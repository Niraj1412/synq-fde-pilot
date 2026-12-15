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

- Hosting platform: Render Web Service (Docker, Singapore, free plan)
- Immutable release: Git commit `8bc9706608b728fafd4c7a51a04aa3814bfdd3cc`; Render deploy `dep-dcgirt0473hc73agfcn0`
- Public demo URL: `https://synq-fde-pilot.onrender.com`
- Deploy result: `Deploy succeeded | Live` on 15 December 2026; duration `1m 37s`
- Hosted `/readyz`: HTTP 200, `{"status":"ready"}`
- Hosted authenticated ingestion retry: HTTP 200, `{"status":"retry"}`
- Local service against pooled Neon production `/readyz`: `{"status":"ready"}`
- Fixture replay summary: `applied, applied, applied, stale, retry, duplicate_revision, applied, applied, stale, applied, applied, expected 409`
- Alder Operations: `answered`, net 30, citation `terms-02` revision 1
- Alder Finance: `conflicting_evidence`, citations `terms-01` revision 3 (net 45) and `terms-02` revision 1 (net 30)
- Birch Operations: `answered`, net 90, citation `terms-01` revision 1
- Isolation result: Alder and Birch records with identical supplier/document IDs remained separate; Operations did not receive Alder Finance-only evidence
- Hosted answer smoke checks reproduced all three answer results above with HTTP 200 responses.
- Final bearer credentials were rotated on 15 December 2026 and stored only in gitignored local files and Render's secret manager; values are intentionally redacted.
- Final credential deployment: Render deploy `dep-dcgm4m61egvs73dus0mg`, `Live`, duration `30.4s`.
- Post-rotation smoke check: `/readyz` HTTP 200 `ready`; authenticated fixture retry HTTP 200 `retry`; Alder Operations HTTP 200 `answered`, net 30, one citation; Alder Finance HTTP 200 `conflicting_evidence`, two citations; Birch Operations HTTP 200 `answered`, net 90, one citation.
- Post-rotation rollback probe: Alder Operations HTTP 200 `answered`, net 17, one citation.
- Final local verification on 15 December 2026: `python -m pytest -q -p no:cacheprovider` completed with `8 passed in 3.11s`, including the real concurrent-connection test.
- Final container verification: `docker build -t synq-fde-pilot:submission .` completed successfully.

## Rollback rehearsal

- Probe created before rollback review: event `rollback-probe-20261215`, document `rollback-probe-01`; hosted ingestion returned HTTP 200 `applied`, and the Operations answer returned HTTP 200 `answered`, net 17 with the exact citation.
- Previous release reviewed: Git commit `8bc9706608b728fafd4c7a51a04aa3814bfdd3cc`, Render deploy `dep-dcgirt0473hc73agfcn0`.
- Render's confirmation showed that this rollback would also restore the pre-rotation `DATABASE_URL` and disable auto-deploy. The rollback was deliberately cancelled because the old database password had already been revoked; completing it would have broken readiness rather than testing application rollback.
- Safe production procedure: keep Neon untouched, deploy the previous immutable application image with the current secret set, verify `/readyz`, and query the probe document. Rehearse that complete action on a separate Render service when configuration history contains revoked credentials.

## Offline fallback

If the hosted demo is unavailable, run the pinned local Postgres container and service using the README commands, replay `fixtures/events.jsonl`, and run `python -m pytest -q`. Attach the latest redacted hosted smoke output so the reviewer can distinguish hosting availability from application behavior.
