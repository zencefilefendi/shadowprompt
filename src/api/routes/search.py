"""
SHADOWPROMPT v1.1 — Search API Route

GET /search/?q=...
  &provider=OPENAI          (optional, case-insensitive)
  &after=2025-01-01         (optional, ISO date, inclusive)
  &before=2026-01-01        (optional, ISO date, exclusive)
  &min_words=100            (optional, integer)
  &fuzzy=false              (optional, bool — use rapidfuzz instead of semantic)
  &top_k=5                  (optional, default 5)
"""
from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Query
from pathlib import Path

from src.search.chunk_search_engine import ChunkSearchEngine
from src.search.filters import SearchFilter, apply_filters, fuzzy_search
from src.search import index_cache
from src.search.backends import active_backend_id
from src.parsers.file_parser import parse_prompt_file
from src.models.prompt import PromptEntry

router = APIRouter()

from src.paths import PROJECT_ROOT as BASE
PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}

# Index parameters — also folded into the cache fingerprint.
_WINDOW = 512
_STRIDE = 256
_MAX_PER_ENTRY = 2

# Lazy-initialized engine (warmed up at startup via lifespan)
_engine: ChunkSearchEngine | None = None
_all_entries: list[PromptEntry] = []


_SUFFIXES = {".txt", ".md", ".mkd"}


def _load_entries() -> list[PromptEntry]:
    # Walk ONLY the known provider directories — never the whole project tree
    # (which would descend into node_modules/.git/.venv and dominate latency).
    entries = []
    for prov in PROVIDER_DIRS:
        d = BASE / prov
        if not d.is_dir():
            continue
        for path in d.rglob("*"):
            if path.is_file() and path.suffix in _SUFFIXES:
                try:
                    entries.append(parse_prompt_file(str(path.relative_to(BASE)), str(BASE)))
                except Exception:
                    pass
    return entries


def build_index(use_cache: bool = True) -> ChunkSearchEngine:
    """
    Build (or restore) the global chunk search engine, setting the module
    globals `_engine` and `_all_entries`.

    On a cache hit the warmed chunks/vectors/embedder are loaded from disk,
    skipping the expensive fit+embed pass. On a miss the index is built fresh
    and persisted for next time.
    """
    global _engine, _all_entries

    entries = _load_entries()
    backend_id = active_backend_id()
    fp = index_cache.fingerprint(entries, backend_id, _WINDOW, _STRIDE)

    engine = ChunkSearchEngine(window=_WINDOW, stride=_STRIDE, max_chunks_per_entry=_MAX_PER_ENTRY)

    cached = index_cache.load(fp) if use_cache else None
    if cached is not None:
        # Restore warmed state — entries come from the cache so chunk.entry
        # references stay consistent with _all_entries.
        engine._embedder = cached.embedder
        engine._chunks = cached.chunks
        engine._vectors = cached.vectors
        engine._entry_vecs = None
        entries = cached.entries
    else:
        engine.index(entries)
        if use_cache:
            index_cache.save(fp, backend_id, entries, engine._chunks, engine._vectors, engine._embedder)

    _engine = engine
    _all_entries = entries
    return engine


def get_engine() -> ChunkSearchEngine:
    """Return (or build) the global chunk search engine."""
    global _engine
    if _engine is None:
        build_index()
    return _engine


def similar_for(file_path: str, top_k: int = 5):
    """Helper used by the prompts route: similar entries for a given file_path."""
    engine = get_engine()
    return engine.similar_entries(file_path, top_k=top_k)


@router.get("/")
def semantic_search(
    q: str = Query(..., min_length=2, description="Search query"),
    provider: Optional[str] = Query(None, description="Filter by provider (e.g. OPENAI)"),
    after: Optional[str] = Query(None, description="Filter: extracted after date YYYY-MM-DD"),
    before: Optional[str] = Query(None, description="Filter: extracted before date YYYY-MM-DD"),
    min_words: Optional[int] = Query(None, description="Minimum word count"),
    fuzzy: bool = Query(False, description="Use fuzzy (typo-tolerant) search instead of semantic"),
    top_k: int = Query(5, ge=1, le=50, description="Number of results"),
):
    global _all_entries
    get_engine()  # ensure loaded

    # Apply structural filters first (fast, no embedding needed)
    f = SearchFilter(provider=provider, after=after, before=before, min_words=min_words)
    filtered = apply_filters(_all_entries, f)

    if fuzzy:
        matched = fuzzy_search(q, filtered, threshold=72)
        return [
            {
                "provider": e.provider,
                "model": e.model,
                "file": e.file_path,
                "score": None,
                "highlight": e.content[:200] + "…",
                "match_type": "fuzzy",
            }
            for e in matched[:top_k]
        ]

    # Semantic search on filtered subset
    if filtered == _all_entries:
        # No filter applied — use pre-built engine
        results = _engine.search(q, top_k=top_k)
    else:
        # Rebuild engine on filtered subset
        sub_engine = ChunkSearchEngine(window=512, stride=256, max_chunks_per_entry=2)
        sub_engine.index(filtered)
        results = sub_engine.search(q, top_k=top_k)

    return [
        {
            "provider": r.chunk.entry.provider,
            "model": r.chunk.entry.model,
            "file": r.chunk.entry.file_path,
            "extracted_date": r.chunk.entry.extracted_date,
            "score": round(r.score, 4),
            "highlight": r.highlight,
            "chunk_idx": r.chunk.chunk_idx,
            "match_type": "semantic",
        }
        for r in results
    ]
