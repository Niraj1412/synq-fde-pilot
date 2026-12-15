# Local verification record

Verified on 15 December 2026 against PostgreSQL 17.2 in Docker.

## Automated tests

Command: `python -m pytest -q`

Result: `8 passed in 1.11s`

This includes the two-independent-connection concurrency test in `tests/test_events.py`.

## Container build

Command: `docker build -t synq-fde-pilot:local .`

Result: successful build of the Python 3.12.8 slim image with pinned direct dependencies.

## Migration rehearsal

On a fresh disposable local database, the first `python scripts/migrate.py` printed `applied 001_initial.sql`. The second invocation completed with no pending migration output.

## Fixture smoke check

The built image ran against the rehearsed database. `/readyz` returned `{"status":"ready"}`. Full fixture replay produced:

```text
applied, applied, applied, stale, retry, duplicate_revision,
applied, applied, stale, applied, applied, expected 409
```

The final Alder Finance query for Kite Bearings returned `conflicting_evidence` with exact citations from `terms-01` revision 3 (`net 45`) and `terms-02` revision 1 (`net 30`). This is the correct result because newer revision only replaces its own document.

This is local fallback evidence, not Neon deployment evidence. Neon proof still needs to be captured in `DEPLOYMENT_EVIDENCE.md` using the candidate's account and hosting environment.
