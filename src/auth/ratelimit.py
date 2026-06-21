"""
Pluggable rate-limit store.

Anonymous rate limiting needs a counter keyed by client IP. An in-process dict
is correct for a single worker, but with multiple uvicorn workers (or multiple
instances behind a load balancer) each process keeps its own window — so a
"10 req/min" limit silently becomes 10×N. That is a real correctness/security
gap at scale.

This module abstracts the counter behind a `RateLimiter` interface with two
backends:
  - InMemoryRateLimiter — sliding window in a locked dict (default, zero-dep).
  - RedisRateLimiter — sliding window via a Redis sorted set, shared across all
    workers and instances.

`get_rate_limiter()` returns Redis when `SHADOWPROMPT_REDIS_URL` is set AND the
`redis` package is importable AND the server answers a PING; otherwise it falls
back to in-memory (logging a warning). An optional dependency never prevents the
app from starting.

Note: the keyed (API-key) rate limit is already shared across workers because it
counts rows in the SQLite usage_log — only the anonymous path needed this.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from threading import Lock
from typing import Protocol, runtime_checkable

from src.observability.logging import get_logger

_log = get_logger("shadowprompt.ratelimit")

ENV_REDIS_URL = "SHADOWPROMPT_REDIS_URL"
_KEY_PREFIX = "sp:rl:"


@runtime_checkable
class RateLimiter(Protocol):
    backend_id: str

    def allow(self, identity: str, limit: int, window_seconds: int) -> bool:
        """Record a hit for `identity`; return True if still within `limit`."""
        ...

    def reset(self) -> None:
        """Clear all state (used by tests / in-memory only)."""
        ...


class InMemoryRateLimiter:
    """Sliding-window limiter backed by a locked dict of hit timestamps."""

    backend_id = "memory"

    def __init__(self) -> None:
        self._hits: dict[str, list[int]] = defaultdict(list)
        self._lock = Lock()

    def allow(self, identity: str, limit: int, window_seconds: int) -> bool:
        now = int(time.time())
        cutoff = now - window_seconds
        with self._lock:
            recent = [t for t in self._hits[identity] if t > cutoff]
            if len(recent) >= limit:
                self._hits[identity] = recent
                return False
            recent.append(now)
            self._hits[identity] = recent
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


class RedisRateLimiter:
    """
    Sliding-window limiter backed by a Redis sorted set per identity.

    Each request ZADDs a unique member scored by the current timestamp, evicts
    members older than the window, then counts the set — all atomically in a
    pipeline. Shared across every worker and instance.
    """

    backend_id = "redis"

    def __init__(self, client) -> None:
        self._r = client

    def allow(self, identity: str, limit: int, window_seconds: int) -> bool:
        now = time.time()
        key = _KEY_PREFIX + identity
        member = f"{now:.6f}:{os.urandom(4).hex()}"
        try:
            pipe = self._r.pipeline()
            pipe.zremrangebyscore(key, 0, now - window_seconds)
            pipe.zadd(key, {member: now})
            pipe.zcard(key)
            pipe.expire(key, window_seconds + 1)
            results = pipe.execute()
            count = results[2]
            return count <= limit
        except Exception as e:
            # Never let a transient Redis hiccup take down request handling —
            # fail open (allow) and log. A persistent outage should be caught
            # by monitoring, not by blocking all traffic.
            _log.warning("ratelimit_redis_error", extra={"reason": str(e)})
            return True

    def reset(self) -> None:
        # Shared store — intentionally a no-op (don't flush a prod Redis).
        return None


def get_rate_limiter() -> RateLimiter:
    """Construct the configured rate limiter, falling back to in-memory."""
    url = os.environ.get(ENV_REDIS_URL)
    if url:
        try:
            import redis  # optional dependency

            client = redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)
            client.ping()
            _log.info("ratelimit_backend", extra={"backend": "redis"})
            return RedisRateLimiter(client)
        except Exception as e:
            _log.warning(
                "ratelimit_fallback",
                extra={"requested": "redis", "reason": str(e)},
            )
    return InMemoryRateLimiter()
