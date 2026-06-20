"""Unit tests for the v2.0 webhook store (src/webhooks/store.py)."""

import pytest

from src.webhooks import store


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the webhook store at a throwaway DB."""
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "webhooks.db")
    store._init_db()
    return tmp_path


def test_register_and_get(temp_db):
    wh = store.register("https://example.com/hook", ["new_prompt"])
    assert wh.id > 0
    assert wh.events == ["new_prompt"]
    fetched = store.get(wh.id)
    assert fetched is not None
    assert fetched.url == "https://example.com/hook"


def test_invalid_event_rejected(temp_db):
    with pytest.raises(ValueError):
        store.register("https://example.com/hook", ["not_a_real_event"])


def test_matching_by_event(temp_db):
    store.register("https://a.com", ["new_prompt"])
    store.register("https://b.com", ["high_threat"])
    matches = store.matching_webhooks("new_prompt")
    assert len(matches) == 1
    assert matches[0].url == "https://a.com"


def test_provider_filter(temp_db):
    store.register("https://a.com", ["new_prompt"], provider_filter="OPENAI")
    assert len(store.matching_webhooks("new_prompt", provider="OPENAI")) == 1
    assert len(store.matching_webhooks("new_prompt", provider="ANTHROPIC")) == 0
    # No provider given → cannot filter, still matches.
    assert len(store.matching_webhooks("new_prompt")) == 1


def test_severity_threshold(temp_db):
    store.register("https://a.com", ["high_threat"], severity_threshold=0.8)
    assert len(store.matching_webhooks("high_threat", score=0.9)) == 1
    assert len(store.matching_webhooks("high_threat", score=0.5)) == 0


def test_delete_deactivates(temp_db):
    wh = store.register("https://a.com", ["new_prompt"])
    assert store.delete(wh.id) is True
    assert store.matching_webhooks("new_prompt") == []
    assert store.get(wh.id).active is False


def test_delete_unknown_returns_false(temp_db):
    assert store.delete(99999) is False


def test_delivery_log_newest_first(temp_db):
    wh = store.register("https://a.com", ["new_prompt"])
    store.record_delivery(wh.id, "new_prompt", "{}", 200, True)
    store.record_delivery(wh.id, "new_prompt", "{}", 500, False, error="boom")
    deliveries = store.get_deliveries(wh.id)
    assert len(deliveries) == 2
    assert deliveries[0].success is False
    assert deliveries[0].error == "boom"
