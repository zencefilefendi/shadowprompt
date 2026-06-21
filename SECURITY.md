# Security Policy

SHADOWPROMPT is a transparency platform that exposes a public read API and a
small set of privileged management endpoints. This document describes the
threat model, the controls in place as of **v2.3.0**, and how to report a
vulnerability.

---

## Reporting a Vulnerability

Please **do not** open a public issue for security problems. Instead, email the
maintainer with:

- a description of the issue and its impact,
- reproduction steps or a proof-of-concept,
- any suggested remediation.

We aim to acknowledge reports within 72 hours. Coordinated disclosure is
appreciated — give us a reasonable window to ship a fix before going public.

---

## Trust Boundaries

| Surface | Audience | Auth |
|---|---|---|
| Browsing/read (`/prompts`, `/search`, `/diff`, `/scan`, `/analysis`, `/community`) | Public | None (anonymous) |
| Bulk egress (`/export`) | Public, metered | Optional API key; rate-limited |
| Submission (`/submit`) | Public, queued | None to submit; review is privileged |
| Key administration (`/auth/keys`, `/auth/audit`) | Operators | **Admin** |
| Webhook management (`/webhooks/*` except `/events`) | Operators | **Admin** |

---

## Controls (v2.3.0)

### Authentication & Authorization
- **API keys** are stored as SHA-256 hashes; the raw secret is shown exactly
  once at creation and is never retrievable. Keys support an optional **TTL**
  (`expires_at` — expired keys fail verification) and **rotation**
  (`POST /auth/keys/{id}/rotate` issues a fresh secret, invalidating the old one
  while preserving id/tier/usage history).
- **Self-serve registration** (`POST /auth/register`) is **abuse-limited per
  source IP** (5/hour, shared store) so a bot cannot mint unlimited keys.
- **Tiered rate limiting**: anonymous 10 rpm (per IP), free 60 rpm, research
  600 rpm. The bulk `/export` endpoint is metered through this same path.
- **Admin gate** (`admin_required`): privileged endpoints accept either
  - an API key whose `is_admin` flag is set (RBAC), or
  - the `SHADOWPROMPT_ADMIN_TOKEN` env var (break-glass bootstrap),
  compared in constant time. Non-admin credentials get a `403` that does not
  distinguish "wrong token" from "not an admin".
- Bootstrap the first admin key with `scripts/create_admin.py`.

### SSRF Protection
Webhook URLs are user-supplied and cause the server to make outbound requests
(confused-deputy risk). `src/webhooks/ssrf.py` validates every URL at
registration **and** at delivery/test time:
- only `http`/`https` schemes; `https` enforced when `SHADOWPROMPT_ENV=production`,
- DNS is resolved and **all** returned addresses are checked — any loopback,
  private, link-local, multicast, reserved, or unspecified address is rejected,
- cloud metadata endpoints (`169.254.169.254`, `100.100.100.200`,
  `metadata.google.internal`) are blocked explicitly.

> Note: application-layer SSRF checks do not fully defeat DNS-rebinding TOCTOU.
> In a hardened deployment, pair this with egress firewall rules.

### Transport & Headers
Every response carries defence-in-depth headers via `SecurityHeadersMiddleware`:
`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
`Referrer-Policy: no-referrer`, a strict `Content-Security-Policy`
(`default-src 'none'`), `Cross-Origin-Resource-Policy`, and `Permissions-Policy`.
`Strict-Transport-Security` is added when `SHADOWPROMPT_ENV=production`.

### CORS
Origins are an explicit allow-list from `SHADOWPROMPT_CORS_ORIGINS`
(comma-separated). Credentials are not allowed; only the `X-SHADOWPROMPT-KEY`
and `Content-Type` request headers are accepted.

### Audit Logging
Every admin mutation (key revocation, webhook registration/deletion, test
pings) is appended to an `audit_log` table in `auth.db`, capturing principal,
action, target, detail, source IP and timestamp. Readable via `GET /auth/audit`.

### Webhook Integrity
Deliveries can be signed with HMAC-SHA256 (`X-SHADOWPROMPT-Signature`) using a
per-webhook secret, letting receivers verify authenticity.

---

## Deployment Hardening Checklist

- [ ] Set `SHADOWPROMPT_ENV=production` (enables HTTPS-only webhooks + HSTS).
- [ ] Set a strong, random `SHADOWPROMPT_ADMIN_TOKEN`, or create an admin key
      and unset the env token afterwards.
- [ ] Set `SHADOWPROMPT_CORS_ORIGINS` to your real frontend origin(s).
- [ ] Terminate TLS at a reverse proxy; forward only HTTPS.
- [ ] Apply egress network rules to back up the SSRF guard.
- [ ] Persist `auth.db` (keys + audit log) on durable storage.
- [ ] Rotate admin keys periodically; review `GET /auth/audit`.

---

## Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `SHADOWPROMPT_ROOT` | Project root / data dir | derived from source location |
| `SHADOWPROMPT_ENV` | `production` toggles HTTPS-only + HSTS | unset (dev) |
| `SHADOWPROMPT_ADMIN_TOKEN` | Break-glass admin credential | unset |
| `SHADOWPROMPT_CORS_ORIGINS` | Comma-separated CORS allow-list | `localhost:3000` |
| `SHADOWPROMPT_LOG_LEVEL` | Structured-log verbosity (DEBUG/INFO/…) | `INFO` |
| `SHADOWPROMPT_EMBEDDER` | `transformer` for sentence-transformers, else LSA | `lsa` |
| `SHADOWPROMPT_EMBED_MODEL` | Transformer model name | `all-MiniLM-L6-v2` |
| `SHADOWPROMPT_REDIS_URL` | Shared rate-limit store across workers | unset (in-memory) |
