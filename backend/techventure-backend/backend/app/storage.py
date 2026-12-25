"""S3 file uploads. Browsers upload straight to a private bucket, so PDFs never pass through the API.
Credentials come from the server's IAM role: no keys in code or env."""
import functools, uuid
import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from .config import settings
from .errors import ApiError

LIMITS = {"resume": 5 * 1024 * 1024, "pitch_deck": 15 * 1024 * 1024}
OFF = ApiError(503, "uploads_unavailable", "File uploads are not available right now.")

def enabled() -> bool: return bool(settings.s3_bucket)

@functools.cache
def _s3():
    return boto3.client("s3", region_name=settings.aws_region, config=Config(
        signature_version="s3v4", connect_timeout=3, read_timeout=5, retries={"max_attempts": 2}))

def presign_upload(kind: str) -> dict:
    if not enabled(): raise OFF
    key = f"pending/{uuid.uuid4().hex}.pdf"
    try:  # S3 itself rejects wrong types and oversized files: the limits are signed into the form
        post = _s3().generate_presigned_post(settings.s3_bucket, key, Fields={"Content-Type": "application/pdf"},
            Conditions=[{"Content-Type": "application/pdf"}, ["content-length-range", 1, LIMITS[kind]]], ExpiresIn=300)
    except BotoCoreError: raise OFF
    return {"key": key, "url": post["url"], "fields": post["fields"], "max_bytes": LIMITS[kind]}

def verify_and_copy(key: str, kind: str) -> tuple[str, int]:
    """Check the uploaded object really is a PDF within limits, then move it to documents/. Returns (final key, size)."""
    if not enabled(): raise OFF
    s3, b = _s3(), settings.s3_bucket
    try:
        head = s3.head_object(Bucket=b, Key=key)
        etag, size = head["ETag"], head["ContentLength"]
        magic = s3.get_object(Bucket=b, Key=key, Range="bytes=0-4", IfMatch=etag)["Body"].read()
    except ClientError:
        raise ApiError(422, "upload_missing", "The uploaded file was not found. Please upload it again.")
    except BotoCoreError: raise OFF
    if size > LIMITS[kind] or not magic.startswith(b"%PDF-"):
        raise ApiError(422, "upload_invalid", "The file must be a PDF within the size limit.")
    final = key.replace("pending/", "documents/", 1)
    try:  # only copy the exact version we checked; a re-upload in between makes S3 refuse
        s3.copy_object(Bucket=b, Key=final, CopySource={"Bucket": b, "Key": key}, CopySourceIfMatch=etag)
    except ClientError as e:
        if e.response.get("Error", {}).get("Code") in ("PreconditionFailed", "412"):
            raise ApiError(422, "upload_invalid", "The uploaded file changed while it was being checked. Please upload it again.")
        raise OFF
    except BotoCoreError: raise OFF
    return final, size

def download_url(key: str) -> str:
    if not enabled(): raise OFF
    return _s3().generate_presigned_url("get_object", ExpiresIn=300, Params={
        "Bucket": settings.s3_bucket, "Key": key, "ResponseContentDisposition": "attachment",
        "ResponseContentType": "application/pdf"})
