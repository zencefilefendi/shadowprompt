"""
API Key management for SHADOWPROMPT.

Keys are stored in SQLite (auth.db). Each key has:
  - A secret token (sha256 prefix of uuid4, 32 hex chars)
  - A human-readable name
  - A tier: "free" (60 req/min) or "research" (600 req/min)
  - Created/last_used timestamps
  - Active flag

The key itself is returned only once at creation time.
The DB stores only the SHA-256 hash of the key (never plaintext).
"""

import hashlib
import secrets
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.paths import PROJECT_ROOT as BASE
DB_PATH = BASE / "auth.db"

TIERS = {
    "free": {"rpm": 60, "label": "Free"},
    "research": {"rpm": 600, "label": "Research"},
}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                key_hash    TEXT NOT NULL UNIQUE,
                key_prefix  TEXT NOT NULL,
                tier        TEXT NOT NULL DEFAULT 'free',
                active      INTEGER NOT NULL DEFAULT 1,
                is_admin    INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                last_used   TEXT
            )
        """)
        # Migrations: add columns to databases that predate them.
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(api_keys)").fetchall()}
        if "is_admin" not in cols:  # pre-v2.3
            conn.execute("ALTER TABLE api_keys ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")
        if "expires_at" not in cols:  # pre-v3.3 (NULL = never expires)
            conn.execute("ALTER TABLE api_keys ADD COLUMN expires_at TEXT")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usage_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                key_id      INTEGER NOT NULL,
                endpoint    TEXT NOT NULL,
                ts          INTEGER NOT NULL,
                FOREIGN KEY(key_id) REFERENCES api_keys(id)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_usage_key_ts ON usage_log(key_id, ts)")


_init_db()


@dataclass
class ApiKey:
    id: int
    name: str
    key_prefix: str
    tier: str
    active: bool
    created_at: str
    last_used: Optional[str]
    rpm: int
    is_admin: bool = False
    expires_at: Optional[str] = None


def _hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def create_key(name: str, tier: str = "free", is_admin: bool = False,
               ttl_days: Optional[int] = None) -> tuple[str, ApiKey]:
    """
    Create a new API key. Returns (raw_key, ApiKey). raw_key shown once only.
    If ttl_days is given, the key expires that many days from now.
    """
    if tier not in TIERS:
        raise ValueError(f"Unknown tier '{tier}'. Choose: {list(TIERS)}")
    if ttl_days is not None and ttl_days <= 0:
        raise ValueError("ttl_days must be a positive integer.")
    raw = "sp_" + secrets.token_hex(20)
    key_hash = _hash_key(raw)
    prefix = raw[:10] + "…"
    with _connect() as conn:
        if ttl_days is None:
            cur = conn.execute(
                "INSERT INTO api_keys (name, key_hash, key_prefix, tier, is_admin) "
                "VALUES (?,?,?,?,?)",
                (name, key_hash, prefix, tier, 1 if is_admin else 0),
            )
        else:
            cur = conn.execute(
                "INSERT INTO api_keys (name, key_hash, key_prefix, tier, is_admin, expires_at) "
                "VALUES (?,?,?,?,?, datetime('now', ?))",
                (name, key_hash, prefix, tier, 1 if is_admin else 0, f"+{int(ttl_days)} days"),
            )
        key_id = cur.lastrowid
    return raw, get_key_by_id(key_id)


def get_key_by_id(key_id: int) -> Optional[ApiKey]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM api_keys WHERE id=?", (key_id,)).fetchone()
    if not row:
        return None
    return _row_to_key(row)


def verify_key(raw: str) -> Optional[ApiKey]:
    """
    Verify a raw key. Returns ApiKey if valid, active and not expired, else None.
    """
    key_hash = _hash_key(raw)
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM api_keys WHERE key_hash=? AND active=1 "
            "AND (expires_at IS NULL OR expires_at > datetime('now'))",
            (key_hash,),
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE api_keys SET last_used=datetime('now') WHERE id=?", (row["id"],)
            )
    if not row:
        return None
    return _row_to_key(row)


def list_keys() -> list[ApiKey]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM api_keys ORDER BY id").fetchall()
    return [_row_to_key(r) for r in rows]


def revoke_key(key_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute("UPDATE api_keys SET active=0 WHERE id=?", (key_id,))
    return cur.rowcount > 0


def rotate_key(key_id: int) -> Optional[tuple[str, ApiKey]]:
    """
    Issue a fresh secret for an existing key, invalidating the old one while
    preserving the key's id, name, tier, admin flag and usage history. Returns
    (new_raw, ApiKey), or None if the key does not exist. The new secret is
    shown only once.
    """
    raw = "sp_" + secrets.token_hex(20)
    key_hash = _hash_key(raw)
    prefix = raw[:10] + "…"
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE api_keys SET key_hash=?, key_prefix=?, last_used=NULL WHERE id=?",
            (key_hash, prefix, key_id),
        )
        if cur.rowcount == 0:
            return None
    return raw, get_key_by_id(key_id)


def set_admin(key_id: int, is_admin: bool = True) -> bool:
    """Grant or revoke admin privilege on a key. Returns True if a row changed."""
    with _connect() as conn:
        cur = conn.execute(
            "UPDATE api_keys SET is_admin=? WHERE id=?", (1 if is_admin else 0, key_id)
        )
    return cur.rowcount > 0


def set_tier(key_id: int, tier: str) -> bool:
    """Change a key's tier (e.g. after a successful upgrade). Returns True if changed."""
    if tier not in TIERS:
        raise ValueError(f"Unknown tier '{tier}'. Choose: {list(TIERS)}")
    with _connect() as conn:
        cur = conn.execute("UPDATE api_keys SET tier=? WHERE id=?", (tier, key_id))
    return cur.rowcount > 0


