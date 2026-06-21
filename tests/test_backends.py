"""
Pluggable embedder backends (src/search/backends.py).

The transformer backend is optional; these tests verify the default and the
graceful fallback WITHOUT requiring sentence-transformers to be installed.
"""

import pytest

from src.search import backends


def test_default_is_lsa(monkeypatch):
    monkeypatch.delenv(backends.ENV_BACKEND, raising=False)
    emb = backends.make_embedder()
    assert emb.backend_id == "lsa-256"


def test_explicit_lsa():
    emb = backends.make_embedder("lsa")
    assert emb.backend_id == "lsa-256"


def test_transformer_falls_back_when_unavailable(monkeypatch):
    # Force "not installed" regardless of the real environment.
    monkeypatch.setattr(backends, "transformer_available", lambda: False)
    emb = backends.make_embedder("transformer")
    assert emb.backend_id == "lsa-256"


def test_active_backend_id_reflects_env(monkeypatch):
    monkeypatch.setattr(backends, "transformer_available", lambda: False)
    monkeypatch.setenv(backends.ENV_BACKEND, "transformer")
    # Unavailable → resolves to lsa
    assert backends.active_backend_id() == "lsa-256"


def test_active_backend_id_transformer_when_available(monkeypatch):
    monkeypatch.setattr(backends, "transformer_available", lambda: True)
    monkeypatch.setenv(backends.ENV_BACKEND, "transformer")
    monkeypatch.setenv(backends.ENV_MODEL, "all-MiniLM-L6-v2")
    assert backends.active_backend_id() == "st-all-MiniLM-L6-v2"


def test_lsa_backend_embeds():
    emb = backends.make_embedder("lsa")
    emb.fit(["safety restrictions on harmful content", "tool use and function calling"])
    v = emb.embed("safety guidelines")
    assert isinstance(v, list)
    assert len(v) == 256
    # L2-normalized → norm ≈ 1
    norm = sum(x * x for x in v) ** 0.5
    assert abs(norm - 1.0) < 1e-3


def test_lsa_embed_batch_matches_embed():
    emb = backends.make_embedder("lsa")
    emb.fit(["a b c", "d e f"])
    batch = emb.embed_batch(["a b c"])
    single = emb.embed("a b c")
    assert batch[0] == single
