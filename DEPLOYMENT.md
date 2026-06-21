# Deployment Guide

How to run SHADOWPROMPT in production. For the security rationale behind each
setting, see [`SECURITY.md`](SECURITY.md).

---

## Topology

```
            ┌──────────────┐
Internet ──▶│ Reverse proxy│  TLS termination, rate limiting, egress control
            │ (Caddy/Nginx)│
            └──────┬───────┘
                   │ http (private network)
        ┌──────────┴──────────┐
        ▼                     ▼
  ┌───────────┐         ┌───────────┐
  │  api:8000 │◀────────│ frontend  │  NEXT_PUBLIC_API_URL → api
  │ (uvicorn) │         │  :3000    │
  └─────┬─────┘         └───────────┘
        │
        ▼
   sp_data volume  (auth.db, community.db, monitor.db, …)
```

The API bakes provider prompt files into the image; only the runtime SQLite
databases need a persistent volume.

---

## 0. One-click platforms

Ready-made configs ship in the repo. Copy [`.env.example`](.env.example) to
`.env` first and fill in secrets.

### Fly.io ([`fly.toml`](fly.toml))

```bash
fly apps create shadowprompt
fly volumes create sp_data --size 1 --region fra
fly secrets set SHADOWPROMPT_ADMIN_TOKEN=$(python3 -c "import secrets;print(secrets.token_urlsafe(32))")
fly secrets set SHADOWPROMPT_CORS_ORIGINS=https://your-frontend.example.com
fly deploy                      # builds ./Dockerfile, health-checks /ready
```

The frontend deploys separately — to **Vercel** (import the repo, root
`frontend/`, set `NEXT_PUBLIC_API_URL` to the API URL) or its own Fly app from
`frontend/Dockerfile`.

### Render.com ([`render.yaml`](render.yaml))

New → **Blueprint** → point at this repo. Render provisions the API (with a
generated `SHADOWPROMPT_ADMIN_TOKEN` and a 1 GB disk at `/app/data`) and the
frontend. Then set `SHADOWPROMPT_CORS_ORIGINS` (API) and `NEXT_PUBLIC_API_URL`
(frontend) in the dashboard.

> After first deploy on any platform, bootstrap an admin key
> (`scripts/create_admin.py`) or use the break-glass token — see §2.

---

## 1. Docker Compose (recommended for self-hosting)

The shipped [`docker-compose.yml`](docker-compose.yml) builds both services,
wires a healthcheck against `/ready`, and persists `sp_data`.

```bash
# Build + start
docker compose up -d --build

# Verify
curl -fsS http://localhost:8000/ready && echo "API ready"
docker compose ps                      # both services healthy
docker compose logs -f api             # structured JSON logs
```

### Production environment

Uncomment / set these in the `api` service `environment:` block (or an
`.env` file):

```yaml
environment:
  - SHADOWPROMPT_ROOT=/app
  - SHADOWPROMPT_ENV=production                       # https-only webhooks + HSTS
  - SHADOWPROMPT_ADMIN_TOKEN=<32+ random bytes>       # break-glass admin
  - SHADOWPROMPT_CORS_ORIGINS=https://shadowprompt.example.com
  - SHADOWPROMPT_LOG_LEVEL=INFO
```

Generate a strong admin token:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## 2. Bootstrap the first admin

Privileged endpoints (`/auth/keys`, `/webhooks/*`, `/submit` moderation) require
an admin credential. Two options:

**A. Break-glass token** — set `SHADOWPROMPT_ADMIN_TOKEN` and send it as the
`X-SHADOWPROMPT-KEY` header. Good for the very first call.

**B. Persistent admin key** — mint one inside the container, then unset the env
token:

```bash
docker compose exec api python3 scripts/create_admin.py "ops"
# → prints the secret ONCE. Store it in your secret manager.
```

Promote an existing key instead:

```bash
docker compose exec api python3 scripts/create_admin.py --promote 7
```

---

## 3. Reverse proxy + TLS

Terminate TLS at the proxy and forward only HTTPS. Example **Caddy**:

