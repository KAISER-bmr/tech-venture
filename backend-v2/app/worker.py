"""Optional, independent SES delivery worker using a transactional outbox."""
import logging
import time
from datetime import timedelta
from uuid import uuid4

import boto3
from botocore.config import Config
from sqlalchemy import select, update

from app.config import settings
from app.db import SessionLocal
from app.models import EmailJob, Registration, utcnow
from app.registrations import event_codes
from app.config import EVENT_NAMES

logger = logging.getLogger("techventure.email")


def claim_job():
    now = utcnow()
    with SessionLocal.begin() as db:
        # A crashed worker's sending lease expires and another can try again.
        job = db.scalar(select(EmailJob).where(
            EmailJob.state.in_(("pending", "sending")), EmailJob.next_attempt_at <= now,
        ).order_by(EmailJob.next_attempt_at).limit(1).with_for_update(skip_locked=True))
        if job is None:
            return None
        if job.attempts >= settings.email_max_attempts:
            job.state = "failed"
            job.lease_id = None
            return None
        registration = db.get(Registration, job.registration_id)
        job.state = "sending"
        job.attempts += 1
        job.lease_id = str(uuid4())
        job.next_attempt_at = now + timedelta(minutes=5)
        return {"job_id": job.id, "lease_id": job.lease_id, "attempts": job.attempts,
                "to": registration.email, "code": registration.code,
                "events": [EVENT_NAMES[c] for c in event_codes(db, registration.id)]}


def finish(job, success: bool):
    values = {"lease_id": None}
    if success:
        values.update(state="sent", sent_at=utcnow())
    else:
        exhausted = job["attempts"] >= settings.email_max_attempts
        values.update(state="failed" if exhausted else "pending",
                      next_attempt_at=utcnow() + timedelta(seconds=min(3600, 30 * 2 ** min(job["attempts"], 7))))
    with SessionLocal.begin() as db:
        db.execute(update(EmailJob).where(EmailJob.id == job["job_id"],
                                         EmailJob.lease_id == job["lease_id"]).values(**values))


def send_once(client) -> bool:
    job = claim_job()
    if not job:
        return False
    try:
        text = ("Your TechVenture 2027 registration has been received.\n\n"
                f"Registration ID: {job['code']}\n"
                f"Event: {', '.join(job['events'])}\n\n"
                "This confirms receipt of your application, not approval. "
                "Please keep your registration ID for future communication.")
        client.send_email(
            FromEmailAddress=settings.ses_sender_email,
            Destination={"ToAddresses": [job["to"]]},
            Content={"Simple": {
                "Subject": {"Data": "TechVenture 2027 registration received", "Charset": "UTF-8"},
                "Body": {"Text": {"Data": text, "Charset": "UTF-8"}},
            }},
        )
    except Exception as exc:
        # Recipient and AWS response content are deliberately not logged.
        logger.warning("SES attempt failed: %s", type(exc).__name__)
        finish(job, False)
    else:
        finish(job, True)
    return True


def main():
    logging.basicConfig(level=logging.INFO)
    if settings.email_mode != "ses":
        raise SystemExit("EMAIL_MODE=ses is required to run the email worker.")
    client = boto3.client("sesv2", region_name=settings.aws_region,
                          config=Config(connect_timeout=5, read_timeout=15,
                                        retries={"max_attempts": 2, "mode": "standard"}))
    logger.info("Registration confirmation worker started")
    while True:
        try:
            worked = send_once(client)
            if not worked:
                time.sleep(3)
        except Exception as exc:
            logger.error("Worker cycle failed: %s", type(exc).__name__)
            time.sleep(10)


if __name__ == "__main__":
    main()
