"""
API-key lifecycle hardening (v3.3): expiry (TTL), rotation, and abuse-limited
self-serve registration.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.auth import audit, keys
from src.auth import middleware as mw

ADMIN_TOKEN = "lifecycle-admin-token"


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(keys, "DB_PATH", tmp_path / "auth.db")
    keys._init_db()
    return tmp_path


# ── Store-level: expiry ─────────────────────────────────────────────────────────

def test_create_with_ttl_sets_expiry(temp_db):
    _raw, key = keys.create_key("temp", tier="free", ttl_days=30)
    assert key.expires_at is not None


def test_no_ttl_never_expires(temp_db):
    _raw, key = keys.create_key("forever")
    assert key.expires_at is None


def test_ttl_must_be_positive(temp_db):
    with pytest.raises(ValueError):
        keys.create_key("bad", ttl_days=0)


def test_expired_key_does_not_verify(temp_db):
    raw, key = keys.create_key("soon", ttl_days=1)
    assert keys.verify_key(raw) is not None
    # Force expiry into the past.
    with keys._connect() as conn:
        conn.execute("UPDATE api_keys SET expires_at=datetime('now','-1 day') WHERE id=?", (key.id,))
    assert keys.verify_key(raw) is None


# ── Store-level: rotation ───────────────────────────────────────────────────────

def test_rotate_invalidates_old_secret(temp_db):
    old_raw, key = keys.create_key("rotate-me", tier="research")
    result = keys.rotate_key(key.id)
    assert result is not None
    new_raw, rotated = result
    assert new_raw != old_raw
    assert rotated.id == key.id            # same record
    assert rotated.tier == "research"      # tier preserved
    assert keys.verify_key(old_raw) is None
    assert keys.verify_key(new_raw) is not None


def test_rotate_unknown_returns_none(temp_db):
    assert keys.rotate_key(99999) is None


# ── Route-level ─────────────────────────────────────────────────────────────────

@pytest.fixture
def client_env(tmp_path, monkeypatch):
    db = tmp_path / "auth.db"
    monkeypatch.setattr(keys, "DB_PATH", db)
    monkeypatch.setattr(audit, "DB_PATH", db)
    keys._init_db()
    audit._init_db()
    monkeypatch.setenv(mw.ADMIN_TOKEN_ENV, ADMIN_TOKEN)
    mw.reset_rate_limits()
    yield TestClient(app, raise_server_exceptions=False)
    mw.reset_rate_limits()


def test_register_is_abuse_limited(client_env):
    # Up to REGISTER_LIMIT registrations succeed, the next is 429.
    from src.api.routes.auth import REGISTER_LIMIT
    for i in range(REGISTER_LIMIT):
        r = client_env.post("/auth/register", json={"name": f"k{i}", "tier": "free"})
        assert r.status_code == 200, r.text
    blocked = client_env.post("/auth/register", json={"name": "over", "tier": "free"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_register_with_ttl(client_env):
    r = client_env.post("/auth/register", json={"name": "temp", "tier": "free", "ttl_days": 7})
    assert r.status_code == 200
    assert r.json()["expires_at"] is not None


def test_rotate_endpoint_requires_admin(client_env):
    raw, key = keys.create_key("victim", tier="free")
    # No admin credential → 401.
    assert client_env.post(f"/auth/keys/{key.id}/rotate").status_code == 401


def test_rotate_endpoint_returns_new_secret(client_env):
    old_raw, key = keys.create_key("ops", tier="free")
    r = client_env.post(f"/auth/keys/{key.id}/rotate",
                        headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    assert r.status_code == 200
    body = r.json()
    assert body["key"].startswith("sp_")
    assert body["key"] != old_raw
    assert keys.verify_key(old_raw) is None
