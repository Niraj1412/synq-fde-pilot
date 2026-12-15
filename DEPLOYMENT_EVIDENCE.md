# Deployment evidence

Complete this after deploying; redact all credentials and connection strings.

## Neon

- Project: `nameless-brook-97020313`
- Disposable branch/database: `migration-rehearsal` / `neondb`
- Region: AWS Asia Pacific 1 (Singapore)
- Migration command: `python scripts/migrate.py`
- First run: `applied 001_initial.sql`
- Second run: completed successfully with no pending-version output
- Verification command: `python scripts/verify_database.py`
- Verification output: `migrations=['001_initial.sql']`, `expected_tables=3`
- Connection mode: direct endpoint for rehearsal migrations; credentials redacted
- Production branch/database: `production` / `neondb`
- Production connection check: pooled application URL and direct migration URL resolve to the same endpoint
- Production first migration run: `applied 001_initial.sql`
- Production second migration run: completed successfully with no pending-version output
- Production verification: `migrations=['001_initial.sql']`, `expected_tables=3`

## Service

- Hosting platform and immutable release/image identifier:
- Public or temporary demo URL:
- Local service against pooled Neon production `/readyz`: `{"status":"ready"}`
- Fixture replay summary: `applied, applied, applied, stale, retry, duplicate_revision, applied, applied, stale, applied, applied, expected 409`
- Alder Operations: `answered`, net 30, citation `terms-02` revision 1
- Alder Finance: `conflicting_evidence`, citations `terms-01` revision 3 (net 45) and `terms-02` revision 1 (net 30)
- Birch Operations: `answered`, net 90, citation `terms-01` revision 1
- Isolation result: Alder and Birch records with identical supplier/document IDs remained separate; Operations did not receive Alder Finance-only evidence

## Rollback rehearsal

- Previous image/release selected:
- Evidence that a record ingested by the newer release remained readable:

## Offline fallback

If the hosted demo is unavailable, run the pinned local Postgres container and service using the README commands, replay `fixtures/events.jsonl`, and run `python -m pytest -q`. Attach the latest redacted hosted smoke output so the reviewer can distinguish hosting availability from application behavior.
