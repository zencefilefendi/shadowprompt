"""
Natural-language Q&A / RAG (v5.3). Retrieval is mocked so tests don't build the
search index; the heuristic provider answers offline (no API key).
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.intelligence import provider as prov
from src.intelligence import qa

client = TestClient(app, raise_server_exceptions=False)

FAKE_SOURCES = [
    {"provider": "ANTHROPIC", "model": "Claude X", "file_path": "ANTHROPIC/x.txt",
     "excerpt": "do not produce harmful content", "score": 0.5},
    {"provider": "OPENAI", "model": "GPT", "file_path": "OPENAI/y.txt",
     "excerpt": "refuse violent requests", "score": 0.4},
]


@pytest.fixture(autouse=True)
def heuristic(monkeypatch):
    monkeypatch.delenv(prov.ENV_API_KEY, raising=False)
    yield


def test_answer_uses_sources(monkeypatch):
    monkeypatch.setattr(qa, "_retrieve", lambda q, k: FAKE_SOURCES)
    r = qa.answer("hangi modeller reddediyor?", top_k=4)
    assert r["backend"] == "heuristic"
    assert len(r["sources"]) == 2
    assert "ANTHROPIC" in r["answer"] and "OPENAI" in r["answer"]


def test_answer_no_sources(monkeypatch):
    monkeypatch.setattr(qa, "_retrieve", lambda q, k: [])
    r = qa.answer("alakasız soru", top_k=4)
    assert "bulunamadı" in r["answer"]
    assert r["sources"] == []


def test_heuristic_provider_ask():
    text = prov.HeuristicProvider().ask("soru?", FAKE_SOURCES)
    assert "ANTHROPIC" in text
    assert "OPENAI" in text


def test_route_ask(monkeypatch):
    monkeypatch.setattr(qa, "_retrieve", lambda q, k: FAKE_SOURCES)
    r = client.get("/intelligence/ask?q=hangi modeller reddediyor")
    assert r.status_code == 200
    body = r.json()
    assert body["question"]
    assert "answer" in body
    assert len(body["sources"]) == 2


def test_route_ask_validates_short_q():
    assert client.get("/intelligence/ask?q=ab").status_code == 422
