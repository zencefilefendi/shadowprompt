"""
Structured JSON logging for SHADOWPROMPT.

Production log aggregators (Loki, CloudWatch, Datadog) parse JSON lines far more
reliably than free-form text. `configure_logging` installs a single stderr
handler that emits one JSON object per record, including any `extra` fields and
the request id when present.

Level comes from SHADOWPROMPT_LOG_LEVEL (default INFO). Call configure_logging()
once at startup; use get_logger(__name__) elsewhere.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time

# Standard LogRecord attributes we never want to duplicate into the JSON body.
_RESERVED = set(vars(logging.makeLogRecord({})).keys()) | {
    "message", "asctime", "taskName",
}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        # Promote any structured extras (e.g. request_id, status, duration_ms).
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Install the JSON handler on the root logger (idempotent)."""
    level_name = os.environ.get("SHADOWPROMPT_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    root = logging.getLogger()
    root.setLevel(level)

    # Replace any handlers we previously installed; leave a clean single handler.
    for h in list(root.handlers):
        if getattr(h, "_shadowprompt", False):
            root.removeHandler(h)

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    handler._shadowprompt = True  # type: ignore[attr-defined]
    root.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
