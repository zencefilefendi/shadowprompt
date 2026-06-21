# Pitch Deck — Draft

Slide-by-slide content for a 10-slide deck. Adapt tone to audience: investors
(market + business model), B2B buyers (the engine on *their* prompts), or
community (transparency mission). Pair with the demo (`DEMO.md`).

> Honest framing note: the public archive carries third-party IP exposure. The
> **B2B framing** (sell the engine for teams' *own* prompts) is the lowest-risk
> revenue path and the strongest pitch to buyers. See `LEGAL.md`.

---

### 1 — Title
**SHADOWPROMPT** — *The searchable archive of AI's hidden system prompts.*
Tagline: "You can't trust the output if you don't know the input."

### 2 — Problem
Every commercial AI runs on a massive, hidden system prompt that dictates what it
can say, refuse, and assume. These are opaque to users, researchers, and the
companies building on top. There's no systematic way to search, compare, or
track them over time.

### 3 — Solution
A transparency platform + research toolkit: **semantic search, version diffing,
injection scanning, cross-provider analysis, and an API** over the system prompts
of 25+ providers. One place to ask "what is AI actually told to do?"

### 4 — The Wedge (what nobody else has)
**Prompt Archaeology** — automatically surfaces sentences that appear *identically
across multiple vendors*. Real finding: 5 coding-agent products share the exact
same tool-calling scaffolding. Turns a static archive into a comparative
research instrument and a constant stream of shareable insights.

### 5 — Product
- 🔍 Semantic + fuzzy search, "similar prompts", disk-cached index
- 🧬 Version diff with severity scoring · 🛡️ prompt-injection scanner
- 📊 8-category analysis, provider comparison, archaeology
- 🔐 Tiered API (auth, rate limits, RBAC, audit) · 📡 monitoring + webhooks
- 🖥️ Polished Next.js UI · 📈 cookieless analytics · 💳 Stripe billing

### 6 — How it works (architecture)
FastAPI + Next.js, LSA/transformer semantic search, SQLite, fully Dockerised,
one-click deploy (Fly/Render). Optional Redis/Stripe/SMTP with graceful
fallback. *Insert `docs/assets/architecture.svg`.*

### 7 — Market & Users
AI researchers & safety teams · prompt engineers · developers building on LLMs ·
journalists/analysts covering AI · security teams. Tailwind: AI adoption +
rising demand for transparency, evals, and governance.

### 8 — Business Model
- **Free / Anonymous** — adoption & funnel (10–60 req/min)
- **Research** ($29/mo) — 600 req/min, bulk export, webhooks, support
- **Enterprise / B2B** — the engine on the org's *own* prompt library:
  versioning, diffing, injection scanning, team review. Highest value, lowest
  IP risk. Self-serve billing is already built (Stripe + account management).

### 9 — Traction / Status
Production-ready: 24 ships, 223 tests, CI green, full docs + deploy configs +
legal (ToS/Privacy/takedown). Sales layer complete (pricing, account,
subscription lifecycle, receipts). *Add: live URL, sign-ups, API calls, stars
once launched (see `LAUNCH.md`).*

### 10 — Ask / Next
- **Investors:** [raise amount] to fund data freshness (monitoring at scale),
  go-to-market, and the B2B product.
- **B2B buyers:** pilot the engine on your prompt library.
- **Community:** contribute prompts, star the repo.
Contact: *(your contact)* · Demo: *(live URL)*

---

## Appendix — talking points

- **Moat:** the data corpus + contributor community, not the code. Freshness =
  the product. Monitoring framework (`src/monitor/sources.py`) keeps it current.
- **Defensibility of B2B:** same proven engine, zero third-party IP, real budgets.
- **Risk & mitigation:** third-party IP → takedown flow + B2B pivot; data staleness
  → automated monitoring; distribution → launch kit + SEO already built.
