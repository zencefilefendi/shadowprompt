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


# ── Pluggable tracing / error tracking (v6.3) ────────────────────────────────────
# Both integrations are off by default and must degrade gracefully — a missing
# dependency or absent config is a no-op, never a crash.

from src.observability import tracing  # noqa: E402


def test_error_tracking_noop_without_dsn(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    tracing._sentry = None
    assert tracing.init_error_tracking() == "noop"


def test_tracing_noop_when_disabled(monkeypatch):
    monkeypatch.delenv("SHADOWPROMPT_OTEL", raising=False)
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    assert tracing.init_tracing(app=object()) == "noop"


def test_capture_exception_is_safe_when_inactive():
    tracing._sentry = None
    tracing.capture_exception(ValueError("boom"))  # must not raise


def test_init_observability_returns_status(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    monkeypatch.delenv("SHADOWPROMPT_OTEL", raising=False)
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    tracing._sentry = None
    assert tracing.init_observability(app=object()) == {"errors": "noop", "tracing": "noop"}


def test_error_tracking_activates_with_fake_sentry(monkeypatch):
    """DSN set + a stub sentry_sdk → 'sentry', and capture forwards the exc."""
    import sys
    import types

    monkeypatch.setenv("SENTRY_DSN", "https://k@o0.ingest.sentry.io/1")
    captured = {}
    fake = types.ModuleType("sentry_sdk")
    fake.init = lambda **kw: captured.update({"init": kw})
    fake.capture_exception = lambda e: captured.update({"exc": e})
    monkeypatch.setitem(sys.modules, "sentry_sdk", fake)
    tracing._sentry = None

    assert tracing.init_error_tracking() == "sentry"
    assert captured["init"]["dsn"].endswith("/1")
    assert captured["init"]["send_default_pii"] is False

    err = RuntimeError("x")
    tracing.capture_exception(err)
    assert captured["exc"] is err
    tracing._sentry = None  # reset global for other tests
