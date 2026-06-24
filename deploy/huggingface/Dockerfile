# SHADOWPROMPT API — Hugging Face Spaces (Docker SDK) image.
#
# HF Spaces run the container as a non-root user (uid 1000) and route traffic to
# port 7860 by default, so this image: (1) creates that user, (2) makes /app
# writable for the runtime SQLite databases (auth.db, data/*.db), and (3) binds
# uvicorn to 7860. Build context is the REPO ROOT:
#
#     docker build -f deploy/huggingface/Dockerfile -t shadowprompt-hf .
#
# See deploy/huggingface/SETUP.md for the full (card-free) Spaces walkthrough.

FROM python:3.13-slim

# Non-root user expected by HF Spaces.
RUN useradd -m -u 1000 user

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    SHADOWPROMPT_ROOT=/app \
    SHADOWPROMPT_ENV=production \
    PORT=7860

WORKDIR /app

# Dependencies first (cached layer).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App source + the prompt dataset. .dockerignore keeps it lean.
COPY . .

# The app writes SQLite files under /app and /app/data at runtime — make them
# owned by the runtime user.
RUN mkdir -p /app/data && chown -R user:user /app

USER user

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:7860/ready').status==200 else 1)"

# Bind to the HF Spaces port. Honour $PORT if the platform overrides it.
CMD ["sh", "-c", "uvicorn src.api.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
