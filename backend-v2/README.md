# TechVenture 2027 — Backend

**Where Innovation Meets Opportunity | PCU**

Hey team! This is the backend connected to our TechVenture 2027 website. It handles registrations for the 36-hour Hackathon, Startup Conclave and Job Fair, saves the data, and gives participants a registration ID. The admin API lets our organizing team manage those registrations.

You do not need an AWS account or Docker to get started. We've kept the local setup simple so everyone can run and test the website on their own laptop.

## 1. Before you start

We're doing this integration on the `aryan` branch. Please work on that branch for testing and coordinate any changes before merging into `main`.

Our repository currently has two backend folders:

```text
Techventure27/
├── frontend/      React website
├── backend/       Existing backend — left untouched
└── backend-v2/    Updated FastAPI backend connected to the website
```

**Use `backend-v2` for the instructions below.** It runs API version **1.1.0**. Do not accidentally start the old backend from `backend` or the original Downloads folder.

Install these tools first:

- Git
- Python 3.12 recommended (the local Windows setup was also run with Python 3.14)
- Node.js LTS and npm for the frontend
- VS Code or an editor of your choice

Docker Desktop is optional. We use SQLite for the simplest local setup and PostgreSQL for production.

## 2. Get the project on your laptop

Once the updated `aryan` branch has been pushed to GitHub, clone the repo using its actual clone URL:

```powershell
git clone --branch aryan "<REPOSITORY-URL>"
cd Techventure27
```

Replace `<REPOSITORY-URL>` with the URL shared by the team. If the cloned folder has a different name, enter that folder instead.

If you already have the repo, make sure you have saved or committed any work you don't want to lose, then open a terminal at its root:

```powershell
git status --short
git fetch origin
git switch aryan
git pull --ff-only origin aryan
```

If the pull cannot fast-forward, stop and coordinate with the team rather than forcing it. If `aryan` hasn't been published yet, ask the team for the integration files rather than starting from an incomplete branch. Once available, verify your branch and folders:

```powershell
git branch --show-current
Get-ChildItem -Name
```

You should see `aryan`, `frontend` and `backend-v2`.

The rest of the main walkthrough is written for Windows PowerShell.

## 3. Start the backend

### Step A — Create a Python environment

From the repository root:

```powershell
cd backend-v2
py -0p
py -3.12 -m venv .venv
```

If you only have Python 3.14 installed, use `py -3.14 -m venv .venv` instead. Python 3.12 is what the Docker image uses.

Install the backend dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The virtual environment keeps the project's Python packages separate from the rest of your laptop. We call its Python executable directly, so you do not need to change PowerShell's script execution policy.

### Step B — Set up the local environment file

