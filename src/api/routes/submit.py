"""
Submission API routes — v1.8

POST /submit/                  — submit a new system prompt
GET  /submit/{id}              — get submission status
GET  /submit/queue             — list submissions (with optional ?status=pending)
GET  /submit/queue/stats       — submission statistics
POST /submit/{id}/validate     — validate content without submitting (dry-run)
"""

from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from typing import Optional

from src.auth import audit
from src.auth.middleware import admin_required
from src.submit.validator import validate, PROVIDER_DIRS
from src.submit.queue import SubmissionQueue
from src.submit.writer import approve_submission, reject_submission

router = APIRouter()

from src.paths import PROJECT_ROOT as BASE
DB_PATH = str(BASE / "data" / "community.db")

_queue = SubmissionQueue(db_path=DB_PATH)


# ── Request models ────────────────────────────────────────────────────────────

class SubmitRequest(BaseModel):
    provider: str    = Field(..., min_length=2, max_length=20,
                             description="Provider name, e.g. OPENAI")
    filename: str    = Field(..., min_length=5, max_length=120,
                             description="Target filename, e.g. gpt-4o-06-17-2026.txt")
    content: str     = Field(..., min_length=50,
                             description="Full system prompt content")
    contributor: str = Field(default="anonymous", max_length=100,
                             description="Your GitHub handle")
    method: Optional[str] = Field(default=None, max_length=100,
                                   description="Extraction method, e.g. direct-ask")
    note: Optional[str]   = Field(default=None, max_length=1000,
                                   description="Additional notes about extraction context")


class ValidateRequest(BaseModel):
    provider: str  = Field(..., min_length=2, max_length=20)
    filename: str  = Field(..., min_length=5, max_length=120)
    content: str   = Field(..., min_length=10)


# ── Validate (dry-run) ────────────────────────────────────────────────────────

@router.post("/validate")
def validate_submission(req: ValidateRequest):
    """Validate a prompt submission without saving it (dry-run)."""
    result = validate(content=req.content, provider=req.provider, filename=req.filename)
    return {
        "valid": result.valid,
        "errors": result.errors,
        "warnings": result.warnings,
        "content_hash": result.content_hash,
        "word_count": result.word_count,
        "duplicate_of": result.duplicate_of,
        "has_proof": result.has_proof,
        "summary": result.summary,
    }


# ── Submit ────────────────────────────────────────────────────────────────────

@router.post("/")
def submit_prompt(req: SubmitRequest):
    """Submit a new system prompt for review."""
    # Validate first
    result = validate(content=req.content, provider=req.provider, filename=req.filename)
    if not result.valid:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Validation failed",
                "errors": result.errors,
                "warnings": result.warnings,
            },
        )

    try:
        submission = _queue.submit(
            provider=req.provider.strip().upper(),
            filename=req.filename.strip(),
            content=req.content.strip(),
            contributor=req.contributor,
            content_hash=result.content_hash,
            word_count=result.word_count,
            has_proof=result.has_proof,
            method=req.method,
            note=req.note,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return {
        "id": submission.id,
        "status": submission.status,
        "content_hash": submission.content_hash,
        "word_count": submission.word_count,
        "has_proof": submission.has_proof,
        "warnings": result.warnings,
        "submitted_at": submission.submitted_at,
        "message": (
            "Submission received! It will be reviewed before being added to the database. "
            f"Track status at GET /submit/{submission.id}"
        ),
    }


# ── Queue stats ───────────────────────────────────────────────────────────────

@router.get("/queue/stats")
def queue_stats():
    """Get submission queue statistics."""
    return _queue.stats()


# ── Queue list ────────────────────────────────────────────────────────────────

@router.get("/queue")
def list_queue(
    admin=Depends(admin_required),
    status: Optional[str] = Query(None, description="Filter: pending | approved | rejected"),
    provider: Optional[str] = Query(None, description="Filter by provider"),
    limit: int = Query(50, ge=1, le=200),
):
    """List submissions (moderator view — no content returned). Admin only."""
    submissions = _queue.list(status=status, provider=provider, limit=limit)
    return {
        "count": len(submissions),
        "submissions": [s.as_dict() for s in submissions],
    }


# ── Get single submission ─────────────────────────────────────────────────────

@router.get("/{submission_id}")
def get_submission(submission_id: int):
    """Get status of a specific submission."""
    sub = _queue.get(submission_id)
    if sub is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    d = sub.as_dict()
    # Don't expose full content in the API — just hash + metadata
    return d


# ── Moderation: approve / reject ──────────────────────────────────────────────

class ReviewRequest(BaseModel):
    review_note: Optional[str] = Field(default=None, max_length=1000,
                                       description="Optional moderator note")


@router.post("/{submission_id}/approve")
def approve_submission_route(submission_id: int, request: Request,
                             req: Optional[ReviewRequest] = None,
                             admin=Depends(admin_required)):
    """
    Approve a pending submission: write it to PROVIDER/filename on disk, mark it
    approved, and fire the `new_prompt` webhook event. Admin only.
    """
    if _queue.get(submission_id) is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    try:
        sub, _path = approve_submission(
            _queue, submission_id, review_note=(req.review_note if req else None)
        )
    except ValueError as e:
        # already reviewed, or target file already exists
        raise HTTPException(status_code=409, detail=str(e))
    audit.record(
        principal=audit.principal_label(admin),
        action="approve_submission",
        target=f"submission:{sub.id}",
        detail={"written_to": f"{sub.provider}/{sub.filename}"},
        ip=request.client.host if request.client else None,
    )
    return {
        "id": sub.id,
        "status": sub.status,
        "written_to": f"{sub.provider}/{sub.filename}",
        "reviewed_at": sub.reviewed_at,
        "message": f"Submission #{sub.id} approved → {sub.provider}/{sub.filename}",
    }


@router.post("/{submission_id}/reject")
def reject_submission_route(submission_id: int, request: Request,
                            req: Optional[ReviewRequest] = None,
                            admin=Depends(admin_required)):
    """Reject a pending submission (no file is written, no webhook fires). Admin only."""
    if _queue.get(submission_id) is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    try:
        sub = reject_submission(
            _queue, submission_id, review_note=(req.review_note if req else None)
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    audit.record(
        principal=audit.principal_label(admin),
        action="reject_submission",
        target=f"submission:{sub.id}",
        ip=request.client.host if request.client else None,
    )
    return {
        "id": sub.id,
        "status": sub.status,
        "reviewed_at": sub.reviewed_at,
        "message": f"Submission #{sub.id} rejected",
    }


# ── Providers list (for form autocomplete) ────────────────────────────────────

@router.get("/meta/providers")
def list_providers():
    """List known providers (for form autocomplete)."""
    return {"providers": sorted(PROVIDER_DIRS)}
