"""
Line-based comment system for SHADOWPROMPT.

Allows researchers and community members to annotate specific lines
of a system prompt with observations, concerns, questions, or verifications.

Schema:
    comments(
        id          INTEGER PRIMARY KEY,
        file_path   TEXT NOT NULL,
        line_number INTEGER,          -- NULL = general comment on whole file
        comment     TEXT NOT NULL,
        author      TEXT NOT NULL,    -- GitHub handle or anonymous
        type        TEXT NOT NULL,    -- observation|concern|question|verified
        created_at  TEXT NOT NULL,
        upvotes     INTEGER DEFAULT 0
    )
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


COMMENT_TYPES = {"observation", "concern", "question", "verified"}


@dataclass
class Comment:
    id: int
    file_path: str
    line_number: Optional[int]
    comment: str
    author: str
    type: str
    created_at: str
    upvotes: int = 0


class CommentsDB:
    def __init__(self, db_path: str = "data/community.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init()

    def _init(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS comments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path   TEXT NOT NULL,
                line_number INTEGER,
                comment     TEXT NOT NULL,
                author      TEXT NOT NULL DEFAULT 'anonymous',
                type        TEXT NOT NULL DEFAULT 'observation',
                created_at  TEXT NOT NULL,
                upvotes     INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_comments_file ON comments(file_path);
            CREATE INDEX IF NOT EXISTS idx_comments_type ON comments(type);
        """)
        self.conn.commit()

    def add(
        self,
        file_path: str,
        comment: str,
        author: str = "anonymous",
        type: str = "observation",
        line_number: Optional[int] = None,
    ) -> Comment:
        if type not in COMMENT_TYPES:
            raise ValueError(f"Invalid type '{type}'. Must be one of: {COMMENT_TYPES}")
        if not comment.strip():
            raise ValueError("comment must not be empty")
        if len(comment) > 2000:
            raise ValueError("comment must be under 2000 characters")

        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            "INSERT INTO comments (file_path, line_number, comment, author, type, created_at) "
            "VALUES (?,?,?,?,?,?)",
            (file_path, line_number, comment.strip(), author[:100], type, now),
        )
        self.conn.commit()
        return Comment(
            id=cur.lastrowid,
            file_path=file_path,
            line_number=line_number,
            comment=comment.strip(),
            author=author[:100],
            type=type,
            created_at=now,
        )

    def get_for_file(self, file_path: str) -> list[Comment]:
        rows = self.conn.execute(
            "SELECT id, file_path, line_number, comment, author, type, created_at, upvotes "
            "FROM comments WHERE file_path=? ORDER BY line_number ASC NULLS LAST, created_at DESC",
            (file_path,),
        ).fetchall()
        return [Comment(*r) for r in rows]

    def get_by_line(self, file_path: str, line_number: int) -> list[Comment]:
        rows = self.conn.execute(
            "SELECT id, file_path, line_number, comment, author, type, created_at, upvotes "
            "FROM comments WHERE file_path=? AND line_number=? ORDER BY created_at DESC",
            (file_path, line_number),
        ).fetchall()
        return [Comment(*r) for r in rows]

    def upvote(self, comment_id: int) -> bool:
        cur = self.conn.execute(
            "UPDATE comments SET upvotes = upvotes + 1 WHERE id=?", (comment_id,)
        )
        self.conn.commit()
        return cur.rowcount > 0

    def recent(self, limit: int = 20) -> list[Comment]:
        rows = self.conn.execute(
            "SELECT id, file_path, line_number, comment, author, type, created_at, upvotes "
            "FROM comments ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [Comment(*r) for r in rows]

    def most_commented(self, limit: int = 10) -> list[dict]:
        """Files with the most comments, highest first."""
        rows = self.conn.execute(
            "SELECT file_path, COUNT(*) as cnt FROM comments "
            "GROUP BY file_path ORDER BY cnt DESC, file_path ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"file_path": r[0], "count": r[1]} for r in rows]

    def stats(self) -> dict:
        row = self.conn.execute(
            "SELECT COUNT(*), COUNT(DISTINCT file_path), COUNT(DISTINCT author) FROM comments"
        ).fetchone()
        by_type = {
            r[0]: r[1]
            for r in self.conn.execute(
                "SELECT type, COUNT(*) FROM comments GROUP BY type"
            ).fetchall()
        }
        return {
            "total_comments": row[0],
            "files_with_comments": row[1],
            "unique_authors": row[2],
            "by_type": by_type,
        }
