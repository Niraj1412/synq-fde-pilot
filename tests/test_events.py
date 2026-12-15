import asyncio

from psycopg import AsyncConnection

from app.models import Event
from app.service import ingest_event
from tests.conftest import TEST_DATABASE_URL, auth


def upsert(event_id: str, revision: int, days: int = 30, document_id: str = "doc-1") -> dict:
    return {
        "event_id": event_id,
        "document_id": document_id,
        "revision": revision,
        "operation": "upsert",
        "supplier": "Kite Bearings",
        "visibility": "operations",
        "excerpt": f"Schedule.\nPayment terms: net {days} days.",
    }


async def test_withdrawal_then_stale_update_keeps_tombstone(post_event, client):
    withdrawn = await post_event(
        "alder-feed-token",
        event_id="withdraw-5",
        document_id="doc-1",
        revision=5,
        operation="withdraw",
    )
    stale = await post_event("alder-feed-token", **upsert("late-4", 4))

    assert withdrawn.json() == {"status": "applied"}
    assert stale.json() == {"status": "stale"}
    answer = await client.post(
        "/answers",
        headers=auth("alder-fin-token"),
        json={"supplier": "Kite Bearings", "question": "What are the payment terms?"},
    )
    assert answer.json() == {"status": "insufficient_evidence", "citations": []}


async def test_retry_duplicate_and_conflicting_revision(post_event):
    event = upsert("first", 3)
    first = await post_event("alder-feed-token", **event)
    retry = await post_event("alder-feed-token", **event)
    duplicate = await post_event("alder-feed-token", **upsert("copy", 3))
    conflict = await post_event("alder-feed-token", **upsert("conflict", 3, days=31))
    changed_id = await post_event("alder-feed-token", **{**event, "revision": 4})

    assert first.json() == {"status": "applied"}
    assert retry.json() == {"status": "retry"}
    assert duplicate.json() == {"status": "duplicate_revision"}
    assert conflict.status_code == 409
    assert changed_id.status_code == 409


async def test_wrong_role_and_company_isolation(post_event, client):
    forbidden = await client.post(
        "/events", headers=auth("alder-ops-token"), json=upsert("x", 1)
    )
    assert forbidden.status_code == 403

    await post_event("alder-feed-token", **upsert("shared-id", 1, days=30))
    await post_event("birch-feed-token", **upsert("shared-id", 1, days=90))
    birch = await client.post(
        "/answers",
        headers=auth("birch-ops-token"),
        json={"supplier": " kite bearings ", "question": " WHAT ARE THE PAYMENT TERMS? "},
    )
    body = birch.json()
    assert body["status"] == "answered"
    assert body["net_days"] == 90
    assert all(citation["document_id"] == "doc-1" for citation in body["citations"])


async def test_real_concurrent_connections_preserve_highest_revision():
    low = Event.model_validate(upsert("low", 10, days=10))
    high = Event.model_validate(upsert("high", 11, days=11))
    conn1 = await AsyncConnection.connect(TEST_DATABASE_URL)
    conn2 = await AsyncConnection.connect(TEST_DATABASE_URL)
    try:
        results = await asyncio.gather(
            ingest_event(conn1, "alder", low),
            ingest_event(conn2, "alder", high),
        )
        assert {result.status for result in results} <= {"applied", "stale"}
        async with await AsyncConnection.connect(TEST_DATABASE_URL) as check:
            row = await (
                await check.execute(
                    "SELECT revision, excerpt FROM documents WHERE company = 'alder' AND document_id = 'doc-1'"
                )
            ).fetchone()
        assert row == (11, "Schedule.\nPayment terms: net 11 days.")
    finally:
        await conn1.close()
        await conn2.close()


async def test_conflict_is_enforced_even_when_revision_is_stale(post_event):
    await post_event("alder-feed-token", **upsert("rev-5", 5, days=50))
    await post_event("alder-feed-token", **upsert("rev-3", 3, days=30))
    conflict = await post_event("alder-feed-token", **upsert("rev-3-other", 3, days=31))
    assert conflict.status_code == 409

