"""
Billing orchestration: turn a (key, plan) into a checkout session, and fulfil a
paid session by upgrading the key's tier.

Fulfilment is idempotent — `store.mark_paid` only returns a session on the
pending→paid transition, so a webhook delivered twice upgrades the key once.
"""

from __future__ import annotations

from typing import Optional

from src.auth import keys
from src.billing import bank_store, bank_transfer, store
from src.billing.plans import Plan, PLANS
from src.billing.provider import get_provider


def create_checkout(key_id: int, plan: Plan, success_url: str, cancel_url: str,
                    email: Optional[str] = None) -> dict:
    provider = get_provider()
    session_id, url = provider.create_session(plan, key_id, success_url, cancel_url)
    store.create(session_id, key_id, plan.id, plan.tier, provider.provider_id, email=email)
    return {"session_id": session_id, "url": url, "provider": provider.provider_id}


def fulfill(session_id: str) -> Optional[str]:
    """
    Mark a session paid and upgrade the key's tier. Returns the granted tier on
    the first fulfilment, or None if the session is unknown or already fulfilled.
    Sends a receipt email when the session carries one (best-effort).
    """
    session = store.mark_paid(session_id)
    if session is None:
        return None
    keys.set_tier(session.key_id, session.tier)
    if session.email:
        _send_receipt(session)
    return session.tier


def _send_receipt(session) -> None:
    try:
        from src.email import provider as mail
        from src.email.templates import payment_receipt
        key = keys.get_key_by_id(session.key_id)
        plan = PLANS.get(session.plan)
        name = key.name if key else "there"
        amount = plan.price_usd if plan else 0
        label = plan.label if plan else session.plan
        subject, body = payment_receipt(name, label, session.tier, amount)
        mail.send(session.email, subject, body)
    except Exception:
        pass


# ── Bank transfer (havale / EFT) ─────────────────────────────────────────────
# A zero-account rail: create a pending order with a reference the buyer quotes
# in their transfer, then an admin confirms receipt → the key is upgraded. The
# confirm step is idempotent (only pending→confirmed upgrades), mirroring the
# checkout fulfilment guarantee.


def create_bank_order(key_id: int, plan: Plan, email: Optional[str] = None) -> dict:
    details = bank_transfer.bank_details()
    reference = bank_transfer.new_reference()
    order = bank_store.create(
        reference, key_id, plan.id, plan.tier,
        amount=plan.price_try, currency=details["currency"], email=email,
    )
    return {
        "reference": order.reference,
        "status": order.status,
        "plan": order.plan,
        "tier": order.tier,
        "amount": order.amount,
        "currency": order.currency,
        "bank": details,
    }


def confirm_bank_order(reference: str) -> Optional[str]:
    """Admin confirms receipt → upgrade the key. Returns the granted tier on the
    first confirmation, else None (unknown or already resolved)."""
    order = bank_store.mark_confirmed(reference)
    if order is None:
        return None
    keys.set_tier(order.key_id, order.tier)
    if order.email:
        _send_bank_receipt(order)
    return order.tier


def reject_bank_order(reference: str) -> bool:
    """Admin rejects an order (no payment received). Idempotent."""
    return bank_store.mark_rejected(reference) is not None


def _send_bank_receipt(order) -> None:
    try:
        from src.email import provider as mail
        from src.email.templates import payment_receipt
        key = keys.get_key_by_id(order.key_id)
        plan = PLANS.get(order.plan)
        name = key.name if key else "there"
        label = plan.label if plan else order.plan
        subject, body = payment_receipt(name, label, order.tier, order.amount)
        mail.send(order.email, subject, body)
    except Exception:
        pass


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
