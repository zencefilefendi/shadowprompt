"""
Trend Analyzer — zaman serisi kategori skoru değişimi.

Version tracker SQLite DB'deki geçmiş versiyonları okur,
her versiyonu kategorize eder ve tarih bazlı skor değişimini döner.

Kullanım:
    analyzer = TrendAnalyzer(db_path="data/versions.db")
    points = analyzer.trend("OPENAI", "safety_restrictions", months=12)
    # [{"date": "2025-01", "score": 0.72}, ...]
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

from .categorizer import get_categorizer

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
class TrendPoint:
    date: str           # YYYY-MM
    score: float        # category score avg for that month
    version_count: int  # how many versions were sampled


@dataclass
class TrendResult:
    provider: str
    category: str
    points: list[TrendPoint]
    direction: str      # "increasing" | "decreasing" | "stable"
    delta_total: float  # last - first


class TrendAnalyzer:
    """
    Reads version history from SQLite, categorizes each stored version,
    and aggregates scores by month.
    """

    def __init__(self, db_path: str = "data/versions.db"):
        self.db_path = db_path
        self._categorizer = get_categorizer()

    def trend(
        self,
        provider: str,
        category: str,
        months: int = 12,
    ) -> Optional[TrendResult]:
        if category not in CATEGORIES:
            return None

        if not Path(self.db_path).exists():
            return TrendResult(provider=provider, category=category, points=[], direction="stable", delta_total=0.0)

        conn = sqlite3.connect(self.db_path)
        cutoff = (datetime.now(timezone.utc) - timedelta(days=months * 30)).isoformat()

        # Fetch all versions for this provider within the time window
        rows = conn.execute(
            "SELECT file_path, content, recorded_at FROM versions "
            "WHERE file_path LIKE ? AND recorded_at >= ? "
            "ORDER BY recorded_at",
            (f"{provider.upper()}/%", cutoff),
        ).fetchall()
        conn.close()

        if not rows:
            return TrendResult(provider=provider, category=category, points=[], direction="stable", delta_total=0.0)

        # Bucket by YYYY-MM
        monthly: dict[str, list[float]] = {}
        for file_path, content, recorded_at in rows:
            month = recorded_at[:7]  # YYYY-MM
            result = self._categorizer.categorize(content)
            score = result.scores[category].score
            monthly.setdefault(month, []).append(score)

        points = [
            TrendPoint(
                date=month,
                score=round(sum(scores) / len(scores), 4),
                version_count=len(scores),
            )
            for month, scores in sorted(monthly.items())
        ]

        # Determine direction
        direction = "stable"
        delta_total = 0.0
        if len(points) >= 2:
            delta_total = round(points[-1].score - points[0].score, 4)
            if delta_total > 0.05:
                direction = "increasing"
            elif delta_total < -0.05:
                direction = "decreasing"

        return TrendResult(
            provider=provider,
            category=category,
            points=points,
            direction=direction,
            delta_total=delta_total,
        )

    def all_trends(self, provider: str, months: int = 12) -> dict[str, Optional[TrendResult]]:
        """Return trends for all categories for a provider."""
        return {cat: self.trend(provider, cat, months) for cat in CATEGORIES}

    def provider_list(self) -> list[str]:
        """Return all distinct provider prefixes recorded in versions DB."""
        if not Path(self.db_path).exists():
            return []
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute("SELECT DISTINCT file_path FROM versions").fetchall()
        conn.close()
        providers = set()
        for (fp,) in rows:
            parts = fp.split("/")
            if parts:
                providers.add(parts[0].upper())
        return sorted(providers)
