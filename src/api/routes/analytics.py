"""
Analytics API routes — v3.8 (admin only).

GET /analytics/summary?days=7  — privacy-friendly traffic summary
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from src.analytics import tracker
from src.auth.middleware import admin_required

router = APIRouter()


@router.get("/summary")
def analytics_summary(admin=Depends(admin_required),
                      days: int = Query(7, ge=1, le=365),
                      top: int = Query(10, ge=1, le=50)):
    """Aggregate traffic: unique visitors, top paths, top search queries. Admin only."""
    return tracker.summary(days=days, top=top)
