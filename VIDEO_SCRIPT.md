# Coding-assistant disclosure video outline

Target length: 60 to 90 seconds. Record this in your own voice and adjust any statement that is not personally true.

## Suggested script

Hi, I’m Niraj. This is my Synq AI Forward Deployed Engineer exercise.

I used a coding assistant to help scaffold the FastAPI service, SQL migration, integration tests, deployment configuration, and documentation. I treated its output as a draft rather than as proof of correctness.

I personally reviewed the full request-to-database path, especially credential-derived company scope, role-based visibility, transaction boundaries, advisory-lock ordering, stale revisions, withdrawals, and exact citation extraction.

I ran the tests against real PostgreSQL rather than an in-memory mock. One real run caught an invalid NUL-delimited PostgreSQL advisory-lock key. I changed it to a canonical JSON lock key and reran the suite. I also verified the two-connection concurrency test preserves the highest revision.

Finally, I replayed the complete fixture, rehearsed the migration on a disposable Neon branch, deployed the service on Render, and manually checked readiness, retry handling, company isolation, Finance conflicts, and exact citations. During the live interview I will explain and modify the submitted code without AI tools.

## Recording checklist

- Show your face or screen as requested by the submission form.
- Do not show `.env`, connection strings, bearer tokens, or Render/Neon secret fields.
- Briefly show the repository, the `8 passed` verification record, and the live `/readyz` result.
- Export to a common format such as MP4 and verify playback before uploading.
