"""
Request-context middleware: correlation id, access logging, metrics.

For every request it:
  - assigns a request id (honouring an inbound X-Request-ID if present),
  - times the handler,
  - records the result in METRICS,
  - emits one structured access-log line,
  - echoes the id back in the X-Request-ID response header.

The id is stashed on request.state.request_id so exception handlers can include
it in error envelopes.
"""

from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from src.observability.logging import get_logger
from src.observability.metrics import METRICS

_log = get_logger("shadowprompt.access")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        inbound = request.headers.get("X-Request-ID")
        request_id = inbound if (inbound and len(inbound) <= 64) else uuid.uuid4().hex
        request.state.request_id = request_id

        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            # Use the route template when available to keep path cardinality low.
            route = request.scope.get("route")
            path = getattr(route, "path", None) or request.url.path
            METRICS.observe(path, status, duration_ms)
            _log.info(
                "request",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "route": path,
                    "status": status,
                    "duration_ms": round(duration_ms, 2),
                    "client": request.client.host if request.client else None,
                },
            )
            # Best-effort: attach the id to the response if one was produced.
            if "response" in locals():
                response.headers["X-Request-ID"] = request_id
