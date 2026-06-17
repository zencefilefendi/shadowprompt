from fastapi import FastAPI
from src.api.routes import prompts, search, diff

app = FastAPI(
    title="SHADOWPROMPT API",
    description="AI system prompt transparency database — every major model's hidden instructions.",
    version="1.0.0",
)

app.include_router(prompts.router, prefix="/prompts", tags=["prompts"])
app.include_router(search.router, prefix="/search", tags=["search"])
app.include_router(diff.router, prefix="/diff", tags=["diff"])


@app.get("/health")
def health():
    return {"status": "ok", "project": "SHADOWPROMPT"}
