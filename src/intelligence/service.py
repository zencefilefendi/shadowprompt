"""
Intelligence orchestration: analyze a prompt (cached) and query extracted rules.
"""

from __future__ import annotations

from src.intelligence import store
from src.intelligence.models import IntelligenceResult
from src.intelligence.provider import get_provider


def analyze(file_path: str, provider: str, model: str, content: str,
            refresh: bool = False) -> IntelligenceResult:
    """
    Return structured intelligence for a prompt. Cached by content hash + active
    backend; only calls the LLM (or heuristic) on a cache miss or when refresh.
    """
    chash = store.content_hash(content)
    llm = get_provider()

    if not refresh:
        cached = store.get(file_path, chash, llm.backend_id)
        if cached is not None:
            return cached

    result = llm.analyze(provider, model, content)
    try:
        store.put(file_path, chash, provider, model, result)
    except Exception:
        pass  # caching is best-effort; never fail the request over it
    return result


def rules(rule_type: str, limit: int = 100) -> list[dict]:
    return store.rules_by_type(rule_type, limit=limit)
