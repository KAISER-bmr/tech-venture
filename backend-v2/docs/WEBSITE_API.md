# Actual website registration API (v2)

Each endpoint validates the exact fields collected by the current React forms.
Success is HTTP 201 and returns `{"data":{...}}` with the server-generated
`registration_id`, private `lookup_token`, and `resume_received` boolean.
Every request requires an `Idempotency-Key` (16–64 safe characters). Reuse the
same key with identical data/file on a transport failure; do not generate a
new key for every retry.

## Shared participant

```json
{
  "full_name": "Example Participant",
  "email": "participant@example.com",
  "phone": "9876543210",
  "organization_type": "College",
  "organization_name": "PCU"
}
```

Organization type is University, College, Company, or Other. Organization
type/name must both be provided for hackathon/startup. Job Fair allows both
to be null. Local Indian 10-digit mobile numbers and international numbers
with a +country code are accepted by the same client/server phone validation.

## POST /api/v2/registrations/hackathon

JSON: team_name (required), leader (participant), members (1–3 additional
participants), consent (true). Total team size 2–4.

## POST /api/v2/registrations/startup

JSON: mode (individual/team), team_name (null for individual; required for team),
participant (primary participant), members (empty for individual; 1–3 for team),
startup_name (optional/null), startup_description (optional/null), consent (true).
Total size is 1 for individual and 2–4 for teams.

## POST /api/v2/registrations/job-fair

multipart/form-data, with text field `payload` set to the JSON representation of
`{"participant": {...}, "consent": true}`. Optional file field `resume` must be
PDF, no more than 5 MiB. The browser must set its own multipart boundary;
the adapter uses FormData. No file is required.

The server checks file type, name, size, header/trailer, and calculates SHA-256.
These are preliminary checks, NOT malware scanning. Files are quarantined in
private local storage or S3, never served through a public route. A successful
receipt confirms the upload was recorded, not that a resume is safe to open.
If file storage fails, the registration transaction rolls back. A process
crash or ambiguous network/DB commit may leave an orphan quarantine object;
production requires reconciliation and retention policies.

## Admin and receipts

Existing /api/admin/login, /api/admin/registrations, /api/admin/analytics,
status updates and CSV routes are unchanged. Registration details include each
member's organization_type and organization name, and optional resume filename,
size and scan status (not storage keys or URLs). Unscanned resumes have no
download endpoint. Organizer-approved scan and controlled retrieval workflow
must be completed before real resumes are accepted in production.

Consent must be true; duplicate email/phone within a selected event returns 409;
valid retry with same key returns the original receipt; a changed payload/file
with that key returns 422. Registration windows still use OPEN_EVENTS.
Legacy /api/registrations routes remain for earlier clients, but the new
frontend must not use them or the simple demo endpoint.
