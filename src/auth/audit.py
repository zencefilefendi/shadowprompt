"""
Audit log for privileged actions.

Every admin-gated mutation (key revocation, webhook registration/deletion,
test pings) is appended here so there is a tamper-evident-ish trail of who
did what and when. Stored alongside the key database in auth.db.

The principal is either an admin key id ("key:7"), the break-glass env token
("env-admin-token"), or "system" for internal callers.
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from typing import Optional

from src.paths import PROJECT_ROOT as BASE

DB_PATH = BASE / "auth.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                ts         INTEGER NOT NULL,
                principal  TEXT NOT NULL,
                action     TEXT NOT NULL,
                target     TEXT,
                detail     TEXT,
                ip         TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts)")


_init_db()


@dataclass
class AuditEntry:
    id: int
    ts: int
    principal: str
    action: str
    target: Optional[str]
    detail: Optional[dict]
    ip: Optional[str]


def record(
    principal: str,
    action: str,
    target: Optional[str] = None,
    detail: Optional[dict] = None,
    ip: Optional[str] = None,
) -> None:
    """Append an audit entry. Never raises — auditing must not break the request."""
    try:
        with _connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (ts, principal, action, target, detail, ip) "
                "VALUES (?,?,?,?,?,?)",
                (
                    int(time.time()),
                    principal,
                    action,
                    target,
                    json.dumps(detail) if detail is not None else None,
                    ip,
                ),
            )
    except Exception:
        pass


def recent(limit: int = 50) -> list[AuditEntry]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY ts DESC, id DESC LIMIT ?", (limit,)
        ).fetchall()
    out: list[AuditEntry] = []
    for r in rows:
        detail = None
        if r["detail"]:
            try:
                detail = json.loads(r["detail"])
            except Exception:
                detail = {"raw": r["detail"]}
        out.append(
            AuditEntry(
                id=r["id"], ts=r["ts"], principal=r["principal"],
                action=r["action"], target=r["target"], detail=detail, ip=r["ip"],
            )
        )
    return out


def principal_label(admin_principal) -> str:
    """Turn an admin_required return value into a stable principal string."""
    # Avoid importing ApiKey to keep this module dependency-light.
    if isinstance(admin_principal, str):
        return admin_principal
    key_id = getattr(admin_principal, "id", None)
    return f"key:{key_id}" if key_id is not None else "unknown"
