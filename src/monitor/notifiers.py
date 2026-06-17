"""
Notification system for SHADOWPROMPT monitor.

Supported channels:
  - Discord webhook (DISCORD_WEBHOOK_URL env var)
  - Slack webhook   (SLACK_WEBHOOK_URL env var)
  - RSS/Atom feed   (generated as static XML, served via FastAPI)

All notifiers share the same NotifierBase interface so MonitorRunner
can fan-out to whichever channels are configured at runtime.
"""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from email.utils import format_datetime
from typing import Optional
from urllib.request import urlopen, Request
from urllib.error import URLError

from .runner import ChangeRecord


class NotifierBase(ABC):
    @abstractmethod
    def notify(self, changes: list[ChangeRecord]) -> None:
        """Send notifications for a batch of changes."""

    @property
    def enabled(self) -> bool:
        return True


# ────────────────────────────────────────────────────────────────────────────
# Discord
# ────────────────────────────────────────────────────────────────────────────

class DiscordNotifier(NotifierBase):
    """
    Posts one embed per change to a Discord channel via webhook.

    Configure:
        export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/…"
    """

    SEVERITY_COLORS = {
        "critical": 0xDC2626,   # red
        "high":     0xF97316,   # orange
        "medium":   0xFACC15,   # yellow
        "low":      0x22C55E,   # green
        "new":      0x7C3AED,   # purple
    }

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or os.getenv("DISCORD_WEBHOOK_URL", "")

    @property
    def enabled(self) -> bool:
        return bool(self.webhook_url)

    def notify(self, changes: list[ChangeRecord]) -> None:
        if not self.enabled or not changes:
            return
        for ch in changes:
            payload = self._build_payload(ch)
            self._post(payload)

    def _severity_label(self, ch: ChangeRecord) -> str:
        if ch.is_new:
            return "new"
        s = ch.severity_score
        if s >= 0.7:   return "critical"
        if s >= 0.4:   return "high"
        if s >= 0.2:   return "medium"
        return "low"

    def _build_payload(self, ch: ChangeRecord) -> dict:
        level = self._severity_label(ch)
        color = self.SEVERITY_COLORS[level]
        icon = "🆕" if ch.is_new else ("🔴" if level == "critical" else "⚠️")
        title = f"{icon} [{level.upper()}] {ch.provider} — {ch.model}"
        description = (
            f"**Yeni prompt eklendi**" if ch.is_new else
            f"Severity: `{ch.severity_score:.2f}` | +{ch.added_lines} / -{ch.removed_lines} satır"
        )
        return {
            "embeds": [{
                "title": title,
                "description": description,
                "color": color,
                "fields": [
                    {"name": "Provider", "value": ch.provider, "inline": True},
                    {"name": "Model", "value": ch.model, "inline": True},
                    {"name": "Dosya", "value": f"`{ch.file_path}`", "inline": False},
                ],
                "footer": {"text": "SHADOWPROMPT Monitor · zencefilefendi"},
                "timestamp": ch.detected_at,
            }]
        }

    def _post(self, payload: dict) -> None:
        data = json.dumps(payload).encode()
        req = Request(
            self.webhook_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req, timeout=10):
                pass
        except URLError as e:
            print(f"[discord] webhook failed: {e}")


# ────────────────────────────────────────────────────────────────────────────
# Slack
# ────────────────────────────────────────────────────────────────────────────

class SlackNotifier(NotifierBase):
    """
    Posts to a Slack channel via Incoming Webhook.

    Configure:
        export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/…"
    """

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or os.getenv("SLACK_WEBHOOK_URL", "")

    @property
    def enabled(self) -> bool:
        return bool(self.webhook_url)

    def notify(self, changes: list[ChangeRecord]) -> None:
        if not self.enabled or not changes:
            return
        for ch in changes:
            payload = self._build_payload(ch)
            self._post(payload)

    def _build_payload(self, ch: ChangeRecord) -> dict:
        icon = "🆕" if ch.is_new else "⚠️"
        text = (
            f"{icon} *[{ch.provider}]* {ch.model} — "
            + ("yeni prompt eklendi" if ch.is_new else
               f"güncellendi | severity `{ch.severity_score:.2f}` | +{ch.added_lines}/-{ch.removed_lines}")
        )
        return {"text": text}

    def _post(self, payload: dict) -> None:
        data = json.dumps(payload).encode()
        req = Request(
            self.webhook_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req, timeout=10):
                pass
        except URLError as e:
            print(f"[slack] webhook failed: {e}")


# ────────────────────────────────────────────────────────────────────────────
# RSS / Atom feed builder
# ────────────────────────────────────────────────────────────────────────────

class RSSFeedBuilder:
    """
    Builds an Atom 1.0 feed XML string from a list of ChangeRecords.
    The FastAPI /feed.xml endpoint calls this with the last N changes from DB.
    """

    FEED_TITLE = "SHADOWPROMPT — AI Sistem Prompt Değişiklikleri"
    FEED_ID    = "https://shadowprompt.zencefilefendi.io/feed.xml"
    FEED_LINK  = "https://shadowprompt.zencefilefendi.io"

    def build(self, changes: list[dict]) -> str:
        updated = changes[0]["detected_at"] if changes else datetime.now(timezone.utc).isoformat()
        entries = "\n".join(self._entry(c) for c in changes[:50])
        return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>{self.FEED_TITLE}</title>
  <link href="{self.FEED_LINK}" />
  <link rel="self" href="{self.FEED_ID}" />
  <id>{self.FEED_ID}</id>
  <updated>{updated}</updated>
  <author><name>zencefilefendi</name></author>
{entries}
</feed>"""

    def _entry(self, c: dict) -> str:
        tag = "NEW" if c.get("is_new") else f"Δ severity={c.get('severity', 0):.2f}"
        title = f"[{c['provider']}] {c['model']} — {tag}"
        content = (
            f"Provider: {c['provider']}\n"
            f"Model: {c['model']}\n"
            f"Dosya: {c['file_path']}\n"
            f"Değişiklik: +{c.get('added_lines',0)} / -{c.get('removed_lines',0)} satır\n"
            f"Severity: {c.get('severity', 0):.2f}"
        )
        uid = f"{self.FEED_ID}#{c['provider']}-{c['model']}-{c['detected_at']}"
        return f"""  <entry>
    <title>{self._esc(title)}</title>
    <id>{self._esc(uid)}</id>
    <updated>{c['detected_at']}</updated>
    <content type="text">{self._esc(content)}</content>
  </entry>"""

    @staticmethod
    def _esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ────────────────────────────────────────────────────────────────────────────
# Fan-out helper
# ────────────────────────────────────────────────────────────────────────────

def notify_all(changes: list[ChangeRecord]) -> None:
    """Dispatch to all configured notifiers."""
    for notifier in [DiscordNotifier(), SlackNotifier()]:
        if notifier.enabled:
            notifier.notify(changes)
