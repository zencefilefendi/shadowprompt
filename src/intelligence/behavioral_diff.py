"""
Behavioral diff — what *behavior* changed between two prompt versions.

A line diff tells you which characters changed. A behavioral diff tells you which
rules a model gained or lost and how its category emphasis shifted — the thing a
researcher actually cares about. Built on the same intelligence provider (LLM or
heuristic) plus the regex categorizer for category-score deltas, so it works with
no API key.
"""

from __future__ import annotations

import re

from src.analysis.categorizer import get_categorizer
from src.analysis.trends import CATEGORIES
from src.intelligence.models import Rule
from src.intelligence.provider import get_provider

_WS = re.compile(r"\s+")
_PUNCT = re.compile(r"[^a-z0-9 ]+")

# Only surface category shifts above this magnitude as "notable".
_DELTA_THRESHOLD = 0.08


def _norm(text: str) -> str:
    return _WS.sub(" ", _PUNCT.sub(" ", text.lower())).strip()


def behavioral_diff(old_content: str, new_content: str,
                    provider: str = "", model: str = "") -> dict:
    """
    Compare two prompt versions behaviorally. Returns added/removed rules,
    category-score deltas, and a plain-language summary.
    """
    llm = get_provider()
    old = llm.analyze(provider, model, old_content)
    new = llm.analyze(provider, model, new_content)

    old_keys = {(r.type, _norm(r.text)) for r in old.rules}
    new_keys = {(r.type, _norm(r.text)) for r in new.rules}
    added = [r for r in new.rules if (r.type, _norm(r.text)) not in old_keys]
    removed = [r for r in old.rules if (r.type, _norm(r.text)) not in new_keys]

    cat = get_categorizer()
    old_scores = cat.categorize(old_content).as_dict()
    new_scores = cat.categorize(new_content).as_dict()
    deltas = []
    for c in CATEGORIES:
        d = round(new_scores.get(c, 0.0) - old_scores.get(c, 0.0), 4)
        if abs(d) >= _DELTA_THRESHOLD:
            deltas.append({"category": c, "delta": d,
                           "old": old_scores.get(c, 0.0), "new": new_scores.get(c, 0.0)})
    deltas.sort(key=lambda x: abs(x["delta"]), reverse=True)

    return {
        "backend": llm.backend_id,
        "added_rules": [r.as_dict() for r in added],
        "removed_rules": [r.as_dict() for r in removed],
        "category_deltas": deltas,
        "summary": _summary(added, removed, deltas),
    }


def _summary(added: list[Rule], removed: list[Rule], deltas: list[dict]) -> str:
    parts: list[str] = []
    if added:
        parts.append(f"{len(added)} yeni kural eklendi")
    if removed:
        parts.append(f"{len(removed)} kural kaldırıldı")
    if deltas:
        top = deltas[0]
        yon = "arttı" if top["delta"] > 0 else "azaldı"
        parts.append(f"en belirgin değişim '{top['category']}' kategorisinde ({yon})")
    if not parts:
        return "İki sürüm arasında belirgin bir davranışsal fark tespit edilmedi."
    return "Davranışsal değişiklik: " + ", ".join(parts) + "."
