"""
Analytics middleware — records cookieless pageviews and search queries.

Only successful GET requests to public browse paths are counted. Operational,
admin and asset paths are skipped so the numbers reflect real usage. Search
queries (the `q` param on /search) are captured separately to surface what
people are actually looking for.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from src.analytics import tracker

# Paths we never count (ops, admin surfaces, assets).
_SKIP_PREFIXES = (
    "/health", "/ready", "/metrics", "/analytics", "/auth", "/webhooks",
    "/favicon", "/docs", "/redoc", "/openapi",
)


def _trackable(request: Request, status: int) -> bool:
    if request.method != "GET" or status != 200:
        return False
    path = request.url.path
    return not any(path == p or path.startswith(p) for p in _SKIP_PREFIXES)


class AnalyticsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        try:
            if _trackable(request, response.status_code):
                ip = request.client.host if request.client else "unknown"
                ua = request.headers.get("user-agent", "")
                path = request.url.path
                tracker.record(path, ip, ua, kind="pageview")
                if path.startswith("/search"):
                    q = request.query_params.get("q")
                    if q:
                        tracker.record(path, ip, ua, kind="search", detail=q)
        except Exception:
            pass
        return response
