"""
HTTP caching: ETag + Cache-Control for read-heavy browse endpoints.

Endpoints like /prompts and /community are read-mostly and identical between
requests until the corpus changes. Adding a content-derived ETag lets browsers
and CDNs revalidate cheaply: a repeat request with `If-None-Match` gets a tiny
`304 Not Modified` instead of the full payload.

Only safe GET responses on whitelisted path prefixes are handled. Bulk egress
(`/export`) and operational endpoints are deliberately excluded — we never want
to buffer a multi-megabyte download just to hash it.
"""

from __future__ import annotations

import hashlib

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Path prefixes whose GET responses are content-addressable and worth caching.
CACHEABLE_PREFIXES = ("/prompts", "/community", "/analysis", "/providers", "/search")

# Browser/CDN may reuse for this long, but must revalidate after (ETag still
# guarantees correctness via 304).
CACHE_CONTROL = "public, max-age=60, must-revalidate"


def _cacheable(request: Request) -> bool:
    if request.method != "GET":
        return False
    path = request.url.path
    return any(path == p or path.startswith(p + "/") or path == p + "/"
               for p in CACHEABLE_PREFIXES)


class ETagMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not _cacheable(request):
            return await call_next(request)

        response = await call_next(request)

        # Only weak-validate successful, non-streamed JSON-ish bodies.
        if response.status_code != 200:
            return response

        body = b""
        async for chunk in response.body_iterator:
            body += chunk

        etag = '"' + hashlib.sha256(body).hexdigest()[:32] + '"'
        inm = request.headers.get("if-none-match")

        # Preserve the headers the inner middlewares already set.
        headers = dict(response.headers)
        headers["ETag"] = etag
        headers["Cache-Control"] = CACHE_CONTROL
        headers.pop("content-length", None)  # recomputed by the new Response

        if inm and inm == etag:
            # Client cache is still fresh — send an empty 304.
            not_modified = Response(status_code=304)
            not_modified.headers["ETag"] = etag
            not_modified.headers["Cache-Control"] = CACHE_CONTROL
            return not_modified

        return Response(
            content=body,
            status_code=200,
            headers=headers,
            media_type=response.media_type,
        )
