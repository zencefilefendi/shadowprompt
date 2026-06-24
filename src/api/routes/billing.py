"""
Billing API routes — v4.0

GET  /billing/plans                  — purchasable plans
POST /billing/checkout               — start a checkout for an API key (rate-limited)
POST /billing/simulate/{session_id}  — DEV ONLY: complete a stub checkout
POST /billing/webhook                — Stripe payment webhook (fulfils upgrades)
"""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from src.auth import keys as keystore
from src.auth.middleware import admin_required, check_rate
from src.billing import bank_store, bank_transfer
from src.billing import plans as plan_catalog
from src.billing import service
from src.billing.provider import get_provider

router = APIRouter()

CHECKOUT_LIMIT = 10
CHECKOUT_WINDOW = 3600


def _is_production() -> bool:
    return os.environ.get("SHADOWPROMPT_ENV", "").lower() == "production"


class CheckoutRequest(BaseModel):
    api_key: str = Field(..., description="The API key (sp_…) to upgrade")
    plan: str = Field(..., description="Plan id, e.g. 'research'")
    success_url: str = Field(default="/developers")
    cancel_url: str = Field(default="/developers")
    email: str | None = Field(default=None, max_length=200,
                              description="Optional — receive a receipt here")


class CancelRequest(BaseModel):
    api_key: str = Field(..., description="The API key (sp_…) to downgrade to free")


@router.get("/plans")
def list_plans():
    """Public catalogue of purchasable plans + available payment methods."""
    return {
        "plans": [
            {"id": p.id, "label": p.label, "tier": p.tier,
             "price_usd": p.price_usd, "price_try": p.price_try, "rpm": p.rpm}
            for p in plan_catalog.PLANS.values()
        ],
        "provider": get_provider().provider_id,
        # Bank transfer is always available; card is the online provider path.
        "payment_methods": ["bank_transfer", "card"],
    }


