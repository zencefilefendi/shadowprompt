"""Tests for the v2.1.2 Hall of Fame aggregation helpers."""

import sqlite3

from src.community.comments import CommentsDB
from src.community.verification import VerificationDB
from src.community.hall_of_fame import _most_discussed, _recently_changed


def test_most_commented(tmp_path):
    dbp = str(tmp_path / "community.db")
    c = CommentsDB(db_path=dbp)
    c.add("OPENAI/a.txt", "one", "u1")
    c.add("OPENAI/a.txt", "two", "u2")
    c.add("OPENAI/b.txt", "three", "u1")
    top = c.most_commented(limit=5)
    assert top[0] == {"file_path": "OPENAI/a.txt", "count": 2}
    assert {"file_path": "OPENAI/b.txt", "count": 1} in top


def test_most_discussed_combines_comments_and_verifications(tmp_path):
    dbp = str(tmp_path / "community.db")
    c = CommentsDB(db_path=dbp)
    v = VerificationDB(db_path=dbp)
    c.add("OPENAI/a.txt", "x", "u1")               # a: 1 comment
    v.verify("OPENAI/a.txt", "u2", "content one")  # a: +1 verification → 2
    v.verify("OPENAI/b.txt", "u3", "content two")  # b: 1 verification → 1
    res = _most_discussed(dbp, limit=5)
    assert res[0]["file_path"] == "OPENAI/a.txt"
    assert res[0]["total"] == 2
    assert res[0]["comments"] == 1 and res[0]["verifications"] == 1
    b = next(r for r in res if r["file_path"] == "OPENAI/b.txt")
    assert b["total"] == 1


def test_most_discussed_empty(tmp_path):
    dbp = str(tmp_path / "community.db")
    CommentsDB(db_path=dbp)  # comments table only, no rows
    assert _most_discussed(dbp, 5) == []


def test_recently_changed_no_monitor_db(tmp_path):
    dbp = str(tmp_path / "community.db")
    CommentsDB(db_path=dbp)  # no sibling monitor.db
    assert _recently_changed(dbp, 5) == []


def test_recently_changed_with_monitor(tmp_path):
    dbp = str(tmp_path / "community.db")
    CommentsDB(db_path=dbp)

    mon = sqlite3.connect(str(tmp_path / "monitor.db"))
    mon.execute(
        """CREATE TABLE monitor_changes (
            id INTEGER PRIMARY KEY, run_id INTEGER, provider TEXT, model TEXT,
            file_path TEXT, url TEXT, severity REAL, added_lines INTEGER,
            removed_lines INTEGER, unified_diff TEXT, detected_at TEXT, is_new INTEGER)"""
    )
    for prov, model, fp in [
        ("OPENAI", "gpt", "OPENAI/x.txt"),
        ("OPENAI", "gpt", "OPENAI/x.txt"),
        ("ANTHROPIC", "claude", "ANTHROPIC/y.txt"),
    ]:
        mon.execute(
            "INSERT INTO monitor_changes (provider, model, file_path, detected_at) "
            "VALUES (?,?,?, datetime('now'))",
            (prov, model, fp),
        )
    mon.commit()
    mon.close()

    res = _recently_changed(dbp, 5)
    assert res[0]["file_path"] == "OPENAI/x.txt"
    assert res[0]["changes"] == 2
    assert {r["file_path"] for r in res} == {"OPENAI/x.txt", "ANTHROPIC/y.txt"}
