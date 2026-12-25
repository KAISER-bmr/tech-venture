# Testing and release gate

## Automated verification

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The 45-test suite includes the v2 forms, boundary tests, PDF validation, private local upload and mocked S3 rollback tests. The suite starts from an empty database, applies the actual initial Alembic
migration and verifies every public registration form, full combined-event
team and recruiter flows, validation, duplicate claims across contracts,
concurrent duplicate/retry behavior, idempotency, closed events, receipt
lookup, admin authorization/revocation, login rate limit, status transitions,
CSV formula sanitization, CORS/body limits and mocked SES delivery/retry.

The default runs against a temporary SQLite file; production requires PostgreSQL.
For PostgreSQL tests, create a separate empty PostgreSQL database and set
TEST_DATABASE_URL to its psycopg URL before running pytest. This suite deletes
its own application rows between cases and refuses any pre-existing tables.
The included GitHub workflow runs tests against a fresh PostgreSQL 16 service
and builds the Docker container. It assumes this extracted project is the repo
root; if kept in a monorepo backend/ directory, set working-directory and
Docker context accordingly.

The AWS team should run the real PostgreSQL job, test certificate validation,
verify RDS backup/restore, and inspect dependency and image vulnerabilities.

## Locust — staging only

Start a separate local or staging API with EMAIL_MODE=disabled,
ALLOW_SIMPLE_REGISTRATIONS=true, and a disposable database. The test uses
synthetic contacts and writes real database rows. Never run it against
production or a shared participant database.

For PowerShell:

```powershell
$env:I_UNDERSTAND_SYNTHETIC_TEST_DATA="yes"
locust -f tests/locustfile.py --host http://localhost:8000
```

Use http://localhost:8089, starting with a low user count. Record API p50/p95,
failures, rate-limit responses, CPU/memory, DB connections and transaction
latency. Raise staging-only limits if necessary to isolate throughput testing;
do not weaken production protections. Increase concurrency gradually with the
college's authorized test environment and approval. Afterward, clean only the
disposable test data.

## Actual release gates

- Confirm official team size, registration windows and duplicate policy.
- Match all current frontend field names/types to the OpenAPI contract.
- Confirm frontend displays backend receipt, real registration error and status.
- Confirm admin auth/MFA policy and restrict data access/exports.
- Pass real PostgreSQL integration, migration and concurrency tests.
- Pass staging user acceptance, WAF tests, backup/restore and measured peak-load
  targets.
- Verify TLS, secrets, IAM, CORS, private DB and no PII in production logs.
- Decide whether resume/pitch uploads and transactional email are required.
- Only then enable real registration in production.

This is a deployable application source package, not a completed infrastructure
deployment or a security certification.
