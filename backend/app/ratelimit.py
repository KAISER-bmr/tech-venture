"""Sliding-window limiter held in memory: each server copy counts on its own, so it is a second line of defence.
The shared limit belongs in the load balancer's WAF (see DEPLOY.md)."""
import threading, time
from collections import deque
from fastapi import Request
from .config import settings
from .errors import ApiError

_hits: dict[str, deque] = {}
_lock = threading.Lock()

def client_ip(r: Request) -> str:
    """Never trust X-Forwarded-For blindly: anyone can send it. With TRUSTED_PROXY_HOPS=n only the n-th entry from the
    right (added by our own proxies) counts. Fewer entries than expected, or n=0, means use the socket address."""
    peer, n = (r.client.host if r.client else "unknown"), settings.trusted_proxy_hops
    parts = [x.strip() for x in r.headers.get("x-forwarded-for", "").split(",") if x.strip()]
    return parts[-n] if n > 0 and len(parts) >= n else peer

def hit(key: str, limit: int, window: int = 60) -> None:
    now = time.monotonic()
    with _lock:
        q = _hits.setdefault(key, deque())
        while q and now - q[0] > window: q.popleft()
        if len(q) >= limit:
            raise ApiError(429, "rate_limited", "Too many requests. Please wait a moment and try again.",
                           headers={"Retry-After": str(int(window - (now - q[0])) + 1)})
        q.append(now)
        if len(_hits) > 20_000:  # keep memory bounded
            for k in [k for k, v in _hits.items() if not v or now - v[-1] > window]: del _hits[k]

def limiter(name: str, setting: str):
    def dep(request: Request) -> None:
        hit(f"{name}|{client_ip(request)}", getattr(settings, setting))
    return dep
