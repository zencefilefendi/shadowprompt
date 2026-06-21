FROM python:3.13-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    SHADOWPROMPT_ROOT=/app

# Dependencies first (cached layer — only rebuilt when requirements change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App source + the prompt dataset (provider dirs). .dockerignore keeps it lean.
COPY . .

EXPOSE 8000

# Lightweight container healthcheck using stdlib (slim image has no curl).
# Uses /ready (200 only once the search index is warmed) — generous start
# period so the container isn't killed during initial index warm-up.
HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/ready').status==200 else 1)"

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
