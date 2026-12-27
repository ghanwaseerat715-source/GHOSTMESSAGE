from collections import defaultdict, deque
from time import monotonic
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-store")
        return response


class InMemoryRateLimitMiddleware(BaseHTTPMiddleware):
    """Development-grade per-process limiter; use Redis/shared storage in multi-worker deployments."""
    def __init__(self, app):
        super().__init__(app)
        self.requests = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api/") and request.method in {"POST"}:
            now = monotonic()
            client = request.client.host if request.client else "unknown"
            bucket = self.requests[client]
            window = settings.rate_limit_window_seconds
            while bucket and now - bucket[0] >= window:
                bucket.popleft()
            if len(bucket) >= settings.rate_limit_requests:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please wait and try again."},
                    headers={"Retry-After": str(window)},
                )
            bucket.append(now)
        return await call_next(request)
