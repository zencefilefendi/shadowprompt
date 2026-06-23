"""
Cache for LLM intelligence results.

Generating intelligence costs an LLM call, so results are cached by
(file_path, content_hash, backend). The content hash means a result is only
regenerated when the prompt text actually changes — the same cost-control idea
as the search index cache (src/search/index_cache.py). Also lets us query the
extracted rules across the whole archive without re-running the LLM.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Optional

from src.intelligence.models import IntelligenceResult
from src.paths import PROJECT_ROOT as BASE

DB_PATH = BASE / "data" / "intelligence.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS intelligence (
                file_path     TEXT NOT NULL,
                content_hash  TEXT NOT NULL,
                backend       TEXT NOT NULL,
                provider      TEXT NOT NULL,
                model         TEXT NOT NULL,
                result_json   TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (file_path, content_hash, backend)
            )
        """)
        # Flat rules table for cross-archive queries ("who refuses X").
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rules (
                file_path TEXT NOT NULL,
                provider  TEXT NOT NULL,
                model     TEXT NOT NULL,
                type      TEXT NOT NULL,
                text      TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_rules_type ON rules(type)")


_init_db()


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()[:16]


def get(file_path: str, chash: str, backend: str) -> Optional[IntelligenceResult]:
    with _connect() as conn:
        row = conn.execute(
            "SELECT result_json FROM intelligence WHERE file_path=? AND content_hash=? AND backend=?",
            (file_path, chash, backend),
        ).fetchone()
    if not row:
        return None
    return IntelligenceResult.from_dict(json.loads(row["result_json"]))


def put(file_path: str, chash: str, provider: str, model: str,
        result: IntelligenceResult) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO intelligence "
            "(file_path, content_hash, backend, provider, model, result_json) "
            "VALUES (?,?,?,?,?,?)",
            (file_path, chash, result.backend, provider, model,
             json.dumps(result.as_dict())),
        )
        # Refresh the flat rules rows for this file.
        conn.execute("DELETE FROM rules WHERE file_path=?", (file_path,))
        for r in result.rules:
            conn.execute(
                "INSERT INTO rules (file_path, provider, model, type, text) VALUES (?,?,?,?,?)",
                (file_path, provider, model, r.as_dict()["type"], r.text),
            )


def rules_by_type(rule_type: str, limit: int = 100) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT file_path, provider, model, type, text FROM rules WHERE type=? LIMIT ?",
            (rule_type, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def stats() -> dict:
    with _connect() as conn:
        analyzed = conn.execute("SELECT COUNT(*) c FROM intelligence").fetchone()["c"]
        by_type = conn.execute(
            "SELECT type, COUNT(*) c FROM rules GROUP BY type ORDER BY c DESC"
        ).fetchall()
    return {"analyzed": analyzed, "rules_by_type": {r["type"]: r["c"] for r in by_type}}
