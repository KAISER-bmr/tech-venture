# Legacy API contract and admin API

For the current frontend, use the exact contracts in WEBSITE_API.md. The original registration routes below are retained for backward compatibility; simple registration is disabled by default.

# API contract

Base URL: http://localhost:8000 (local), HTTPS API origin on AWS.

Every successful JSON operation returns `{"data": ...}`. Errors return
`{"error":{"code":"...","message":"...","details":null}}`. Validation errors
include fields and messages, never the submitted input values.
The health endpoints return a simple status object. Logout is 204 and CSV
export returns text/csv.

## Routes

| Method | Path | Access |
| --- | --- | --- |
| GET | /health/live | Public |
| GET | /health/ready | Public |
| GET | /api/events | Public |
| POST | /api/registrations/simple | Public; opt-in interest form |
| POST | /api/registrations | Public; full startup/hackathon team |
| POST | /api/registrations/job-fair | Public; full candidate |
| POST | /api/registrations/recruiter | Public; full recruiter |
| POST | /api/registrations/lookup | Private receipt token |
| GET | /api/registrations/{registration_id} | X-Registration-Token header |
| POST | /api/admin/login | Admin credentials |
| POST | /api/admin/logout | Signed-in admin |
| GET | /api/admin/me | Signed-in admin |
| GET | /api/admin/registrations | Any active admin |
| GET | /api/admin/registrations/{id_or_code} | Any active admin |
| PATCH | /api/admin/registrations/{id_or_code} | Organizer or super_admin |
| GET | /api/admin/analytics | Any active admin |
| GET | /api/admin/dashboard-stats | Alias of analytics |
| GET | /api/admin/registrations/export | Organizer or super_admin |

## Registration requests

Every POST that creates a registration must include a random
`Idempotency-Key` (16–64 letters/digits/hyphens/underscores). Reuse that
same key only for unchanged data on retry, e.g. when a request times out.
A key reused with changed data returns 422. A fresh key with a duplicate
email or phone for the same event returns 409.

### Simple form (exact saved frontend values)

```json
{
  "event": "Hackathon",
  "name": "Demo Participant",
  "email": "participant@example.com",
  "phone": "+91 98765 43210",
  "college": "PCU",
  "team": "Demo Team",
  "extra": "4",
  "consent": true
}
```

Event values: Hackathon, Startup Conclave, Job Fair Candidate,
Job Fair Recruiter. `team` and `extra` match the dynamic form labels.
Hackathon extra is an optional numeric team-size; if present, it must fit the
configured rules. College/team/extra may be empty to match the saved demo.
Simple registrations record the submitted contact as an interest; they do not
prove the declared team size or the identity of other members.

### Full team form

```json
{
  "events": ["startup", "hackathon"],
  "team_name": "Example Team",
  "college": "PCU",
  "city": "Pune",
  "state": "Maharashtra",
  "country": "India",
  "leader": {
    "full_name": "Demo Lead",
    "email": "lead@example.com",
    "phone": "+919876543211",
    "year_or_status": "Third year"
  },
  "members": [{
    "full_name": "Demo Member",
    "email": "member@example.com",
    "phone": "+919876543212",
    "year_or_status": "Third year"
  }],
  "startup": {
    "startup_name": "Example Venture",
    "description": "Example idea",
    "problem": "Example problem",
    "solution": "Example solution",
    "industry": "Education",
    "stage": "Idea",
    "is_operating": false
  },
  "hackathon": {
    "title": "Example project",
    "domain": "AI",
    "description": "Example project description",
    "solution": "Example proposed solution",
    "tech_stack": "Python"
  },
  "consent": true
}
```

For only one selected event, omit the other event's details. Optional member
organization, startup link and hackathon experience, github_url and notes are
also accepted. Team size is computed from the submitted roster.

### Full candidate

```json
{
  "full_name": "Demo Candidate",
  "email": "candidate@example.com",
  "phone": "9876543213",
  "city": "Pune",
  "state": "Maharashtra",
  "college": "PCU",
  "graduation_year": 2027,
  "qualification": "BTech",
  "specialization": "CSE",
  "employment_status": "Student",
  "skills": "Python, React",
  "preferred_roles": "Backend Engineer",
  "linkedin_url": "https://www.linkedin.com/in/example",
  "employment_type": "Internship",
  "consent": true
}
```

Optional country (India by default), experience, portfolio_url.

### Full recruiter

```json
{
  "full_name": "Demo Recruiter",
  "email": "recruiter@example.com",
  "phone": "9876543214",
  "company_name": "Example Company",
  "hiring_roles": "Software Engineering Intern",
  "website": "https://example.com",
  "consent": true
}
```

Optional organization and website. The company representative's contact is the
duplicate key; the API does not enforce only one recruiter per company.

### Receipt

201 response data contains `id`, `registration_id` (same as `code`), kind,
the event codes in `events`, display `event`, machine `status`,
`statusLabel`, `submitted_at`, `createdAt` and a private `lookup_token`.
No participant PII is returned.

Lookup body:

```json
{"registration_id":"SERVER_GENERATED_CODE","lookup_token":"PRIVATE_RECEIPT_TOKEN"}
```

The lookup result contains only registration code, tracks, timestamps and
status, no PII. Unlike the old backend, guessing a registration ID alone does
not expose status. Keep the receipt token private. Changing RECEIPT_SECRET
invalidates older tokens; use a managed, stable secret while the event is live.

## Admin

Login:

```json
{"email":"admin@example.com","password":"YOUR_UNIQUE_ADMIN_PASSWORD"}
```

Response contains an opaque `access_token`, `expires_at`, `role`, and email.
For admin calls use `Authorization: Bearer ACCESS_TOKEN`. Never put the token
in URL parameters.

List query: `event`, `status`, `q`, `city`, `college`, `page` (default 1),
`page_size` (default 25, maximum 100). Supports event labels or codes.
Results include `meta.total`, `meta.page`, `meta.page_size` and the fields
needed by the saved demo's admin table. Use `statusLabel` to display; use
`status` to modify. For a combined registration, `event` includes both labels
and `events` contains both codes. `source` distinguishes simple/full records.

PATCH a registration using its code or UUID:

```json
{"status":"under_review","note":"Optional internal note"}
```

Statuses: submitted, under_review, approved, rejected, cancelled. Rejected
and cancelled applications retain history, release uniqueness claims, and
cannot be re-opened. Initial approval is never automatic.

Roles:
- viewer: read-only dashboard and registration details.
- organizer: viewer access + status updates + CSV export.
- super_admin: same API permissions as organizer; operator can create/disable
  accounts using the CLI. No open admin creation endpoint.

## Errors

400 malformed request / unsupported protocol, 401 missing/wrong session,
403 event closed or unauthorized role, 404 unknown/private receipt,
409 duplicate or final status, 413 body too large, 422 invalid input/key reused,
429 rate limited, 500 unexpected failure. A browser should distinguish 409
and 422, show actionable errors, and retry network failures with the same key
instead of silently creating a new registration.
