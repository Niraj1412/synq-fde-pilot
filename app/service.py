import hashlib
import json
import re
from dataclasses import dataclass

from psycopg import AsyncConnection

from app.models import AnswerResponse, Citation, Event


@dataclass(frozen=True)
class EventResult:
    status: str


class EventConflict(Exception):
    pass


def _canonical_hash(value: dict) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def event_hashes(event: Event) -> tuple[str, str, dict]:
    payload = event.model_dump(exclude_none=True)
    business = {"operation": event.operation}
    if event.operation == "upsert":
        business.update(
            supplier=event.supplier,
            visibility=event.visibility,
            excerpt=event.excerpt,
        )
    return _canonical_hash(payload), _canonical_hash(business), payload


async def ingest_event(conn: AsyncConnection, company: str, event: Event) -> EventResult:
    payload_hash, business_hash, payload = event_hashes(event)

    async with conn.transaction():
        # Two namespaces and a fixed acquisition order prevent event-ID and document races.
        await conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (json.dumps(["event", company, event.event_id], separators=(",", ":")),),
        )
        await conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (json.dumps(["document", company, event.document_id], separators=(",", ":")),),
        )

        existing_id = await conn.execute(
            "SELECT payload_hash FROM document_events WHERE company = %s AND event_id = %s",
            (company, event.event_id),
        )
        row = await existing_id.fetchone()
        if row is not None:
            if row[0] != payload_hash:
                raise EventConflict("event_id already exists with different contents")
            return EventResult("retry")

        existing_revision = await conn.execute(
            """
            SELECT business_hash
            FROM document_events
            WHERE company = %s AND document_id = %s AND revision = %s
            """,
            (company, event.document_id, event.revision),
        )
        row = await existing_revision.fetchone()
        if row is not None:
            if row[0] != business_hash:
                raise EventConflict("document revision already exists with different business fields")
            status = "duplicate_revision"
        else:
            current = await conn.execute(
                "SELECT revision FROM documents WHERE company = %s AND document_id = %s",
                (company, event.document_id),
            )
            current_row = await current.fetchone()
            status = "stale" if current_row is not None and current_row[0] > event.revision else "applied"

        await conn.execute(
            """
            INSERT INTO document_events
                (company, event_id, document_id, revision, operation, supplier,
                 visibility, excerpt, payload, payload_hash, business_hash, outcome)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s)
            """,
            (
                company, event.event_id, event.document_id, event.revision,
                event.operation, event.supplier, event.visibility, event.excerpt,
                json.dumps(payload), payload_hash, business_hash, status,
            ),
        )

        if status == "applied":
            await conn.execute(
                """
                INSERT INTO documents
                    (company, document_id, revision, operation, supplier, visibility, excerpt, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, now())
                ON CONFLICT (company, document_id) DO UPDATE SET
                    revision = EXCLUDED.revision,
                    operation = EXCLUDED.operation,
                    supplier = EXCLUDED.supplier,
                    visibility = EXCLUDED.visibility,
                    excerpt = EXCLUDED.excerpt,
                    updated_at = now()
                """,
                (
                    company, event.document_id, event.revision, event.operation,
                    event.supplier, event.visibility, event.excerpt,
                ),
            )

    return EventResult(status)


PAYMENT_LINE = re.compile(r"Payment terms: net ([1-9][0-9]*) days\.")


async def answer_question(
    conn: AsyncConnection,
    company: str,
    role: str,
    supplier: str,
) -> AnswerResponse:
    visibility_filter = "" if role == "finance" else "AND visibility = 'operations'"
    cursor = await conn.execute(
        f"""
        SELECT document_id, revision, excerpt
        FROM documents
        WHERE company = %s
          AND operation = 'upsert'
          AND lower(btrim(supplier)) = lower(btrim(%s))
          {visibility_filter}
        ORDER BY document_id, revision
        """,
        (company, supplier),
    )
    citations_by_term: dict[int, list[Citation]] = {}
    async for document_id, revision, excerpt in cursor:
        for line in excerpt.splitlines():
            match = PAYMENT_LINE.fullmatch(line)
            if match:
                days = int(match.group(1))
                citations_by_term.setdefault(days, []).append(
                    Citation(document_id=document_id, revision=revision, line=line)
                )

    citations = [citation for group in citations_by_term.values() for citation in group]
    if not citations:
        return AnswerResponse(status="insufficient_evidence", citations=[])
    if len(citations_by_term) > 1:
        return AnswerResponse(status="conflicting_evidence", citations=citations)
    days = next(iter(citations_by_term))
    return AnswerResponse(status="answered", net_days=days, citations=citations)

