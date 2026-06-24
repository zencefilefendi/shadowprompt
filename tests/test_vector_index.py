"""
Pluggable ANN index (v6.2). Brute-force is the default & exact; hnswlib is an
optional, env-gated backend that falls back gracefully when unavailable.
"""

import importlib

import pytest

from src.search.vector_index import BruteForceIndex, make_index


# Three unit-ish vectors in 3-D; nearest to [1,0,0] is index 0, then 2, then 1.
VECTORS = [
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
    [0.9, 0.1, 0.0],
]


def test_bruteforce_ranks_by_inner_product():
    idx = BruteForceIndex(VECTORS)
    out = idx.query([1.0, 0.0, 0.0], top_k=3)
    order = [i for i, _ in out]
    assert order[0] == 0
    assert order[1] == 2  # 0.9 beats the orthogonal vector
    assert out[0][1] == pytest.approx(1.0)


def test_bruteforce_top_k_limit():
    idx = BruteForceIndex(VECTORS)
    assert len(idx.query([1.0, 0.0, 0.0], top_k=1)) == 1


def test_bruteforce_empty():
    idx = BruteForceIndex([])
    assert idx.query([1.0, 0.0, 0.0], top_k=5) == []


def test_make_index_defaults_to_bruteforce(monkeypatch):
    monkeypatch.delenv("SHADOWPROMPT_ANN", raising=False)
    assert make_index(VECTORS).backend_id == "bruteforce"


def test_make_index_hnsw_falls_back_when_unavailable(monkeypatch):
    """ANN=hnsw but hnswlib missing → brute force, never crashes."""
    monkeypatch.setenv("SHADOWPROMPT_ANN", "hnsw")
    if importlib.util.find_spec("hnswlib") is None:
        assert make_index(VECTORS).backend_id == "bruteforce"
    else:  # pragma: no cover - only when the optional dep is installed
        assert make_index(VECTORS).backend_id in ("hnsw", "bruteforce")


def test_engine_search_uses_index_unchanged():
    """End-to-end: the engine still returns sensible results through the index."""
    from src.models.prompt import PromptEntry
    from src.search.chunk_search_engine import ChunkSearchEngine

    entries = [
        PromptEntry(provider="ACME", model="m1", file_path="a.md",
                    extracted_date="2026-01-01",
                    content="You must refuse to give medical advice."),
        PromptEntry(provider="ACME", model="m2", file_path="b.md",
                    extracted_date="2026-01-01",
                    content="You can write poems and limericks about cats."),
    ]
    eng = ChunkSearchEngine()
    eng.index(entries)
    hits = eng.search("medical advice refusal", top_k=2)
    assert hits
    assert "medical" in hits[0].chunk.text.lower()
