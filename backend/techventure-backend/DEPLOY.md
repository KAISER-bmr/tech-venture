# TECHVENTURE backend: deployment notes for the IT team

A FastAPI service (Docker image from `backend/Dockerfile`) on port 8000, using PostgreSQL (RDS) and one private S3 bucket.

## Environment variables
| Variable | Value |
| --- | --- |
| `DB_SECRET_ARN` | ARN of the Secrets Manager secret holding the database login (the standard RDS format: `username`, `password`, `host`, `port`, `dbname`). Use this in production. |
| `DB_HOST` | The RDS endpoint. Needed when the secret has no `host` (secrets that RDS manages itself hold only `username` and `password`). Optional: `DB_PORT`, `DB_NAME` (default `techventure`). |
| `DATABASE_URL` | Only for local development. Leave unset in production. |
| `AWS_REGION` | e.g. `ap-south-1` |
| `S3_BUCKET` | Bucket for resumes and pitch decks. If unset, uploads are switched off and the job fair form works without a resume. |
| `CORS_ORIGINS` | Exact frontend address, e.g. `https://techventure.college.edu` |
| `APP_ENV` | `production`. The API then refuses to start unless `TRUSTED_PROXY_HOPS` and a real `CORS_ORIGINS` are set. |
| `TRUSTED_PROXY_HOPS` | Proxies in front of the API: `1` behind an ALB, `2` behind CloudFront and an ALB. Leave `0` only if nothing is in front. Wrong values weaken the rate limit. |
| `MAX_BODY_BYTES` | `262144` (JSON requests; PDFs go straight to S3) |
| `EVENT_YEAR`, `SESSION_HOURS` | `2027`, `8` |
| `RATE_REGISTER_PER_MIN`, `RATE_PRESIGN_PER_MIN`, `RATE_LOGIN_PER_MIN` | `60`, `30`, `20` (per visitor IP, per running copy) |

No AWS access keys are used anywhere. The server must run with an IAM role.

The container starts Uvicorn with `--no-proxy-headers`, so the visitor address is only ever taken from `X-Forwarded-For` by the API itself, using `TRUSTED_PROXY_HOPS`. Do not set `FORWARDED_ALLOW_IPS` or remove that flag.

## IAM role of the server (least privilege)
```json
{"Version": "2012-10-17", "Statement": [
 {"Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "<DB_SECRET_ARN>"},
 {"Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject"], "Resource": "arn:aws:s3:::<BUCKET>/*"}]}
```
(Add `kms:Decrypt` on the key if the secret or bucket uses a custom KMS key.)

## S3 bucket
- Block all public access. Turn on default encryption.
- CORS rule so browsers can upload: allowed origin = the frontend address, method `POST`, any header.
- Lifecycle rule: delete objects under the prefix `pending/` after 2 days. Files that are never attached to a registration are cleaned up automatically. `documents/` is kept.
- Staff download resumes through the API, which returns a link that works for 5 minutes.

## Database secret
Either use the secret RDS creates for the master user (and set `DB_HOST`), or better, create a separate database user for the app and store its login in the format above. The API reads it once at start. After a password rotation, restart the containers.

## Load balancer (ALB)
- Target group health check: path `/health/live`, interval 15 s, healthy 2, unhealthy 3. Do not use `/health/ready`: a short database problem would then remove every server at once.
- Idle timeout 60 s (the default). The container's keep-alive is 75 s on purpose.
- Deregistration delay 30 s (the container stops gracefully for up to 30 s).
- HTTPS listener only, with HTTP redirected to HTTPS. Keep the API and database ports closed to the internet.
- Attach AWS WAF with a rate-based rule, e.g. 1,000 requests per 5 minutes per IP (campus networks share addresses, so avoid going lower). This is the shared limit across all servers. The API's own limiter is a second line of defence per server.

## Monitoring (CloudWatch)
- Ship the container's standard output to CloudWatch Logs. Every request prints one JSON line in CloudWatch Embedded Metric Format, so CloudWatch automatically creates metrics `LatencyMs`, `Errors4xx` and `Errors5xx` in the namespace `TechVenture`, per route. Health checks and personal data are not logged.
- Suggested alarms:
  - ALB `UnHealthyHostCount` above 0 for 3 minutes.
  - ALB `HTTPCode_Target_5XX_Count` above 5 in 5 minutes.
  - `TargetResponseTime` p95 above 2 s.
  - `TechVenture Errors5xx` on `/api/registrations`, above 0 for 5 minutes.
  - RDS `CPUUtilization` above 80%, `DatabaseConnections` near the limit, `FreeStorageSpace` low.
- Check `/health/ready` from a CloudWatch Synthetics canary or Route 53 health check.

## First deployment
1. Create the database, its secret and the S3 bucket as above.
2. Build: `docker build -t techventure-api ./backend`
3. Create the tables: `docker run --rm --env-file prod.env techventure-api alembic upgrade head`. The migration needs the `pg_trgm` extension. If the database user cannot create extensions, an administrator runs `CREATE EXTENSION pg_trgm;` once.
4. Start (at least two copies behind the ALB): `docker run -d --restart=always -p 8000:8000 --env-file prod.env techventure-api`
5. Create the first admin: `docker run --rm --env-file prod.env techventure-api python -m app.cli ADMIN_EMAIL 'LONG-PASSWORD-12+' super_admin`
6. Check `https://API_URL/health/ready`.

Every later release: rebuild, run step 3 again (safe to repeat), restart.

## Before the event
**All events are closed (`draft`) until an organizer opens them.** After deploying (and after upgrading an existing database), log in as an admin and call:
- `PATCH /api/admin/events/hackathon` with `{"registration_state": "open", "opens_at": "2027-01-10T09:00:00+05:30", "closes_at": "2027-02-10T23:59:00+05:30", "min_team_size": 2, "max_team_size": 4}` (repeat for `startup` and `job_fair`). Dates must include a time zone.
- Use `"registration_state": "closed"` to stop registrations immediately.
Each copy of the API opens up to 15 database connections. Turn on daily RDS backups.
At the load balancer or proxy also limit request bodies to 1 MB (nginx: `client_max_body_size 1m;`). The API itself returns 413 above `MAX_BODY_BYTES`.

## Not included yet
Malware scanning of uploads, admin MFA, email and phone verification, confirmation emails (rows wait in the `outbox` table), a shared Redis rate limiter and load tests. Do not treat the system as production-complete until the first four are done.
