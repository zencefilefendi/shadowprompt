"""
Auth API routes — v2.0

POST   /auth/register      — create a new API key (the secret is returned ONCE)
GET    /auth/keys          — list all keys (metadata only, never the secret)
DELETE /auth/keys/{id}     — revoke a key
GET    /auth/usage         — usage summary for the calling key (requires key)
GET    /auth/tiers         — available tiers and their rate limits
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from src.auth import audit
from src.auth import keys as keystore
from src.auth.keys import ApiKey, TIERS
from src.auth.middleware import admin_required, auth_required, check_rate

router = APIRouter()

# Abuse guard: anonymous self-serve registration is capped per source IP so a
# bot cannot mint unlimited keys. Shared across workers when Redis is configured.
REGISTER_LIMIT = 5
REGISTER_WINDOW = 3600  # 1 hour


# ── Request models ────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=60,
                      description="A human-readable label for this key")
    tier: str = Field(default="free",
                      description=f"One of: {', '.join(TIERS)}")
    ttl_days: Optional[int] = Field(
        default=None, ge=1, le=3650,
        description="Optional expiry in days. Omit for a non-expiring key.")


# ── Tiers (for the registration form) ─────────────────────────────────────────

@router.get("/tiers")
def list_tiers():
    """List available tiers and their per-minute rate limits."""
    return {
        "tiers": [
            {"id": tid, "label": info["label"], "rpm": info["rpm"]}
            for tid, info in TIERS.items()
        ]
    }


# ── Register ──────────────────────────────────────────────────────────────────

@router.post("/register")
def register_key(req: RegisterRequest, request: Request):
    """
    Create a new API key. The raw secret is returned **only once** in this
    response — it is stored as a SHA-256 hash and can never be retrieved again.

    Self-serve registration is abuse-limited per source IP.
    """
    ip = request.client.host if request.client else "unknown"
    if not check_rate(f"register:{ip}", REGISTER_LIMIT, REGISTER_WINDOW):
        raise HTTPException(
            status_code=429,
            detail=f"Registration limit reached ({REGISTER_LIMIT}/hour). Try again later.",
            headers={"Retry-After": str(REGISTER_WINDOW)},
        )
    try:
        raw, key = keystore.create_key(
            name=req.name.strip(), tier=req.tier, ttl_days=req.ttl_days
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "key": raw,
        "warning": "Save this key now — it will never be shown again.",
        **_key_dict(key),
    }


# ── List keys (admin) ─────────────────────────────────────────────────────────

@router.get("/keys")
def list_keys(admin=Depends(admin_required)):
    """List all API keys (prefixes only — secrets are never exposed). Admin only."""
    return {"keys": [_key_dict(k) for k in keystore.list_keys()]}


# ── Revoke (admin) ────────────────────────────────────────────────────────────

@router.post("/keys/{key_id}/rotate")
def rotate_key(key_id: int, request: Request, admin=Depends(admin_required)):
    """
    Issue a fresh secret for an existing key (preserving id/name/tier/usage),
    invalidating the old secret. The new secret is shown only once. Admin only.
    """
    result = keystore.rotate_key(key_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Key not found")
    raw, key = result
    audit.record(
        principal=audit.principal_label(admin),
        action="rotate_key",
        target=f"key:{key_id}",
        ip=request.client.host if request.client else None,
    )
    return {
        "key": raw,
        "warning": "Save this key now — the old secret is no longer valid.",
        **_key_dict(key),
    }


@router.delete("/keys/{key_id}")
def revoke_key(key_id: int, request: Request, admin=Depends(admin_required)):
    """Revoke (deactivate) a key. Idempotent-ish: 404 if the id is unknown. Admin only."""
    if not keystore.revoke_key(key_id):
        raise HTTPException(status_code=404, detail="Key not found")
    audit.record(
        principal=audit.principal_label(admin),
        action="revoke_key",
        target=f"key:{key_id}",
        ip=request.client.host if request.client else None,
    )
    return {"revoked": True, "id": key_id}


# ── Audit log (admin) ─────────────────────────────────────────────────────────

@router.get("/audit")
def audit_log(admin=Depends(admin_required), limit: int = 50):
    """Recent privileged actions, newest first. Admin only."""
    limit = max(1, min(limit, 200))
    return {
        "entries": [
            {
                "id": e.id, "ts": e.ts, "principal": e.principal,
                "action": e.action, "target": e.target,
                "detail": e.detail, "ip": e.ip,
            }
            for e in audit.recent(limit=limit)
        ]
    }


# ── Usage ─────────────────────────────────────────────────────────────────────

@router.get("/usage")
def usage(key: ApiKey = Depends(auth_required)):
    """
    Usage summary for the calling key. Requires the X-SHADOWPROMPT-KEY header.
    Counts against the caller's own rate limit.
    """
    current = keystore.usage_stats(key.id, window_seconds=60)
    summary = keystore.key_usage_summary(key.id)
    return {
        "key": _key_dict(key),
        "current_minute": current,
        "rpm_limit": key.rpm,
        "remaining": max(0, key.rpm - current),
        **summary,
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _key_dict(k: ApiKey) -> dict:
    return {
        "id": k.id,
        "name": k.name,
        "key_prefix": k.key_prefix,
        "tier": k.tier,
        "rpm": k.rpm,
        "active": k.active,
        "is_admin": k.is_admin,
        "expires_at": k.expires_at,
        "created_at": k.created_at,
        "last_used": k.last_used,
    }
