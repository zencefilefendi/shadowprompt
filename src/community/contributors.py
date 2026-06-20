"""
Contributor leaderboard — turns community activity into ranked profiles.

Aggregates the shared community.db (submissions / comments / verifications) and,
best-effort, git commit counts into a single per-handle score. Pure read-only;
safe to call anytime. Handles are normalised (strip leading '@', whitespace) so
the same person counts once across channels.

Scoring (tunable):
    approved submission  ×10
    pending submission   × 1
    verification         × 3
    comment              × 1
    git commit           × 2
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
from collections import Counter
from dataclasses import asdict, dataclass

from src.paths import PROJECT_ROOT

W_APPROVED = 10
W_PENDING_SUB = 1
W_VERIFICATION = 3
W_COMMENT = 1
W_COMMIT = 2


@dataclass
class ContributorProfile:
    handle: str
    approved_submissions: int
    total_submissions: int
    verifications: int
    comments: int
    commits: int
    score: int

    def as_dict(self) -> dict:
        return asdict(self)


def _norm(handle: str | None) -> str:
    h = (handle or "anonymous").strip().lstrip("@").strip()
    return h or "anonymous"


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def _git_commit_counts() -> dict[str, int]:
    """author handle → commit count from git log. Empty dict if git unavailable."""
    try:
        out = subprocess.run(
            ["git", "-C", str(PROJECT_ROOT), "log", "--no-merges", "--format=%aN"],
            capture_output=True, text=True, timeout=10,
        )
        if out.returncode != 0:
            return {}
        return dict(Counter(
            line.strip() for line in out.stdout.splitlines() if line.strip()
        ))
    except Exception:
        return {}


class ContributorsDB:
    def __init__(self, db_path: str = "data/community.db"):
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)

    def _aggregate(self) -> dict[str, dict]:
        data: dict[str, dict] = {}

        def bucket(handle: str | None) -> dict:
            key = _norm(handle)
            if key not in data:
                data[key] = {
                    "handle": key, "approved_submissions": 0, "total_submissions": 0,
                    "verifications": 0, "comments": 0, "commits": 0,
                }
            return data[key]

        if _table_exists(self.conn, "submissions"):
            for contributor, status, cnt in self.conn.execute(
                "SELECT contributor, status, COUNT(*) FROM submissions GROUP BY contributor, status"
            ).fetchall():
                b = bucket(contributor)
                b["total_submissions"] += cnt
                if status == "approved":
                    b["approved_submissions"] += cnt

        if _table_exists(self.conn, "verifications"):
            for verifier, cnt in self.conn.execute(
                "SELECT verifier, COUNT(*) FROM verifications WHERE matches=1 GROUP BY verifier"
            ).fetchall():
                bucket(verifier)["verifications"] += cnt

        if _table_exists(self.conn, "comments"):
            for author, cnt in self.conn.execute(
                "SELECT author, COUNT(*) FROM comments GROUP BY author"
            ).fetchall():
                bucket(author)["comments"] += cnt

        return data

    @staticmethod
    def _score(d: dict) -> int:
        pending = d["total_submissions"] - d["approved_submissions"]
        return (
            d["approved_submissions"] * W_APPROVED
            + pending * W_PENDING_SUB
            + d["verifications"] * W_VERIFICATION
            + d["comments"] * W_COMMENT
            + d["commits"] * W_COMMIT
        )

    def leaderboard(self, limit: int = 50, include_git: bool = True) -> list[ContributorProfile]:
        data = self._aggregate()

        if include_git:
            for handle, commits in _git_commit_counts().items():
                bucket = data.get(_norm(handle))
                if bucket is None:
                    bucket = {
                        "handle": _norm(handle), "approved_submissions": 0,
                        "total_submissions": 0, "verifications": 0,
                        "comments": 0, "commits": 0,
                    }
                    data[bucket["handle"]] = bucket
                bucket["commits"] += commits

        profiles = [ContributorProfile(score=self._score(d), **d) for d in data.values()]
        # Highest score first; deterministic tiebreak on handle (A→Z).
        profiles.sort(key=lambda p: (-p.score, p.handle.lower()))
        return profiles[:limit]

    def stats(self) -> dict:
        data = self._aggregate()
        return {
            "total_contributors": len(data),
            "approved_submissions": sum(d["approved_submissions"] for d in data.values()),
            "verifications": sum(d["verifications"] for d in data.values()),
            "comments": sum(d["comments"] for d in data.values()),
        }


def generate_contributors_md(db_path: str = "data/community.db", include_git: bool = True) -> str:
    """Render the leaderboard as a Markdown table (for CONTRIBUTORS.md)."""
    board = ContributorsDB(db_path).leaderboard(limit=100, include_git=include_git)
    lines = [
        "# Contributors",
        "",
        "SHADOWPROMPT topluluğuna katkıda bulunanlar — `scripts/contributors.py` ile otomatik üretilir.",
        "",
        "| # | Katkıcı | Onaylı Gönderim | Doğrulama | Yorum | Commit | Skor |",
        "|---|---------|:---------------:|:---------:|:-----:|:------:|:----:|",
    ]
    for i, p in enumerate(board, 1):
        lines.append(
            f"| {i} | {p.handle} | {p.approved_submissions} | {p.verifications} "
            f"| {p.comments} | {p.commits} | **{p.score}** |"
        )
    if not board:
        lines.append("| — | *henüz katkıcı yok* | 0 | 0 | 0 | 0 | 0 |")
    lines += ["", "*SHADOWPROMPT · otomatik CONTRIBUTORS.md*", ""]
    return "\n".join(lines)
