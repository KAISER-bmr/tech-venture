"""FastAPI entrypoint. Run migrations separately before starting the server."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from starlette.exceptions import HTTPException
from starlette.datastructures import MutableHeaders

from app.config import settings
from app.db import SessionLocal
from app.errors import APIError
from app.models import Registration
from app.routes import admin, public
from app.website_routes import website
from app.resumes import JOB_FAIR_UPLOAD_PATH, MAX_RESUME_BYTES

logger = logging.getLogger("techventure")


def error(status, code, message, details=None, headers=None):
    return JSONResponse(status_code=status,
                        content={"error": {"code": code, "message": message, "details": details}},
                        headers=headers)


class RequestControls:
    """Bound request bodies even for chunked requests; never cache API responses."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = False

        async def secure_send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                if scope["path"].startswith("/api/"):
                    headers["Cache-Control"] = "no-store"
                if settings.is_production:
                    headers["Strict-Transport-Security"] = "max-age=31536000"
            await send(message)

        async def call_app(body_receiver):
            try:
                await self.app(scope, body_receiver, secure_send)
            except Exception as exc:
                logger.error("Unhandled %s in %s request", type(exc).__name__, scope["method"])
                if started:
                    # A streaming response cannot be replaced; suppress potentially
                    # sensitive exception details in the server traceback.
                    raise RuntimeError("Response interrupted") from None
                await error(500, "internal_error", "Something went wrong. Please try again.")(
                    scope, body_receiver, secure_send)

        if scope["method"] in {"POST", "PUT", "PATCH"}:
            received = bytearray()
            # Only the dedicated multipart endpoint accepts larger bodies.
            # Never apply the upload allowance to login or JSON registrations.
            limit = (MAX_RESUME_BYTES + 128 * 1024
                     if scope["path"].rstrip("/") == JOB_FAIR_UPLOAD_PATH
                     else settings.max_body_bytes)
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                received.extend(message.get("body", b""))
                if len(received) > limit:
                    await error(413, "request_too_large", "Request body exceeds the size limit.")(scope, receive, secure_send)
                    return
                if not message.get("more_body", False):
                    break
            returned = False

            async def receive_body():
                nonlocal returned
                if returned:
                    return await receive()
                returned = True
                return {"type": "http.request", "body": bytes(received), "more_body": False}

            await call_app(receive_body)
        else:
            await call_app(receive)


app = FastAPI(title="TechVenture 2027 API", version="1.1.0",
              docs_url=None if settings.is_production else "/docs",
              redoc_url=None if settings.is_production else "/redoc",
              openapi_url=None if settings.is_production else "/openapi.json")
app.add_middleware(RequestControls)
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Registration-Token"],
                   expose_headers=["Retry-After", "Content-Disposition"])
app.include_router(public)
app.include_router(admin)
app.include_router(website)


@app.exception_handler(APIError)
async def application_error(request: Request, exc: APIError):
    return error(exc.status, exc.code, exc.message, exc.details, exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Do not return raw submitted values or Pydantic exception context.
    details = [{"field": ".".join(str(part) for part in item["loc"][1:]),
                "message": item["msg"]} for item in exc.errors()]
    return error(422, "validation_error", "Some fields are invalid.", details)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return error(exc.status_code, "http_error", "The request could not be completed.", headers=exc.headers)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    # Do not log SQL parameters, participant fields, header tokens or query strings.
    logger.error("Unhandled %s in %s request", type(exc).__name__, request.method)
    return error(500, "internal_error", "Something went wrong. Please try again.")


@app.get("/")
def root():
    return {"service": "TechVenture 2027 API", "status": "running"}


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        with SessionLocal() as db:
            db.execute(select(Registration.id).limit(1))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ok"}
