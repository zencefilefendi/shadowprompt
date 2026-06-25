"""
SHADOWPROMPT v1.1 API
"""
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.analytics.middleware import AnalyticsMiddleware
from src.api.caching import ETagMiddleware
from src.auth.middleware import auth_optional
from src.observability.logging import configure_logging, get_logger
from src.observability.metrics import METRICS
from src.observability.middleware import RequestContextMiddleware
from src.observability.tracing import capture_exception, init_observability

from src.api.routes import prompts, diff, scan, monitor, analysis, community, submit, export
from src.api.routes import auth, webhooks, legal, billing, intelligence, reports
from src.api.routes import analytics as analytics_route
from src.api.routes import search as search_route

configure_logging()
_log = get_logger("shadowprompt.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Warm up the search index at startup so the first request is fast.

    build_index() transparently restores a previously-warmed index from the
    on-disk cache (skipping the fit+embed pass) when the corpus and embedder
    backend are unchanged; otherwise it builds fresh and persists the result.
    """
    import time as _time
    t0 = _time.perf_counter()
    print("\n[SHADOWPROMPT] Warming up search index…")
    engine = search_route.build_index(use_cache=True)
    elapsed = (_time.perf_counter() - t0) * 1000.0
    _log.info(
        "index_ready",
        extra={
            "prompts": len(search_route._all_entries),
            "chunks": len(engine._chunks),
            "warmup_ms": round(elapsed, 1),
            "backend": getattr(engine._embedder, "backend_id", "unknown"),
        },
    )
    print(f"[SHADOWPROMPT] Index ready — {len(search_route._all_entries)} prompts, "
          f"{len(engine._chunks)} chunks in {elapsed:.0f}ms.\n")

    yield
    # cleanup (nothing to do)


app = FastAPI(
    title="SHADOWPROMPT API",
    description="AI system prompt transparency database — every major model's hidden instructions.",
    version="6.11.0",
    lifespan=lifespan,
)

# ── Observability (optional, off by default) ──────────────────────────────────
# Wires Sentry error tracking (SENTRY_DSN) and OpenTelemetry tracing
# (SHADOWPROMPT_OTEL=1) when configured + installed; otherwise a no-op. Never
# crashes startup for a missing optional dependency.
_obs = init_observability(app)
_log.info("observability_ready", extra=_obs)


# ── Security headers ──────────────────────────────────────────────────────────
# Applied to every response. These are defence-in-depth headers that cost
# nothing and harden the API surface against clickjacking, MIME sniffing and
# referrer leakage. The CSP is intentionally strict — this is a JSON API, not a
# page server, so it disallows everything by default.
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        for header, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        # HSTS only makes sense over TLS in production.
        if os.environ.get("SHADOWPROMPT_ENV", "").lower() == "production":
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


app.add_middleware(SecurityHeadersMiddleware)

# ── CORS ──────────────────────────────────────────────────────────────────────
# Origins come from SHADOWPROMPT_CORS_ORIGINS (comma-separated). Default allows
# the local dev frontend only. Set explicitly in production.
_cors_origins = [
    o.strip()
    for o in os.environ.get(
        "SHADOWPROMPT_CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["X-SHADOWPROMPT-KEY", "Content-Type"],
)

# Cookieless analytics — records pageviews + search queries (no IP/cookies).
app.add_middleware(AnalyticsMiddleware)

# ETag / Cache-Control for read-heavy browse endpoints. Added before
# RequestContext so the request-id middleware stays outermost and still logs
# 304 responses.
app.add_middleware(ETagMiddleware)

# Request-context (id + access log + metrics). Added last → runs outermost, so
# it sees the final status code and wraps everything below it.
app.add_middleware(RequestContextMiddleware)


# ── Global exception handler ──────────────────────────────────────────────────
# Any unhandled exception becomes a consistent JSON envelope that carries the
# request id, so a caller can quote it when reporting a problem. The real
# traceback is logged server-side, never leaked to the client.
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None)
    _log.error(
        "unhandled_exception",
        extra={"request_id": request_id, "path": request.url.path,
               "error": type(exc).__name__},
        exc_info=exc,
    )
    # Forward to Sentry when active (no-op otherwise) for production triage.
    capture_exception(exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred.",
            "request_id": request_id,
        },
        headers={"X-Request-ID": request_id} if request_id else None,
    )

app.include_router(prompts.router, prefix="/prompts", tags=["prompts"])
app.include_router(search_route.router, prefix="/search", tags=["search"])
app.include_router(diff.router, prefix="/diff", tags=["diff"])
app.include_router(scan.router, prefix="/scan", tags=["scan"])
app.include_router(monitor.router, prefix="/monitor", tags=["monitor"])
app.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
app.include_router(community.router, prefix="/community", tags=["community"])
app.include_router(submit.router, prefix="/submit", tags=["submit"])
# /export is the bulk-egress endpoint — meter it with tiered rate limiting
# (anonymous 10/min, free 60, research 600). Browsing endpoints stay open.
app.include_router(
    export.router, prefix="/export", tags=["export"],
    dependencies=[Depends(auth_optional)],
)
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
app.include_router(legal.router, prefix="/legal", tags=["legal"])
app.include_router(analytics_route.router, prefix="/analytics", tags=["analytics"])
app.include_router(billing.router, prefix="/billing", tags=["billing"])
app.include_router(intelligence.router, prefix="/intelligence", tags=["intelligence"])
app.include_router(reports.router, prefix="/reports", tags=["reports"])


@app.get("/health", tags=["ops"])
def health():
    """Liveness: the process is up and serving. Always 200 if reachable."""
    return {
        "status": "ok",
        "project": "SHADOWPROMPT",
        "version": "6.11.0",
        "indexed_prompts": len(search_route._all_entries),
        "indexed_chunks": len(search_route._engine._chunks) if search_route._engine else 0,
    }


@app.get("/ready", tags=["ops"])
def ready():
    """
    Readiness: the search index has finished warming up. Returns 503 until the
    lifespan warm-up has populated the engine, so orchestrators don't route
    traffic before the first request can actually be served.
    """
    index_ready = search_route._engine is not None and bool(search_route._all_entries)
    body = {
        "ready": index_ready,
        "indexed_prompts": len(search_route._all_entries),
        "indexed_chunks": len(search_route._engine._chunks) if search_route._engine else 0,
    }
    return JSONResponse(status_code=200 if index_ready else 503, content=body)


@app.get("/metrics", tags=["ops"])
def metrics(format: str = "json"):
    """
    In-process request metrics. `?format=prometheus` returns text exposition
    format for scraping; default is JSON.
    """
    if format == "prometheus":
        return PlainTextResponse(METRICS.prometheus(), media_type="text/plain; version=0.0.4")
    return METRICS.snapshot()
