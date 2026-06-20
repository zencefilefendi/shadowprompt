"""
Webhook registration and delivery log.

Events:
  - new_prompt      A new prompt file was added
  - updated_prompt  An existing prompt changed (diff detected)
  - high_threat     A scan result returned HIGH or CRITICAL

Each webhook has:
  - A URL
  - A list of subscribed events
  - Optional provider filter (only fire for this provider)
  - Optional severity_threshold (for high_threat events, minimum score)
  - Active flag
"""

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.paths import PROJECT_ROOT as BASE
DB_PATH = BASE / "webhooks.db"

VALID_EVENTS = {"new_prompt", "updated_prompt", "high_threat"}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS webhooks (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                url                 TEXT NOT NULL,
                events              TEXT NOT NULL,
                provider_filter     TEXT,
                severity_threshold  REAL DEFAULT 0.0,
                active              INTEGER NOT NULL DEFAULT 1,
                secret              TEXT,
                created_at          TEXT NOT NULL DEFAULT (datetime('now')),
                key_id              INTEGER
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS deliveries (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                webhook_id      INTEGER NOT NULL,
                event           TEXT NOT NULL,
                payload         TEXT NOT NULL,
                status_code     INTEGER,
                success         INTEGER NOT NULL DEFAULT 0,
                attempt         INTEGER NOT NULL DEFAULT 1,
                delivered_at    TEXT NOT NULL DEFAULT (datetime('now')),
                error           TEXT,
                FOREIGN KEY(webhook_id) REFERENCES webhooks(id)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_del_webhook ON deliveries(webhook_id)")


_init_db()


@dataclass
class Webhook:
    id: int
    url: str
    events: list[str]
    provider_filter: Optional[str]
    severity_threshold: float
    active: bool
    secret: Optional[str]
    created_at: str
    key_id: Optional[int]


@dataclass
class Delivery:
    id: int
    webhook_id: int
    event: str
    status_code: Optional[int]
    success: bool
    attempt: int
    delivered_at: str
    error: Optional[str]


def register(
    url: str,
    events: list[str],
    provider_filter: Optional[str] = None,
    severity_threshold: float = 0.0,
    secret: Optional[str] = None,
    key_id: Optional[int] = None,
) -> Webhook:
    unknown = set(events) - VALID_EVENTS
    if unknown:
        raise ValueError(f"Unknown events: {unknown}. Valid: {VALID_EVENTS}")
    events_str = ",".join(sorted(set(events)))
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO webhooks
               (url, events, provider_filter, severity_threshold, secret, key_id)
               VALUES (?,?,?,?,?,?)""",
            (url, events_str, provider_filter, severity_threshold, secret, key_id),
        )
        wid = cur.lastrowid
    return get(wid)


def get(webhook_id: int) -> Optional[Webhook]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM webhooks WHERE id=?", (webhook_id,)).fetchone()
    return _row_to_webhook(row) if row else None


def list_webhooks(key_id: Optional[int] = None) -> list[Webhook]:
    with _connect() as conn:
        if key_id is not None:
            rows = conn.execute(
                "SELECT * FROM webhooks WHERE key_id=? ORDER BY id", (key_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM webhooks ORDER BY id").fetchall()
    return [_row_to_webhook(r) for r in rows]


def delete(webhook_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute("UPDATE webhooks SET active=0 WHERE id=?", (webhook_id,))
    return cur.rowcount > 0


def record_delivery(
    webhook_id: int,
    event: str,
    payload: str,
    status_code: Optional[int],
    success: bool,
    attempt: int = 1,
    error: Optional[str] = None,
) -> int:
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO deliveries
               (webhook_id, event, payload, status_code, success, attempt, error)
               VALUES (?,?,?,?,?,?,?)""",
            (webhook_id, event, payload, status_code, int(success), attempt, error),
        )
        return cur.lastrowid


def get_deliveries(webhook_id: int, limit: int = 20) -> list[Delivery]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM deliveries WHERE webhook_id=? ORDER BY id DESC LIMIT ?",
            (webhook_id, limit),
        ).fetchall()
    return [_row_to_delivery(r) for r in rows]


def matching_webhooks(event: str, provider: Optional[str] = None, score: float = 0.0) -> list[Webhook]:
    """Return active webhooks that should fire for this event."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM webhooks WHERE active=1").fetchall()
    result = []
    for row in rows:
        wh = _row_to_webhook(row)
        if event not in wh.events:
            continue
        if wh.provider_filter and provider and wh.provider_filter.upper() != provider.upper():
            continue
        if event == "high_threat" and score < wh.severity_threshold:
            continue
        result.append(wh)
    return result


def _row_to_webhook(row) -> Webhook:
    return Webhook(
        id=row["id"],
        url=row["url"],
        events=row["events"].split(",") if row["events"] else [],
        provider_filter=row["provider_filter"],
        severity_threshold=row["severity_threshold"] or 0.0,
        active=bool(row["active"]),
        secret=row["secret"],
        created_at=row["created_at"],
        key_id=row["key_id"],
    )


def _row_to_delivery(row) -> Delivery:
    return Delivery(
        id=row["id"],
        webhook_id=row["webhook_id"],
        event=row["event"],
        status_code=row["status_code"],
        success=bool(row["success"]),
        attempt=row["attempt"],
        delivered_at=row["delivered_at"],
        error=row["error"],
    )
