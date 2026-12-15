# Operations note

## Readiness and smoke checks

`/healthz` proves the process can serve HTTP. `/readyz` executes a query against `schema_migrations`, so use it for rollout readiness and load-balancer admission. A deployment smoke check should call `/readyz`, ingest a uniquely named disposable document, query it with a same-company reader, verify its exact citation, then withdraw it at a higher revision. Never put tokens, excerpts, or database URLs in screenshots or shared logs.

## Repeated errors after a deploy

Start with status-code and latency counts by route and deployment version. For `5xx`, correlate application exception type with Neon connection and transaction metrics; do not log request bodies, authorization headers, supplier names, excerpts, or answer citations. For repeated `409`, ask the feed owner for event ID, document ID, revision, and their payload hash, then compare to the stored hashes—access to raw payloads should be restricted. For readiness failures, check migration state and connection budget before restarting instances.

If the new version is at fault, route traffic to the previous immutable image. Do not restore or replace the database: events accepted by the bad release must survive. Migrations are designed to be backward compatible; repair data or schema with an reviewed forward migration.

## Helping a customer verify an answer

Collect the company, reader role, supplier spelling, returned document ID/revision, and cited line. Confirm the credential maps to the expected company/role, inspect the latest document row, and compare the cited line byte-for-byte with that revision's excerpt. Check for other visible current documents that create a conflict. Never send Finance evidence to an Operations user; if visibility is the explanation, say only that no accessible supporting evidence exists.

## Known gaps and next priority

This pilot stores demo credentials in process configuration, has no credential rotation endpoint, and has only basic health telemetry. The next priority is production identity integration plus structured, redacted metrics for outcome/status counts. Rate limiting, audit export, and automated retention policy would follow. The payment-line parser is deliberately narrow to match the brief rather than a general document extraction system.

## Review example

Implementation decision: transaction-scoped advisory locks use canonical JSON keys and a fixed event-then-document order. This serializes conflicting identities and revisions across app instances while remaining compatible with pooled connections.

Test that caught a mistake: the real-Postgres run rejected the original NUL-delimited advisory key, a behavior an in-memory test would miss. The concurrent two-connection test also protects against accidentally moving current-state comparison outside the lock/transaction.

