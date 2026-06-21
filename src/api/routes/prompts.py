from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pathlib import Path

from src.parsers.file_parser import parse_prompt_file

router = APIRouter()

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}
from src.paths import PROJECT_ROOT as BASE


_SUFFIXES = {".txt", ".md", ".mkd"}


def _all_entries() -> list[dict]:
    # Iterate only provider directories — avoid rglob over the whole project
    # tree (node_modules/.git/.venv) on every /prompts request.
    results = []
    for prov in PROVIDER_DIRS:
        d = BASE / prov
        if not d.is_dir():
            continue
        for path in d.rglob("*"):
            if path.is_file() and path.suffix in _SUFFIXES:
                try:
                    entry = parse_prompt_file(str(path.relative_to(BASE)), str(BASE))
                    results.append({
                        "provider": entry.provider,
                        "model": entry.model,
                        "file_path": entry.file_path,
                        "extracted_date": entry.extracted_date,
                        "word_count": entry.word_count,
                        "hash": entry.hash,
                    })
                except Exception:
                    continue
    return results


@router.get("/stats")
def prompt_stats():
    """Aggregate statistics: total prompts, providers, word count, recent additions."""
    results = _all_entries()
    providers = {e["provider"] for e in results}
    total_words = sum(e["word_count"] for e in results)
    cutoff = (date.today() - timedelta(days=7)).isoformat()
    recent_count = sum(1 for e in results if e["extracted_date"] and e["extracted_date"] >= cutoff)
    return {
        "total_prompts": len(results),
        "total_providers": len(providers),
        "total_words": total_words,
        "recent_7d": recent_count,
        "providers": sorted(providers),
    }


@router.get("/")
def list_prompts(
    provider: Optional[str] = Query(None, description="Filter by provider (case-insensitive)"),
    sort: str = Query("date", description="Sort by: date | words | provider"),
    order: str = Query("desc", description="Sort order: asc | desc"),
    limit: int = Query(500, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    results = _all_entries()

    if provider:
        results = [r for r in results if r["provider"] == provider.upper()]

    sort_key = {
        "date": lambda x: x["extracted_date"] or "",
        "words": lambda x: x["word_count"],
        "provider": lambda x: x["provider"],
    }.get(sort, lambda x: x["extracted_date"] or "")

    results.sort(key=sort_key, reverse=(order == "desc"))

    total = len(results)
    paged = results[offset: offset + limit]

    # Backward compat: return list directly (clients expect list)
    return paged


@router.get("/{provider}/{filename:path}/similar")
def similar_prompts(provider: str, filename: str, top_k: int = Query(5, ge=1, le=20)):
    """
    Return the prompts most semantically similar to PROVIDER/filename, using
    mean-pooled per-entry embeddings from the search index. Excludes itself.
    Defined before the catch-all content route so the /similar suffix wins.
    """
    if provider.upper() not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail="Provider not found")
    file_path = f"{provider}/{filename}"
    if not (BASE / provider / filename).exists():
        raise HTTPException(status_code=404, detail="Prompt not found")

    # Imported here to avoid a circular import at module load.
    from src.api.routes.search import similar_for
    results = similar_for(file_path, top_k=top_k)
    return {
        "file_path": file_path,
        "count": len(results),
        "similar": [
            {"file_path": r.file_path, "provider": r.provider,
             "model": r.model, "score": round(r.score, 4)}
            for r in results
        ],
    }


@router.get("/{provider}/{filename:path}")
def get_prompt(provider: str, filename: str):
    if provider.upper() not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail="Provider not found")
    path = BASE / provider / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Prompt not found")
    entry = parse_prompt_file(f"{provider}/{filename}", str(BASE))
    return {
        "content": entry.content,
        "meta": {
            "provider": entry.provider,
            "model": entry.model,
            "file_path": entry.file_path,
            "extracted_date": entry.extracted_date,
            "word_count": entry.word_count,
            "hash": entry.hash,
        },
    }
