"""
Pluggable billing provider.

Default is a `StubProvider` that requires no external account — checkout returns
a local simulate URL so the whole upgrade flow works in dev/demo. When
`STRIPE_SECRET_KEY` is set and the `stripe` package is installed, `get_provider`
returns a real `StripeProvider`. Same pattern as the embedder and rate-limit
backends: optional dependency, graceful default.
"""

from __future__ import annotations

import os
import secrets

from src.billing.plans import Plan, stripe_price_id
from src.observability.logging import get_logger

_log = get_logger("shadowprompt.billing")

ENV_STRIPE_KEY = "STRIPE_SECRET_KEY"
ENV_WEBHOOK_SECRET = "STRIPE_WEBHOOK_SECRET"


class StubProvider:
    """No external account. Produces a local session a caller can 'simulate'."""

    provider_id = "stub"

    def create_session(self, plan: Plan, key_id: int, success_url: str, cancel_url: str) -> tuple[str, str]:
        session_id = "stub_" + secrets.token_hex(12)
        # The frontend / a manual POST hits /billing/simulate/{id} to complete.
        return session_id, f"/billing/simulate/{session_id}"

    def parse_webhook(self, payload: bytes, signature: str | None) -> dict | None:
        return None  # stub has no real webhooks


class StripeProvider:
    """Real Stripe Checkout. Lazily imports stripe."""

    provider_id = "stripe"

    def __init__(self, api_key: str):
        import stripe  # optional dependency
        stripe.api_key = api_key
        self._stripe = stripe

    def create_session(self, plan: Plan, key_id: int, success_url: str, cancel_url: str) -> tuple[str, str]:
        price = stripe_price_id(plan)
        if not price:
            raise ValueError(f"Missing Stripe price id ({plan.stripe_price_env}).")
        session = self._stripe.checkout.Session.create(
            mode="subscription",
            line_items=[{"price": price, "quantity": 1}],
            success_url=success_url,
            cancel_url=cancel_url,
            client_reference_id=str(key_id),
            metadata={"key_id": str(key_id), "plan": plan.id},
            # Propagate key_id onto the subscription so cancellation webhooks
            # (customer.subscription.deleted) can map back to the key.
            subscription_data={"metadata": {"key_id": str(key_id), "plan": plan.id}},
        )
        return session["id"], session["url"]

    def parse_webhook(self, payload: bytes, signature: str | None) -> dict | None:
        secret = os.environ.get(ENV_WEBHOOK_SECRET)
        if not secret or not signature:
            return None
        event = self._stripe.Webhook.construct_event(payload, signature, secret)
        return dict(event)


def get_provider():
    """Return the active billing provider (Stripe when configured, else stub)."""
    key = os.environ.get(ENV_STRIPE_KEY)
    if key:
        try:
            import stripe  # noqa: F401
            return StripeProvider(key)
        except Exception as e:
            _log.warning("billing_fallback", extra={"requested": "stripe", "reason": str(e)})
    return StubProvider()
