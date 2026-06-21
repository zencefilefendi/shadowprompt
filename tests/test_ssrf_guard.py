"""
SSRF guard for webhook URLs (src/webhooks/ssrf.py).

DNS resolution is monkeypatched so tests are deterministic and offline:
fake_resolve(host -> ip) lets us assert that a hostname pointing at a private
address is rejected regardless of how innocent the name looks.
"""

import pytest

from src.webhooks import ssrf
from src.webhooks.ssrf import SSRFError, validate_webhook_url


def _patch_resolve(monkeypatch, mapping):
    """Make socket.getaddrinfo return the IP we choose for a given host."""
    def fake_getaddrinfo(host, port, *args, **kwargs):
        ip = mapping.get(host)
        if ip is None:
            import socket
            raise socket.gaierror(f"no fake mapping for {host}")
        # getaddrinfo returns 5-tuples; only [4][0] (the address) is read.
        return [(2, 1, 6, "", (ip, port or 0))]
    monkeypatch.setattr(ssrf.socket, "getaddrinfo", fake_getaddrinfo)


def test_rejects_non_http_scheme():
    with pytest.raises(SSRFError):
        validate_webhook_url("ftp://example.com/hook")
    with pytest.raises(SSRFError):
        validate_webhook_url("file:///etc/passwd")


def test_rejects_localhost_by_name():
    with pytest.raises(SSRFError):
        validate_webhook_url("http://localhost/hook")


def test_rejects_loopback_ip(monkeypatch):
    _patch_resolve(monkeypatch, {"sneaky.example.com": "127.0.0.1"})
    with pytest.raises(SSRFError):
        validate_webhook_url("https://sneaky.example.com/hook")


def test_rejects_private_ip(monkeypatch):
    _patch_resolve(monkeypatch, {"intra.example.com": "10.0.0.5"})
    with pytest.raises(SSRFError):
        validate_webhook_url("https://intra.example.com/hook")


def test_rejects_link_local_metadata(monkeypatch):
    _patch_resolve(monkeypatch, {"meta.example.com": "169.254.169.254"})
    with pytest.raises(SSRFError):
        validate_webhook_url("https://meta.example.com/latest/meta-data")


def test_allows_public_ip(monkeypatch):
    _patch_resolve(monkeypatch, {"hooks.example.com": "93.184.216.34"})
    # Should not raise.
    validate_webhook_url("https://hooks.example.com/hook")


def test_production_requires_https(monkeypatch):
    monkeypatch.setenv("SHADOWPROMPT_ENV", "production")
    _patch_resolve(monkeypatch, {"hooks.example.com": "93.184.216.34"})
    with pytest.raises(SSRFError):
        validate_webhook_url("http://hooks.example.com/hook")
    # https is fine
    validate_webhook_url("https://hooks.example.com/hook")
