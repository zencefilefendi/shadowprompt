"""
Billing session store.

Tracks checkout sessions through their lifecycle (pending → paid) so a payment
webhook can idempotently fulfil exactly one upgrade per session. Stored in
billing.db.
"""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from typing import Optional

from src.paths import PROJECT_ROOT as BASE

DB_PATH = BASE / "data" / "billing.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                key_id     INTEGER NOT NULL,
                plan       TEXT NOT NULL,
                tier       TEXT NOT NULL,
                status     TEXT NOT NULL DEFAULT 'pending',
                provider   TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                paid_at    INTEGER
            )
        """)


_init_db()


@dataclass
class Session:
    session_id: str
    key_id: int
    plan: str
    tier: str
    status: str
    provider: str
    created_at: int
    paid_at: Optional[int]


def create(session_id: str, key_id: int, plan: str, tier: str, provider: str) -> Session:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO sessions (session_id, key_id, plan, tier, status, provider, created_at) "
            "VALUES (?,?,?,?, 'pending', ?, ?)",
            (session_id, key_id, plan, tier, provider, int(time.time())),
        )
    return get(session_id)  # type: ignore[return-value]


def get(session_id: str) -> Optional[Session]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE session_id=?", (session_id,)).fetchone()
    return _row(row) if row else None


def mark_paid(session_id: str) -> Optional[Session]:
    """Idempotently mark a session paid. Returns the session only if it just
    transitioned pending→paid (so the caller fulfils exactly once), else None."""
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE sessions SET status='paid', paid_at=? WHERE session_id=? AND status='pending'",
            (int(time.time()), session_id),
        )
        if cur.rowcount == 0:
            return None
    return get(session_id)


def _row(r) -> Session:
    return Session(
        session_id=r["session_id"], key_id=r["key_id"], plan=r["plan"], tier=r["tier"],
        status=r["status"], provider=r["provider"], created_at=r["created_at"], paid_at=r["paid_at"],
    )
