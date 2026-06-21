"""
Billing skeleton (v4.0): plans, checkout, stub fulfilment (tier upgrade),
idempotency, and route gating. Uses the default StubProvider — no Stripe needed.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.auth import keys
from src.auth import middleware as mw
from src.billing import service, store


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(keys, "DB_PATH", tmp_path / "auth.db")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "billing.db")
    keys._init_db()
    store._init_db()
    monkeypatch.delenv("SHADOWPROMPT_ENV", raising=False)   # not production → simulate enabled
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)  # force stub provider
    mw.reset_rate_limits()
    yield TestClient(app, raise_server_exceptions=False)
    mw.reset_rate_limits()


# ── Service layer ───────────────────────────────────────────────────────────────

def test_checkout_creates_pending_session(env):
    raw, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/cancel")
    assert out["provider"] == "stub"
    s = store.get(out["session_id"])
    assert s.status == "pending"
    assert s.tier == "research"


def test_fulfill_upgrades_tier(env):
    raw, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/cancel")
    tier = service.fulfill(out["session_id"])
    assert tier == "research"
    assert keys.get_key_by_id(key.id).tier == "research"


def test_fulfill_is_idempotent(env):
    raw, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/cancel")
    assert service.fulfill(out["session_id"]) == "research"
    # Second delivery of the same session must not re-fulfil.
    assert service.fulfill(out["session_id"]) is None


# ── Routes ──────────────────────────────────────────────────────────────────────

def test_plans_endpoint(env):
    r = env.get("/billing/plans")
    assert r.status_code == 200
    body = r.json()
    assert any(p["id"] == "research" for p in body["plans"])
    assert body["provider"] == "stub"


def test_checkout_requires_valid_key(env):
    r = env.post("/billing/checkout", json={"api_key": "sp_nope", "plan": "research"})
    assert r.status_code == 401


def test_checkout_unknown_plan(env):
    raw, key = keys.create_key("buyer", tier="free")
    r = env.post("/billing/checkout", json={"api_key": raw, "plan": "enterprise"})
    assert r.status_code == 404


def test_full_checkout_then_simulate_upgrades(env):
    raw, key = keys.create_key("buyer", tier="free")
    co = env.post("/billing/checkout", json={"api_key": raw, "plan": "research"})
    assert co.status_code == 200
    sid = co.json()["session_id"]
    sim = env.post(f"/billing/simulate/{sid}")
    assert sim.status_code == 200
    assert sim.json()["upgraded_to"] == "research"
    assert keys.verify_key(raw).tier == "research"


def test_simulate_disabled_in_production(env, monkeypatch):
    monkeypatch.setenv("SHADOWPROMPT_ENV", "production")
    raw, key = keys.create_key("buyer", tier="free")
    co = env.post("/billing/checkout", json={"api_key": raw, "plan": "research"})
    sid = co.json()["session_id"]
    assert env.post(f"/billing/simulate/{sid}").status_code == 403


def test_webhook_without_stripe_is_400(env):
    # Stub provider can't verify webhooks → 400 (not a 500).
    r = env.post("/billing/webhook", content=b"{}", headers={"stripe-signature": "x"})
    assert r.status_code == 400


# ── Cancellation / downgrade (v4.3) ─────────────────────────────────────────────

def test_service_cancel_downgrades_to_free(env):
    raw, key = keys.create_key("buyer", tier="research")
    assert service.cancel(key.id) is True
    assert keys.get_key_by_id(key.id).tier == "free"


def test_service_cancel_unknown_key(env):
    assert service.cancel(99999) is False


def test_cancel_endpoint_requires_valid_key(env):
    r = env.post("/billing/cancel", json={"api_key": "sp_nope"})
    assert r.status_code == 401


def test_cancel_endpoint_downgrades(env):
    raw, key = keys.create_key("buyer", tier="research")
    r = env.post("/billing/cancel", json={"api_key": raw})
    assert r.status_code == 200
    assert r.json()["tier"] == "free"
    assert keys.verify_key(raw).tier == "free"


def test_webhook_subscription_deleted_downgrades(env, monkeypatch):
    # Drive the webhook handler with a fake provider that returns a deletion event.
    raw, key = keys.create_key("buyer", tier="research")
    from src.api.routes import billing as billing_route

    class _FakeProvider:
        provider_id = "stripe"
        def parse_webhook(self, payload, sig):
            return {
                "type": "customer.subscription.deleted",
                "data": {"object": {"status": "canceled", "metadata": {"key_id": str(key.id)}}},
            }
    monkeypatch.setattr(billing_route, "get_provider", lambda: _FakeProvider())

    r = env.post("/billing/webhook", content=b"{}", headers={"stripe-signature": "x"})
    assert r.status_code == 200
    assert keys.get_key_by_id(key.id).tier == "free"
