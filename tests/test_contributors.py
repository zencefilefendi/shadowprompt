"""Tests for the contributor leaderboard (src/community/contributors.py)."""

import pytest

from src.submit.queue import SubmissionQueue
from src.community.comments import CommentsDB
from src.community.verification import VerificationDB
from src.community.contributors import ContributorsDB, _norm, generate_contributors_md


@pytest.fixture
def seeded(tmp_path):
    """A community.db with three contributors of differing activity."""
    dbp = str(tmp_path / "community.db")
    q = SubmissionQueue(db_path=dbp)
    c = CommentsDB(db_path=dbp)
    v = VerificationDB(db_path=dbp)

    # alice: 1 approved submission + 1 verification
    s = q.submit("OPENAI", "a.txt", "x" * 60, "alice", "h_alice", 10, False)
    q.conn.execute("UPDATE submissions SET status='approved' WHERE id=?", (s.id,))
    q.conn.commit()
    v.verify("OPENAI/a.txt", "alice", "content one two three")

    # bob: 2 comments
    c.add("OPENAI/a.txt", "looks legit", "bob", "observation")
    c.add("OPENAI/a.txt", "a concern", "bob", "concern")

    # carol: 1 pending submission, handle written with a leading '@'
    q.submit("ANTHROPIC", "c.txt", "y" * 60, "@carol", "h_carol", 10, False)
    return dbp


def test_norm():
    assert _norm("@alice") == "alice"
    assert _norm("  bob ") == "bob"
    assert _norm(None) == "anonymous"
    assert _norm("") == "anonymous"


def test_leaderboard_scoring_and_order(seeded):
    board = ContributorsDB(seeded).leaderboard(include_git=False)
    handles = [p.handle for p in board]

    assert handles[0] == "alice"  # 1*10 + 1*3 = 13 → top
    assert set(handles) == {"alice", "bob", "carol"}

    alice = next(p for p in board if p.handle == "alice")
    assert alice.approved_submissions == 1
    assert alice.verifications == 1
    assert alice.score == 13

    bob = next(p for p in board if p.handle == "bob")
    assert bob.comments == 2
    assert bob.score == 2

    carol = next(p for p in board if p.handle == "carol")  # '@' normalised away
    assert carol.total_submissions == 1
    assert carol.approved_submissions == 0
    assert carol.score == 1  # one pending submission


def test_stats(seeded):
    st = ContributorsDB(seeded).stats()
    assert st["total_contributors"] == 3
    assert st["approved_submissions"] == 1
    assert st["verifications"] == 1
    assert st["comments"] == 2


def test_empty_db_no_git(tmp_path):
    board = ContributorsDB(str(tmp_path / "empty.db")).leaderboard(include_git=False)
    assert board == []


def test_generate_md(seeded):
    md = generate_contributors_md(db_path=seeded, include_git=False)
    assert "# Contributors" in md
    assert "alice" in md
    assert "| 1 |" in md
