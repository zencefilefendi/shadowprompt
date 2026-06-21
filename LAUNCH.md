# Launch Kit

Everything needed to take SHADOWPROMPT public. Decide positioning first (see
the strategic note at the bottom), then run the channels.

---

## Positioning (one line)

> **SHADOWPROMPT** — the searchable archive of the hidden system prompts behind
> every major AI. See what OpenAI, Anthropic, Google and 25+ providers secretly
> tell their models.

The differentiator competitors don't have: **Prompt Archaeology** — phrases that
appear *identically* across multiple vendors, exposing the shared DNA of
commercial system prompts.

---

## Pre-launch checklist

- [ ] Decide public vs. B2B (see strategy note). If public, complete `LEGAL.md`
      operator checklist and publish a contact on `/legal`.
- [ ] Deploy (see `DEPLOYMENT.md`); set `SHADOWPROMPT_ENV=production`,
      `SHADOWPROMPT_CORS_ORIGINS`, a strong `SHADOWPROMPT_ADMIN_TOKEN`.
- [ ] Set `NEXT_PUBLIC_SITE_URL` so sitemap/OG/canonical URLs are correct.
- [ ] Bootstrap an admin key (`scripts/create_admin.py`).
- [ ] Smoke test: `/`, `/search`, `/archaeology`, `/developers`, `/ready`.
- [ ] Confirm `/sitemap.xml` and `/robots.txt` resolve.
- [ ] Pick 3–4 "wow" archaeology findings as launch screenshots.

---

## Demo script (90 seconds)

1. Open `/` — "Every AI runs on a hidden system prompt. Here's the archive."
2. `/search?q=jailbreak protection` — semantic search across all providers.
3. Open a prompt → scroll to **Similar Prompts** (semantic neighbours).
4. `/archaeology` — "5 different vendors use the *same* sentence." (the hook)
5. `/developers` — "Free API. Grab a key, `curl` it live."

---

## Channel copy

### Hacker News (Show HN)

> **Show HN: SHADOWPROMPT – searchable archive of leaked AI system prompts**
>
> I built a transparency archive of the hidden system prompts behind major AI
> models (OpenAI, Anthropic, Google, xAI, and 25+ others), with semantic search,
> version diffing, prompt-injection scanning, and a REST API.
>
> The most interesting feature is "Prompt Archaeology": it finds sentences that
> appear near-identically across multiple vendors' prompts — e.g. several
> coding-agent products share the exact same tool-calling scaffolding. It turns
> the archive into a comparative research tool, not just a dump.
>
> Stack: FastAPI + Next.js, LSA semantic search (optional transformer backend),
> SQLite, fully Dockerised. Open source.
>
> Live: <URL> · Code: <repo> · Feedback welcome.

### Reddit (r/LocalLLaMA, r/MachineLearning, r/artificial)

> **I made a searchable archive of 25+ AI providers' system prompts — with
> cross-provider "archaeology"**
>
> Search/diff/scan the hidden instructions behind ChatGPT, Claude, Gemini, Grok
> and more. The fun part: it detects identical sentences shared across vendors
> (turns out a lot of coding agents copy each other's tool-calling scaffolding).
> Free API too. Link + happy to answer questions.

### X / Twitter (thread)

> 1/ Every AI you use runs on a giant hidden system prompt — the rules it can't
> break. I archived them. Search, diff, and analyze the prompts behind 25+
> providers 👇
>
> 2/ The killer feature: "Prompt Archaeology". It finds sentences that appear
> *identically* across different companies' prompts. Spoiler: they copy each
> other more than you'd think.
>
> 3/ Semantic search, version diffs, injection scanning, a free API, cookieless
> analytics, full Docker deploy. Open source.
>
> 4/ Live: <URL>  ·  Code: <repo>

### LinkedIn (professional framing)

> Transparency matters as AI mediates more decisions. SHADOWPROMPT is an open
> archive + research toolkit for the system prompts that govern commercial AI
> behavior — with semantic search, comparative analysis, and an API for
> researchers. <URL>

---

## SEO notes

- Per-page titles use the `%s · SHADOWPROMPT` template (see `app/layout.tsx`).
- `sitemap.xml` / `robots.txt` are generated (`app/sitemap.ts`, `app/robots.ts`).
- Set `NEXT_PUBLIC_SITE_URL` in production for correct canonical/OG URLs.
- Target long-tail queries: "ChatGPT system prompt", "Claude system prompt
  leaked", "<provider> system prompt" — individual prompt pages rank for these.

---

## Strategy note — public vs. B2B

This is a **data product**: its value is the freshness and breadth of the
corpus, and the moat is the contributor community, not the code.

- **Public/community** (mission-driven): reputation, GitHub stars, citations. No
  revenue, real legal exposure (hosting third-party IP). Complete `LEGAL.md`.
- **API product**: the tiered key system is ready; add billing (Stripe) to sell
  research/enterprise tiers. Same IP exposure caveat.
- **B2B pivot** (lowest risk, real budget): sell the *engine* — search, diff,
  version-tracking, injection-scanning, team comments — to companies for
  managing **their own** prompts. Zero third-party IP risk, same codebase.

Recommendation: launch private → validate value yourself → if public, do the
legal work first; if monetizing, the B2B framing is the safest path.
