# AWS deployment handoff for the PCU cloud team

The source is Docker-ready; the AWS services and permissions are not
provisioned by this archive. The college must confirm available region,
budget, quotas, DNS ownership, expected concurrency, and official event dates.

## Proposed architecture

```text
React/Vite (Vercel initially; university hosting optional)
  -> HTTPS API subdomain / college DNS
  -> AWS WAF (attached to public ALB)
  -> Application Load Balancer + ACM TLS certificate
  -> ECS Fargate tasks (private app subnets)
  -> Amazon RDS PostgreSQL (private DB subnets)
                       + Secrets Manager / CloudWatch
                       + optional SES worker
```

ECR stores the container image. An ECS execution role lets the task pull it,
write logs and retrieve assigned secrets. The API task role needs no broad AWS
permissions. A separate worker role gets scoped SES sending permissions.
No static AWS access keys should be used by the backend.

## 1. Networking and database

Create/use a VPC with public ALB subnets and private app/DB subnets across
multiple availability zones. Security groups:

- ALB: HTTPS ingress; HTTP only to redirect to HTTPS.
- ECS: port 8000 only from the ALB security group; no public IP.
- RDS: PostgreSQL port 5432 only from approved API/worker/migration security
  groups. No public DB endpoint or direct frontend access.

Set up private endpoint/NAT connectivity as appropriate for ECR image pulls,
CloudWatch Logs, Secrets Manager, and SES API access. Confirm applicable
service/region-specific endpoints with the college cloud team.

Provision an encrypted RDS PostgreSQL instance and fresh database.
Enable automated backups and retention appropriate to the event, alarms,
and a tested restore. Decide Multi-AZ and sizing based on budget/availability.
Use separate privileged migration and least-privilege application DB accounts.
Give the runtime user only required DML on the application schema; migration
role gets schema change rights. PostgreSQL credentials belong in Secrets Manager.

Download the correct current AWS RDS CA bundle directly from official AWS RDS
documentation and place it at `certs/rds-ca-bundle.pem` before building.
The production configuration requires hostname-verifying database TLS:
```text
postgresql+psycopg://APP_USER:URL_ENCODED_PASSWORD@RDS_HOST:5432/techventure?sslmode=verify-full&sslrootcert=/app/certs/rds-ca-bundle.pem
```

Use the real RDS hostname, not an arbitrary IP or certificate-mismatching alias.
Keep the entire DB URL in a Secrets Manager secret; use a separate migration
DB URL secret for the one-off migration task.

## 2. Build and deploy

1. Run CI tests against PostgreSQL 16, then build Docker image.
2. College team publishes an immutable image tag/digest to ECR.
3. Create CloudWatch log groups and appropriate IAM roles. Fill the explicit
   placeholders in `deploy/aws/ecs-api-task.template.json`.
4. Create a **one-off** ECS task from the same image and migration DB secret.
   Override its container command to `alembic upgrade head`.
   Run successfully before deploying API tasks; do not run schema migrations
   at the startup of every replica.
5. Provision an application load balancer, HTTPS listener (ACM certificate),
   target group using port 8000, target type ip and /health/ready health check.
6. Create an ECS service using private subnets, no public task IP, desired count
   of at least two tasks for availability if budget allows. Use ECS rolling
   deployments and service autoscaling informed by measured CPU, memory and
   response latency.
7. Map the university-approved API DNS name to the load balancer. Set exact
   HTTPS frontend origins in CORS_ORIGINS. Set WAF protections.
8. Create the first approved admin through a secured operator mechanism, e.g.
   an ECS Exec session with the organization's MFA and audit controls:
   `python -m app.cli create-admin name@university.edu --role super_admin`.
9. Set the frontend's VITE_API_BASE_URL to the HTTPS API origin and deploy.
   Run smoke tests with a separate staging database.
10. Set OPEN_EVENTS only after approval. Leave ALLOW_SIMPLE_REGISTRATIONS=false for the actual v2 website.

Production config requires valid HTTPS origins, PostgreSQL SSL verification and
a securely generated RECEIPT_SECRET (keep stable for receipt lookup).
Use a password manager or `python -c "import secrets; print(secrets.token_urlsafe(48))"`
privately to generate it. Do not paste secrets into chat, source, build logs or
Vite variables. Task secret ARN values are placeholders, not actual resources.
ECS-injected secrets are read when the task starts; coordinate explicit rollout
on change. Be aware that changing RECEIPT_SECRET invalidates existing lookup
tokens.

## 3. Traffic and security

