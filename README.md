# Synq procurement evidence pilot

A small FastAPI/PostgreSQL service that ingests an unreliable document feed and answers the supported payment-terms question with exact citations. Company and role scope always come from the bearer credential; neither can be selected in a request.

## Design

`POST /events` validates the complete body before opening its transaction. Inside one transaction it takes an event-ID advisory lock and then a company/document advisory lock. This fixed ordering serializes both kinds of race without relying on connection session state. It then:

1. identifies an exact event retry or rejects a changed event ID;
2. identifies an identical duplicate revision or rejects changed business fields, including for stale revisions;
3. records the event outcome and updates the current document only for a higher revision.

Withdrawals are current-document tombstones. A delayed lower upsert is recorded as stale and cannot revive one. `documents` contains only each document's latest state; `document_events` is the immutable ingestion history.

`POST /answers` queries only the credential's company and permitted current rows. It never falls back to an older revision. A payment term must occupy an entire line matching `Payment terms: net N days.` with positive `N`. Agreement produces an answer, disagreement produces all citations without choosing a value, and absent/inaccessible evidence produces the same insufficient-evidence shape.

## Local setup 

Requirements: Python 3.12 and Docker.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
docker compose up -d --wait
python scripts/generate_credentials.py
python scripts/migrate.py
python scripts/run_local.py
```

The local launcher selects the event loop Psycopg requires on Windows. Container and hosted Linux deployments continue to use the Dockerfile's Uvicorn command.

Verify the applied migration without printing connection details:

```powershell
python scripts/verify_database.py
```

The credential generator preserves an existing gitignored `.env`, appends `CREDENTIALS_JSON`, and creates the matching gitignored `demo_tokens.json` file without printing secrets. It refuses to rotate existing credentials implicitly. The application uses the pooled `DATABASE_URL`. The migration runner loads `.env` and prefers the direct `MIGRATION_DATABASE_URL`, falling back to `DATABASE_URL` for local development. Tests use `TEST_DATABASE_URL` or the compose default.

Rotate all six demo bearer credentials explicitly with `python scripts/generate_credentials.py --rotate`, then replace the hosted `CREDENTIALS_JSON` secret and repeat the smoke checks. The command preserves database URLs and never prints token values.

Replay the supplied fixture in a second shell:

```powershell
python scripts/replay.py fixtures/events.jsonl
```

The replay reports every response and continues through the fixture's intentional final Alder `409`. On a clean database, expected statuses include `applied`, `stale`, `retry`, and `duplicate_revision`.

Query example (substitute a token from the private `demo_tokens.json` file):

```powershell
curl.exe -sS http://localhost:8000/answers `
  -H "Authorization: Bearer <private-reader-token>" `
  -H "Content-Type: application/json" `
  -d '{"supplier":"Kite Bearings","question":"What are the payment terms?"}'
```

## Tests

The suite requires real PostgreSQL and truncates only the two application tables in the configured test database.

```powershell
docker compose up -d --wait
$env:TEST_DATABASE_URL='postgresql://postgres:postgres@localhost:55432/synq_test'
python -m pytest -q
```

`test_real_concurrent_connections_preserve_highest_revision` issues simultaneous writes over two independent PostgreSQL connections and asserts revision 11 is final. The suite also covers tombstone/stale behavior, retries, duplicate and conflicting revisions, stale conflicts, malformed-input atomicity, visibility, role, and company isolation.

## Container and deployment

Build with `docker build -t synq-fde-pilot .`. Run migrations as a release step using the same image and direct `DATABASE_URL`, then start the web command from the Dockerfile. Supply `DATABASE_URL` and `CREDENTIALS_JSON` through the hosting platform's secret manager, never image build arguments.

For Render, `render.yaml` defines a Singapore Docker web service with `/readyz` health checks. Its two secrets use `sync: false`, so Render prompts for them during Blueprint creation and they never enter source control. Migrations remain a deliberate release step using the direct Neon URL; the running service receives only the pooled `DATABASE_URL` and application credentials.

For Neon, use its pooled connection string as `DATABASE_URL` for the web service because requests are short transactions and no logic depends on session state. Use a direct connection string as `MIGRATION_DATABASE_URL` for `scripts/migrate.py`. SSL settings are carried in Neon-provided URLs. Keep pool size within the deployment and Neon connection budgets.

A migration rehearsal should create a disposable Neon branch (or database), point `DATABASE_URL` at its direct URL, run `python scripts/migrate.py` twice to prove idempotent tracking, start the service against its pooled URL, and check `/readyz`. Save redacted command output showing the branch/database name, migration version, readiness response, and a fixture answer. Do not capture connection strings or bearer tokens.

Deployment evidence is environment-specific and is intentionally not fabricated in this repository; use [DEPLOYMENT_EVIDENCE.md](DEPLOYMENT_EVIDENCE.md) to record it. Actual local Postgres, migration, image-build, and fixture results are recorded in [VERIFICATION.md](VERIFICATION.md).

## API summary

- `GET /healthz`: process liveness; no database call.
- `GET /readyz`: database connectivity and migration-table readiness.
- `POST /events`: feed credential only; success body is `{"status":"applied|stale|retry|duplicate_revision"}`. Conflicts return `409`; validation returns `422`.
- `POST /answers`: operations/finance readers only. Only the documented literal question is supported (case and surrounding whitespace ignored); other questions return `422`.

## Release rollback

Database migrations are forward-only and applied before app rollout. To stop a bad release, route traffic back to the previous immutable app image while leaving Neon untouched; newly ingested records remain. Schema changes must remain backward compatible for at least one app version. A corrective forward migration is safer than rolling data back. See [OPERATIONS.md](OPERATIONS.md).

## Assistant disclosure

Coding assistance helped draft the service structure, SQL, tests, and documentation. I personally reviewed the transaction and authorization boundaries and ran the complete suite against real PostgreSQL. The first real run caught an invalid NUL-delimited advisory-lock key; it was replaced with a canonical JSON lock key and the suite was rerun. Before submitting, the candidate should be able to explain and modify every path, especially `ingest_event`.

A short recording outline is available in [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md); record it in your own words so the personal-verification statements remain accurate.
