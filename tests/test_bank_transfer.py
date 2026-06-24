"""
Bank-transfer (havale/EFT) payment rail (v6.7) + virtual-POS provider selection.

The bank rail needs no payment processor: create a pending order, an admin
confirms receipt, the key is upgraded — idempotently. The provider selection
covers the ready-to-activate iyzico (sanal POS) seam without a live account.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.auth import keys
from src.auth import middleware as mw
from src.billing import bank_store, service, store

ADMIN = "test-admin-token"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(keys, "DB_PATH", tmp_path / "auth.db")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "billing.db")
    monkeypatch.setattr(bank_store, "DB_PATH", tmp_path / "billing.db")
    keys._init_db()
    store._init_db()
    bank_store._init_db()
    monkeypatch.setenv("SHADOWPROMPT_ADMIN_TOKEN", ADMIN)
    monkeypatch.delenv("SHADOWPROMPT_ENV", raising=False)
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    monkeypatch.delenv("SHADOWPROMPT_BILLING_PROVIDER", raising=False)
    mw.reset_rate_limits()
    yield TestClient(app, raise_server_exceptions=False)
    mw.reset_rate_limits()


# ── Service layer ───────────────────────────────────────────────────────────────

def test_create_bank_order_is_pending(env):
    _, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_bank_order(key.id, PLANS["research"], email="b@x.io")
    assert out["status"] == "pending"
    assert out["currency"] == "TRY"
    assert out["amount"] == PLANS["research"].price_try
    assert out["reference"].startswith("SP-")
    assert "iban" in out["bank"]


def test_confirm_upgrades_tier(env):
    _, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    ref = service.create_bank_order(key.id, PLANS["research"])["reference"]
    assert service.confirm_bank_order(ref) == "research"
    assert keys.get_key_by_id(key.id).tier == "research"


def test_confirm_is_idempotent(env):
    _, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    ref = service.create_bank_order(key.id, PLANS["research"])["reference"]
    assert service.confirm_bank_order(ref) == "research"
    assert service.confirm_bank_order(ref) is None  # already resolved


def test_reject_blocks_later_confirm(env):
    _, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    ref = service.create_bank_order(key.id, PLANS["research"])["reference"]
    assert service.reject_bank_order(ref) is True
    assert service.confirm_bank_order(ref) is None
    assert keys.get_key_by_id(key.id).tier == "free"


# ── Routes ──────────────────────────────────────────────────────────────────────

def test_bank_transfer_endpoint_creates_order(env):
    raw, _ = keys.create_key("buyer", tier="free")
    r = env.post("/billing/bank-transfer", json={"api_key": raw, "plan": "research"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "pending"
    assert body["bank"]["iban"]


def test_status_endpoint(env):
    raw, _ = keys.create_key("buyer", tier="free")
    ref = env.post("/billing/bank-transfer", json={"api_key": raw, "plan": "research"}).json()["reference"]
    r = env.get(f"/billing/bank-transfer/{ref}")
    assert r.status_code == 200 and r.json()["status"] == "pending"


def test_confirm_requires_admin(env):
    raw, _ = keys.create_key("buyer", tier="free")
    ref = env.post("/billing/bank-transfer", json={"api_key": raw, "plan": "research"}).json()["reference"]
    # No admin credential → 401.
    assert env.post(f"/billing/bank-transfer/{ref}/confirm").status_code == 401
    # With admin token → upgrades.
    r = env.post(f"/billing/bank-transfer/{ref}/confirm", headers={"X-SHADOWPROMPT-KEY": ADMIN})
    assert r.status_code == 200 and r.json()["upgraded_to"] == "research"


def test_admin_list_pending(env):
    raw, _ = keys.create_key("buyer", tier="free")
    env.post("/billing/bank-transfer", json={"api_key": raw, "plan": "research"})
    r = env.get("/billing/bank-transfer", headers={"X-SHADOWPROMPT-KEY": ADMIN})
    assert r.status_code == 200 and r.json()["count"] == 1


def test_plans_expose_payment_methods_and_try_price(env):
    r = env.get("/billing/plans")
    body = r.json()
    assert "bank_transfer" in body["payment_methods"]
    assert body["plans"][0]["price_try"] > 0


# ── Provider selection (virtual POS seam) ────────────────────────────────────────

def test_provider_defaults_to_stub_without_credentials(monkeypatch):
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    monkeypatch.delenv("SHADOWPROMPT_BILLING_PROVIDER", raising=False)
    from src.billing.provider import get_provider
    assert get_provider().provider_id == "stub"


def test_iyzico_selection_falls_back_when_unconfigured(monkeypatch):
    monkeypatch.setenv("SHADOWPROMPT_BILLING_PROVIDER", "iyzico")
    monkeypatch.delenv("IYZICO_API_KEY", raising=False)
    monkeypatch.delenv("IYZICO_SECRET", raising=False)
    from src.billing.provider import get_provider
    # No creds → graceful fallback to stub, never crashes.
    assert get_provider().provider_id == "stub"


# ── Online payment callback + my-orders + receipt currency (v6.8) ────────────────

def test_confirm_online_payment_fulfils_via_stub(env):
    """Stub provider's retrieve reports success → the session is fulfilled."""
    _, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/cancel")
    tier = service.confirm_online_payment(out["session_id"])
    assert tier == "research"
    assert keys.get_key_by_id(key.id).tier == "research"
    # Idempotent — a replayed callback does not upgrade twice.
    assert service.confirm_online_payment(out["session_id"]) is None


def test_iyzico_callback_route(env):
    _, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    out = service.create_checkout(key.id, PLANS["research"], "/ok", "/cancel")
    r = env.post("/billing/iyzico/callback", data={"token": out["session_id"]})
    assert r.status_code == 200
    body = r.json()
    assert body["fulfilled"] is True and body["tier"] == "research"


def test_iyzico_callback_requires_token(env):
    assert env.post("/billing/iyzico/callback").status_code == 400


def test_my_orders_lists_only_own(env):
    raw, key = keys.create_key("buyer", tier="free")
    from src.billing.plans import PLANS
    service.create_bank_order(key.id, PLANS["research"])
    r = env.post("/billing/my-orders", json={"api_key": raw})
    assert r.status_code == 200
    orders = r.json()["orders"]
    assert len(orders) == 1 and orders[0]["status"] == "pending"


def test_receipt_currency_rendering():
    from src.email.templates import payment_receipt
    _, usd = payment_receipt("A", "Research", "research", 29, currency="USD")
    _, tryl = payment_receipt("A", "Research", "research", 999, currency="TRY")
    assert "$29" in usd
    assert "999 TRY" in tryl
