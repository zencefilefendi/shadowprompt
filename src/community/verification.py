"""
Community verification system — "I verified this too" feature.

Verifications allow community members to confirm that they independently
obtained the same (or a conflicting) version of a system prompt.

Schema:
    verifications(
        id          INTEGER PRIMARY KEY,
        file_path   TEXT NOT NULL,
        verifier    TEXT NOT NULL,      -- GitHub handle
        content_hash TEXT NOT NULL,     -- sha256[:16] of submitted content
        matches     INTEGER NOT NULL,   -- 1 = confirms, 0 = conflicts
        method      TEXT,               -- how they extracted it
        date        TEXT NOT NULL,
        note        TEXT
        UNIQUE(file_path, verifier)     -- one verification per user per file
    )
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Verification:
    id: int
    file_path: str
    verifier: str
    content_hash: str
    matches: bool
    method: Optional[str]
    date: str
    note: Optional[str]


@dataclass
class VerificationSummary:
    file_path: str
    confirms: int       # number of confirming verifications
    conflicts: int      # number of conflicting verifications
    total: int
    badge: str          # ✓1 ✓2 ✓5+ or ⚠conflict
    verifiers: list[str]


class VerificationDB:
    def __init__(self, db_path: str = "data/community.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init()

    def _init(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS verifications (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path    TEXT NOT NULL,
                verifier     TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                matches      INTEGER NOT NULL DEFAULT 1,
                method       TEXT,
                date         TEXT NOT NULL,
                note         TEXT,
                UNIQUE(file_path, verifier)
            );
            CREATE INDEX IF NOT EXISTS idx_ver_file ON verifications(file_path);
        """)
        self.conn.commit()

    def verify(
        self,
        file_path: str,
        verifier: str,
        content: str,
        matches: bool = True,
        method: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Verification:
        if not verifier.strip():
            raise ValueError("verifier must not be empty")

        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        now = datetime.now(timezone.utc).isoformat()
        try:
            cur = self.conn.execute(
                "INSERT INTO verifications (file_path, verifier, content_hash, matches, method, date, note) "
                "VALUES (?,?,?,?,?,?,?)",
                (file_path, verifier[:100], content_hash, int(matches), method, now, note),
            )
            self.conn.commit()
            rid = cur.lastrowid
        except sqlite3.IntegrityError:
            # Already verified — update
            self.conn.execute(
                "UPDATE verifications SET content_hash=?, matches=?, method=?, date=?, note=? "
                "WHERE file_path=? AND verifier=?",
                (content_hash, int(matches), method, now, note, file_path, verifier[:100]),
            )
            self.conn.commit()
            rid = self.conn.execute(
                "SELECT id FROM verifications WHERE file_path=? AND verifier=?",
                (file_path, verifier[:100]),
            ).fetchone()[0]

        return Verification(
            id=rid, file_path=file_path, verifier=verifier[:100],
            content_hash=content_hash, matches=matches,
            method=method, date=now, note=note,
        )

    def summary(self, file_path: str) -> VerificationSummary:
        rows = self.conn.execute(
            "SELECT verifier, matches FROM verifications WHERE file_path=?",
            (file_path,),
        ).fetchall()
        confirms = sum(1 for _, m in rows if m)
        conflicts = sum(1 for _, m in rows if not m)
        total = len(rows)
        verifiers = [r[0] for r in rows]

        if conflicts > 0:
            badge = f"⚠ {conflicts} conflict" + ("s" if conflicts > 1 else "")
        elif confirms >= 5:
            badge = "✓5+"
        elif confirms > 0:
            badge = f"✓{confirms}"
        else:
            badge = "unverified"

        return VerificationSummary(
            file_path=file_path,
            confirms=confirms,
            conflicts=conflicts,
            total=total,
            badge=badge,
            verifiers=verifiers,
        )

    def most_verified(self, limit: int = 10) -> list[dict]:
        rows = self.conn.execute(
            "SELECT file_path, SUM(matches) as confirms, COUNT(*) as total "
            "FROM verifications GROUP BY file_path "
            "ORDER BY confirms DESC, total DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"file_path": r[0], "confirms": r[1], "total": r[2]} for r in rows]
