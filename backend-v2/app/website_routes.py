"""Public API for the three actual registration pages."""
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import ValidationError

from app.errors import APIError
from app.registrations import register
from app.resumes import parse_resume
from app.routes import DB, Key, ok, registration_limit
from app.website_schemas import WebsiteHackathon, WebsiteJobFair, WebsiteStartup

website = APIRouter(prefix="/api/v2/registrations", tags=["Website registration"])


@website.post("/hackathon", status_code=201, dependencies=[Depends(registration_limit)])
def hackathon(body: WebsiteHackathon, key: Key, db: DB):
    return ok(register(db, key, body))


@website.post("/startup", status_code=201, dependencies=[Depends(registration_limit)])
def startup(body: WebsiteStartup, key: Key, db: DB):
    return ok(register(db, key, body))


@website.post("/job-fair", status_code=201, dependencies=[Depends(registration_limit)])
def job_fair(key: Key, db: DB,
             payload: Annotated[str, Form(max_length=65536)],
             resume: Annotated[UploadFile | None, File()] = None):
    try:
        body = WebsiteJobFair.model_validate_json(payload)
    except ValidationError as exc:
        details = [{"field": ".".join(map(str, item["loc"])), "message": item["msg"]}
                   for item in exc.errors(include_input=False, include_context=False)]
        raise APIError(422, "validation_error", "Some fields are invalid.", details) from None
    try:
        attachment = parse_resume(resume)
    finally:
        if resume is not None:
            resume.file.close()
    return ok(register(db, key, body, resume=attachment))