Configure AWS WAF managed common protections and scoped rate-based rules for
registration, status lookup and login. Add bot challenge/CAPTCHA protection if
necessary, testing real campus/NAT traffic to avoid blocking legitimate users.
Set `TRUST_ALB_FORWARDED_FOR=true` only when the backend can be reached solely
through a trusted ALB that appends the connecting IP to X-Forwarded-For. Under
any other topology leave false or implement the appropriate trusted proxy
policy. Disable direct access to tasks. CORS is a browser policy, not an
authentication mechanism.

The app includes distributed DB rate buckets; use WAF/ALB to reject abusive
traffic before consuming application and database resources. Set CloudWatch
alarms on 5xx/latency, ECS CPU/memory/restarts, RDS connections/storage/CPU
and email queue failures. Set a scheduled one-off task using
`python -m app.cli cleanup` to delete expired session and rate-limit rows (e.g.
daily). Keep logs free of participant details; review AWS and application logging
configuration. Use TLS, restrictive IAM, deployment audit trails, dependency
and image vulnerability scanning, and separate staging/production data.

Session roles do not replace university-approved MFA/SSO. The supplied admin
login is password + short-lived opaque token, not Cognito/MFA. Before go-live
with real personal data, PCU should require an approved identity/MFA solution
(or restrict admin access via approved SSO-protected infrastructure), audit
who can read/export PII, and confirm consent wording and retention/deletion
process.

Do not treat the event's total visitor estimate as peak concurrent requests.
Adjust DB pool/overflow and task count together. For example, 2 API tasks with
5 base connections plus 5 overflow each can open up to 20 DB connections for
API alone; reserve headroom for workers, migrations and RDS administration.
Scale based on results, not guesses.

## 4. Optional registration confirmation emails

- Verify a university-controlled sender/domain in SES in the selected region;
  configure DKIM and request SES production access if appropriate.
- Create separate least-privilege SES task role using the policy template;
  scope identity/sender to the verified address.
- Set EMAIL_MODE=ses and SES_SENDER_EMAIL on both API and worker. Fill worker
  task template and run a separate ECS service with no public endpoint.
- Database jobs are committed with successful registrations. A worker claims
  jobs, uses an expiring lease, retries with backoff and records final failure.
  A crash after SES accepts but before DB commit can cause repeat email delivery
  (at-least-once semantics); duplicate registrations are not created.
- Monitor failures and delivery/bounce metrics. The app does not yet include
  bounce/complaint webhook processing; the college must configure SES feedback
  and suppression handling. Do not load-test real SES sending.

SES is disabled until authorized. No email will be sent from tests.

## 5. Optional Job Fair resumes

The actual website accepts optional PDF resumes up to 5 MiB. Its dedicated
multipart endpoint stores a quarantine object and metadata atomically with
registration to the extent the DB/storage transaction permits. S3 and DB
commits are not a distributed atomic transaction: reconcile orphan objects
after crashes or ambiguous commits. Keep RESUME_BACKEND=disabled initially.

Before allowing real resumes, provision a private, encrypted bucket with
Block Public Access, least-privilege IAM and restricted quarantine prefix.
Configure `RESUME_BACKEND=s3`, `RESUME_S3_BUCKET` and if required
`RESUME_S3_KMS_KEY_ID`, alongside AWS_REGION. The API task role needs
s3:PutObject restricted to quarantine/resumes/*; an example policy template
is supplied. A KMS-encrypted bucket requires the appropriate narrow KMS
permissions, reviewed by the cloud team. Supply no static credentials.

Configure malware scanning and a trusted clean-object promotion workflow,
access logs, retention and orphan reconciliation. The API checks size and
PDF signature/trailer only; it has no scanner and no public or admin
download route. Do not open quarantined documents or enable real resume
collection until authorized clean-file retrieval is designed and tested.
If upload is disabled, a candidate can still register without a resume.

## 6. Alternative if college provides EC2 only

The same Docker image can run on EC2 behind an HTTPS reverse proxy or ALB,
using an IAM instance role, private RDS and Secrets Manager. The college
would own OS updates, container supervision, scaling and network rules.
Do not expose port 8000 directly to the public Internet. Docker Compose is
a local development convenience, not a production RDS deployment plan.

## Delivery responsibilities

Developers: frontend contract verification, backend code, tests, migrations,
Docker source, fixes, integration and staging tests.
College cloud team: RDS/VPC/ECS/ECR/IAM/ACM/WAF/DNS, secure secrets, logging,
backup and restore, SES approval and launch sign-off.
