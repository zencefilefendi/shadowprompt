"""
Webhook API routes — v2.0

POST   /webhooks                  — register a webhook
GET    /webhooks                  — list registered webhooks
GET    /webhooks/events           — list valid event types
DELETE /webhooks/{id}             — deactivate a webhook
GET    /webhooks/{id}/deliveries  — recent delivery attempts (with status codes)
POST   /webhooks/{id}/test        — send a one-off test ping to verify the endpoint
"""

from __future__ import annotations

import threading
import time
from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl

from src.webhooks import store
from src.webhooks.store import VALID_EVENTS, Webhook
from src.webhooks.dispatcher import _deliver

router = APIRouter()

EVENT_DESCRIPTIONS = {
    "new_prompt":     "A new prompt file was added to the database",
    "updated_prompt": "An existing prompt changed (a diff was detected)",
    "high_threat":    "A scan result returned HIGH or CRITICAL severity",
}


# ── Request model ─────────────────────────────────────────────────────────────

class WebhookRequest(BaseModel):
    url: HttpUrl = Field(..., description="Endpoint that will receive POSTed events")
    events: list[str] = Field(..., min_length=1,
                              description=f"Subset of: {', '.join(sorted(VALID_EVENTS))}")
    provider_filter: Optional[str] = Field(
        default=None, max_length=40,
        description="Only fire for this provider (e.g. OPENAI). Omit for all.")
    severity_threshold: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="Minimum threat score (0-1) for high_threat events")
    secret: Optional[str] = Field(
        default=None, max_length=200,
        description="If set, deliveries are signed with HMAC-SHA256 "
                    "in the X-SHADOWPROMPT-Signature header")


# ── Event catalogue (for the registration form) ───────────────────────────────

@router.get("/events")
def list_events():
    """List the valid event types a webhook can subscribe to."""
    return {
        "events": [
            {"id": eid, "description": EVENT_DESCRIPTIONS[eid]}
            for eid in sorted(VALID_EVENTS)
        ]
    }


# ── Register ──────────────────────────────────────────────────────────────────

@router.post("/")
def register_webhook(req: WebhookRequest):
    """Register a new webhook subscription."""
    try:
        wh = store.register(
            url=str(req.url),
            events=req.events,
            provider_filter=(req.provider_filter.strip().upper()
                             if req.provider_filter else None),
            severity_threshold=req.severity_threshold,
            secret=(req.secret or None),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _webhook_dict(wh)


# ── List ──────────────────────────────────────────────────────────────────────

@router.get("/")
def list_webhooks():
    """List all active and inactive webhooks (secrets are never exposed)."""
    return {"webhooks": [_webhook_dict(w) for w in store.list_webhooks()]}


# ── Delete ────────────────────────────────────────────────────────────────────

@router.delete("/{webhook_id}")
def delete_webhook(webhook_id: int):
    """Deactivate a webhook. 404 if the id is unknown."""
    if not store.delete(webhook_id):
        raise HTTPException(status_code=404, detail="Webhook not found")
    return {"deleted": True, "id": webhook_id}


# ── Deliveries ────────────────────────────────────────────────────────────────

@router.get("/{webhook_id}/deliveries")
def webhook_deliveries(webhook_id: int, limit: int = Query(20, ge=1, le=100)):
    """Recent delivery attempts for a webhook, newest first."""
    if store.get(webhook_id) is None:
        raise HTTPException(status_code=404, detail="Webhook not found")
    deliveries = store.get_deliveries(webhook_id, limit=limit)
    return {
        "webhook_id": webhook_id,
        "count": len(deliveries),
        "deliveries": [asdict(d) for d in deliveries],
    }


# ── Test ping ─────────────────────────────────────────────────────────────────

@router.post("/{webhook_id}/test")
def test_webhook(webhook_id: int):
    """
    Send a one-off test payload to the webhook URL (fire-and-forget, in a
    background thread). Check GET /webhooks/{id}/deliveries for the result.
    """
    wh = store.get(webhook_id)
    if wh is None:
        raise HTTPException(status_code=404, detail="Webhook not found")
    payload = {
        "event": "test",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "data": {"message": "Test delivery from SHADOWPROMPT.", "webhook_id": webhook_id},
    }
    threading.Thread(target=_deliver, args=(wh, "test", payload), daemon=True).start()
    return {"queued": True, "webhook_id": webhook_id, "url": wh.url}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _webhook_dict(w: Webhook) -> dict:
    return {
        "id": w.id,
        "url": w.url,
        "events": w.events,
        "provider_filter": w.provider_filter,
        "severity_threshold": w.severity_threshold,
        "active": w.active,
        "has_secret": bool(w.secret),
        "created_at": w.created_at,
    }
