"""
SHADOWPROMPT v1.1 — Search Filters + Fuzzy Match

Provides:
  - SearchFilter dataclass for structured query parameters
  - apply_filters() — deterministic pre-search filter
  - fuzzy_search() — rapidfuzz token-set-ratio over prompt content
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from rapidfuzz import fuzz

from src.models.prompt import PromptEntry


@dataclass
class SearchFilter:
    """All fields are optional. Only non-None fields are applied."""
    provider: Optional[str] = None      # case-insensitive exact match
    after: Optional[str] = None         # ISO date string "YYYY-MM-DD" inclusive
    before: Optional[str] = None        # ISO date string "YYYY-MM-DD" exclusive
    min_words: Optional[int] = None     # minimum word count


def apply_filters(entries: List[PromptEntry], f: SearchFilter) -> List[PromptEntry]:
    """Return entries that satisfy all non-None filter fields."""
    result = entries

    if f.provider is not None:
        target = f.provider.upper()
        result = [e for e in result if e.provider.upper() == target]

    if f.after is not None:
        result = [e for e in result if e.extracted_date >= f.after]

    if f.before is not None:
        result = [e for e in result if e.extracted_date < f.before]

    if f.min_words is not None:
        result = [e for e in result if e.word_count >= f.min_words]

    return result


def fuzzy_search(
    query: str,
    entries: List[PromptEntry],
    threshold: int = 75,
) -> List[PromptEntry]:
    """
    Return entries whose content fuzzy-matches the query above `threshold`.

    Uses rapidfuzz token_set_ratio — tolerant of word order and typos.
    threshold: 0–100 (75 = permissive, 90 = strict)
    """
    matched: List[PromptEntry] = []
    q = query.lower()
    for entry in entries:
        sample = entry.content[:2000].lower()
        # Use max of two strategies:
        # - partial_ratio: good for short query typos against long text
        # - token_set_ratio: good for multi-word queries ignoring word order
        score = max(
            fuzz.partial_ratio(q, sample),
            fuzz.token_set_ratio(q, sample),
        )
        if score >= threshold:
            matched.append(entry)
    return matched
