"""
Optional distributed tracing + error tracking — same pluggable philosophy as
the embedder / rate-limit / billing / LLM backends.

Both integrations are **off by default** and **degrade gracefully**:

* **Error tracking (Sentry)** — enabled only when ``SENTRY_DSN`` is set *and*
  ``sentry-sdk`` is installed. Otherwise ``init_error_tracking()`` is a no-op
  and ``capture_exception()`` quietly does nothing, so call sites never branch.
* **Tracing (OpenTelemetry)** — enabled only when
  ``SHADOWPROMPT_OTEL=1`` (or an ``OTEL_EXPORTER_OTLP_ENDPOINT`` is present)
  *and* the OpenTelemetry packages are installed. It instruments the FastAPI
  app for request spans exported via OTLP.

A missing optional dependency or a misconfiguration must never crash the API —
observability is strictly additive. Each initialiser returns the backend id it
activated (``"sentry"`` / ``"otel"``) or ``"noop"`` so startup can log it.
"""

from __future__ import annotations

import os
from typing import Optional

_sentry = None  # the sentry_sdk module, when active


def init_error_tracking() -> str:
    """Wire up Sentry if configured + installed. Returns the active backend id."""
    global _sentry
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn:
        return "noop"
    try:
        import sentry_sdk  # type: ignore
    except Exception:  # pragma: no cover - optional dep absent
        return "noop"
    try:
        sentry_sdk.init(
            dsn=dsn,
            environment=os.environ.get("SHADOWPROMPT_ENV", "development"),
            release=os.environ.get("SHADOWPROMPT_RELEASE") or None,
            traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "0") or 0),
            send_default_pii=False,
        )
    except Exception:  # pragma: no cover - misconfig must not crash startup
        return "noop"
    _sentry = sentry_sdk
    return "sentry"


def capture_exception(exc: BaseException) -> None:
    """Forward an exception to Sentry when active; otherwise a no-op."""
    if _sentry is None:
        return
    try:  # pragma: no cover - exercised only with a live DSN
        _sentry.capture_exception(exc)
    except Exception:
        pass


def _otel_enabled() -> bool:
    return (
        os.environ.get("SHADOWPROMPT_OTEL", "").lower() in ("1", "true", "yes")
        or bool(os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip())
    )


def init_tracing(app) -> str:
    """Instrument the FastAPI app with OpenTelemetry if enabled + installed."""
    if not _otel_enabled():
        return "noop"
    try:
        from opentelemetry import trace  # type: ignore
        from opentelemetry.sdk.resources import Resource  # type: ignore
        from opentelemetry.sdk.trace import TracerProvider  # type: ignore
        from opentelemetry.sdk.trace.export import BatchSpanProcessor  # type: ignore
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (  # type: ignore
            OTLPSpanExporter,
        )
        from opentelemetry.instrumentation.fastapi import (  # type: ignore
            FastAPIInstrumentor,
        )
    except Exception:  # pragma: no cover - optional deps absent
        return "noop"
    try:  # pragma: no cover - requires the otel stack installed
        provider = TracerProvider(
            resource=Resource.create({"service.name": "shadowprompt-api"})
        )
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        trace.set_tracer_provider(provider)
        FastAPIInstrumentor.instrument_app(app)
    except Exception:
        return "noop"
    return "otel"


def init_observability(app) -> dict:
    """Initialise both integrations; return a small status dict for logging."""
    return {
        "errors": init_error_tracking(),
        "tracing": init_tracing(app),
    }
