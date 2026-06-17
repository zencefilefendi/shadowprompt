"""
Submission queue — stores pending prompt submissions in SQLite.

Each submission goes through states: pending → approved / rejected.
Approved submissions can be written to disk by the CLI tool.

Schema:
    submissions(
        id           INTEGER PRIMARY KEY,
        provider     TEXT NOT NULL,
        filename     TEXT NOT NULL,
        content      TEXT NOT NULL,
        contributor  TEXT NOT NULL,      -- GitHub handle or anonymous
        method       TEXT,               -- extraction method
        note         TEXT,
        content_hash TEXT NOT NULL,
        word_count   INTEGER NOT NULL,
        has_proof    INTEGER NOT NULL,
        status       TEXT NOT NULL DEFAULT 'pending',
        submitted_at TEXT NOT NULL,
        reviewed_at  TEXT,
        review_note  TEXT
    )
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Submission:
    id: int
    provider: str
    filename: str
    content: str
    contributor: str
    method: Optional[str]
    note: Optional[str]
    content_hash: str
    word_count: int
    has_proof: bool
    status: str          # pending | approved | rejected
    submitted_at: str
    reviewed_at: Optional[str]
    review_note: Optional[str]

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "provider": self.provider,
            "filename": self.filename,
            "contributor": self.contributor,
            "method": self.method,
            "note": self.note,
            "content_hash": self.content_hash,
            "word_count": self.word_count,
            "has_proof": self.has_proof,
            "status": self.status,
            "submitted_at": self.submitted_at,
            "reviewed_at": self.reviewed_at,
            "review_note": self.review_note,
        }


class SubmissionQueue:
    def __init__(self, db_path: str = "data/community.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init()

    def _init(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS submissions (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                provider     TEXT NOT NULL,
                filename     TEXT NOT NULL,
                content      TEXT NOT NULL,
                contributor  TEXT NOT NULL DEFAULT 'anonymous',
                method       TEXT,
                note         TEXT,
                content_hash TEXT NOT NULL,
                word_count   INTEGER NOT NULL,
                has_proof    INTEGER NOT NULL DEFAULT 0,
                status       TEXT NOT NULL DEFAULT 'pending',
                submitted_at TEXT NOT NULL,
                reviewed_at  TEXT,
                review_note  TEXT,
                UNIQUE(content_hash)
            );
            CREATE INDEX IF NOT EXISTS idx_sub_status ON submissions(status);
            CREATE INDEX IF NOT EXISTS idx_sub_provider ON submissions(provider);
        """)
        self.conn.commit()

    def submit(
        self,
        provider: str,
        filename: str,
        content: str,
        contributor: str,
        content_hash: str,
        word_count: int,
        has_proof: bool,
        method: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Submission:
        now = datetime.now(timezone.utc).isoformat()
        try:
            cur = self.conn.execute(
                """INSERT INTO submissions
                   (provider, filename, content, contributor, method, note,
                    content_hash, word_count, has_proof, status, submitted_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    provider, filename, content, contributor[:100],
                    method, note, content_hash, word_count,
                    int(has_proof), "pending", now,
                ),
            )
            self.conn.commit()
            return self._row_to_submission(self.conn.execute(
                "SELECT * FROM submissions WHERE id=?", (cur.lastrowid,)
            ).fetchone())
        except sqlite3.IntegrityError:
            raise ValueError(
                f"A submission with hash '{content_hash}' already exists in the queue."
            )

    def get(self, submission_id: int) -> Optional[Submission]:
        row = self.conn.execute(
            "SELECT * FROM submissions WHERE id=?", (submission_id,)
        ).fetchone()
        return self._row_to_submission(row) if row else None

    def list(
        self,
        status: Optional[str] = None,
        provider: Optional[str] = None,
        limit: int = 50,
    ) -> list[Submission]:
        q = "SELECT * FROM submissions"
        params: list = []
        where = []
        if status:
            where.append("status=?"); params.append(status)
        if provider:
            where.append("provider=?"); params.append(provider)
        if where:
            q += " WHERE " + " AND ".join(where)
        q += " ORDER BY submitted_at DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(q, params).fetchall()
        return [self._row_to_submission(r) for r in rows]

    def stats(self) -> dict:
        row = self.conn.execute(
            """SELECT
                COUNT(*) as total,
                SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status='approved' THEN 1 ELSE 0 END) as approved,
                SUM(CASE WHEN status='rejected' THEN 1 ELSE 0 END) as rejected
               FROM submissions"""
        ).fetchone()
        return {
            "total": row[0], "pending": row[1],
            "approved": row[2], "rejected": row[3],
        }

    @staticmethod
    def _row_to_submission(row) -> Submission:
        return Submission(
            id=row[0], provider=row[1], filename=row[2], content=row[3],
            contributor=row[4], method=row[5], note=row[6],
            content_hash=row[7], word_count=row[8], has_proof=bool(row[9]),
            status=row[10], submitted_at=row[11],
            reviewed_at=row[12], review_note=row[13],
        )
