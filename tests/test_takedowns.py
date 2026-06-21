"""
Takedown system (v3.7): store + /legal routes.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.auth import audit, keys
from src.auth import middleware as mw
from src.legal import takedowns

ADMIN_TOKEN = "legal-admin-token"


# ── Store ───────────────────────────────────────────────────────────────────────

@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(takedowns, "DB_PATH", tmp_path / "legal.db")
    takedowns._init_db()
    return takedowns


def test_submit_creates_open_request(store):
    t = store.submit("OPENAI/x.txt", "Acme", "legal@acme.com", "We own this prompt.")
    assert t.id > 0
    assert t.status == "open"


def test_list_and_filter(store):
    store.submit("A/1.txt", "r", "c@x.com", "reason one here")
    store.submit("B/2.txt", "r", "c@x.com", "reason two here")
    assert len(store.list_all()) == 2
    assert len(store.list_all(status="open")) == 2
    assert len(store.list_all(status="resolved")) == 0


def test_resolve_moves_status(store):
    t = store.submit("A/1.txt", "r", "c@x.com", "reason text here")
    out = store.resolve(t.id, "resolved", "Removed the file.")
    assert out.status == "resolved"
    assert out.resolved_at is not None
    assert store.stats()["resolved"] == 1


def test_resolve_invalid_status(store):
    t = store.submit("A/1.txt", "r", "c@x.com", "reason text here")
    with pytest.raises(ValueError):
        store.resolve(t.id, "bogus")


def test_resolve_unknown_returns_none(store):
    assert store.resolve(9999, "resolved") is None


# ── Routes ──────────────────────────────────────────────────────────────────────

@pytest.fixture
def client_env(tmp_path, monkeypatch):
    monkeypatch.setattr(takedowns, "DB_PATH", tmp_path / "legal.db")
    takedowns._init_db()
    adb = tmp_path / "auth.db"
    monkeypatch.setattr(keys, "DB_PATH", adb)
    monkeypatch.setattr(audit, "DB_PATH", adb)
    keys._init_db()
    audit._init_db()
    monkeypatch.setenv(mw.ADMIN_TOKEN_ENV, ADMIN_TOKEN)
    mw.reset_rate_limits()
    yield TestClient(app, raise_server_exceptions=False)
    mw.reset_rate_limits()


VALID = {
    "file_path": "OPENAI/x.txt", "requester": "Acme Corp",
    "contact": "legal@acme.com", "reason": "We are the rights holder of this prompt.",
}


def test_public_can_submit_takedown(client_env):
    r = client_env.post("/legal/takedown", json=VALID)
    assert r.status_code == 200
    assert r.json()["status"] == "open"


def test_takedown_is_abuse_limited(client_env):
    from src.api.routes.legal import TAKEDOWN_LIMIT
    for _ in range(TAKEDOWN_LIMIT):
        assert client_env.post("/legal/takedown", json=VALID).status_code == 200
    assert client_env.post("/legal/takedown", json=VALID).status_code == 429


def test_list_takedowns_requires_admin(client_env):
    assert client_env.get("/legal/takedowns").status_code == 401


def test_admin_can_list_and_resolve(client_env):
    client_env.post("/legal/takedown", json=VALID)
    h = {"X-SHADOWPROMPT-KEY": ADMIN_TOKEN}
    listing = client_env.get("/legal/takedowns", headers=h)
    assert listing.status_code == 200
    tid = listing.json()["takedowns"][0]["id"]
    r = client_env.post(f"/legal/takedowns/{tid}/resolve",
                        json={"status": "resolved", "resolution": "done"}, headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "resolved"
