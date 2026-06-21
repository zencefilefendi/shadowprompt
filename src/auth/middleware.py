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

import os
import secrets
from typing import Optional

from fastapi import Depends, Header, HTTPException, Request

from src.auth.keys import ApiKey, log_request, usage_stats, verify_key
from src.auth.ratelimit import get_rate_limiter

ANON_RPM = 10

# Env var holding a break-glass admin token. When set, a request presenting
# this exact value in X-SHADOWPROMPT-KEY is treated as admin even before any
# admin-flagged key exists in the database (bootstrap path).
ADMIN_TOKEN_ENV = "SHADOWPROMPT_ADMIN_TOKEN"

# Shared rate-limit store for the anonymous path. Redis-backed when
# SHADOWPROMPT_REDIS_URL is set (correct across workers/instances), else an
# in-process sliding window. The keyed path uses the SQLite usage_log, which is
# already shared, so it needs no change here.
_limiter = get_rate_limiter()


def reset_rate_limits() -> None:
    """Clear the in-memory rate-limit window (test helper; no-op for Redis)."""
    _limiter.reset()


def check_rate(identity: str, limit: int, window_seconds: int) -> bool:
    """
    Shared-store rate-limit check for callers outside the auth dependency
    (e.g. abuse-limiting /auth/register by IP). Returns True if still allowed.
    """
    return _limiter.allow(identity, limit, window_seconds)

def _check_anon_rate(ip: str) -> bool:
    """True if this anonymous IP is still within ANON_RPM in the last minute."""
    return _limiter.allow(f"anon:{ip}", ANON_RPM, 60)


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


# Sentinel returned by admin_required when the break-glass env token is used
# rather than a database-backed admin key.
ENV_ADMIN_PRINCIPAL = "env-admin-token"


async def admin_required(
    x_shadowprompt_key: Optional[str] = Header(default=None),
):
    """
    Gate for privileged management endpoints (key administration, webhook
    management). Two ways to authenticate:

      1. Break-glass: X-SHADOWPROMPT-KEY equals the SHADOWPROMPT_ADMIN_TOKEN
         env var (constant-time compared). Returns ENV_ADMIN_PRINCIPAL.
      2. RBAC: a valid, active API key whose is_admin flag is set.

    Raises 401 if no credential is supplied, 403 if it is present but not
    privileged. We deliberately do NOT reveal whether the token simply did
    not match versus is not an admin key — both yield 403.
    """
    if not x_shadowprompt_key:
        raise HTTPException(
            status_code=401,
            detail="Admin credential required. Provide X-SHADOWPROMPT-KEY.",
        )

    # 1. Break-glass env token (constant-time comparison)
    admin_token = os.environ.get(ADMIN_TOKEN_ENV)
    if admin_token and secrets.compare_digest(x_shadowprompt_key, admin_token):
        return ENV_ADMIN_PRINCIPAL

    # 2. RBAC — admin-flagged key
    key = verify_key(x_shadowprompt_key)
    if key is not None and key.is_admin:
        return key

    raise HTTPException(status_code=403, detail="Admin privileges required.")
