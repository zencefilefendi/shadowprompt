"""
Provider-specific scraper implementations.

Each class knows where its provider publishes system prompt documentation
(usage policies, model cards, system prompt disclosures). Most providers
don't publish raw system prompts; scrapers target the closest public source
(model spec pages, usage policy docs, API reference system-prompt sections).

When a provider's public page is JavaScript-rendered and can't be fetched
with urllib, the scraper raises ScraperError so the runner logs a SKIP
instead of crashing. A future Playwright integration can replace those stubs.
"""

from __future__ import annotations

import json
import re

from .scraper import BaseScraper, ScraperError


# ────────────────────────────────────────────────────────────────────────────
# OpenAI
# ────────────────────────────────────────────────────────────────────────────

class OpenAIScraper(BaseScraper):
    provider = "OPENAI"

    def targets(self):
        return [
            ("https://platform.openai.com/docs/guides/system-prompt", "chatgpt-system-prompt-guide"),
            ("https://openai.com/policies/usage-policies", "usage-policy"),
        ]

    def extract(self, raw: str, url: str) -> str:
        # Strip HTML tags, collapse whitespace
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        # Extract the most relevant section
        marker = re.search(r"(system prompt|System prompt)", text, re.I)
        if marker:
            return text[marker.start():marker.start() + 8000].strip()
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# Anthropic
# ────────────────────────────────────────────────────────────────────────────

class AnthropicScraper(BaseScraper):
    provider = "ANTHROPIC"

    def targets(self):
        return [
            ("https://www.anthropic.com/research/claude-character", "claude-character"),
            ("https://www.anthropic.com/legal/usage-policy", "usage-policy"),
        ]

    def extract(self, raw: str, url: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# xAI (Grok)
# ────────────────────────────────────────────────────────────────────────────

class XAIScraper(BaseScraper):
    provider = "XAI"

    def targets(self):
        return [
            ("https://x.ai/legal/usage-policy", "grok-usage-policy"),
        ]

    def extract(self, raw: str, url: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# Google (Gemini)
# ────────────────────────────────────────────────────────────────────────────

class GoogleScraper(BaseScraper):
    provider = "GOOGLE"

    def targets(self):
        return [
            ("https://ai.google.dev/gemini-api/docs/system-instructions", "gemini-system-instructions"),
        ]

    def extract(self, raw: str, url: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# Cursor
# ────────────────────────────────────────────────────────────────────────────

class CursorScraper(BaseScraper):
    provider = "CURSOR"

    def targets(self):
        return [
            ("https://cursor.sh/privacy", "cursor-privacy-policy"),
        ]

    def extract(self, raw: str, url: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# Windsurf (Codeium)
# ────────────────────────────────────────────────────────────────────────────

class WindsurfScraper(BaseScraper):
    provider = "WINDSURF"

    def targets(self):
        return [
            ("https://codeium.com/terms-of-service", "windsurf-terms"),
        ]

    def extract(self, raw: str, url: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# Perplexity
# ────────────────────────────────────────────────────────────────────────────

class PerplexityScraper(BaseScraper):
    provider = "PERPLEXITY"

    def targets(self):
        return [
            ("https://www.perplexity.ai/hub/legal/privacy-policy", "perplexity-privacy"),
        ]

    def extract(self, raw: str, url: str) -> str:
        text = re.sub(r"<[^>]+>", " ", raw)
        text = re.sub(r"\s{2,}", "\n", text)
        return text[:8000].strip()


# ────────────────────────────────────────────────────────────────────────────
# Registry
# ────────────────────────────────────────────────────────────────────────────

ALL_SCRAPERS: list[type[BaseScraper]] = [
    OpenAIScraper,
    AnthropicScraper,
    XAIScraper,
    GoogleScraper,
    CursorScraper,
    WindsurfScraper,
    PerplexityScraper,
]
