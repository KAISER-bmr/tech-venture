from fastapi import HTTPException
from starlette.responses import JSONResponse
from .config import settings

class BodyLimit:
    """413 for oversized JSON: checks the declared length first, then counts bytes as they stream in."""
    def __init__(self, app): self.app = app
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http": return await self.app(scope, receive, send)
        limit, seen = settings.max_body_bytes, 0
        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > limit:
            body = {"error": {"code": "payload_too_large", "message": "The request is too large.", "details": None}}
            return await JSONResponse(body, 413)(scope, receive, send)
        async def counted():
            nonlocal seen
            msg = await receive()
            if msg["type"] == "http.request":
                seen += len(msg.get("body", b""))
                if seen > limit: raise HTTPException(413, "The request is too large.")
            return msg
        await self.app(scope, counted, send)
