"""
SSRF protection for outbound webhook URLs.

The webhook system makes the server issue HTTP requests to user-supplied URLs.
Without validation, an attacker could point a webhook at internal services
(cloud metadata endpoints, databases, admin panels) and use SHADOWPROMPT as a
confused deputy — the classic Server-Side Request Forgery pattern.

`validate_webhook_url` rejects any URL that:
  - is not http/https
  - in production (SHADOWPROMPT_ENV=production) is not https
  - resolves to a loopback, private, link-local, multicast, or otherwise
    non-public IP address (checked across ALL resolved addresses, so a
    DNS name that maps to 127.0.0.1 is rejected too)

This is a best-effort guard at registration AND delivery time. It does not
defeat TOCTOU rebinding on its own — pair with egress firewall rules in a
hardened deployment.
"""

from __future__ import annotations

import ipaddress
import os
import socket
from urllib.parse import urlparse

# Hostnames that should never be reachable, independent of DNS resolution.
_BLOCKED_HOSTNAMES = {
    "localhost",
    "metadata.google.internal",  # GCP metadata
}

# Cloud metadata IPs (AWS/Azure/GCP/Alibaba/OpenStack all use 169.254.169.254).
_BLOCKED_IPS = {
    "169.254.169.254",
    "100.100.100.200",  # Alibaba Cloud metadata
}


class SSRFError(ValueError):
    """Raised when a webhook URL targets a disallowed destination."""


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    if str(ip) in _BLOCKED_IPS:
        return False
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _production() -> bool:
    return os.environ.get("SHADOWPROMPT_ENV", "").lower() == "production"


def validate_webhook_url(url: str) -> None:
    """
    Raise SSRFError if `url` is not a safe outbound webhook destination.
    Returns None on success.
    """
    parsed = urlparse(url)

    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise SSRFError(f"URL scheme must be http or https, got '{parsed.scheme}'.")

    if _production() and scheme != "https":
        raise SSRFError("Only https webhook URLs are allowed in production.")

    host = parsed.hostname
    if not host:
        raise SSRFError("URL has no host.")

    if host.lower() in _BLOCKED_HOSTNAMES:
        raise SSRFError(f"Host '{host}' is not an allowed webhook destination.")

    # Resolve every address the host maps to; reject if ANY is non-public.
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if scheme == "https" else 80))
    except socket.gaierror as e:
        raise SSRFError(f"Could not resolve host '{host}': {e}")

    resolved = {info[4][0] for info in infos}
    if not resolved:
        raise SSRFError(f"Host '{host}' did not resolve to any address.")

    for ip_str in resolved:
        if not _is_public_ip(ip_str):
            raise SSRFError(
                f"Host '{host}' resolves to non-public address {ip_str}; "
                "internal/private destinations are blocked."
            )
