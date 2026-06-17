"""
Base scraper infrastructure for SHADOWPROMPT monitor.

Each provider subclass knows where to find its system prompt page(s).
The base class handles: rate limiting, retry with backoff, robots.txt
compliance, and returning a ScrapedPrompt result.
"""

from __future__ import annotations

import time
import hashlib
import urllib.robotparser
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


@dataclass
class ScrapedPrompt:
    provider: str
    model: str
    url: str
    content: str
    scraped_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def file_path(self) -> str:
        """Canonical relative path: PROVIDER/model-MM-DD-YYYY.txt"""
        dt = datetime.now(timezone.utc)
        date_str = dt.strftime("%m-%d-%Y")
        safe_model = self.model.lower().replace(" ", "-").replace("/", "-")
        return f"{self.provider}/{safe_model}-{date_str}.txt"

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]


class ScraperError(Exception):
    """Raised when scraping fails after all retries."""


class BaseScraper(ABC):
    """
    Abstract base for all provider scrapers.

    Subclasses implement `targets()` → list of (url, model_name) pairs,
    and `extract(html)` → raw prompt text from page HTML/JSON.
    """

    MAX_RETRIES: int = 3
    RETRY_DELAY: float = 2.0   # seconds, doubles on each retry
    REQUEST_TIMEOUT: int = 15  # seconds
    USER_AGENT: str = (
        "SHADOWPROMPT-Monitor/1.3 (+https://github.com/zencefilefendi/shadowprompt)"
    )

    def __init__(self):
        self._robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}

    # ------------------------------------------------------------------ #
    # Required interface                                                   #
    # ------------------------------------------------------------------ #

    @property
    @abstractmethod
    def provider(self) -> str:
        """Upper-case provider identifier, e.g. 'OPENAI'."""

    @abstractmethod
    def targets(self) -> list[tuple[str, str]]:
        """Return list of (url, model_name) to scrape."""

    @abstractmethod
    def extract(self, raw: str, url: str) -> str:
        """
        Parse raw HTTP response body (HTML or JSON string) and return
        the clean prompt text. Raise ScraperError if content not found.
        """

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def scrape_all(self) -> list[ScrapedPrompt]:
        """Scrape all targets for this provider. Returns successfully scraped ones."""
        results = []
        for url, model in self.targets():
            try:
                prompt = self._scrape_one(url, model)
                results.append(prompt)
            except ScraperError as e:
                print(f"[{self.provider}] SKIP {model}: {e}")
        return results

    # ------------------------------------------------------------------ #
    # Internal helpers                                                     #
    # ------------------------------------------------------------------ #

    def _scrape_one(self, url: str, model: str) -> ScrapedPrompt:
        if not self._robots_allowed(url):
            raise ScraperError(f"robots.txt disallows {url}")

        raw = self._fetch(url)
        content = self.extract(raw, url)
        if not content.strip():
            raise ScraperError("extract() returned empty content")

        return ScrapedPrompt(
            provider=self.provider,
            model=model,
            url=url,
            content=content.strip(),
        )

    def _fetch(self, url: str) -> str:
        delay = self.RETRY_DELAY
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                req = Request(url, headers={"User-Agent": self.USER_AGENT})
                with urlopen(req, timeout=self.REQUEST_TIMEOUT) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except HTTPError as e:
                last_exc = e
                if e.code in (404, 410):
                    raise ScraperError(f"HTTP {e.code} — page gone")
                if e.code == 429:
                    wait = delay * 3
                    print(f"[{self.provider}] rate-limited, waiting {wait}s")
                    time.sleep(wait)
                else:
                    time.sleep(delay)
            except URLError as e:
                last_exc = e
                time.sleep(delay)
            delay *= 2
        raise ScraperError(f"failed after {self.MAX_RETRIES} retries: {last_exc}")

    def _robots_allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots_cache:
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(f"{origin}/robots.txt")
            try:
                rp.read()
            except Exception:
                # If robots.txt is unreachable, allow (fail open)
                rp.allow_all = True  # type: ignore[attr-defined]
            self._robots_cache[origin] = rp
        return self._robots_cache[origin].can_fetch(self.USER_AGENT, url)
