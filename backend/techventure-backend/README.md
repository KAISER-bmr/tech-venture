# TECHVENTURE backend

FastAPI + PostgreSQL. One API serves the public site and the admin dashboard. Deployment notes for IT: `DEPLOY.md`.

## Run locally
    docker compose up --build            # API on http://localhost:8000, docs at /docs
    docker compose run --rm api python -m app.cli you@college.edu 'a-long-password' super_admin
Events start **closed**. Open one with `PATCH /api/admin/events/{code}` and `{"registration_state": "open"}`.

## Test (the tests ERASE the database they use)
    docker compose up -d db
    docker compose exec db createdb -U tv techventure_test
    cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.lock
    export TEST_DATABASE_URL=postgresql+psycopg://tv:tv@localhost:5432/techventure_test
    DATABASE_URL=$TEST_DATABASE_URL alembic upgrade head && python -m pytest -q
The test run refuses to start unless `TEST_DATABASE_URL` names a local database ending in `_test`. Never point it at real data.

## API (JSON; success `{"data": ...}`, errors `{"error": {"code","message","details"}}`)
| Method and path | Who | Notes |
| --- | --- | --- |
| GET `/api/events` | public | team sizes, `registration_state` (draft, open, closed), `registration_open` |
| POST `/api/registrations` | public | team: `events` is startup, hackathon or both. Header `Idempotency-Key` (16-64 chars, new per form, reused on retry). 201 returns `registration_id` and `status_token` |
| POST `/api/registrations/job-fair` | public | individual, same header |
| GET `/api/registrations/{status_token}` | public | status only. Only the secret token works, not the readable ID. Send the token to the participant (in the confirmation email) |
| POST `/api/uploads/presign` | public | see Uploads |
| POST `/api/admin/login`, `/logout` | admin | bearer token (8 h) |
| GET `/api/admin/registrations` | any admin | `event, status, q, city, college, page, page_size` |
| GET `/api/admin/registrations/{id}` | any admin | members and all details |
| PATCH `/api/admin/registrations/{id}` | organizer+ | `{"status","note"}`; rejected and cancelled are final and free the people to re-register |
| PATCH `/api/admin/events/{code}` | organizer+ | `registration_state`, `opens_at`, `closes_at` (with time zone), `min_team_size`, `max_team_size`. Logged |
| GET `/api/admin/analytics` | any admin | totals, per event, combined, cities, last 30 days |
| GET `/api/admin/registrations/export` | organizer+ | CSV of the current filters |
| GET `/api/admin/registrations/{id}/documents/{resume or pitch_deck}` | any admin | 5-minute download link (logged) |

Status codes: 201 created, 401 not logged in, 403 wrong role or registration not open, 404, 409 already registered or final status, 413 body too large, 422 invalid data, 429 rate limit (with `Retry-After`).

## Uploads (resume, pitch deck)
1. `POST /api/uploads/presign` with `{"kind": "resume"}` (or `"pitch_deck"`) returns `{url, fields, key}`.
2. The browser sends a multipart `POST` to `url` with all `fields` plus the PDF as the last field `file`. S3 enforces PDF and the size limit (5 MB resume, 15 MB deck).
3. The form is then submitted with `resume_key` (job fair) or `pitch_deck_key` (Startup Conclave only) set to the returned `key`.
Each key is recorded when issued and works for one registration only, within 30 minutes. The API also checks the file is a real PDF. Uploads are off when `S3_BUCKET` is unset (local development); when set, the job fair resume is required.

## Rules the database enforces
One active team or job fair entry per person per event; at most one leader per team; team size from each event's limits; IDs like `TV-SH-2027-00001`.

## Not built yet
Malware scanning of uploads, admin MFA, email and phone verification, the email worker for the `outbox` table, a shared (Redis) rate limiter, load tests. Downloads are therefore not scan-checked yet.
