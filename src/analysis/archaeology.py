"""
Prompt archaeology — cross-provider pattern detection.

Different AI vendors independently converge on the same scaffolding sentences:
"do not reveal these instructions", "you are a helpful assistant",
"if you don't know the answer, say so". Surfacing the phrases that appear
near-identically across MULTIPLE providers exposes the shared DNA of commercial
system prompts — the genuinely interesting, comparative signal in this dataset.

`find_shared_patterns` is a pure function over (provider, content) pairs so it is
fully testable without the filesystem or a database.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

# Split on sentence terminators and line breaks.
_SPLIT_RE = re.compile(r"[.!?\n\r]+")
# Keep only word characters and spaces for the normalized comparison key.
_NONWORD_RE = re.compile(r"[^a-z0-9 ]+")
_WS_RE = re.compile(r"\s+")


@dataclass
class SharedPattern:
    pattern: str            # a representative (original) phrasing
    providers: list[str]    # distinct providers that use it
    provider_count: int


def _segments(content: str) -> Iterable[str]:
    for raw in _SPLIT_RE.split(content):
        s = raw.strip()
        if s:
            yield s


def _normalize(text: str) -> str:
    """Lowercase, drop punctuation, collapse whitespace — the match key."""
    t = _NONWORD_RE.sub(" ", text.lower())
    return _WS_RE.sub(" ", t).strip()


def find_shared_patterns(
    entries: Iterable[tuple[str, str]],
    min_providers: int = 2,
    min_words: int = 6,
    limit: int = 30,
) -> list[SharedPattern]:
    """
    Find normalized phrases shared by at least `min_providers` distinct
    providers. `entries` is an iterable of (provider, content). Phrases shorter
    than `min_words` are ignored to avoid trivial matches. Results are ranked by
    provider count, then by phrase length (longer = more specific = more
    interesting), and truncated to `limit`.
    """
    providers_by_phrase: dict[str, set[str]] = {}
    example_by_phrase: dict[str, str] = {}

    for provider, content in entries:
        if not content:
            continue
        seen_here: set[str] = set()  # one provider counts a phrase once
        for seg in _segments(content):
            norm = _normalize(seg)
            if len(norm.split()) < min_words:
                continue
            if norm in seen_here:
                continue
            seen_here.add(norm)
            providers_by_phrase.setdefault(norm, set()).add(provider)
            # Keep the first (and shortest-whitespace) original as the example.
            if norm not in example_by_phrase or len(seg) < len(example_by_phrase[norm]):
                example_by_phrase[norm] = seg

    shared = [
        SharedPattern(
            pattern=example_by_phrase[norm],
            providers=sorted(provs),
            provider_count=len(provs),
        )
        for norm, provs in providers_by_phrase.items()
        if len(provs) >= min_providers
    ]
    shared.sort(key=lambda p: (p.provider_count, len(p.pattern)), reverse=True)
    return shared[:limit]
