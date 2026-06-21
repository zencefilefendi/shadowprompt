# Demo Recording Storyboard

A shot-by-shot script for a **60–90 second** product demo (GIF or screen
recording) for the landing page, Show HN, and social. Goal: land the hook
(*"AI's hidden instructions, searchable"*) fast, then show the one feature
nobody else has (**Prompt Archaeology**).

> Record at 1280×800, hide bookmarks/extensions, light-on-dark theme. Keep the
> cursor calm. Each shot ≤ the listed seconds. Trim dead air in post.

---

## Setup (before recording)

```bash
# Terminal 1 — API
SHADOWPROMPT_ENV= uvicorn src.api.main:app --port 8000

# Terminal 2 — frontend
cd frontend && npm run dev
# open http://localhost:3000 in a clean browser window
```

Pre-warm the search index (hit `/search` once) so the demo is instant.

---

## Shots

| # | Sec | Screen | Action | On-screen text / VO |
|---|----|--------|--------|---------------------|
| 1 | 0–6 | `/` landing | Slow scroll over hero | **"Every AI runs on a hidden system prompt."** |
| 2 | 6–10 | hero CTAs | Hover "Aramaya başla" | "We archived them — 25 providers." |
| 3 | 10–20 | `/search?q=jailbreak protection` | Type query, results appear | "Semantic search across every provider." |
| 4 | 20–30 | a prompt page | Scroll to **🧬 Benzer Promptlar** | "See semantically similar prompts." |
| 5 | 30–45 | `/archaeology` | Click thresholds 2→5 | **"5 vendors use the *exact same* sentence."** ← the hook |
| 6 | 45–55 | `/diff` or `/scan` | Paste two versions / suspicious text | "Diff versions. Scan for injection." |
| 7 | 55–70 | `/developers` | Create a free key, copy curl | "Free API. Grab a key, call it live." |
| 8 | 70–80 | terminal | Run the copied `curl` → JSON | (show real API response) |
| 9 | 80–90 | `/pricing` | Slow pan over plans | "Free to start. Pro when you scale." + URL |

---

## The 3 "wow" archaeology findings to pre-stage

Run this and screenshot the top 3 for thumbnails / tweet images:

```bash
curl -s "http://localhost:8000/analysis/archaeology?min_providers=4&limit=5" | python3 -m json.tool
```

Real example from the dataset: **5 coding-agent vendors** (Anthropic, Cursor,
Factory, SameDev, Windsurf) share identical tool-calling scaffolding —
*"Answer the user's request using the relevant tool(s), if they are available."*

---

## Captions for social (pick one)

- "I searched the hidden system prompts of 25 AIs. Turns out they copy each other."
- "Every AI's secret instructions — now searchable, diffable, and free to query."
- "Prompt Archaeology: the sentences AI companies all secretly share. 🧬"

## Export

- GIF: ≤ 8 MB, 12–15 fps, loop shots 3–5 for the embeddable hero clip.
- MP4: full 90s with captions for YouTube/X.
- Stills: shots 5 and 8 make the best static thumbnails.
