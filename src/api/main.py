"""
SHADOWPROMPT v1.1 API
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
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
    version="2.2.0",
    lifespan=lifespan,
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
        "version": "2.2.0",
        "indexed_prompts": len(search_route._all_entries),
        "indexed_chunks": len(search_route._engine._chunks) if search_route._engine else 0,
    }
