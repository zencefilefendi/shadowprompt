"""
Pluggable rate-limit store (src/auth/ratelimit.py).

The in-memory backend is tested directly; the Redis backend is exercised with a
tiny fake pipeline (no server needed) plus its fail-open behaviour. The factory
is tested for default + graceful fallback.
"""

import pytest

from src.auth import ratelimit as rl


# ── In-memory backend ───────────────────────────────────────────────────────────

def test_inmemory_allows_up_to_limit():
    lim = rl.InMemoryRateLimiter()
    assert all(lim.allow("ip1", 3, 60) for _ in range(3))
    assert lim.allow("ip1", 3, 60) is False        # 4th blocked


def test_inmemory_identities_independent():
    lim = rl.InMemoryRateLimiter()
    for _ in range(3):
        lim.allow("a", 3, 60)
    assert lim.allow("a", 3, 60) is False
    assert lim.allow("b", 3, 60) is True           # different identity unaffected


def test_inmemory_reset_clears():
    lim = rl.InMemoryRateLimiter()
    for _ in range(3):
        lim.allow("a", 3, 60)
    assert lim.allow("a", 3, 60) is False
    lim.reset()
    assert lim.allow("a", 3, 60) is True


def test_inmemory_window_eviction(monkeypatch):
    lim = rl.InMemoryRateLimiter()
    t = [1000]
    monkeypatch.setattr(rl.time, "time", lambda: t[0])
    for _ in range(3):
        lim.allow("a", 3, 60)
    assert lim.allow("a", 3, 60) is False
    t[0] += 61                                     # advance past the window
    assert lim.allow("a", 3, 60) is True


# ── Factory ─────────────────────────────────────────────────────────────────────

def test_factory_default_is_memory(monkeypatch):
    monkeypatch.delenv(rl.ENV_REDIS_URL, raising=False)
    lim = rl.get_rate_limiter()
    assert lim.backend_id == "memory"


def test_factory_falls_back_when_redis_unreachable(monkeypatch):
    monkeypatch.setenv(rl.ENV_REDIS_URL, "redis://127.0.0.1:6390/0")
    # No redis server on that port → connection error → fall back to memory.
    lim = rl.get_rate_limiter()
    assert lim.backend_id == "memory"


# ── Redis backend (fake pipeline) ───────────────────────────────────────────────

class _FakePipeline:
    def __init__(self, store, key_counts):
        self._store = store
        self._key_counts = key_counts
        self._zcard_key = None

    def zremrangebyscore(self, key, lo, hi):
        return self

    def zadd(self, key, mapping):
        self._key_counts[key] = self._key_counts.get(key, 0) + 1
        self._zcard_key = key
        return self

    def zcard(self, key):
        self._zcard_key = key
        return self

    def expire(self, key, ttl):
        return self

    def execute(self):
        count = self._key_counts.get(self._zcard_key, 0)
        return [0, 1, count, True]


class _FakeRedis:
    def __init__(self):
        self._counts = {}

    def pipeline(self):
        return _FakePipeline(self, self._counts)


def test_redis_backend_counts_and_blocks():
    lim = rl.RedisRateLimiter(_FakeRedis())
    assert all(lim.allow("ip", 3, 60) for _ in range(3))
    assert lim.allow("ip", 3, 60) is False         # 4th over the limit


def test_redis_backend_fails_open_on_error():
    class _Broken:
        def pipeline(self):
            raise RuntimeError("redis down")
    lim = rl.RedisRateLimiter(_Broken())
    # A transient Redis failure must not block requests.
    assert lim.allow("ip", 1, 60) is True
