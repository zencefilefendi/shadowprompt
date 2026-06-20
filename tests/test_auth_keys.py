"""Unit tests for the v2.0 API-key store (src/auth/keys.py)."""

import pytest

from src.auth import keys


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the key store at a throwaway DB so tests never touch the real one."""
    monkeypatch.setattr(keys, "DB_PATH", tmp_path / "auth.db")
    keys._init_db()
    return tmp_path


def test_create_and_verify(temp_db):
    raw, key = keys.create_key("my-key", tier="free")
    assert raw.startswith("sp_")
    assert key.tier == "free"
    assert key.rpm == 60
    verified = keys.verify_key(raw)
    assert verified is not None
    assert verified.id == key.id


def test_verify_unknown_key(temp_db):
    assert keys.verify_key("sp_does_not_exist") is None


def test_revoke_invalidates(temp_db):
    raw, key = keys.create_key("revoke-me")
    assert keys.verify_key(raw) is not None
    assert keys.revoke_key(key.id) is True
    assert keys.verify_key(raw) is None


def test_revoke_unknown_returns_false(temp_db):
    assert keys.revoke_key(99999) is False


def test_invalid_tier_rejected(temp_db):
    with pytest.raises(ValueError):
        keys.create_key("bad", tier="enterprise")


def test_research_tier_rpm(temp_db):
    _, key = keys.create_key("research-key", tier="research")
    assert key.rpm == 600


def test_usage_logging_and_window(temp_db):
    _, key = keys.create_key("usage-key")
    keys.log_request(key.id, "/search/")
    keys.log_request(key.id, "/prompts/")
    assert keys.usage_stats(key.id) == 2
    summary = keys.key_usage_summary(key.id)
    assert summary["total_requests"] == 2
    assert summary["last_hour"] == 2


def test_list_keys(temp_db):
    keys.create_key("k1")
    keys.create_key("k2")
    assert len(keys.list_keys()) == 2


def test_hash_never_stored_plaintext(temp_db):
    raw, key = keys.create_key("secret-key")
    # The stored prefix is truncated; the raw secret must not equal it.
    assert key.key_prefix != raw
    assert raw not in key.key_prefix
