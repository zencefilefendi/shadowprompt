"""
Webhook dispatcher — fire-and-forget with 3 retries (exponential backoff).

Call dispatch_event() anywhere in the codebase. It runs in a background
thread so it never blocks the HTTP response.
"""

import hashlib
import hmac
import json
import threading
import time
import urllib.error
import urllib.request
from typing import Optional

from src.webhooks.store import matching_webhooks, record_delivery, Webhook


def _sign_payload(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def _deliver(webhook: Webhook, event: str, payload: dict, attempt: int = 1):
    body = json.dumps(payload).encode()
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "SHADOWPROMPT-Webhooks/2.0",
        "X-SHADOWPROMPT-Event": event,
        "X-SHADOWPROMPT-Delivery": f"{webhook.id}-{attempt}-{int(time.time())}",
    }
    if webhook.secret:
        headers["X-SHADOWPROMPT-Signature"] = _sign_payload(webhook.secret, body)

    req = urllib.request.Request(webhook.url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.getcode()
            success = 200 <= status < 300
            record_delivery(webhook.id, event, json.dumps(payload), status, success, attempt)
            if not success and attempt < 3:
                _retry(webhook, event, payload, attempt)
    except urllib.error.HTTPError as e:
        record_delivery(webhook.id, event, json.dumps(payload), e.code, False, attempt, str(e))
        if attempt < 3:
            _retry(webhook, event, payload, attempt)
    except Exception as e:
        record_delivery(webhook.id, event, json.dumps(payload), None, False, attempt, str(e))
        if attempt < 3:
            _retry(webhook, event, payload, attempt)


def _retry(webhook: Webhook, event: str, payload: dict, attempt: int):
    delay = 2 ** attempt  # 2s, 4s, 8s
    def run():
        time.sleep(delay)
        _deliver(webhook, event, payload, attempt + 1)
    threading.Thread(target=run, daemon=True).start()


def dispatch_event(
    event: str,
    payload: dict,
    provider: Optional[str] = None,
    score: float = 0.0,
):
    """
    Fire webhooks for `event` in background threads.

    event   — one of: new_prompt, updated_prompt, high_threat
    payload — JSON-serialisable dict
    provider — optional provider name for filtering
    score   — threat score for high_threat filtering
    """
    webhooks = matching_webhooks(event, provider=provider, score=score)
    full_payload = {
        "event": event,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "data": payload,
    }
    for wh in webhooks:
        threading.Thread(
            target=_deliver,
            args=(wh, event, full_payload),
            daemon=True,
        ).start()
