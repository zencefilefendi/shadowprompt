"""
Legal / compliance API routes — v3.7

POST /legal/takedown               — submit a takedown request (rate-limited)
GET  /legal/takedowns              — list requests (ADMIN)
GET  /legal/takedowns/stats        — aggregate counts (ADMIN)
POST /legal/takedowns/{id}/resolve — resolve/reject a request (ADMIN)
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from src.auth import audit
from src.auth.middleware import admin_required, check_rate
from src.legal import takedowns

router = APIRouter()

# Abuse guard for the public takedown form.
TAKEDOWN_LIMIT = 5
TAKEDOWN_WINDOW = 3600


class TakedownRequest(BaseModel):
    file_path: str = Field(..., min_length=3, max_length=300,
                           description="Path of the content, e.g. OPENAI/ChatGPT5.txt")
    requester: str = Field(..., min_length=2, max_length=120,
                           description="Name / organisation making the request")
    contact: str = Field(..., min_length=5, max_length=200,
                         description="Email or other contact for follow-up")
    reason: str = Field(..., min_length=10, max_length=2000,
                        description="Basis for the request (ownership, legal grounds)")


class ResolveRequest(BaseModel):
    status: str = Field(..., description="resolved | rejected")
    resolution: Optional[str] = Field(default=None, max_length=2000)


@router.post("/takedown")
def submit_takedown(req: TakedownRequest, request: Request):
    """Submit a takedown request. Public but abuse-limited per source IP."""
    ip = request.client.host if request.client else "unknown"
    if not check_rate(f"takedown:{ip}", TAKEDOWN_LIMIT, TAKEDOWN_WINDOW):
        raise HTTPException(
            status_code=429,
            detail=f"Too many requests ({TAKEDOWN_LIMIT}/hour). Try again later.",
            headers={"Retry-After": str(TAKEDOWN_WINDOW)},
        )
    t = takedowns.submit(
        file_path=req.file_path, requester=req.requester,
        contact=req.contact, reason=req.reason,
    )
    return {
        "id": t.id,
        "status": t.status,
        "message": "Takedown request received. We will review it and follow up at your contact.",
    }


@router.get("/takedowns")
def list_takedowns(admin=Depends(admin_required),
                   status: Optional[str] = Query(None, description="open|resolved|rejected"),
                   limit: int = Query(100, ge=1, le=500)):
    """List takedown requests, newest first. Admin only."""
    items = takedowns.list_all(status=status, limit=limit)
    return {
        "count": len(items),
        "takedowns": [
            {
                "id": t.id, "file_path": t.file_path, "requester": t.requester,
                "contact": t.contact, "reason": t.reason, "status": t.status,
                "created_at": t.created_at, "resolved_at": t.resolved_at,
                "resolution": t.resolution,
            }
            for t in items
        ],
    }


@router.get("/takedowns/stats")
def takedown_stats(admin=Depends(admin_required)):
    """Aggregate takedown counts by status. Admin only."""
    return takedowns.stats()


@router.post("/takedowns/{takedown_id}/resolve")
def resolve_takedown(takedown_id: int, req: ResolveRequest, request: Request,
                     admin=Depends(admin_required)):
    """Resolve or reject a takedown request. Admin only."""
    try:
        t = takedowns.resolve(takedown_id, req.status, req.resolution)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if t is None:
        raise HTTPException(status_code=404, detail="Takedown not found")
    audit.record(
        principal=audit.principal_label(admin),
        action=f"takedown_{req.status}",
        target=f"takedown:{takedown_id}",
        detail={"file_path": t.file_path},
        ip=request.client.host if request.client else None,
    )
    return {"id": t.id, "status": t.status, "resolved_at": t.resolved_at}
