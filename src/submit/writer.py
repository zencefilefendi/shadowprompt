"""
Submission writer — writes approved submissions to the prompt directory.

Used by the CLI tool (`scripts/submit.py approve <id>`) to:
  1. Create provider directory if needed
  2. Write content to BASE/PROVIDER/filename
  3. Mark submission as approved in the queue DB
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from src.submit.queue import SubmissionQueue, Submission

from src.paths import PROJECT_ROOT as BASE


def approve_submission(
    queue: SubmissionQueue,
    submission_id: int,
    review_note: Optional[str] = None,
) -> tuple[Submission, Path]:
    """
    Approve a pending submission: write to disk and update queue status.

    Returns (submission, written_path).
    Raises ValueError if submission not found, not pending, or file already exists.
    """
    sub = queue.get(submission_id)
    if sub is None:
        raise ValueError(f"Submission #{submission_id} not found.")
    if sub.status != "pending":
        raise ValueError(f"Submission #{submission_id} is already '{sub.status}'.")

    target = BASE / sub.provider / sub.filename
    if target.exists():
        raise ValueError(
            f"File already exists at '{sub.provider}/{sub.filename}'. "
            "Rename the submission or delete the existing file first."
        )

    # Create provider dir if needed
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(sub.content, encoding="utf-8")

    # Update DB
    now = datetime.now(timezone.utc).isoformat()
    queue.conn.execute(
        "UPDATE submissions SET status='approved', reviewed_at=?, review_note=? WHERE id=?",
        (now, review_note, submission_id),
    )
    queue.conn.commit()

    sub.status = "approved"
    sub.reviewed_at = now
    sub.review_note = review_note

    # Fire the `new_prompt` webhook event (fire-and-forget; never break approval).
    # Lazy import so importing the writer/CLI alone does not initialise webhooks.db.
    try:
        from ..webhooks.dispatcher import dispatch_event
        dispatch_event(
            "new_prompt",
            {
                "provider": sub.provider,
                "model": sub.filename,
                "file_path": f"{sub.provider}/{sub.filename}",
                "contributor": sub.contributor,
                "word_count": sub.word_count,
                "content_hash": sub.content_hash,
                "source": "submission",
            },
            provider=sub.provider,
        )
    except Exception:
        pass

    return sub, target


def reject_submission(
    queue: SubmissionQueue,
    submission_id: int,
    review_note: Optional[str] = None,
) -> Submission:
    """Mark a submission as rejected without writing to disk."""
    sub = queue.get(submission_id)
    if sub is None:
        raise ValueError(f"Submission #{submission_id} not found.")
    if sub.status != "pending":
        raise ValueError(f"Submission #{submission_id} is already '{sub.status}'.")

    now = datetime.now(timezone.utc).isoformat()
    queue.conn.execute(
        "UPDATE submissions SET status='rejected', reviewed_at=?, review_note=? WHERE id=?",
        (now, review_note, submission_id),
    )
    queue.conn.commit()
    sub.status = "rejected"
    sub.reviewed_at = now
    sub.review_note = review_note
    return sub
