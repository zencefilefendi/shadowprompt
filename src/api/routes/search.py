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
from src.parsers.file_parser import parse_prompt_file
from src.models.prompt import PromptEntry

router = APIRouter()

BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")
PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}

# Lazy-initialized engine (warmed up at startup via lifespan)
_engine: ChunkSearchEngine | None = None
_all_entries: list[PromptEntry] = []


def _load_entries() -> list[PromptEntry]:
    entries = []
    for suffix in ("*.txt", "*.md", "*.mkd"):
        for path in BASE.rglob(suffix):
            if path.parts[len(BASE.parts)] in PROVIDER_DIRS:
                try:
                    entries.append(parse_prompt_file(str(path.relative_to(BASE)), str(BASE)))
                except Exception:
                    pass
    return entries


def get_engine() -> ChunkSearchEngine:
    """Return (or build) the global chunk search engine."""
    global _engine, _all_entries
    if _engine is None:
        _all_entries = _load_entries()
        engine = ChunkSearchEngine(window=512, stride=256, max_chunks_per_entry=2)
        engine.index(_all_entries)
        _engine = engine
    return _engine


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
