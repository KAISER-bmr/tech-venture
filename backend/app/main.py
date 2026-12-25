import json, logging, time, uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException
from .config import settings
from .db import SessionLocal
from .errors import ApiError
from .limits import BodyLimit
from .routes import admin, public

log = logging.getLogger("techventure")
app = FastAPI(title="TECHVENTURE API", version="0.4.0")
app.include_router(public); app.include_router(admin)
app.add_middleware(BodyLimit)

@app.middleware("http")
async def observe(request: Request, call_next):
    """One JSON line per request in CloudWatch Embedded Metric Format: CloudWatch turns it into LatencyMs,
    Errors4xx and Errors5xx metrics per route. Health checks are skipped; query strings (which hold searches) are never logged."""
    t0, status = time.perf_counter(), 500
    rid = request.headers.get("x-amzn-trace-id") or uuid.uuid4().hex  # the ALB adds this header
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = rid
        return response
    finally:
        if not request.url.path.startswith("/health/"):
            ms = round((time.perf_counter() - t0) * 1000, 1)
            route = getattr(request.scope.get("route"), "path", None) or "unmatched"
            print(json.dumps({"_aws": {"Timestamp": int(time.time() * 1000), "CloudWatchMetrics": [{
                "Namespace": "TechVenture", "Dimensions": [["Route"]],
                "Metrics": [{"Name": "LatencyMs", "Unit": "Milliseconds"}, {"Name": "Errors4xx", "Unit": "Count"},
                            {"Name": "Errors5xx", "Unit": "Count"}]}]},
                "Route": route, "Method": request.method, "Status": status, "LatencyMs": ms,
                "Errors4xx": int(400 <= status < 500), "Errors5xx": int(status >= 500), "RequestId": rid}), flush=True)

app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
                   allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
                   expose_headers=["Retry-After", "X-Request-ID"])

def err(status, code, message, details=None, headers=None):
    return JSONResponse({"error": {"code": code, "message": message, "details": details}}, status, headers)

@app.exception_handler(ApiError)
async def _api(_: Request, e: ApiError): return err(e.status, e.code, e.message, e.details, e.headers)

@app.exception_handler(RequestValidationError)
async def _val(_: Request, e: RequestValidationError):  # never echo the input back: it may be personal data
    return err(422, "validation_error", "Some fields are invalid.",
               [{"field": ".".join(map(str, x["loc"][1:])), "message": x["msg"]} for x in e.errors()])

@app.exception_handler(HTTPException)
async def _http(_: Request, e: HTTPException):
    return err(e.status_code, {413: "payload_too_large", 404: "not_found", 405: "method_not_allowed"}.get(e.status_code, "http_error"), str(e.detail))

@app.exception_handler(Exception)
async def _any(request: Request, e: Exception):
    log.error("unhandled %s on %s", type(e).__name__, request.url.path)  # no personal data in logs
    return err(500, "internal_error", "Something went wrong. Please try again.")

@app.get("/health/live")
def live():  # ALB target-group check: only "is this process alive". Never touches the database.
    return {"status": "ok"}

@app.get("/health/ready")
def ready():  # for CloudWatch/Route 53 checks. If the ALB used this, a database blip would remove every server at once.
    try:
        with SessionLocal() as db: db.execute(text("select 1"))
    except Exception:
        return JSONResponse({"status": "unavailable"}, 503)
    return {"status": "ok"}
