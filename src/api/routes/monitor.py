"""
Monitor API routes.

GET /monitor/status  — per-provider scraper status + recent run summary
GET /monitor/history — last N days of detected changes
GET /feed.xml        — Atom RSS feed of changes
"""

from fastapi import APIRouter, Query
from fastapi.responses import Response

from src.monitor.runner import MonitorDB
from src.monitor.notifiers import RSSFeedBuilder

router = APIRouter()

_db = MonitorDB()


@router.get("/status")
def monitor_status():
    """
    Returns:
    - recent_runs: last 10 monitor runs (timestamps, counts)
    - scraper_status: per-provider last change + run time
    """
    return {
        "recent_runs": _db.recent_runs(limit=10),
        "scraper_status": _db.scraper_status(),
    }


@router.get("/history")
def monitor_history(days: int = Query(default=30, ge=1, le=365)):
    """Returns detected changes from the last `days` days."""
    changes = _db.recent_changes(days=days)
    return {"days": days, "count": len(changes), "changes": changes}


@router.get("/feed.xml", include_in_schema=False)
def rss_feed():
    """Atom 1.0 RSS feed — last 50 changes."""
    changes = _db.recent_changes(days=365)
    builder = RSSFeedBuilder()
    xml = builder.build(changes)
    return Response(content=xml, media_type="application/atom+xml; charset=utf-8")
