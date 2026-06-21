"""
Similar-prompts feature: ChunkSearchEngine.similar_entries + the
/prompts/{provider}/{filename}/similar route.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes import prompts as prompts_route
from src.models.prompt import PromptEntry
from src.search.chunk_search_engine import ChunkSearchEngine


def _entry(provider, fp, content):
    return PromptEntry(
        provider=provider, model="m", file_path=fp,
        extracted_date="2026-01-01", content=content, notes=None,
    )


def _engine(entries):
    eng = ChunkSearchEngine(window=128, stride=64, max_chunks_per_entry=0)
    eng.index(entries)
    return eng


def test_similar_excludes_self():
    entries = [
        _entry("OPENAI", "OPENAI/a.txt", "safety restrictions harmful content violence " * 30),
        _entry("ANTHROPIC", "ANTHROPIC/b.txt", "safety restrictions harmful content violence " * 30),
        _entry("XAI", "XAI/c.txt", "tool use function calling python code execution " * 30),
    ]
    eng = _engine(entries)
    sim = eng.similar_entries("OPENAI/a.txt", top_k=5)
    fps = [s.file_path for s in sim]
    assert "OPENAI/a.txt" not in fps          # never returns itself
    assert "ANTHROPIC/b.txt" in fps


def test_similar_ranks_closest_first():
    entries = [
        _entry("OPENAI", "OPENAI/a.txt", "safety restrictions harmful content violence weapons " * 30),
        _entry("ANTHROPIC", "ANTHROPIC/b.txt", "safety restrictions harmful content violence weapons " * 30),
        _entry("XAI", "XAI/c.txt", "tool use function calling python code execution shell " * 30),
    ]
    eng = _engine(entries)
    sim = eng.similar_entries("OPENAI/a.txt", top_k=2)
    # The near-identical safety prompt should outrank the tool-use one.
    assert sim[0].file_path == "ANTHROPIC/b.txt"
    assert sim[0].score >= sim[-1].score


def test_similar_unknown_file_returns_empty():
    eng = _engine([_entry("OPENAI", "OPENAI/a.txt", "hello world " * 30)])
    assert eng.similar_entries("DOES/not-exist.txt") == []


def test_similar_empty_engine():
    eng = ChunkSearchEngine()
    assert eng.similar_entries("any") == []


# ── Route: /similar must win over the catch-all content route ───────────────────

client = TestClient(app, raise_server_exceptions=False)


def test_similar_route_unknown_provider_404():
    r = client.get("/prompts/NOTAPROVIDER/x.txt/similar")
    assert r.status_code == 404


def test_similar_route_returns_payload(monkeypatch):
    entries = [
        _entry("OPENAI", "OPENAI/a.txt", "safety restrictions harmful content " * 30),
        _entry("ANTHROPIC", "ANTHROPIC/b.txt", "safety restrictions harmful content " * 30),
    ]
    eng = _engine(entries)
    # Point the search route's engine at our tiny in-memory index.
    from src.api.routes import search as search_route
    monkeypatch.setattr(search_route, "_engine", eng)
    monkeypatch.setattr(search_route, "_all_entries", entries)
    # Pretend the file exists on disk so the route passes its existence check.
    monkeypatch.setattr(prompts_route.Path, "exists", lambda self: True)

    r = client.get("/prompts/OPENAI/a.txt/similar?top_k=3")
    assert r.status_code == 200
    body = r.json()
    assert body["file_path"] == "OPENAI/a.txt"
    assert all(s["file_path"] != "OPENAI/a.txt" for s in body["similar"])
