"""
Billing orchestration: turn a (key, plan) into a checkout session, and fulfil a
paid session by upgrading the key's tier.

Fulfilment is idempotent — `store.mark_paid` only returns a session on the
pending→paid transition, so a webhook delivered twice upgrades the key once.
"""

from __future__ import annotations

from typing import Optional

from src.auth import keys
from src.billing import store
from src.billing.plans import Plan
from src.billing.provider import get_provider


def create_checkout(key_id: int, plan: Plan, success_url: str, cancel_url: str) -> dict:
    provider = get_provider()
    session_id, url = provider.create_session(plan, key_id, success_url, cancel_url)
    store.create(session_id, key_id, plan.id, plan.tier, provider.provider_id)
    return {"session_id": session_id, "url": url, "provider": provider.provider_id}


def fulfill(session_id: str) -> Optional[str]:
    """
    Mark a session paid and upgrade the key's tier. Returns the granted tier on
    the first fulfilment, or None if the session is unknown or already fulfilled.
    """
    session = store.mark_paid(session_id)
    if session is None:
        return None
    keys.set_tier(session.key_id, session.tier)
    return session.tier


DEFAULT_TIER = "free"


def cancel(key_id: int) -> bool:
    """
    Downgrade a key to the free tier (subscription cancelled / expired). Returns
    True if the key existed. Idempotent — cancelling an already-free key is a
    no-op success.
    """
    if keys.get_key_by_id(key_id) is None:
        return False
    keys.set_tier(key_id, DEFAULT_TIER)
    return True
