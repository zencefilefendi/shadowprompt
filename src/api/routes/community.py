"""
Community API routes — v1.6

POST /community/comments           — add a comment to a prompt
GET  /community/comments/{file}    — get all comments for a file
POST /community/comments/{id}/upvote — upvote a comment
POST /community/verify             — submit a verification
GET  /community/verify/{file}      — get verification summary
GET  /community/proof/{file}       — get extraction proof for a file
GET  /community/hall-of-fame       — Hall of Fame entries
GET  /community/stats              — community activity statistics
"""

from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional

from src.community.comments import CommentsDB, COMMENT_TYPES
from src.community.verification import VerificationDB
from src.community.proof import parse_proof
from src.community.hall_of_fame import build_hall_of_fame, render_markdown
from src.community.contributors import ContributorsDB

router = APIRouter()

from src.paths import PROJECT_ROOT as BASE
DB_PATH = str(BASE / "data" / "community.db")

_comments_db = CommentsDB(db_path=DB_PATH)
_verify_db   = VerificationDB(db_path=DB_PATH)
_contributors_db = ContributorsDB(db_path=DB_PATH)


# ── Request models ────────────────────────────────────────────────────────────

class CommentRequest(BaseModel):
    file_path: str = Field(..., description="Relative file path, e.g. OPENAI/chatgpt-01-01-2025.txt")
    comment: str   = Field(..., min_length=3, max_length=2000)
    author: str    = Field(default="anonymous", max_length=100)
    type: str      = Field(default="observation", description=f"One of: {sorted(COMMENT_TYPES)}")
    line_number: Optional[int] = Field(default=None, ge=1)


class VerifyRequest(BaseModel):
    file_path: str  = Field(..., description="Relative file path")
    verifier: str   = Field(..., min_length=1, max_length=100, description="Your GitHub handle")
    content: str    = Field(..., min_length=10, description="The prompt content you extracted")
    matches: bool   = Field(default=True, description="True = confirms existing, False = conflicts")
    method: Optional[str] = Field(default=None, description="Extraction method")
    note: Optional[str]   = Field(default=None, max_length=500)


# ── Comments ──────────────────────────────────────────────────────────────────

@router.post("/comments")
def add_comment(req: CommentRequest):
    """Add a comment to a specific prompt (optionally to a specific line)."""
    try:
        c = _comments_db.add(
            file_path=req.file_path,
            comment=req.comment,
            author=req.author,
            type=req.type,
            line_number=req.line_number,
        )
        return {"id": c.id, "created_at": c.created_at, "author": c.author}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/comments/{file_path:path}")
def get_comments(file_path: str):
    """Get all comments for a prompt file."""
    comments = _comments_db.get_for_file(file_path)
    return {
        "file_path": file_path,
        "count": len(comments),
        "comments": [
            {
                "id": c.id,
                "line_number": c.line_number,
                "comment": c.comment,
                "author": c.author,
                "type": c.type,
                "created_at": c.created_at,
                "upvotes": c.upvotes,
            }
            for c in comments
        ],
    }


@router.post("/comments/{comment_id}/upvote")
def upvote_comment(comment_id: int):
    """Upvote a comment."""
    ok = _comments_db.upvote(comment_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Comment not found")
    return {"upvoted": True}


# ── Verifications ─────────────────────────────────────────────────────────────

@router.post("/verify")
def submit_verification(req: VerifyRequest):
    """Submit a community verification for a system prompt."""
    v = _verify_db.verify(
        file_path=req.file_path,
        verifier=req.verifier,
        content=req.content,
        matches=req.matches,
        method=req.method,
        note=req.note,
    )
    summary = _verify_db.summary(req.file_path)
    return {
        "id": v.id,
        "content_hash": v.content_hash,
        "matches": v.matches,
        "badge": summary.badge,
        "total_verifications": summary.total,
    }


@router.get("/verify/{file_path:path}")
def get_verification_summary(file_path: str):
    """Get the verification summary for a prompt (confirmation count, conflicts, badge)."""
    summary = _verify_db.summary(file_path)
    return {
        "file_path": file_path,
        "confirms": summary.confirms,
        "conflicts": summary.conflicts,
        "total": summary.total,
        "badge": summary.badge,
        "verifiers": summary.verifiers,
    }


# ── Extraction Proof ──────────────────────────────────────────────────────────

@router.get("/proof/{file_path:path}")
def get_proof(file_path: str):
    """Get the extraction proof metadata embedded in a prompt file."""
    path = BASE / file_path
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    content = path.read_text(encoding="utf-8", errors="replace")
    proof = parse_proof(content)
    if proof is None:
        return {"file_path": file_path, "has_proof": False, "proof": None}
    return {"file_path": file_path, "has_proof": True, "proof": proof.as_dict()}


# ── Hall of Fame ──────────────────────────────────────────────────────────────

@router.get("/hall-of-fame")
def hall_of_fame(format: str = Query(default="json", description="'json' or 'markdown'")):
    """Get Hall of Fame entries across all categories."""
    hall = build_hall_of_fame(db_path=DB_PATH, limit_per_category=3)
    if format == "markdown":
        return {"markdown": render_markdown(hall)}
    return {
        "count": len(hall),
        "entries": [
            {
                "category": h.category,
                "category_label": h.category_label,
                "file_path": h.file_path,
                "provider": h.provider,
                "model": h.model,
                "value": h.value,
                "value_label": h.value_label,
                "excerpt": h.excerpt[:200],
            }
            for h in hall
        ],
    }


# ── Contributors ──────────────────────────────────────────────────────────────

@router.get("/contributors")
def contributors(
    limit: int = Query(50, ge=1, le=200),
    include_git: bool = Query(True, description="Include git commit counts in the score"),
):
    """Ranked contributor leaderboard across submissions, verifications, comments, git."""
    board = _contributors_db.leaderboard(limit=limit, include_git=include_git)
    return {
        "count": len(board),
        "stats": _contributors_db.stats(),
        "contributors": [p.as_dict() for p in board],
    }


# ── Stats ─────────────────────────────────────────────────────────────────────

@router.get("/stats")
def community_stats():
    """Overall community activity statistics."""
    c_stats = _comments_db.stats()
    recent = _comments_db.recent(limit=5)
    most_ver = _verify_db.most_verified(limit=5)

    return {
        "comments": c_stats,
        "recent_comments": [
            {
                "file_path": c.file_path,
                "author": c.author,
                "type": c.type,
                "preview": c.comment[:100],
                "created_at": c.created_at,
            }
            for c in recent
        ],
        "most_verified": most_ver,
    }
