"""
FastAPI dependency for optional API key auth + rate limiting.

Usage in routes:
    from src.auth.middleware import auth_optional, auth_required

    @router.get("/endpoint")
    def my_endpoint(key: Optional[ApiKey] = Depends(auth_optional)):
        ...

Anonymous requests are allowed but rate-limited to ANON_RPM = 10 req/min.
Keyed requests follow their tier's RPM limit.
"""

import time
from collections import defaultdict
from threading import Lock
from typing import Optional

from fastapi import Depends, Header, HTTPException, Request

from src.auth.keys import ApiKey, log_request, usage_stats, verify_key

ANON_RPM = 10

# In-memory sliding window for anonymous IPs
_anon_counts: dict[str, list[int]] = defaultdict(list)
_anon_lock = Lock()


def _check_anon_rate(ip: str) -> bool:
    now = int(time.time())
    cutoff = now - 60
    with _anon_lock:
        _anon_counts[ip] = [t for t in _anon_counts[ip] if t > cutoff]
        if len(_anon_counts[ip]) >= ANON_RPM:
            return False
        _anon_counts[ip].append(now)
    return True


async def auth_optional(
    request: Request,
    x_shadowprompt_key: Optional[str] = Header(default=None),
) -> Optional[ApiKey]:
    """
    Resolve API key if provided; enforce rate limits.
    Returns the ApiKey or None for anonymous requests.
    """
    endpoint = request.url.path

    if x_shadowprompt_key:
        key = verify_key(x_shadowprompt_key)
        if key is None:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key.")
        # Rate limit check
        current = usage_stats(key.id, window_seconds=60)
        if current >= key.rpm:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded ({key.rpm} req/min for tier '{key.tier}'). "
                       f"Retry after {60} seconds.",
                headers={"Retry-After": "60", "X-RateLimit-Limit": str(key.rpm),
                         "X-RateLimit-Remaining": "0"},
            )
        log_request(key.id, endpoint)
        return key

    # Anonymous — rate limit by IP
    ip = request.client.host if request.client else "unknown"
    if not _check_anon_rate(ip):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded ({ANON_RPM} req/min for anonymous). "
                   "Register for a free API key to get 60 req/min.",
            headers={"Retry-After": "60"},
        )
    return None


async def auth_required(
    key: Optional[ApiKey] = Depends(auth_optional),
) -> ApiKey:
    """Like auth_optional but raises 401 if no key provided."""
    if key is None:
        raise HTTPException(
            status_code=401,
            detail="API key required. Use X-SHADOWPROMPT-KEY header.",
        )
    return key
