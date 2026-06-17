"""
Provider Comparator — iki provider'ın kategori skorlarını karşılaştırır.

Kullanım:
    comp = ProviderComparator(data_dir=".")
    result = comp.compare("OPENAI", "ANTHROPIC")
    # result.radar_data → frontend radar chart için JSON
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .categorizer import PromptCategorizer, get_categorizer

CATEGORIES = [
    "safety_restrictions",
    "persona_definition",
    "tool_use",
    "memory_policy",
    "output_format",
    "political_framing",
    "copyright",
    "jailbreak_resistance",
]


@dataclass
class ProviderProfile:
    provider: str
    prompt_count: int
    scores: dict[str, float]          # category → avg score 0.0–1.0
    top_categories: list[str]          # top 3 strongest categories


@dataclass
class ComparisonResult:
    provider_a: ProviderProfile
    provider_b: ProviderProfile
    delta: dict[str, float]            # category → (a - b), positive = a is stronger
    radar_data: list[dict]             # [{category, a, b}] for chart rendering
    insight: str                       # human-readable one-liner


class ProviderComparator:
    """
    Loads prompt files from the data directory, categorizes them,
    and computes per-provider aggregated scores.
    """

    def __init__(self, data_dir: str = "."):
        self.data_dir = Path(data_dir)
        self._categorizer: PromptCategorizer = get_categorizer()
        self._cache: dict[str, ProviderProfile] = {}

    def profile(self, provider: str) -> Optional[ProviderProfile]:
        """Compute (or return cached) profile for a provider."""
        key = provider.upper()
        if key in self._cache:
            return self._cache[key]

        provider_dir = self.data_dir / key
        if not provider_dir.is_dir():
            return None

        prompt_files = list(provider_dir.glob("*.txt")) + list(provider_dir.glob("*.md"))
        if not prompt_files:
            return None

        accumulator: dict[str, float] = {cat: 0.0 for cat in CATEGORIES}
        count = 0

        for pf in prompt_files:
            try:
                text = pf.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            result = self._categorizer.categorize(text)
            for cat in CATEGORIES:
                accumulator[cat] += result.scores[cat].score
            count += 1

        if count == 0:
            return None

        avg_scores = {cat: round(accumulator[cat] / count, 4) for cat in CATEGORIES}
        top = sorted(CATEGORIES, key=lambda c: avg_scores[c], reverse=True)[:3]

        profile = ProviderProfile(
            provider=key,
            prompt_count=count,
            scores=avg_scores,
            top_categories=top,
        )
        self._cache[key] = profile
        return profile

    def compare(self, provider_a: str, provider_b: str) -> Optional[ComparisonResult]:
        pa = self.profile(provider_a)
        pb = self.profile(provider_b)
        if pa is None or pb is None:
            return None

        delta = {cat: round(pa.scores[cat] - pb.scores[cat], 4) for cat in CATEGORIES}

        radar_data = [
            {"category": cat, pa.provider: pa.scores[cat], pb.provider: pb.scores[cat]}
            for cat in CATEGORIES
        ]

        # Generate a simple human-readable insight
        max_delta_cat = max(delta, key=lambda c: abs(delta[c]))
        winner = pa.provider if delta[max_delta_cat] > 0 else pb.provider
        diff_pct = round(abs(delta[max_delta_cat]) * 100)
        insight = (
            f"{winner} scores {diff_pct}pp higher on '{max_delta_cat}' "
            f"than {''.join(p.provider for p in [pa, pb] if p.provider != winner)}."
        )

        return ComparisonResult(
            provider_a=pa,
            provider_b=pb,
            delta=delta,
            radar_data=radar_data,
            insight=insight,
        )

    def all_profiles(self) -> list[ProviderProfile]:
        """Profile every provider directory found in data_dir."""
        profiles = []
        for d in sorted(self.data_dir.iterdir()):
            if d.is_dir() and not d.name.startswith(".") and d.name.isupper():
                p = self.profile(d.name)
                if p:
                    profiles.append(p)
        return profiles
