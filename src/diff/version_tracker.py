import sqlite3
import hashlib
from dataclasses import dataclass
from typing import List


@dataclass
class VersionRecord:
    file_path: str
    content_hash: str
    recorded_at: str
    content: str


class VersionTracker:
    def __init__(self, db_path: str = "data/versions.db"):
        # check_same_thread=False: reused across the API's request threads.
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS versions (
                id INTEGER PRIMARY KEY,
                file_path TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                content TEXT NOT NULL,
                UNIQUE(file_path, content_hash)
            )
        """)
        self.conn.commit()

    def record(self, file_path: str, content: str, recorded_at: str):
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        try:
            self.conn.execute(
                "INSERT INTO versions (file_path, content_hash, recorded_at, content) VALUES (?,?,?,?)",
                (file_path, content_hash, recorded_at, content),
            )
            self.conn.commit()
        except sqlite3.IntegrityError:
            pass  # duplicate — skip

    def get_history(self, file_path: str) -> List[VersionRecord]:
        rows = self.conn.execute(
            "SELECT file_path, content_hash, recorded_at, content FROM versions "
            "WHERE file_path=? ORDER BY recorded_at",
            (file_path,),
        ).fetchall()
        return [VersionRecord(*r) for r in rows]
