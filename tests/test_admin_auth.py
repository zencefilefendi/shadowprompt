"""
Admin gate on privileged management endpoints (v2.3).

Verifies that /auth/keys, /auth/keys/{id}, /auth/audit and the /webhooks/*
management routes reject anonymous and non-admin callers, and accept both the
break-glass env token and an is_admin-flagged API key. Audit entries are
written for mutations.

DB paths for keys + audit are redirected to a throwaway file so the real
auth.db is never touched.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.auth import audit
from src.auth import keys
from src.auth import middleware as mw

ADMIN_TOKEN = "test-break-glass-token-123"


@pytest.fixture(autouse=True)
def temp_auth(tmp_path, monkeypatch):
    db = tmp_path / "auth.db"
    monkeypatch.setattr(keys, "DB_PATH", db)
    monkeypatch.setattr(audit, "DB_PATH", db)
    keys._init_db()
    audit._init_db()
    monkeypatch.setenv(mw.ADMIN_TOKEN_ENV, ADMIN_TOKEN)
    # Anonymous rate-limit window must be clean each test.
    mw._anon_counts.clear()
    yield
    mw._anon_counts.clear()


client = TestClient(app, raise_server_exceptions=False)


# ── Gate behaviour ─────────────────────────────────────────────────────────────

def test_list_keys_requires_credential():
    r = client.get("/auth/keys")
    assert r.status_code == 401


def test_list_keys_rejects_wrong_token():
    r = client.get("/auth/keys", headers={"X-SHADOWPROMPT-KEY": "nope"})
    assert r.status_code == 403


def test_list_keys_accepts_env_token():
    r = client.get("/auth/keys", headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    assert r.status_code == 200
    assert "keys" in r.json()


def test_non_admin_key_is_forbidden():
    raw, _ = keys.create_key("regular-user", tier="free")
    r = client.get("/auth/keys", headers={"X-SHADOWPROMPT-KEY": raw})
    assert r.status_code == 403


def test_admin_key_is_allowed():
    raw, _ = keys.create_key("ops", tier="research", is_admin=True)
    r = client.get("/auth/keys", headers={"X-SHADOWPROMPT-KEY": raw})
    assert r.status_code == 200


# ── Webhook management is gated too ─────────────────────────────────────────────

def test_webhook_register_requires_admin():
    r = client.post("/webhooks/", json={"url": "https://x.example.com/h", "events": ["new_prompt"]})
    assert r.status_code == 401


def test_webhook_list_requires_admin():
    assert client.get("/webhooks/").status_code == 401


# ── Audit trail ─────────────────────────────────────────────────────────────────

def test_revoke_writes_audit_entry():
    raw, key = keys.create_key("victim", tier="free")
    r = client.delete(f"/auth/keys/{key.id}", headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    assert r.status_code == 200
    entries = audit.recent(limit=10)
    actions = [e.action for e in entries]
    assert "revoke_key" in actions


def test_audit_endpoint_lists_entries():
    raw, key = keys.create_key("victim2", tier="free")
    client.delete(f"/auth/keys/{key.id}", headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    r = client.get("/auth/audit", headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    assert r.status_code == 200
    assert len(r.json()["entries"]) >= 1


# ── Submission moderation is gated (v2.3.1) ─────────────────────────────────────

def test_submission_queue_requires_admin():
    assert client.get("/submit/queue").status_code == 401


def test_submission_approve_requires_admin():
    r = client.post("/submit/1/approve", json={})
    assert r.status_code == 401


def test_submission_reject_requires_admin():
    r = client.post("/submit/1/reject", json={})
    assert r.status_code == 401


# ── Security headers present on every response ──────────────────────────────────

def test_security_headers_present():
    r = client.get("/auth/tiers")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
