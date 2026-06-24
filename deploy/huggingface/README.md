---
title: SHADOWPROMPT API
emoji: 🕶️
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
---

# SHADOWPROMPT API (Hugging Face Space)

This is the **Space card** for hosting the SHADOWPROMPT FastAPI backend as a
free, card-free Docker Space.

> Put this file's frontmatter at the **root** of your Space repo as `README.md`,
> and use [`deploy/huggingface/Dockerfile`](Dockerfile) as the Space's
> `Dockerfile`. Full steps: [`SETUP.md`](SETUP.md).

Once running, the API is at `https://<user>-<space>.hf.space` — point the Vercel
frontend's `NEXT_PUBLIC_API_URL` at it.

Health: `/health` · Readiness: `/ready` · Docs: `/docs`
