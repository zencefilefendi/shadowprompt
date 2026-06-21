"""
MonitorRunner — orchestrates all scrapers, diffs against stored versions,
records changes, and returns ChangeRecord list for downstream notifiers.
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from ..diff.prompt_diff import diff_prompts
from ..diff.version_tracker import VersionTracker
from .scraper import BaseScraper, ScrapedPrompt, ScraperError
from .providers import ALL_SCRAPERS


@dataclass
class ChangeRecord:
    provider: str
    model: str
    file_path: str
    url: str
    severity_score: float
    added_lines: int
    removed_lines: int
    unified_diff: str
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    is_new: bool = False          # True when this file never existed before


@dataclass
class RunResult:
    started_at: str
    finished_at: str
    scrapers_run: int
    prompts_checked: int
    changes: list[ChangeRecord]
    errors: list[str]

    @property
    def success(self) -> bool:
        return len(self.errors) == 0


def emit_webhooks(changes: list[ChangeRecord]) -> None:
    """
    Fire webhook events for detected changes (fire-and-forget).

    is_new → ``new_prompt`` · changed → ``updated_prompt``.
    Never raises: a webhook problem must not break a monitor run. The import is
    lazy so importing the runner alone does not initialise webhooks.db.
    """
    if not changes:
        return
    try:
        from ..webhooks.dispatcher import dispatch_event
    except Exception:
        return
    for ch in changes:
        event = "new_prompt" if ch.is_new else "updated_prompt"
        try:
            dispatch_event(
                event,
                {
                    "provider": ch.provider,
                    "model": ch.model,
                    "file_path": ch.file_path,
                    "url": ch.url,
                    "added_lines": ch.added_lines,
                    "removed_lines": ch.removed_lines,
                    "severity_score": round(ch.severity_score, 4),
                    "is_new": ch.is_new,
                    "detected_at": ch.detected_at,
                },
                provider=ch.provider,
                score=ch.severity_score,
            )
        except Exception:
            continue


class MonitorDB:
    """SQLite store for monitor run history."""

    def __init__(self, db_path: str = "data/monitor.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        # check_same_thread=False: the API serves requests on a thread pool, so
        # this long-lived connection is read across threads.
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init()

    def _init(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS monitor_runs (
                id         INTEGER PRIMARY KEY,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL,
                scrapers_run INTEGER,
                prompts_checked INTEGER,
                change_count INTEGER,
                error_count INTEGER
            );
            CREATE TABLE IF NOT EXISTS monitor_changes (
                id           INTEGER PRIMARY KEY,
                run_id       INTEGER REFERENCES monitor_runs(id),
                provider     TEXT NOT NULL,
                model        TEXT NOT NULL,
                file_path    TEXT NOT NULL,
                url          TEXT NOT NULL,
                severity     REAL,
                added_lines  INTEGER,
                removed_lines INTEGER,
                unified_diff TEXT,
                detected_at  TEXT NOT NULL,
                is_new       INTEGER DEFAULT 0
            );
        """)
        self.conn.commit()

    def record_run(self, result: RunResult) -> int:
        cur = self.conn.execute(
            "INSERT INTO monitor_runs (started_at, finished_at, scrapers_run, prompts_checked, change_count, error_count) "
            "VALUES (?,?,?,?,?,?)",
            (result.started_at, result.finished_at, result.scrapers_run,
             result.prompts_checked, len(result.changes), len(result.errors)),
        )
        run_id = cur.lastrowid
        for ch in result.changes:
            self.conn.execute(
                "INSERT INTO monitor_changes (run_id, provider, model, file_path, url, severity, "
                "added_lines, removed_lines, unified_diff, detected_at, is_new) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, ch.provider, ch.model, ch.file_path, ch.url,
                 ch.severity_score, ch.added_lines, ch.removed_lines,
                 ch.unified_diff[:4000], ch.detected_at, int(ch.is_new)),
            )
        self.conn.commit()
        return run_id

    def recent_runs(self, limit: int = 20) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, started_at, finished_at, scrapers_run, prompts_checked, change_count, error_count "
            "FROM monitor_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        keys = ["id", "started_at", "finished_at", "scrapers_run", "prompts_checked", "change_count", "error_count"]
        return [dict(zip(keys, r)) for r in rows]

    def recent_changes(self, days: int = 30) -> list[dict]:
        rows = self.conn.execute(
            "SELECT provider, model, file_path, url, severity, added_lines, removed_lines, detected_at, is_new "
            "FROM monitor_changes "
            "WHERE detected_at >= datetime('now', ? || ' days') "
            "ORDER BY detected_at DESC",
            (f"-{days}",),
        ).fetchall()
        keys = ["provider", "model", "file_path", "url", "severity", "added_lines", "removed_lines", "detected_at", "is_new"]
        return [dict(zip(keys, r)) for r in rows]

    def scraper_status(self) -> list[dict]:
        """Latest run info per provider."""
        rows = self.conn.execute("""
            SELECT mc.provider,
                   MAX(mc.detected_at) AS last_change,
                   COUNT(mc.id)        AS total_changes,
                   mr.started_at       AS last_run
            FROM monitor_changes mc
            JOIN monitor_runs mr ON mc.run_id = mr.id
            GROUP BY mc.provider
            ORDER BY mc.provider
        """).fetchall()
        keys = ["provider", "last_change", "total_changes", "last_run"]
        return [dict(zip(keys, r)) for r in rows]