def has_admin_key() -> bool:
    """True if at least one active admin key exists (used to detect bootstrap state)."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM api_keys WHERE is_admin=1 AND active=1"
        ).fetchone()
    return (row["cnt"] if row else 0) > 0


def usage_stats(key_id: int, window_seconds: int = 60) -> int:
    """Return request count for key_id in the last window_seconds."""
    cutoff = int(time.time()) - window_seconds
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM usage_log WHERE key_id=? AND ts>?",
            (key_id, cutoff),
        ).fetchone()
    return row["cnt"] if row else 0


def log_request(key_id: int, endpoint: str):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO usage_log (key_id, endpoint, ts) VALUES (?,?,?)",
            (key_id, endpoint, int(time.time())),
        )


def key_usage_summary(key_id: int) -> dict:
    with _connect() as conn:
        total = conn.execute(
            "SELECT COUNT(*) as cnt FROM usage_log WHERE key_id=?", (key_id,)
        ).fetchone()["cnt"]
        last_hour = conn.execute(
            "SELECT COUNT(*) as cnt FROM usage_log WHERE key_id=? AND ts>?",
            (key_id, int(time.time()) - 3600),
        ).fetchone()["cnt"]
        by_endpoint = conn.execute(
            """SELECT endpoint, COUNT(*) as cnt FROM usage_log
               WHERE key_id=? GROUP BY endpoint ORDER BY cnt DESC LIMIT 10""",
            (key_id,),
        ).fetchall()
    return {
        "total_requests": total,
        "last_hour": last_hour,
        "top_endpoints": [{"endpoint": r["endpoint"], "count": r["cnt"]} for r in by_endpoint],
    }


def _row_to_key(row) -> ApiKey:
    tier = row["tier"] if row["tier"] in TIERS else "free"
    keys = row.keys()
    return ApiKey(
        id=row["id"],
        name=row["name"],
        key_prefix=row["key_prefix"],
        tier=tier,
        active=bool(row["active"]),
        created_at=row["created_at"],
        last_used=row["last_used"],
        rpm=TIERS[tier]["rpm"],
        is_admin=bool(row["is_admin"]) if "is_admin" in keys else False,
        expires_at=row["expires_at"] if "expires_at" in keys else None,
    )
