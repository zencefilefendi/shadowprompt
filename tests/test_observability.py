"""
Observability layer (v2.4): structured logging, request-id middleware,
metrics, readiness probe, global exception handler.

TestClient is used WITHOUT the lifespan context manager, so the search index is
not warmed — which is exactly the "not ready yet" state we assert on /ready.
"""

import json

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes import search as search_route
from src.observability.logging import JsonFormatter
from src.observability.metrics import Metrics

client = TestClient(app, raise_server_exceptions=False)


# ── Health vs readiness ─────────────────────────────────────────────────────────

def test_health_is_always_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ready_is_503_before_warmup(monkeypatch):
    # No lifespan → engine is None → not ready.
    monkeypatch.setattr(search_route, "_engine", None)
    monkeypatch.setattr(search_route, "_all_entries", [])
    r = client.get("/ready")
    assert r.status_code == 503
    assert r.json()["ready"] is False


def test_ready_is_200_when_warmed(monkeypatch):
    class _FakeEngine:
        _chunks = [1, 2, 3]
    monkeypatch.setattr(search_route, "_engine", _FakeEngine())
    monkeypatch.setattr(search_route, "_all_entries", [{"x": 1}])
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["ready"] is True


# ── Request id ──────────────────────────────────────────────────────────────────

def test_response_has_request_id_header():
    r = client.get("/health")
    assert r.headers.get("X-Request-ID")


def test_inbound_request_id_is_echoed():
    r = client.get("/health", headers={"X-Request-ID": "trace-abc-123"})
    assert r.headers.get("X-Request-ID") == "trace-abc-123"


# ── Metrics ─────────────────────────────────────────────────────────────────────

def test_metrics_json_shape():
    client.get("/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    body = r.json()
    assert "requests_total" in body
    assert body["requests_total"] >= 1
    assert "latency_ms" in body


def test_metrics_prometheus_format():
    client.get("/health")
    r = client.get("/metrics?format=prometheus")
    assert r.status_code == 200
    assert "shadowprompt_requests_total" in r.text
    assert "shadowprompt_request_duration_ms_bucket" in r.text


# ── Metrics unit behaviour ──────────────────────────────────────────────────────

def test_metrics_counts_errors():
    m = Metrics()
    m.observe("/a", 200, 12.0)
    m.observe("/a", 500, 30.0)
    m.observe("/b", 404, 5.0)
    snap = m.snapshot()
    assert snap["requests_total"] == 3
    assert snap["errors_total"] == 1
    assert snap["by_status_class"]["2xx"] == 1
    assert snap["by_status_class"]["5xx"] == 1


def test_metrics_latency_average():
    m = Metrics()
    m.observe("/a", 200, 10.0)
    m.observe("/a", 200, 20.0)
    assert m.snapshot()["latency_ms"]["avg"] == 15.0


# ── JSON log formatter ──────────────────────────────────────────────────────────

def test_json_formatter_emits_valid_json():
    import logging
    rec = logging.makeLogRecord({
        "name": "test", "levelno": logging.INFO, "levelname": "INFO",
        "msg": "hello", "args": (),
    })
    rec.request_id = "rid-1"
    rec.status = 200
    out = JsonFormatter().format(rec)
    parsed = json.loads(out)
    assert parsed["msg"] == "hello"
    assert parsed["request_id"] == "rid-1"
    assert parsed["status"] == 200
    assert parsed["level"] == "INFO"
