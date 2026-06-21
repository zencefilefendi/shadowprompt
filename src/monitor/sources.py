"""
Config-driven monitor sources.

The hand-written provider scrapers in `providers.py` need a Python subclass per
site. That's brittle and slows down keeping the corpus fresh. `sources.py` lets
new sources be added by editing a JSON file — no code — which is the practical
path to data freshness.

Each source declares where to fetch and how to extract:

    {
      "provider": "OPENAI",
      "model": "ChatGPT 5",
      "url": "https://raw.githubusercontent.com/.../OPENAI/ChatGPT5.txt",
      "mode": "raw"                       // raw | json | regex
      // "selector": "data.system_prompt" // dotted path (json) or pattern (regex)
    }

Prefer pointing at stable raw text sources (e.g. public prompt-collection repos)
rather than scraping vendor pages — more reliable, and it keeps the legal
posture clean (see LEGAL.md).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from src.monitor.scraper import BaseScraper, ScraperError
from src.paths import PROJECT_ROOT

ENV_SOURCES = "SHADOWPROMPT_MONITOR_SOURCES"
DEFAULT_PATH = PROJECT_ROOT / "monitor_sources.json"

VALID_MODES = ("raw", "json", "regex")


@dataclass
class ConfigSource:
    provider: str
    model: str
    url: str
    mode: str = "raw"
    selector: str | None = None


def _dig(obj, dotted: str):
    """Walk a dotted path through nested dicts/lists. Raises KeyError on miss."""
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


class GenericConfigScraper(BaseScraper):
    """A scraper driven entirely by ConfigSource entries for one provider."""

    def __init__(self, provider: str, sources: list[ConfigSource]):
        super().__init__()
        self._provider = provider.upper()
        self._sources = sources
        self._by_url = {s.url: s for s in sources}

    @property
    def provider(self) -> str:
        return self._provider

    def targets(self) -> list[tuple[str, str]]:
        return [(s.url, s.model) for s in self._sources]

    def extract(self, raw: str, url: str) -> str:
        src = self._by_url.get(url)
        mode = src.mode if src else "raw"

        if mode == "raw":
            return raw

        if mode == "json":
            if not src or not src.selector:
                raise ScraperError("json mode requires a 'selector'")
            try:
                return str(_dig(json.loads(raw), src.selector))
            except (KeyError, IndexError, ValueError) as e:
                raise ScraperError(f"json selector '{src.selector}' failed: {e}")

        if mode == "regex":
            if not src or not src.selector:
                raise ScraperError("regex mode requires a 'selector'")
            m = re.search(src.selector, raw, re.DOTALL)
            if not m:
                raise ScraperError(f"regex '{src.selector}' did not match")
            return m.group(1) if m.groups() else m.group(0)

        raise ScraperError(f"unknown extract mode '{mode}'")


def load_sources(path: Path | str | None = None) -> list[ConfigSource]:
    """Load source definitions from JSON. Returns [] if the file is absent."""
    p = Path(path or os.environ.get(ENV_SOURCES) or DEFAULT_PATH)
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    sources: list[ConfigSource] = []
    for item in data:
        mode = item.get("mode", "raw")
        if mode not in VALID_MODES:
            raise ValueError(f"invalid mode '{mode}' for {item.get('url')}")
        sources.append(ConfigSource(
            provider=item["provider"], model=item["model"], url=item["url"],
            mode=mode, selector=item.get("selector"),
        ))
    return sources


def build_scrapers(sources: list[ConfigSource]) -> list[GenericConfigScraper]:
    """Group sources by provider into one scraper instance each."""
    by_provider: dict[str, list[ConfigSource]] = {}
    for s in sources:
        by_provider.setdefault(s.provider.upper(), []).append(s)
    return [GenericConfigScraper(prov, srcs) for prov, srcs in by_provider.items()]


def config_scrapers(path: Path | str | None = None) -> list[GenericConfigScraper]:
    """Convenience: load + build. Returns [] when no config exists."""
    return build_scrapers(load_sources(path))
