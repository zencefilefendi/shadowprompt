"""
Bank-transfer order store.

Tracks manual havale/EFT orders through pending → confirmed/rejected. Confirmation
is idempotent (only the pending→confirmed transition returns the order), so an
admin double-clicking "confirm" upgrades the key exactly once. Lives in the same
billing.db as checkout sessions, in its own table.
"""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from typing import List, Optional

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
            CREATE TABLE IF NOT EXISTS bank_orders (
                reference   TEXT PRIMARY KEY,
                key_id      INTEGER NOT NULL,
                plan        TEXT NOT NULL,
                tier        TEXT NOT NULL,
                amount      INTEGER NOT NULL,
                currency    TEXT NOT NULL,
                status      TEXT NOT NULL DEFAULT 'pending',
                email       TEXT,
                created_at  INTEGER NOT NULL,
                resolved_at INTEGER
            )
        """)


_init_db()


@dataclass
class BankOrder:
    reference: str
    key_id: int
    plan: str
    tier: str
    amount: int
    currency: str
    status: str
    email: Optional[str]
    created_at: int
    resolved_at: Optional[int]


def create(reference: str, key_id: int, plan: str, tier: str, amount: int,
           currency: str, email: Optional[str] = None) -> BankOrder:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO bank_orders "
            "(reference, key_id, plan, tier, amount, currency, status, email, created_at) "
            "VALUES (?,?,?,?,?,?, 'pending', ?, ?)",
            (reference, key_id, plan, tier, amount, currency, email, int(time.time())),
        )
    return get(reference)  # type: ignore[return-value]


def get(reference: str) -> Optional[BankOrder]:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM bank_orders WHERE reference=?", (reference,)
        ).fetchone()
    return _row(row) if row else None


def mark_confirmed(reference: str) -> Optional[BankOrder]:
    """Idempotently confirm. Returns the order only on pending→confirmed."""
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE bank_orders SET status='confirmed', resolved_at=? "
            "WHERE reference=? AND status='pending'",
            (int(time.time()), reference),
        )
        if cur.rowcount == 0:
            return None
    return get(reference)


def mark_rejected(reference: str) -> Optional[BankOrder]:
    """Idempotently reject. Returns the order only on pending→rejected."""
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE bank_orders SET status='rejected', resolved_at=? "
            "WHERE reference=? AND status='pending'",
            (int(time.time()), reference),
        )
        if cur.rowcount == 0:
            return None
    return get(reference)


def list_pending(limit: int = 100) -> List[BankOrder]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM bank_orders WHERE status='pending' ORDER BY created_at ASC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row(r) for r in rows]


def list_for_key(key_id: int, limit: int = 50) -> List[BankOrder]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM bank_orders WHERE key_id=? ORDER BY created_at DESC LIMIT ?",
            (key_id, limit),
        ).fetchall()
    return [_row(r) for r in rows]


def _row(r) -> BankOrder:
    return BankOrder(
        reference=r["reference"], key_id=r["key_id"], plan=r["plan"], tier=r["tier"],
        amount=r["amount"], currency=r["currency"], status=r["status"],
        email=r["email"], created_at=r["created_at"], resolved_at=r["resolved_at"],
    )
