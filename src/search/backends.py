"""
Pluggable embedder backends.

The default backend is the dependency-free LSA embedder (TF-IDF + SVD). When
`SHADOWPROMPT_EMBEDDER=transformer` is set AND `sentence-transformers` is
installed, `make_embedder()` returns a transformer-backed embedder
(all-MiniLM-L6-v2, 384-dim) which produces far better semantic matches.

If the transformer backend is requested but its dependency is missing, we log a
warning and gracefully fall back to LSA — the API never fails to start because
of an optional dependency.

Every backend implements the same minimal interface (matching sentence-
transformers): `fit(texts) -> self`, `embed(text) -> list[float]`,
`embed_batch(texts) -> list[list[float]]`, plus a `backend_id` that is folded
into the index-cache fingerprint so switching backends invalidates the cache.
"""

from __future__ import annotations

import os
from typing import List, Protocol, runtime_checkable

from src.observability.logging import get_logger
from src.search.embedder import Embedder as LsaEmbedder

_log = get_logger("shadowprompt.search")

ENV_BACKEND = "SHADOWPROMPT_EMBEDDER"
ENV_MODEL = "SHADOWPROMPT_EMBED_MODEL"
DEFAULT_MODEL = "all-MiniLM-L6-v2"


@runtime_checkable
class EmbedderBackend(Protocol):
    backend_id: str

    def fit(self, texts: List[str]) -> "EmbedderBackend": ...
    def embed(self, text: str) -> List[float]: ...
    def embed_batch(self, texts: List[str]) -> List[List[float]]: ...


class _LsaBackend(LsaEmbedder):
    """LSA embedder tagged with a backend id (256-dim, zero-dependency)."""

    backend_id = "lsa-256"


class TransformerBackend:
    """
    sentence-transformers backend. Pretrained, so `fit` is a no-op. Encoding is
    batched and L2-normalized to keep cosine similarity == dot product, matching
    the LSA backend's contract.
    """

    def __init__(self, model_name: str = DEFAULT_MODEL):
        from sentence_transformers import SentenceTransformer  # lazy import

        self._model_name = model_name
        self._model = SentenceTransformer(model_name)
        self.backend_id = f"st-{model_name}"

    # Pickle by model NAME only — the heavy model is reloaded on unpickle so the
    # index cache stays small and portable.
    def __getstate__(self) -> dict:
        return {"_model_name": self._model_name, "backend_id": self.backend_id}

    def __setstate__(self, state: dict) -> None:
        from sentence_transformers import SentenceTransformer

        self._model_name = state["_model_name"]
        self.backend_id = state["backend_id"]
        self._model = SentenceTransformer(self._model_name)

    def fit(self, texts: List[str]) -> "TransformerBackend":
        return self  # pretrained — nothing to fit

    def embed(self, text: str) -> List[float]:
        vec = self._model.encode(text, normalize_embeddings=True)
        return vec.tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        vecs = self._model.encode(list(texts), normalize_embeddings=True, batch_size=64)
        return [v.tolist() for v in vecs]


def transformer_available() -> bool:
    """True if sentence-transformers can be imported."""
    try:
        import sentence_transformers  # noqa: F401
        return True
    except Exception:
        return False


def make_embedder(name: str | None = None) -> EmbedderBackend:
    """
    Construct the configured embedder backend.

    Resolution order: explicit `name` arg → SHADOWPROMPT_EMBEDDER env → "lsa".
    A requested transformer backend that cannot be loaded falls back to LSA.
    """
    requested = (name or os.environ.get(ENV_BACKEND, "lsa")).strip().lower()

    if requested in ("transformer", "st", "sentence-transformers"):
        if transformer_available():
            try:
                model = os.environ.get(ENV_MODEL, DEFAULT_MODEL)
                backend = TransformerBackend(model)
                _log.info("embedder_backend", extra={"backend": backend.backend_id})
                return backend  # type: ignore[return-value]
            except Exception as e:  # model download / load failure
                _log.warning(
                    "embedder_fallback",
                    extra={"requested": "transformer", "reason": str(e)},
                )
        else:
            _log.warning(
                "embedder_fallback",
                extra={"requested": "transformer", "reason": "sentence-transformers not installed"},
            )

    return _LsaBackend()


def active_backend_id() -> str:
    """The backend id that make_embedder() would currently produce (no model load)."""
    requested = os.environ.get(ENV_BACKEND, "lsa").strip().lower()
    if requested in ("transformer", "st", "sentence-transformers") and transformer_available():
        return f"st-{os.environ.get(ENV_MODEL, DEFAULT_MODEL)}"
    return "lsa-256"
