from fastapi import APIRouter, Query
from pathlib import Path
from src.search.search_engine import SearchEngine
from src.parsers.file_parser import parse_prompt_file

router = APIRouter()

BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")
PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}

_engine: SearchEngine | None = None


def _get_engine() -> SearchEngine:
    global _engine
    if _engine is None:
        engine = SearchEngine()
        entries = []
        for suffix in ("*.txt", "*.md", "*.mkd"):
            for path in BASE.rglob(suffix):
                if path.parts[len(BASE.parts)] in PROVIDER_DIRS:
                    try:
                        entries.append(parse_prompt_file(str(path.relative_to(BASE)), str(BASE)))
                    except Exception:
                        pass
        engine.index(entries)
        _engine = engine
    return _engine


@router.get("/")
def semantic_search(q: str = Query(..., min_length=2), top_k: int = 5):
    engine = _get_engine()
    results = engine.search(q, top_k=top_k)
    return [
        {
            "provider": r.entry.provider,
            "model": r.entry.model,
            "file": r.entry.file_path,
            "score": round(r.score, 4),
        }
        for r in results
    ]