```caddy
shadowprompt.example.com {
    reverse_proxy localhost:3000          # frontend
}
api.shadowprompt.example.com {
    reverse_proxy localhost:8000          # API
}
```

Example **Nginx** location for the API:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Request-ID $request_id;   # propagate correlation id
}
```

> The app already emits `X-Request-ID`; passing the proxy's id through lets you
> trace a request end-to-end across proxy and app logs.

---

## 4. Persistence & backups

All mutable state lives in SQLite files under the `sp_data` volume:

| File | Contents |
|---|---|
| `auth.db` | API keys (hashed) + usage log + **audit log** |
| `community.db` | comments, verifications, submissions |
| `monitor.db` | scrape runs + detected changes |
| `versions.db` | prompt version history |
| `webhooks.db` | webhook subscriptions + deliveries |

Back them up with a periodic volume snapshot or:

```bash
docker compose exec api sh -c 'sqlite3 /app/auth.db ".backup /app/data/auth.bak"'
```

Losing `auth.db` invalidates all issued keys and the audit trail — protect it.

---

## 5. Observability

- **Liveness**: `GET /health` — process is up.
- **Readiness**: `GET /ready` — returns 503 until the search index warms
  (~5-10s). Use this for load-balancer health checks so traffic isn't routed
  early. The Docker healthcheck already uses it (90s start period).
- **Metrics**: `GET /metrics` (JSON) or `GET /metrics?format=prometheus`.
  Point a Prometheus scrape at the latter.
- **Logs**: structured JSON to stderr; ship to Loki/CloudWatch/Datadog. Set
  `SHADOWPROMPT_LOG_LEVEL=DEBUG` for verbose tracing.

Example Prometheus scrape:

```yaml
scrape_configs:
  - job_name: shadowprompt
    metrics_path: /metrics
    params: { format: ["prometheus"] }
    static_configs:
      - targets: ["api.shadowprompt.example.com"]
```

---

## 6. Hardening checklist

- [ ] `SHADOWPROMPT_ENV=production` set.
- [ ] Strong `SHADOWPROMPT_ADMIN_TOKEN`, or persistent admin key created and env
      token removed afterwards.
- [ ] `SHADOWPROMPT_CORS_ORIGINS` pinned to real frontend origin(s).
- [ ] TLS terminated at the proxy; HTTP redirected to HTTPS.
- [ ] Egress firewall rules in place (defence-in-depth behind the SSRF guard).
- [ ] `sp_data` on durable, backed-up storage.
- [ ] `/ready` wired to the load balancer; `/metrics` scraped.
- [ ] Periodically review `GET /auth/audit` and rotate admin keys.

---

## 7. Manual (non-Docker) run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export SHADOWPROMPT_ENV=production
export SHADOWPROMPT_ADMIN_TOKEN=...
export SHADOWPROMPT_CORS_ORIGINS=https://shadowprompt.example.com
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 1
```

> **Workers note:** the anonymous rate-limit window is shared across workers and
> instances when `SHADOWPROMPT_REDIS_URL` is set (Redis sorted-set sliding
> window); otherwise it is per-process in-memory and a `10/min` limit becomes
> `10×workers`. The keyed (API-key) rate limit is always shared — it counts rows
> in the SQLite `usage_log`. Metrics counters remain per-process (scrape each
> worker, or aggregate in Prometheus). The search index is held per-process, so
> multiple workers each warm up independently (the on-disk index cache makes
> that cheap after the first build).

### Shared rate limiting (Redis)

For multiple workers/instances, point all of them at one Redis:

```yaml
environment:
  - SHADOWPROMPT_REDIS_URL=redis://redis:6379/0
```

Install the optional dependency (`pip install 'shadowprompt[redis]'` or add
`redis>=5.0.0`). If Redis is unset, unreachable, or the package is missing, the
app logs a warning and falls back to the in-memory limiter — it never fails to
start. A transient Redis error during a request fails **open** (allows the
request) rather than blocking traffic.

Frontend:

```bash
cd frontend
NEXT_PUBLIC_API_URL=https://api.shadowprompt.example.com npm run build
node .next/standalone/server.js
```
