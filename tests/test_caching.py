"""
HTTP caching middleware (src/api/caching.py): ETag + Cache-Control + 304.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_cacheable_endpoint_sets_etag():
    r = client.get("/prompts/stats")
    assert r.status_code == 200
    assert r.headers.get("ETag")
    assert "max-age" in r.headers.get("Cache-Control", "")


def test_if_none_match_returns_304():
    r1 = client.get("/prompts/stats")
    etag = r1.headers["ETag"]
    r2 = client.get("/prompts/stats", headers={"If-None-Match": etag})
    assert r2.status_code == 304
    assert r2.headers["ETag"] == etag
    assert r2.content == b""


def test_etag_changes_with_different_resource():
    a = client.get("/prompts/stats").headers["ETag"]
    b = client.get("/community/stats").headers["ETag"]
    assert a != b


def test_stale_if_none_match_returns_full_body():
    r = client.get("/prompts/stats", headers={"If-None-Match": '"deadbeef"'})
    assert r.status_code == 200
    assert r.json()["total_prompts"] >= 0


def test_non_cacheable_path_has_no_etag():
    # /health is operational, not in CACHEABLE_PREFIXES.
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers.get("ETag") is None


def test_export_is_not_buffered_or_etagged():
    r = client.get("/export/formats")
    # Export is excluded from caching entirely.
    assert r.headers.get("ETag") is None
