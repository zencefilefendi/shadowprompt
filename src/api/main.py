"""
SHADOWPROMPT v1.1 API
"""
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.middleware.base import BaseHTTPMiddleware
from tqdm import tqdm

from src.auth.middleware import auth_optional
from src.observability.logging import configure_logging, get_logger
from src.observability.metrics import METRICS
from src.observability.middleware import RequestContextMiddleware

from src.api.routes import prompts, diff, scan, monitor, analysis, community, submit, export
from src.api.routes import auth, webhooks
from src.api.routes import search as search_route

configure_logging()
_log = get_logger("shadowprompt.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm up the search index at startup so the first request is fast."""
    print("\n[SHADOWPROMPT] Warming up search index…")
    entries = search_route._load_entries()
    from src.search.chunk_search_engine import ChunkSearchEngine
    engine = ChunkSearchEngine(window=512, stride=256, max_chunks_per_entry=2)

    # Chunk all entries with progress bar
    from src.search.chunker import Chunker
    chunker = Chunker(window=512, stride=256)
    all_chunks = []
    for entry in tqdm(entries, desc="Chunking prompts", unit="file"):
        all_chunks.extend(chunker.chunk(entry))

    # Embed all chunks with progress bar
    from src.search.embedder import Embedder
    embedder = Embedder()
    texts = [c.text for c in all_chunks]
    print(f"[SHADOWPROMPT] Fitting embedder on {len(texts)} chunks…")
    embedder.fit(texts)

    vectors = []
    for text in tqdm(texts, desc="Embedding chunks", unit="chunk"):
        vectors.append(embedder.embed(text))

    # Inject into engine internals (avoid re-fitting)
    engine._chunker = chunker
    engine._embedder = embedder
    engine._chunks = all_chunks
    engine._vectors = vectors

    search_route._engine = engine
    search_route._all_entries = entries
    print(f"[SHADOWPROMPT] Index ready — {len(entries)} prompts, {len(all_chunks)} chunks.\n")

    yield
    # cleanup (nothing to do)


app = FastAPI(
    title="SHADOWPROMPT API",
    description="AI system prompt transparency database — every major model's hidden instructions.",
    version="2.5.0",
    lifespan=lifespan,
)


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


@app.get("/health", tags=["ops"])
def health():
    """Liveness: the process is up and serving. Always 200 if reachable."""
    return {
        "status": "ok",
        "project": "SHADOWPROMPT",
        "version": "2.5.0",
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
