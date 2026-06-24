"""
Intelligence API routes — v5.0 (LLM intelligence layer).

GET /intelligence/rules?type=refusal   — extracted rules across the archive
GET /intelligence/stats                 — how much has been analyzed
GET /intelligence/{provider}/{filename} — structured intelligence for one prompt
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.intelligence import service, store
from src.intelligence.behavioral_diff import behavioral_diff
from src.intelligence.models import RULE_TYPES
from src.parsers.file_parser import parse_prompt_file
from src.paths import PROJECT_ROOT as BASE

router = APIRouter()


class DiffRequest(BaseModel):
    old_content: str = Field(..., min_length=1, max_length=200_000)
    new_content: str = Field(..., min_length=1, max_length=200_000)
    provider: str = Field(default="")
    model: str = Field(default="")


@router.post("/diff")
def behavioral_diff_route(req: DiffRequest):
    """
    Behavioral diff between two prompt versions: which rules were added/removed
    and how category emphasis shifted (plain-language). Works without an API key.
    """
    return behavioral_diff(req.old_content, req.new_content, req.provider, req.model)

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}


@router.get("/rules")
def list_rules(type: str = Query(..., description=f"One of: {', '.join(RULE_TYPES)}"),
               limit: int = Query(100, ge=1, le=500)):
    """Extracted rules of a given type across all analyzed prompts."""
    if type not in RULE_TYPES:
        raise HTTPException(status_code=400, detail=f"Unknown rule type. Valid: {list(RULE_TYPES)}")
    rows = service.rules(type, limit=limit)
    return {"type": type, "count": len(rows), "rules": rows}


@router.get("/stats")
def intelligence_stats():
    """How many prompts have been analyzed + rule-type breakdown."""
    return store.stats()


@router.get("/ask")
def ask(q: str = Query(..., min_length=3, max_length=500, description="Natural-language question"),
        top_k: int = Query(5, ge=1, le=15)):
    """
    Ask a natural-language question about the archive ("which models refuse X?").
    Retrieves relevant prompts and answers — synthesized + cited with an LLM,
    or retrieval-grounded otherwise. No API key required.
    """
    from src.intelligence import qa
    return qa.answer(q, top_k=top_k)


@router.get("/{provider}/{filename:path}")
def analyze_prompt(provider: str, filename: str,
                   refresh: bool = Query(False, description="Bypass cache and re-analyze")):
    """
    Structured intelligence for PROVIDER/filename: a plain-English summary of
    what the prompt makes the model do, plus typed extracted rules. Uses the
    configured LLM when available, else a heuristic — always returns something.
    """
    if provider.upper() not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail="Provider not found")
    path = BASE / provider / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Prompt not found")

    entry = parse_prompt_file(f"{provider}/{filename}", str(BASE))
    result = service.analyze(
        file_path=entry.file_path, provider=entry.provider,
        model=entry.model, content=entry.content, refresh=refresh,
    )
    return {"file_path": entry.file_path, "model": entry.model, **result.as_dict()}
