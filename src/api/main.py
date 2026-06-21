"""
SHADOWPROMPT v1.1 API
"""
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from tqdm import tqdm

from src.auth.middleware import auth_optional

from src.api.routes import prompts, diff, scan, monitor, analysis, community, submit, export
from src.api.routes import auth, webhooks
from src.api.routes import search as search_route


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
    version="2.3.0",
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


@app.get("/health")
def health():
    return {
        "status": "ok",
        "project": "SHADOWPROMPT",
        "version": "2.3.0",
        "indexed_prompts": len(search_route._all_entries),
        "indexed_chunks": len(search_route._engine._chunks) if search_route._engine else 0,
    }
