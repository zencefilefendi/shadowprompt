"""
Takedown request store.

A public transparency archive needs a clear, auditable way for rights holders to
request removal of specific content. Requests are persisted with a status
lifecycle (open → resolved/rejected) so there is a defensible paper trail.

Stored in legal.db alongside the other runtime databases.
"""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.paths import PROJECT_ROOT as BASE

DB_PATH = BASE / "data" / "legal.db"

VALID_STATUSES = ("open", "resolved", "rejected")


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS takedowns (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path   TEXT NOT NULL,
                requester   TEXT NOT NULL,
                contact     TEXT NOT NULL,
                reason      TEXT NOT NULL,
                status      TEXT NOT NULL DEFAULT 'open',
                created_at  INTEGER NOT NULL,
                resolved_at INTEGER,
                resolution  TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_takedown_status ON takedowns(status)")


_init_db()


@dataclass
class Takedown:
    id: int
    file_path: str
    requester: str
    contact: str
    reason: str
    status: str
    created_at: int
    resolved_at: Optional[int]
    resolution: Optional[str]


def submit(file_path: str, requester: str, contact: str, reason: str) -> Takedown:
    """Record a new takedown request (status=open). Returns the stored row."""
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO takedowns (file_path, requester, contact, reason, status, created_at) "
            "VALUES (?,?,?,?, 'open', ?)",
            (file_path.strip(), requester.strip(), contact.strip(), reason.strip(),
             int(time.time())),
        )
        tid = cur.lastrowid
    return get(tid)  # type: ignore[return-value]


def get(takedown_id: int) -> Optional[Takedown]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM takedowns WHERE id=?", (takedown_id,)).fetchone()
    return _row(row) if row else None


def list_all(status: Optional[str] = None, limit: int = 100) -> list[Takedown]:
    with _connect() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM takedowns WHERE status=? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM takedowns ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
    return [_row(r) for r in rows]


def resolve(takedown_id: int, status: str, resolution: Optional[str] = None) -> Optional[Takedown]:
    """Move a request to resolved/rejected. Returns the updated row, or None."""
    if status not in ("resolved", "rejected"):
        raise ValueError("status must be 'resolved' or 'rejected'")
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE takedowns SET status=?, resolved_at=?, resolution=? WHERE id=?",
            (status, int(time.time()), resolution, takedown_id),
        )
        if cur.rowcount == 0:
            return None
    return get(takedown_id)


def stats() -> dict:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS c FROM takedowns GROUP BY status"
        ).fetchall()
    by = {r["status"]: r["c"] for r in rows}
    return {"open": by.get("open", 0), "resolved": by.get("resolved", 0),
            "rejected": by.get("rejected", 0), "total": sum(by.values())}


def _row(r) -> Takedown:
    return Takedown(
        id=r["id"], file_path=r["file_path"], requester=r["requester"],
        contact=r["contact"], reason=r["reason"], status=r["status"],
        created_at=r["created_at"], resolved_at=r["resolved_at"], resolution=r["resolution"],
    )
