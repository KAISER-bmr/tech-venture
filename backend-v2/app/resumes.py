"""Optional PDF uploads. Validation is preliminary; every file is quarantined."""
from dataclasses import dataclass
import hashlib
import logging
from pathlib import Path
import re

import boto3
from botocore.config import Config
from fastapi import UploadFile

from app.config import settings
from app.errors import APIError

MAX_RESUME_BYTES = 5 * 1024 * 1024
JOB_FAIR_UPLOAD_PATH = "/api/v2/registrations/job-fair"
logger = logging.getLogger("techventure.resumes")


@dataclass(frozen=True)
class ResumeUpload:
    original_name: str
    content: bytes
    sha256: str

    @property
    def size_bytes(self):
        return len(self.content)


def parse_resume(file: UploadFile | None) -> ResumeUpload | None:
    if file is None:
        return None
    name = re.split(r"[/\\]", file.filename or "")[-1]
    if not name.lower().endswith(".pdf") or len(name) > 180 or any(ord(c) < 32 for c in name):
        raise APIError(422, "invalid_resume", "Choose a PDF file with a valid filename.")
    if file.content_type not in ("application/pdf", "application/octet-stream", None, ""):
        raise APIError(422, "invalid_resume", "Only PDF resumes are accepted.")
    contents = file.file.read(MAX_RESUME_BYTES + 1)
    if len(contents) > MAX_RESUME_BYTES:
        raise APIError(413, "resume_too_large", "The resume must not exceed 5 MB.")
    if not contents.startswith(b"%PDF-") or b"%%EOF" not in contents[-1024:]:
        raise APIError(422, "invalid_resume", "The file is not a valid-looking PDF.")
    return ResumeUpload(name, contents, hashlib.sha256(contents).hexdigest())


def store_resume(key: str, upload: ResumeUpload):
    """Write a private object only after all relational constraints have passed.

    Never serve or execute unscanned content. Object/file names use random
    registration identifiers, never a participant-supplied path.
    """
    if settings.resume_backend == "disabled":
        raise APIError(503, "resume_upload_unavailable", "Resume upload is currently unavailable. Try again or submit without a resume.")
    try:
        if settings.resume_backend == "local":
            directory = Path(settings.resume_local_dir).resolve()
            target = directory.joinpath(*key.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            # Exclusive creation prevents overwrite even if a key were reused.
            with target.open("xb") as out:
                out.write(upload.content)
            return

        client = boto3.client("s3", region_name=settings.aws_region,
                              config=Config(connect_timeout=5, read_timeout=15,
                                            retries={"max_attempts": 2, "mode": "standard"}))
        encryption = {"ServerSideEncryption": "AES256"}
        if settings.resume_s3_kms_key_id:
            encryption = {"ServerSideEncryption": "aws:kms",
                          "SSEKMSKeyId": settings.resume_s3_kms_key_id}
        client.put_object(Bucket=settings.resume_s3_bucket, Key=key,
                          Body=upload.content, ContentType="application/pdf",
                          ContentDisposition="attachment",
                          Metadata={"sha256": upload.sha256},
                          **encryption)
    except Exception as exc:
        # No filenames, original bytes, participant details or AWS responses in logs.
        logger.error("Resume storage failed: %s", type(exc).__name__)
        raise APIError(503, "resume_storage_failed",
                       "Your registration was not completed. Please retry.") from None
