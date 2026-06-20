"""
Anonymous rate-limit on /export endpoints.

auth_optional enforces ANON_RPM=10 req/min per IP via an in-memory
sliding window keyed by request.client.host.  We isolate the test by
monkeypatching the shared _anon_counts dict so parallel test runs
don't bleed into each other.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.auth import middleware as mw

ENDPOINT = "/export/formats"


@pytest.fixture(autouse=True)
def reset_anon_counts():
    """Clear the sliding-window dict before and after each test."""
    mw._anon_counts.clear()
    yield
    mw._anon_counts.clear()


client = TestClient(app, raise_server_exceptions=False)


def test_first_ten_requests_allowed():
    for i in range(10):
        r = client.get(ENDPOINT)
        assert r.status_code == 200, f"Request {i+1} should succeed, got {r.status_code}"


def test_eleventh_request_is_429():
    for _ in range(10):
        client.get(ENDPOINT)
    r = client.get(ENDPOINT)
    assert r.status_code == 429


def test_429_includes_retry_after_header():
    for _ in range(10):
        client.get(ENDPOINT)
    r = client.get(ENDPOINT)
    assert r.status_code == 429
    assert "Retry-After" in r.headers


def test_429_body_mentions_free_key():
    for _ in range(10):
        client.get(ENDPOINT)
    r = client.get(ENDPOINT)
    assert r.status_code == 429
    body = r.json()
    assert "detail" in body
    assert "free" in body["detail"].lower() or "api key" in body["detail"].lower()


def test_after_reset_requests_allowed_again():
    for _ in range(10):
        client.get(ENDPOINT)
    # 11th is blocked
    assert client.get(ENDPOINT).status_code == 429
    # Clear window — simulates a new minute
    mw._anon_counts.clear()
    # Now requests should succeed again
    assert client.get(ENDPOINT).status_code == 200
