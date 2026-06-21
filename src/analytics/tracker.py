"""
Privacy-friendly, cookieless analytics.

We never store raw IPs or set tracking cookies. A "visitor" is a per-day,
non-reversible hash of (date + server salt + IP + user-agent). Because the date
is mixed in, the same person produces a different hash each day — there is no
cross-day individual tracking, only daily unique counts. This is the Plausible /
Fathom model: useful aggregates, no personal data at rest.

Stored in analytics.db. All writes are best-effort and never raise into the
request path.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from datetime import date, datetime, timedelta, timezone

from src.paths import PROJECT_ROOT as BASE

DB_PATH = BASE / "data" / "analytics.db"

# A stable secret keeps visitor hashes consistent across restarts within a day.
# Set SHADOWPROMPT_ANALYTICS_SALT in production; otherwise a process-random salt
# is used (slightly over-counts uniques across restarts — acceptable).
_SALT = os.environ.get("SHADOWPROMPT_ANALYTICS_SALT") or os.urandom(16).hex()


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                ts      INTEGER NOT NULL,
                day     TEXT NOT NULL,
                path    TEXT NOT NULL,
                visitor TEXT NOT NULL,
                kind    TEXT NOT NULL DEFAULT 'pageview',
                detail  TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_day ON events(day)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_kind ON events(kind)")


_init_db()


def _visitor_hash(day: str, ip: str, user_agent: str) -> str:
    h = hashlib.sha256(f"{day}|{_SALT}|{ip}|{user_agent}".encode()).hexdigest()
    return h[:16]


def record(path: str, ip: str, user_agent: str = "",
           kind: str = "pageview", detail: str | None = None) -> None:
    """Append an analytics event. Never raises."""
    try:
        today = date.today().isoformat()
        visitor = _visitor_hash(today, ip or "unknown", user_agent or "")
        with _connect() as conn:
            conn.execute(
                "INSERT INTO events (ts, day, path, visitor, kind, detail) VALUES (?,?,?,?,?,?)",
                (int(time.time()), today, path, visitor, kind,
                 (detail[:200] if detail else None)),
            )
    except Exception:
        pass


def summary(days: int = 7, top: int = 10) -> dict:
    """Aggregate the last `days` days: views, unique visitors, top paths/queries."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    with _connect() as conn:
        total_views = conn.execute(
            "SELECT COUNT(*) c FROM events WHERE day >= ? AND kind='pageview'", (cutoff,)
        ).fetchone()["c"]
        unique = conn.execute(
            "SELECT COUNT(DISTINCT visitor) c FROM events WHERE day >= ?", (cutoff,)
        ).fetchone()["c"]
        top_paths = conn.execute(
            "SELECT path, COUNT(*) c FROM events WHERE day >= ? AND kind='pageview' "
            "GROUP BY path ORDER BY c DESC LIMIT ?", (cutoff, top),
        ).fetchall()
        top_queries = conn.execute(
            "SELECT detail q, COUNT(*) c FROM events WHERE day >= ? AND kind='search' "
            "AND detail IS NOT NULL GROUP BY detail ORDER BY c DESC LIMIT ?", (cutoff, top),
        ).fetchall()
        by_day = conn.execute(
            "SELECT day, COUNT(*) views, COUNT(DISTINCT visitor) visitors "
            "FROM events WHERE day >= ? GROUP BY day ORDER BY day", (cutoff,),
        ).fetchall()
    return {
        "window_days": days,
        "total_views": total_views,
        "unique_visitors": unique,
        "top_paths": [{"path": r["path"], "count": r["c"]} for r in top_paths],
        "top_search_queries": [{"query": r["q"], "count": r["c"]} for r in top_queries],
        "by_day": [{"day": r["day"], "views": r["views"], "visitors": r["visitors"]} for r in by_day],
    }
