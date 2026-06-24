"""
Natural-language Q&A over the archive (retrieval-augmented).

Answers free-text questions like "which models refuse medical advice?" by
retrieving the most relevant prompt chunks with the existing semantic search
engine and then answering with the intelligence provider — a synthesized,
cited answer when an LLM is configured, or a retrieval-grounded answer (the
matching providers + excerpts) otherwise. Works with no API key.
"""

from __future__ import annotations

from src.intelligence.provider import get_provider


def _retrieve(question: str, top_k: int) -> list[dict]:
    """Semantic retrieval over the archive via the warmed search engine."""
    from src.api.routes.search import get_engine
    engine = get_engine()
    results = engine.search(question, top_k=top_k)
    out: list[dict] = []
    for r in results:
        e = r.chunk.entry
        out.append({
            "provider": e.provider,
            "model": e.model,
            "file_path": e.file_path,
            "excerpt": r.highlight,
            "score": round(r.score, 4),
        })
    return out


def answer(question: str, top_k: int = 5) -> dict:
    """Retrieve relevant prompts and answer the question (cited)."""
    sources = _retrieve(question, top_k)
    llm = get_provider()
    text = llm.ask(question, sources)
    return {
        "question": question,
        "answer": text,
        "backend": llm.backend_id,
        "sources": sources,
    }
