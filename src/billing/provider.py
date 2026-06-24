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
# Optional explicit selection: auto (default) | stripe | iyzico | stub.
ENV_PROVIDER = "SHADOWPROMPT_BILLING_PROVIDER"
ENV_IYZICO_KEY = "IYZICO_API_KEY"
ENV_IYZICO_SECRET = "IYZICO_SECRET"
ENV_IYZICO_BASE = "IYZICO_BASE_URL"  # https://sandbox-api.iyzipay.com | https://api.iyzipay.com


class StubProvider:
    """No external account. Produces a local session a caller can 'simulate'."""

    provider_id = "stub"

    def create_session(self, plan: Plan, key_id: int, success_url: str, cancel_url: str) -> tuple[str, str]:
        session_id = "stub_" + secrets.token_hex(12)
        # The frontend / a manual POST hits /billing/simulate/{id} to complete.
        return session_id, f"/billing/simulate/{session_id}"

    def parse_webhook(self, payload: bytes, signature: str | None) -> dict | None:
        return None  # stub has no real webhooks

    def retrieve(self, token: str) -> dict:
        # Dev/demo: any callback token is treated as a successful payment so the
        # online-card flow can be exercised end-to-end without a live processor.
        return {"status": "success", "paymentStatus": "SUCCESS", "token": token}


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


class IyzicoProvider:
    """
    Turkish virtual-POS (sanal POS) card payments via iyzico.

    This is the **ready-to-activate** online rail for the local market: set
    ``SHADOWPROMPT_BILLING_PROVIDER=iyzico`` plus ``IYZICO_API_KEY`` /
    ``IYZICO_SECRET`` (and install the optional ``iyzipay`` SDK) and the
    checkout flow initialises an iyzico Checkout Form, returning its hosted
    payment-page URL — exactly the (session_id, url) shape the rest of the
    billing service already consumes. Until configured it raises a clear error
    and ``get_provider`` falls back, so nothing breaks before credentials exist.
    """

    provider_id = "iyzico"

    def __init__(self, api_key: str, secret: str, base_url: str):
        self._api_key = api_key
        self._secret = secret
        self._base_url = base_url

    def _options(self):
        import iyzipay  # optional dependency
        return {"api_key": self._api_key, "secret_key": self._secret, "base_url": self._base_url}

    def create_session(self, plan: Plan, key_id: int, success_url: str, cancel_url: str) -> tuple[str, str]:
        import iyzipay  # optional dependency
        conversation_id = f"sp-{key_id}-{secrets.token_hex(4)}"
        request = {
            "locale": "tr",
            "conversationId": conversation_id,
            "price": str(plan.price_try),
            "paidPrice": str(plan.price_try),
            "currency": "TRY",
            "basketId": f"sp-{plan.id}",
            "paymentGroup": "SUBSCRIPTION",
            "callbackUrl": success_url,
            "buyer": {"id": str(key_id), "name": "SHADOWPROMPT", "surname": "User",
                      "identityNumber": "11111111111", "email": "user@example.com",
                      "registrationAddress": "-", "city": "Istanbul", "country": "Turkey"},
            "basketItems": [{
                "id": plan.id, "name": plan.label, "category1": "Subscription",
                "itemType": "VIRTUAL", "price": str(plan.price_try),
            }],
        }
        form = iyzipay.CheckoutFormInitialize().create(request, self._options())
        import json as _json
        result = _json.loads(form.read().decode("utf-8"))
        if result.get("status") != "success":
            raise ValueError(f"iyzico error: {result.get('errorMessage', 'unknown')}")
        return result["token"], result["paymentPageUrl"]

    def parse_webhook(self, payload: bytes, signature: str | None) -> dict | None:
        # iyzico uses a synchronous callback (token retrieve), not signed
        # webhooks — fulfilment is wired via the /billing/iyzico/callback route.
        return None

    def retrieve(self, token: str) -> dict:
        """Verify a completed Checkout Form payment by its token."""
        import iyzipay  # optional dependency
        import json as _json
        req = {"locale": "tr", "token": token}
        res = iyzipay.CheckoutForm().retrieve(req, self._options())
        result = _json.loads(res.read().decode("utf-8"))
        # Normalise to the shape confirm_online_payment expects.
        return {"status": result.get("status"), "paymentStatus": result.get("paymentStatus"),
                "token": token, "raw": result}


def _make_iyzico():
    api_key = os.environ.get(ENV_IYZICO_KEY)
    secret = os.environ.get(ENV_IYZICO_SECRET)
    base = os.environ.get(ENV_IYZICO_BASE, "https://sandbox-api.iyzipay.com")
    if not (api_key and secret):
        raise ValueError("IYZICO_API_KEY / IYZICO_SECRET not set")
    import iyzipay  # noqa: F401 — fail fast if SDK missing
    return IyzicoProvider(api_key, secret, base)


def get_provider():
    """
    Return the active online-payment provider.

    Selection (``SHADOWPROMPT_BILLING_PROVIDER``): ``stripe`` / ``iyzico`` force
    that backend; ``stub`` forces the no-account dev stub; ``auto`` (default)
    picks Stripe when ``STRIPE_SECRET_KEY`` is set, otherwise the stub. Any
    misconfiguration degrades gracefully to the stub — the upgrade flow (and the
    parallel bank-transfer rail) keep working.
    """
    choice = os.environ.get(ENV_PROVIDER, "auto").lower()

    if choice == "stub":
        return StubProvider()

    if choice == "iyzico":
        try:
            return _make_iyzico()
        except Exception as e:
            _log.warning("billing_fallback", extra={"requested": "iyzico", "reason": str(e)})
            return StubProvider()

    key = os.environ.get(ENV_STRIPE_KEY)
    if choice == "stripe" or (choice == "auto" and key):
        if key:
            try:
                import stripe  # noqa: F401
                return StripeProvider(key)
            except Exception as e:
                _log.warning("billing_fallback", extra={"requested": "stripe", "reason": str(e)})
    return StubProvider()
