"""
Tests for submission moderation (src/submit/writer.py):
approve writes the prompt to disk + fires new_prompt; reject does neither.
BASE and dispatch_event are monkeypatched so nothing touches the real repo,
network, or webhooks.db.
"""

import pytest

from src.submit.queue import SubmissionQueue
from src.submit import writer
from src.webhooks import dispatcher as dispatcher_mod


@pytest.fixture
def captured(monkeypatch):
    calls: list[dict] = []
    monkeypatch.setattr(
        dispatcher_mod, "dispatch_event",
        lambda event, payload, provider=None, score=0.0:
            calls.append({"event": event, "payload": payload, "provider": provider}),
    )
    return calls


@pytest.fixture
def queue(tmp_path, monkeypatch):
    monkeypatch.setattr(writer, "BASE", tmp_path)
    return SubmissionQueue(db_path=str(tmp_path / "community.db"))


def _submit(q, content_hash="h1", provider="TESTPROV", filename="test-prompt.txt"):
    return q.submit(
        provider=provider, filename=filename, content="SYSTEM PROMPT CONTENT " * 10,
        contributor="tester", content_hash=content_hash, word_count=30, has_proof=False,
    )


def test_approve_writes_file_and_dispatches(queue, captured, tmp_path):
    sub = _submit(queue)
    result, path = writer.approve_submission(queue, sub.id, review_note="looks good")

    assert result.status == "approved"
    assert result.review_note == "looks good"
    assert path == tmp_path / "TESTPROV" / "test-prompt.txt"
    assert path.exists()
    assert "SYSTEM PROMPT CONTENT" in path.read_text()

    assert len(captured) == 1
    assert captured[0]["event"] == "new_prompt"
    assert captured[0]["provider"] == "TESTPROV"
    assert captured[0]["payload"]["file_path"] == "TESTPROV/test-prompt.txt"
    assert captured[0]["payload"]["source"] == "submission"


def test_reject_no_write_no_dispatch(queue, captured, tmp_path):
    sub = _submit(queue)
    result = writer.reject_submission(queue, sub.id, review_note="duplicate")
    assert result.status == "rejected"
    assert not (tmp_path / "TESTPROV").exists()
    assert captured == []


def test_approve_twice_conflicts(queue, captured):
    sub = _submit(queue)
    writer.approve_submission(queue, sub.id)
    with pytest.raises(ValueError):
        writer.approve_submission(queue, sub.id)  # already approved


def test_approve_unknown_raises(queue, captured):
    with pytest.raises(ValueError):
        writer.approve_submission(queue, 99999)


def test_reject_then_approve_conflicts(queue, captured):
    sub = _submit(queue)
    writer.reject_submission(queue, sub.id)
    with pytest.raises(ValueError):
        writer.approve_submission(queue, sub.id)  # no longer pending
