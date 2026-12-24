# TECHVENTURE backend

FastAPI + PostgreSQL. One API serves the public site and the admin dashboard.

## Run locally
    docker compose up --build            # API on http://localhost:8000, docs at /docs
    docker compose run --rm api python -m app.cli you@college.edu 'a-long-password' super_admin

## Test (empties the local database)
    docker compose up -d db
    cd backend && cp .env.example .env
    python -m venv .venv && . .venv/bin/activate && pip install -r requirements.lock
    alembic upgrade head && python -m pytest -q

## API (all JSON; success is `{"data": ...}`, errors are `{"error": {"code","message","details"}}`)
| Method and path | Who | Notes |
| --- | --- | --- |
| GET `/api/events` | public | team sizes, `registration_open` |
| POST `/api/registrations` | public | team: `events` is startup, hackathon or both. Needs header `Idempotency-Key` (8-64 chars, new per form, reused on retry). 201 returns `registration_id` |
| POST `/api/registrations/job-fair` | public | individual, same header |
| GET `/api/registrations/{id}` | public | status only, no personal data |
| POST `/api/admin/login`, `/logout` | admin | returns a bearer token (8 h) |
| GET `/api/admin/registrations` | any admin | `event, status, q, city, college, page, page_size` |
| GET `/api/admin/registrations/{id}` | any admin | members and all submitted details |
| PATCH `/api/admin/registrations/{id}` | organizer+ | `{"status","note"}`; rejected and cancelled are final and free the people to re-register |
| GET `/api/admin/analytics` | any admin | totals, per event, combined, cities, last 30 days |
| GET `/api/admin/registrations/export` | organizer+ | CSV of the current filters |

Status codes: 201 created, 401 not logged in, 403 wrong role or registration closed, 404, 409 already registered or final status, 422 invalid data (or an Idempotency-Key reused with different data), 429 login limit.

## Rules the database enforces
One active team or job fair entry per person per event; at most one leader per team; team size from the events' limits (change them in the `events` table); IDs like `TV-SH-2027-00001` from a locked counter (year from `EVENT_YEAR`).

## Not built yet
The email worker for the `outbox` table (rows are written but nothing sends them), Locust load tests, and the EC2/RDS/CloudFront deployment. The login limiter is per process; add an AWS WAF rate rule in production. Set `CORS_ORIGINS` to the real frontend domain.

## Uploads (resume and pitch deck)
1. `POST /api/uploads/presign` with `{"kind": "resume"}` (or `"pitch_deck"`) returns `{url, fields, key}`.
2. The browser sends a multipart `POST` to `url` with all `fields` plus the PDF as the last field `file`. S3 enforces PDF and the size limit (5 MB resume, 15 MB deck).
3. The browser then submits the form with `resume_key` (job fair) or `pitch_deck_key` (Startup Conclave only) set to the returned `key`. The API checks the file is a real PDF before saving the registration.
Uploads are switched off when `S3_BUCKET` is unset, so local development works without AWS. When it is set, the job fair resume is required.
Admins get a 5-minute download link from `GET /api/admin/registrations/{id}/documents/{resume|pitch_deck}` (logged in `audit_logs`).

## Production settings
Database login from AWS Secrets Manager (`DB_SECRET_ARN`), ALB health checks, rate limits and CloudWatch metrics: see `DEPLOY.md`. Too many requests return 429 with a `Retry-After` header.
