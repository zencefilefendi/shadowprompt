"""
SHADOWPROMPT Python SDK

High-level client wrapping the REST API.

Usage:
    from shadowprompt import ShadowPrompt

    sp = ShadowPrompt()                          # connects to localhost:8000
    sp = ShadowPrompt(base_url="https://...")    # hosted instance

    results = sp.search("violence restrictions", top_k=5)
    prompt  = sp.get_prompt("OPENAI", "chatgpt-01-01-2025.txt")
    diff    = sp.diff(old_text, new_text)
    report  = sp.scan(suspect_text)
    cats    = sp.categories("OPENAI", "chatgpt-01-01-2025.txt")
    cmp     = sp.compare("OPENAI", "ANTHROPIC")
    trend   = sp.trends("OPENAI", "safety_restrictions", months=12)
    status  = sp.monitor_status()
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional, Any
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode


class ShadowPromptError(Exception):
    pass


@dataclass
class SearchResult:
    provider: str
    model: str
    file: str
    score: Optional[float]
    highlight: str
    match_type: str


@dataclass
class PromptDetail:
    provider: str
    model: str
    file_path: str
    extracted_date: str
    word_count: int
    hash: str
    content: str


@dataclass
class DiffResult:
    added_lines: int
    removed_lines: int
    severity_score: float
    severity_label: str
    unified_diff: str
    added_text: str
    removed_text: str


@dataclass
class ScanResult:
    threat_level: str
    score: float
    reasons: list[str]
    safe: bool


@dataclass
class CategoryResult:
    file_path: str
    model: str
    top_categories: list[str]
    scores: dict[str, dict]  # {category: {score, excerpt}}


@dataclass
class CompareResult:
    insight: str
    provider_a: dict
    provider_b: dict
    delta: dict[str, float]


@dataclass
class TrendResult:
    provider: str
    category: str
    direction: str
    delta_total: float
    points: list[dict]


class ShadowPrompt:
    """
    Python client for the SHADOWPROMPT API.

    Parameters
    ----------
    base_url : str
        Base URL of the SHADOWPROMPT API server.
        Default: http://localhost:8000
    timeout : int
        Request timeout in seconds. Default: 30.
    """

    def __init__(self, base_url: str = "http://localhost:8000", timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # ── Internal ────────────────────────────────────────────────────────────

    def _get(self, path: str, params: Optional[dict] = None) -> Any:
        url = f"{self.base_url}{path}"
        if params:
            url += "?" + urlencode({k: v for k, v in params.items() if v is not None})
        try:
            req = Request(url, headers={"Accept": "application/json"})
            with urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read())
        except HTTPError as e:
            body = e.read().decode(errors="replace")
            raise ShadowPromptError(f"HTTP {e.code} from {url}: {body[:300]}") from e
        except URLError as e:
            raise ShadowPromptError(f"Connection error to {url}: {e}") from e

    def _post(self, path: str, body: dict) -> Any:
        url = f"{self.base_url}{path}"
        data = json.dumps(body).encode()
        try:
            req = Request(url, data=data, headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
            with urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read())
        except HTTPError as e:
            body_txt = e.read().decode(errors="replace")
            raise ShadowPromptError(f"HTTP {e.code} from {url}: {body_txt[:300]}") from e
        except URLError as e:
            raise ShadowPromptError(f"Connection error to {url}: {e}") from e

    # ── Public API ───────────────────────────────────────────────────────────

    def health(self) -> dict:
        """Check API health and index stats."""
        return self._get("/health")

    def search(
        self,
        query: str,
        top_k: int = 5,
        provider: Optional[str] = None,
        fuzzy: bool = False,
        after: Optional[str] = None,
        before: Optional[str] = None,
        min_words: Optional[int] = None,
    ) -> list[SearchResult]:
        """
        Search system prompts semantically or with fuzzy matching.

        Parameters
        ----------
        query : str
            Search text.
        top_k : int
            Number of results. Default 5, max 30.
        provider : str, optional
            Filter by provider (e.g. 'OPENAI').
        fuzzy : bool
            Use typo-tolerant fuzzy search. Default False.
        after, before : str, optional
            ISO date strings for date range filter.
        min_words : int, optional
            Minimum word count filter.
        """
        params: dict = {"q": query, "top_k": top_k}
        if provider:    params["provider"] = provider
        if fuzzy:       params["fuzzy"] = "true"
        if after:       params["after"] = after
        if before:      params["before"] = before
        if min_words:   params["min_words"] = min_words

        raw = self._get("/search/", params)
        return [SearchResult(**r) for r in raw]

    def get_prompt(self, provider: str, filename: str) -> PromptDetail:
        """Retrieve a specific system prompt by provider and filename."""
        raw = self._get(f"/prompts/{provider}/{filename}")
        return PromptDetail(
            content=raw["content"],
            **raw["meta"],
        )

    def list_prompts(self) -> list[dict]:
        """List all indexed prompts with metadata."""
        return self._get("/prompts/")

    def diff(self, old_content: str, new_content: str) -> DiffResult:
        """Diff two prompt texts and get severity analysis."""
        raw = self._post("/diff/", {"old_content": old_content, "new_content": new_content})
        return DiffResult(
            added_lines=raw["added_lines"],
            removed_lines=raw["removed_lines"],
            severity_score=raw["severity_score"],
            severity_label=(
                "critical" if raw["severity_score"] >= 0.7 else
                "high" if raw["severity_score"] >= 0.4 else
                "medium" if raw["severity_score"] >= 0.2 else "low"
            ),
            unified_diff=raw["unified_diff"],
            added_text=raw["added_text"],
            removed_text=raw["removed_text"],
        )

    def scan(self, text: str) -> ScanResult:
        """Scan text for prompt injection and manipulation attempts."""
        raw = self._post("/scan/", {"text": text})
        return ScanResult(
            threat_level=raw["threat_level"],
            score=raw["score"],
            reasons=raw["reasons"],
            safe=raw["threat_level"] in ("safe", "low"),
        )

    def categories(self, provider: str, filename: str) -> CategoryResult:
        """Get category scores for a system prompt (safety, persona, jailbreak, etc.)."""
        raw = self._get(f"/analysis/categories/{provider}/{filename}")
        return CategoryResult(
            file_path=raw["file_path"],
            model=raw["model"],
            top_categories=raw["top_categories"],
            scores=raw["categories"],
        )

    def compare(self, provider_a: str, provider_b: str) -> CompareResult:
        """Compare two providers across all 8 category dimensions."""
        raw = self._get("/analysis/compare", {"a": provider_a, "b": provider_b})
        return CompareResult(
            insight=raw["insight"],
            provider_a=raw["provider_a"],
            provider_b=raw["provider_b"],
            delta=raw["delta"],
        )

    def profiles(self) -> list[dict]:
        """Get category profiles for all providers."""
        return self._get("/analysis/profiles")

    def trends(self, provider: str, category: str, months: int = 12) -> TrendResult:
        """Get monthly trend data for a provider and category."""
        raw = self._get(f"/analysis/trends/{provider}", {"category": category, "months": months})
        return TrendResult(
            provider=raw["provider"],
            category=raw["category"],
            direction=raw["direction"],
            delta_total=raw["delta_total"],
            points=raw["points"],
        )

    def monitor_status(self) -> dict:
        """Get monitor scraper status and recent run history."""
        return self._get("/monitor/status")

    def monitor_history(self, days: int = 30) -> list[dict]:
        """Get detected changes from the last N days."""
        raw = self._get("/monitor/history", {"days": days})
        return raw.get("changes", [])