Make a local copy of our example configuration (only if you don't already have one):

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
notepad .env
```

In that file, update these settings. Keep the other values from the example.

```dotenv
ENVIRONMENT=development
DATABASE_URL=sqlite:///./techventure-dev.db
OPEN_EVENTS=hackathon,startup,job_fair
ALLOW_SIMPLE_REGISTRATIONS=false
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
EMAIL_MODE=disabled
RESUME_BACKEND=local
RESUME_LOCAL_DIR=./private_uploads
```

The database will be a file on your laptop, not the college's AWS database. No cloud keys or live email credentials are required.

The example receipt secret is only for fictional, disposable tests. To set your own random local secret, run:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Put the generated value into the existing `RECEIPT_SECRET` setting in `.env`. Keep it private and stable; changing it invalidates existing receipt lookup tokens. Never use the example secret in production.

### Step C — Create the database tables

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Alembic applies the database migrations. For this version, the current revision should be `0002 (head)`.

Do this in `backend-v2` with its own database. Do not run these migrations against the other backend's database.

### Step D — Run the API

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Keep this terminal running. Press Ctrl+C when you want to stop the server.

Open these URLs in your browser:

| URL | What to expect |
| --- | --- |
| [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | API running |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI — explore and test APIs |
| [http://127.0.0.1:8000/health/live](http://127.0.0.1:8000/health/live) | Server is alive |
| [http://127.0.0.1:8000/health/ready](http://127.0.0.1:8000/health/ready) | Database is reachable |

Swagger should show **TechVenture 2027 API — 1.1.0** and the Website registration endpoints under `/api/v2/registrations/`.

If you're on macOS or Linux, use `python3.12 -m venv .venv`, `cp .env.example .env` (only for a new config), and `./.venv/bin/python` in place of the Windows Python executable. Edit the same environment values and run the same pip, Alembic and Uvicorn arguments.

## 4. Connect and start the frontend

Open a **second terminal**, starting at the repository root:

```powershell
cd frontend
npm ci
```

Create or open `.env.local` in that directory. If it already exists, keep your other settings and add or update this line:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Run:

```powershell
npm run build
npm run dev
```

Open the URL printed by Vite (normally [http://localhost:5173](http://localhost:5173/)).

That's it. The registration forms now communicate with the FastAPI server. Keep both terminals open while testing.

The frontend does not connect directly to the database. It sends the form details to the backend, and the backend validates and stores them. A successful response gives the frontend the real registration ID and private status token. The confirmation page means the registration has been received, not that the team has been approved.

If Vite changes its port, update the exact frontend origin in the backend's `CORS_ORIGINS` setting or free port 5173. Restart the backend after editing its config and restart Vite after editing the frontend environment.

## 5. What can participants register for?

| Event | Registration rules |
| --- | --- |
| 36-hour Hackathon | Team of 2–4 people, including the leader |
| Startup Conclave | Individual or team of 2–4; idea name and description are optional |
| Job Fair | Individual; organization details and a PDF resume are optional |

Organization type and name are required for Hackathon and Startup registrations. For Job Fair, supply both or leave both blank. A resume can be at most 5 MiB (5 × 1024 × 1024 bytes). All registrations require consent.

The database prevents the same email **or** phone number from being actively registered twice for the same event. Participants can register for different events. The server also protects against repeated requests from double-clicks and network retries.

## 6. Test the APIs in Swagger

Go to [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Expand an endpoint, click **Try it out**, fill in the body and execute the request.

The three `/api/v2/registrations/` POST routes are the ones used by our website. The API also provides event information and receipt lookup:

| Method | Endpoint |
| --- | --- |
| GET | `/api/events` — event information |
| POST | `/api/v2/registrations/hackathon` — team registration |
| POST | `/api/v2/registrations/startup` — solo or team |
| POST | `/api/v2/registrations/job-fair` — individual, optional resume |
| POST | `/api/registrations/lookup` — check receipt/status using ID and token |

Older registration endpoints exist for compatibility. Don't use them for our current website forms.

For any of the three registration POST requests, enter an `Idempotency-Key` of 16–64 safe characters. For example, generate one in PowerShell with `[guid]::NewGuid().ToString("N")`. Use a fresh key for a genuinely new submission and the **same** key for an identical retry. Don't reuse a key with a different request.

Here's a fictional Startup Conclave individual submission you can paste into the Swagger request body:

```json
{
  "mode": "individual",
  "team_name": null,
  "participant": {
    "full_name": "Example Participant",
    "email": "startup-test@example.com",
    "phone": "9876541234",
    "organization_type": "College",
    "organization_name": "Example College"
  },
  "members": [],
  "startup_name": "Example Idea",
  "startup_description": null,
  "consent": true
}
```

Use unique fictional details for each new test. Expect HTTP 201 and a response containing `data.registration_id` and `data.lookup_token`. For Job Fair, Swagger accepts a multipart request: put the JSON string in the `payload` field and optionally attach a PDF in `resume`.

The exact request formats are in [Website API](docs/WEBSITE_API.md). The other endpoints and response fields are explained in [API reference](docs/API.md).

### Quick guide to response codes

| Code | Meaning |
| --- | --- |
| 200 | Request successful |
| 201 | Registration created or identical submission replayed |
| 401 | Admin login/token required or invalid |
| 403 | Registration closed or insufficient permissions |
| 404 | Not found, or invalid receipt token |
| 409 | Already registered (or conflicting status change) |
| 413 | File or request exceeds size limit |
| 422 | Invalid form fields, missing consent, or reused key with changed data |
| 429 | Too many requests; wait before trying again |
| 503 | Service or storage temporarily unavailable |

## 7. Create a local admin and check saved records

There is no default admin password. Everyone should create their own local test account rather than share credentials.

Open another terminal in `backend-v2`:

```powershell
.\.venv\Scripts\python.exe -m app.cli create-admin admin@example.com --role super_admin
```

Choose a private password of at least 14 characters and confirm it when prompted. This account belongs to your local database only.

Use the following PowerShell commands to test admin access. Swagger also lets you try the login endpoint, but protected routes need the bearer header. The credential prompt avoids typing your password directly into the command history.

```powershell
$cred = Get-Credential -UserName "admin@example.com" -Message "Local TechVenture admin"
$session = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/admin/login" `
    -Method POST -ContentType "application/json" `
    -Body (@{
        email = "admin@example.com"
        password = $cred.GetNetworkCredential().Password
    } | ConvertTo-Json)

$headers = @{
    Authorization = "Bearer " + $session.data.access_token
}

$records = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/admin/registrations" -Headers $headers
$records.data | Format-Table code, name, event, status
$records.meta.total
```

You should see the registrations submitted from the website or Swagger. Don't share passwords, bearer tokens or private status tokens in screenshots or group chats.

### Admin features available through the API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/admin/login` | Sign in |
| GET | `/api/admin/me` | Check your account and role |
| GET | `/api/admin/registrations` | List, search and filter records |
| GET | `/api/admin/registrations/{key}` | Inspect a registration and its participants |
| PATCH | `/api/admin/registrations/{key}` | Change registration status |
| GET | `/api/admin/dashboard-stats` | View event and status counts |
| GET | `/api/admin/registrations/export` | Export authorized registration data as CSV |
| POST | `/api/admin/logout` | End the current session |

Replace `{key}` with a registration ID. Use an `Authorization: Bearer <access_token>` header for protected endpoints. Organizers and super admins can update statuses and export records; viewers have read-only access to registration data. These are backend APIs, not a separate admin website.

When done, log out:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/admin/logout" -Method POST -Headers $headers
Remove-Variable cred, session, headers
```

## 8. Run the automated tests

From the `backend-v2` directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m pytest -q
```

With no test database override, pytest creates its own temporary SQLite database, runs the migrations, and cleans up its data. It does not need a running Uvicorn server. It should not be pointed at a participant database or a shared AWS database.

Expected result for the current version: **45 passed** (you may also see dependency deprecation warnings).

The tests cover team-size boundaries, duplicates and retries, consent, admin permissions, rate limits, secure receipt lookup, CSV export, file upload validation and rollback. AWS S3 and SES calls are mocked. Those tests do not prove that the live AWS services are configured correctly.

### Browser testing checklist

Use fictional data and a harmless test PDF, not someone's real resume.

- [ ] Register a Hackathon team of 2 and a team of 4.
- [ ] Register an individual and a team for Startup Conclave.
- [ ] Register for Job Fair with and without a PDF smaller than 5 MiB.
- [ ] Check invalid fields and missing consent; the form/API should reject them.
- [ ] Resubmit a previously registered contact for the same event; it should not create another record.
- [ ] Verify that the confirmation page shows a real registration ID.
- [ ] Use the admin API to verify team members, registration status and resume metadata.

## 9. What about Docker and PostgreSQL?

The SQLite setup is enough for normal local development. If you want a local PostgreSQL environment using Docker Desktop and Compose, stop the Python API first, then run these commands in `backend-v2`:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
docker compose up --build
```

Compose starts PostgreSQL 16, applies migrations and runs the API. It supplies the container's database connection automatically. This is a separate database from your SQLite file; your existing local SQLite registrations will not automatically appear there.

To create an admin inside the container from another terminal in the same directory:

```powershell
docker compose exec api python -m app.cli create-admin admin@example.com --role super_admin
```

Use `docker compose down` to stop the services when you're done. Avoid `docker compose down -v` unless you intentionally want to delete the local database and resume volumes.

The Docker and PostgreSQL integration still needs to pass live testing. For instructions on running tests with a dedicated, empty PostgreSQL database, see [Testing and release gates](docs/TESTING.md).

## 10. Current project status

Here is what we have actually verified so far:

- The backend's 45 automated tests passed using SQLite.
- A separate local Uvicorn instance passed 41 additional HTTP checks, including concurrent duplicate requests, all three registration flows, real PDF upload, admin permissions and record persistence after restarting.
- Nine production configuration checks passed without connecting to AWS. Alembic migration and schema consistency checks passed.
- The full React frontend build succeeded on Aryan's laptop.
- A Hackathon registration was successfully submitted from the actual website.

These are local functional checks, not a production security certification. The Startup Conclave and Job Fair forms passed backend API tests, but their full browser flows on the team's actual website still need confirmation.

**Resolved:** The dashboard now excludes individual Startup Conclave registrations from team counts. A regression test verifies this fix.

**Important limitation:** resumes are checked for filename, type, size and basic PDF signatures, then stored privately with scan status `pending`. Malware scanning and an authorized download process are not implemented. Do not accept real resumes in production until those are ready.

## 11. AWS handoff — still pending

The backend is designed to run on AWS, but the college's live AWS resources have not been connected or verified yet.

The proposed deployment uses:

- **ECR and ECS Fargate** — container image and FastAPI service
- **RDS PostgreSQL** — production database
- **S3** — private, quarantined PDF storage
- **SES** — optional registration confirmation emails
- **Secrets Manager and IAM roles** — service credentials and scoped permissions
- **ALB, ACM, WAF and CloudWatch** — HTTPS traffic, protection and operational monitoring

The college AWS team will need to configure actual resources, IAM permissions, network access, the database, TLS certificates, secrets and the API domain. No static cloud keys belong in the frontend or GitHub.

Before going live: test PostgreSQL migrations and concurrency, the Docker image, real S3/SES, backup/restore, resume scanning, admin access controls/MFA and expected event traffic. The frontend will then use the deployed HTTPS API URL instead of localhost.

For the full handoff, read [AWS deployment guide](docs/AWS_DEPLOYMENT.md). The templates are under `deploy/aws/`. The example GitHub Actions workflow inside this backend folder needs to be adapted to the repository root and `backend-v2` path before it will run automatically in our monorepo.

## 12. If something isn't working

| Problem | What to do |
| --- | --- |
| Python not found | Check `py -0p` and use the installed Python version to create the venv. |
| Swagger shows 1.0.0 | You're probably running the old backend. Stop it and start from `backend-v2`. |
| Port 8000 already in use | Use `Get-NetTCPConnection -LocalPort 8000 -State Listen` to identify the listener. Stop the old Uvicorn terminal with Ctrl+C. Don't kill an unknown process. |
| Health readiness returns 503 | Check `.env`, the database URL and whether the migrations ran. |
| Website can't reach the API | Check the API server, `VITE_API_BASE_URL`, CORS and the frontend's actual port. Restart after editing environment files. |
| Response is 409 | The email or phone may already be registered for that event. Use new fictional test details. |
| Response is 422 | Check the response's validation details, team size, consent and request format. |
| Resume upload fails | Check the file type/size and whether `RESUME_BACKEND=local` is set for local testing. |

## Before committing anything

Keep `main` safe. Review changes on the agreed branch and only stage intended files. Do not commit `.env`, `.env.local`, virtual environments, database files, uploaded PDFs, admin passwords, tokens, AWS credentials or real participant information. The backend has its own ignore file; confirm files are ignored before staging.

Useful reference files:

- [Website API](docs/WEBSITE_API.md)
- [API reference](docs/API.md)
- [Testing guide](docs/TESTING.md)
- [AWS deployment guide](docs/AWS_DEPLOYMENT.md)
- [OpenAPI specification](docs/openapi.json)

If something fails, share the command, API response code and relevant error message with the team (with sensitive details removed). That makes debugging much easier than just saying the backend isn't working.

Happy building!
