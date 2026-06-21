"""
Privacy-friendly analytics (v3.8): tracker store + /analytics/summary route.
"""

import pytest
from fastapi.testclient import TestClient

from src.analytics import tracker
from src.api.main import app
from src.auth import audit, keys
from src.auth import middleware as mw

ADMIN_TOKEN = "analytics-admin-token"


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(tracker, "DB_PATH", tmp_path / "analytics.db")
    tracker._init_db()
    return tracker


# ── Tracker store ───────────────────────────────────────────────────────────────

def test_record_and_summary_counts_views(store):
    store.record("/prompts", "1.2.3.4", "ua")
    store.record("/search", "1.2.3.4", "ua")
    s = store.summary(days=7)
    assert s["total_views"] == 2


def test_unique_visitor_dedup_same_day(store):
    # Same IP+UA on the same day → one unique visitor, two views.
    store.record("/prompts", "1.2.3.4", "ua")
    store.record("/search", "1.2.3.4", "ua")
    s = store.summary(days=7)
    assert s["unique_visitors"] == 1
    assert s["total_views"] == 2


def test_different_visitors_counted(store):
    store.record("/prompts", "1.1.1.1", "ua")
    store.record("/prompts", "2.2.2.2", "ua")
    assert store.summary(days=7)["unique_visitors"] == 2


def test_does_not_store_raw_ip(store):
    store.record("/prompts", "9.9.9.9", "secret-agent")
    with store._connect() as conn:
        rows = conn.execute("SELECT visitor FROM events").fetchall()
    # The visitor token must not contain the raw IP.
    assert all("9.9.9.9" not in r["visitor"] for r in rows)
    assert all(len(r["visitor"]) == 16 for r in rows)


def test_search_queries_aggregated(store):
    store.record("/search", "1.1.1.1", "ua", kind="search", detail="jailbreak")
    store.record("/search", "2.2.2.2", "ua", kind="search", detail="jailbreak")
    store.record("/search", "3.3.3.3", "ua", kind="search", detail="safety")
    top = store.summary(days=7)["top_search_queries"]
    assert top[0]["query"] == "jailbreak"
    assert top[0]["count"] == 2


def test_visitor_hash_rotates_by_day(store):
    a = store._visitor_hash("2026-01-01", "1.1.1.1", "ua")
    b = store._visitor_hash("2026-01-02", "1.1.1.1", "ua")
    assert a != b   # same person, different day → different token


# ── Route + middleware ──────────────────────────────────────────────────────────

@pytest.fixture
def client_env(tmp_path, monkeypatch):
    monkeypatch.setattr(tracker, "DB_PATH", tmp_path / "analytics.db")
    tracker._init_db()
    adb = tmp_path / "auth.db"
    monkeypatch.setattr(keys, "DB_PATH", adb)
    monkeypatch.setattr(audit, "DB_PATH", adb)
    keys._init_db()
    audit._init_db()
    monkeypatch.setenv(mw.ADMIN_TOKEN_ENV, ADMIN_TOKEN)
    mw.reset_rate_limits()
    yield TestClient(app, raise_server_exceptions=False)
    mw.reset_rate_limits()


def test_summary_requires_admin(client_env):
    assert client_env.get("/analytics/summary").status_code == 401


def test_summary_returns_payload(client_env):
    r = client_env.get("/analytics/summary", headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    assert r.status_code == 200
    body = r.json()
    assert "unique_visitors" in body
    assert "top_paths" in body
    assert "top_search_queries" in body


def test_middleware_records_pageview(client_env):
    client_env.get("/prompts/stats")
    r = client_env.get("/analytics/summary", headers={"X-SHADOWPROMPT-KEY": ADMIN_TOKEN})
    # The /prompts/stats GET should have been counted; /analytics itself is skipped.
    assert r.json()["total_views"] >= 1