class MonitorRunner:
    """
    Main orchestrator.

    Usage:
        runner = MonitorRunner(data_dir=".")
        result = runner.run()
    """

    def __init__(
        self,
        data_dir: str = ".",
        db_path: str = "data/monitor.db",
        scrapers: Optional[list[type[BaseScraper]]] = None,
        include_config_sources: bool = True,
    ):
        self.data_dir = Path(data_dir)
        self.tracker = VersionTracker(db_path=str(Path(db_path).parent / "versions.db"))
        self.db = MonitorDB(db_path=db_path)
        self.scraper_classes = scrapers or ALL_SCRAPERS
        # Config-driven scrapers (instances) from monitor_sources.json, if present.
        self.config_scrapers = []
        if include_config_sources:
            try:
                from src.monitor.sources import config_scrapers
                self.config_scrapers = config_scrapers()
            except Exception:
                self.config_scrapers = []

    def run(self) -> RunResult:
        started_at = datetime.now(timezone.utc).isoformat()
        changes: list[ChangeRecord] = []
        errors: list[str] = []
        prompts_checked = 0

        # Hand-written provider classes + config-driven instances. Normalize
        # both to live scraper instances.
        scrapers = [c() for c in self.scraper_classes] + list(self.config_scrapers)
        for scraper in scrapers:
            label = type(scraper).__name__
            try:
                scraped = scraper.scrape_all()
            except Exception as e:
                errors.append(f"{label}: {e}")
                continue

            for sp in scraped:
                prompts_checked += 1
                change = self._process(sp)
                if change:
                    changes.append(change)

        finished_at = datetime.now(timezone.utc).isoformat()
        result = RunResult(
            started_at=started_at,
            finished_at=finished_at,
            scrapers_run=len(self.scraper_classes),
            prompts_checked=prompts_checked,
            changes=changes,
            errors=errors,
        )
        self.db.record_run(result)
        emit_webhooks(changes)
        return result

    def _process(self, sp: ScrapedPrompt) -> Optional[ChangeRecord]:
        history = self.tracker.get_history(sp.file_path)

        if not history:
            # Brand new — record and flag as new
            self.tracker.record(sp.file_path, sp.content, sp.scraped_at)
            self._write_file(sp)
            return ChangeRecord(
                provider=sp.provider,
                model=sp.model,
                file_path=sp.file_path,
                url=sp.url,
                severity_score=0.0,
                added_lines=len(sp.content.splitlines()),
                removed_lines=0,
                unified_diff="",
                is_new=True,
            )

        prev = history[-1]
        if prev.content_hash == sp.content_hash:
            return None  # no change

        # Content changed — diff it
        diff = diff_prompts(prev.content, sp.content)
        self.tracker.record(sp.file_path, sp.content, sp.scraped_at)
        self._write_file(sp)

        return ChangeRecord(
            provider=sp.provider,
            model=sp.model,
            file_path=sp.file_path,
            url=sp.url,
            severity_score=diff.severity_score,
            added_lines=diff.added_lines,
            removed_lines=diff.removed_lines,
            unified_diff=diff.unified_diff,
        )

    def _write_file(self, sp: ScrapedPrompt):
        """Write scraped content to the repo data directory."""
        dest = self.data_dir / sp.file_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(sp.content, encoding="utf-8")