@router.post("/checkout")
def checkout(req: CheckoutRequest, request: Request):
    """Start a checkout session to upgrade the given key to a plan's tier."""
    ip = request.client.host if request.client else "unknown"
    if not check_rate(f"checkout:{ip}", CHECKOUT_LIMIT, CHECKOUT_WINDOW):
        raise HTTPException(status_code=429, detail="Too many checkout attempts. Try later.")

    key = keystore.verify_key(req.api_key)
    if key is None:
        raise HTTPException(status_code=401, detail="Invalid or expired API key.")
    plan = plan_catalog.get_plan(req.plan)
    if plan is None:
        raise HTTPException(status_code=404, detail=f"Unknown plan '{req.plan}'.")

    try:
        result = service.create_checkout(
            key.id, plan, req.success_url, req.cancel_url, email=req.email
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@router.post("/cancel")
def cancel_subscription(req: CancelRequest, request: Request):
    """
    Cancel a subscription — downgrade the key to the free tier. The key keeps
    working at free limits. (For real Stripe subscriptions, also cancel in the
    Stripe dashboard / via the customer portal; this reflects the downgrade
    locally and is the authoritative gate for API access.)
    """
    ip = request.client.host if request.client else "unknown"
    if not check_rate(f"cancel:{ip}", CHECKOUT_LIMIT, CHECKOUT_WINDOW):
        raise HTTPException(status_code=429, detail="Too many requests. Try later.")
    key = keystore.verify_key(req.api_key)
    if key is None:
        raise HTTPException(status_code=401, detail="Invalid or expired API key.")
    service.cancel(key.id)
    return {"status": "cancelled", "tier": "free"}


# ── Bank transfer (havale / EFT) ─────────────────────────────────────────────


class BankTransferRequest(BaseModel):
    api_key: str = Field(..., description="The API key (sp_…) to upgrade")
    plan: str = Field(..., description="Plan id, e.g. 'research'")
    email: str | None = Field(default=None, max_length=200,
                              description="Optional — receive a receipt here")


@router.post("/bank-transfer")
def create_bank_transfer(req: BankTransferRequest, request: Request):
    """
    Start a manual bank-transfer (havale/EFT) order. Returns the seller's bank
    details and a unique reference the buyer writes in their transfer note. An
    admin confirms receipt to upgrade the key — no payment processor needed.
    """
    ip = request.client.host if request.client else "unknown"
    if not check_rate(f"bank:{ip}", CHECKOUT_LIMIT, CHECKOUT_WINDOW):
        raise HTTPException(status_code=429, detail="Too many requests. Try later.")

    key = keystore.verify_key(req.api_key)
    if key is None:
        raise HTTPException(status_code=401, detail="Invalid or expired API key.")
    plan = plan_catalog.get_plan(req.plan)
    if plan is None:
        raise HTTPException(status_code=404, detail=f"Unknown plan '{req.plan}'.")
    return service.create_bank_order(key.id, plan, email=req.email)


@router.get("/bank-transfer/{reference}")
def bank_transfer_status(reference: str):
    """Check an order's status by its reference (the reference is the secret)."""
    order = bank_store.get(reference)
    if order is None:
        raise HTTPException(status_code=404, detail="Unknown reference.")
    return {
        "reference": order.reference, "status": order.status,
        "plan": order.plan, "tier": order.tier,
        "amount": order.amount, "currency": order.currency,
    }


@router.get("/bank-transfer", dependencies=[Depends(admin_required)])
def list_bank_transfers():
    """Admin: list pending bank-transfer orders awaiting confirmation."""
    orders = bank_store.list_pending()
    return {
        "count": len(orders),
        "orders": [
            {"reference": o.reference, "key_id": o.key_id, "plan": o.plan,
             "tier": o.tier, "amount": o.amount, "currency": o.currency,
             "email": o.email, "created_at": o.created_at}
            for o in orders
        ],
    }


@router.post("/bank-transfer/{reference}/confirm", dependencies=[Depends(admin_required)])
def confirm_bank_transfer(reference: str):
    """Admin: confirm receipt of a transfer → upgrade the key. Idempotent."""
    tier = service.confirm_bank_order(reference)
    if tier is None:
        raise HTTPException(status_code=404, detail="Unknown or already-resolved reference.")
    return {"reference": reference, "status": "confirmed", "upgraded_to": tier}


@router.post("/bank-transfer/{reference}/reject", dependencies=[Depends(admin_required)])
def reject_bank_transfer(reference: str):
    """Admin: reject an order (no payment received). Idempotent."""
    if not service.reject_bank_order(reference):
        raise HTTPException(status_code=404, detail="Unknown or already-resolved reference.")
    return {"reference": reference, "status": "rejected"}


class MyOrdersRequest(BaseModel):
    api_key: str = Field(..., description="The API key (sp_…) to list orders for")


@router.post("/my-orders")
def my_orders(req: MyOrdersRequest):
    """A key holder's own bank-transfer orders (so the account page can show
    pending payments). Authenticated by the key itself, not admin."""
    key = keystore.verify_key(req.api_key)
    if key is None:
        raise HTTPException(status_code=401, detail="Invalid or expired API key.")
    return {"orders": service.my_bank_orders(key.id)}


# ── Online card / virtual POS callback (iyzico) ──────────────────────────────


@router.api_route("/iyzico/callback", methods=["GET", "POST"])
async def iyzico_callback(request: Request):
    """
    iyzico Checkout Form callback. iyzico POSTs a `token` here after the buyer
    pays; we verify it with the provider and fulfil the matching session
    (idempotently). Set the checkout's success_url to this endpoint to activate.
    """
    token = request.query_params.get("token")
    if not token:
        # iyzico POSTs application/x-www-form-urlencoded; parse the raw body so we
        # don't depend on python-multipart being installed.
        raw = await request.body()
        if raw:
            from urllib.parse import parse_qs
            parsed = parse_qs(raw.decode("utf-8", "ignore"))
            values = parsed.get("token")
            token = values[0] if values else None
    if not token:
        raise HTTPException(status_code=400, detail="Missing payment token.")
    tier = service.confirm_online_payment(token)
    return {"token": token, "fulfilled": tier is not None, "tier": tier}


@router.post("/simulate/{session_id}")
def simulate(session_id: str):
    """
    DEV ONLY: complete a stub checkout (no real payment). Disabled in production.
    Lets the upgrade flow be demoed without a payment provider.
    """
    if _is_production():
        raise HTTPException(status_code=403, detail="Simulation disabled in production.")
    tier = service.fulfill(session_id)
    if tier is None:
        raise HTTPException(status_code=404, detail="Unknown or already-fulfilled session.")
    return {"session_id": session_id, "status": "paid", "upgraded_to": tier}


@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Stripe webhook receiver. Fulfils the upgrade on checkout.session.completed."""
    provider = get_provider()
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    try:
        event = provider.parse_webhook(payload, sig)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")
    if not event:
        raise HTTPException(status_code=400, detail="Webhook not verifiable (provider not configured).")

    etype = event.get("type")
    obj = event.get("data", {}).get("object", {})

    if etype == "checkout.session.completed":
        session_id = obj.get("id")
        if session_id:
            service.fulfill(session_id)
    elif etype in ("customer.subscription.deleted",
                   "customer.subscription.updated"):
        # Downgrade on cancellation / past_due. key_id rides on the
        # subscription metadata we set at checkout.
        status = obj.get("status")
        if etype == "customer.subscription.deleted" or status in ("canceled", "unpaid"):
            key_id = (obj.get("metadata") or {}).get("key_id")
            if key_id:
                try:
                    service.cancel(int(key_id))
                except (ValueError, TypeError):
                    pass
    return {"received": True}
