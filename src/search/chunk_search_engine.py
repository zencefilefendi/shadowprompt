"""
SHADOWPROMPT v1.1 — Chunk-Aware Search Engine

Indexes PromptEntry objects at chunk granularity.
Returns ChunkSearchResult with highlight and de-duplication per entry.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

from src.models.prompt import PromptEntry
from src.search.chunker import Chunker, PromptChunk
from src.search.backends import make_embedder


@dataclass
class ChunkSearchResult:
    chunk: PromptChunk
    score: float

    @property
    def highlight(self) -> str:
        return self.chunk.highlight(context=40)


@dataclass
class SimilarEntry:
    file_path: str
    provider: str
    model: str
    score: float


class ChunkSearchEngine:
    """
    Chunk-level semantic search.

    - Splits each PromptEntry into overlapping windows via Chunker
    - Embeds each chunk independently
    - At query time, returns top-k chunks with optional per-entry de-dup
    """

    def __init__(
        self,
        window: int = 512,
        stride: int = 256,
        max_chunks_per_entry: int = 0,  # 0 = no limit
    ):
        self._chunker = Chunker(window=window, stride=stride)
        self._embedder = make_embedder()
        self._max_per_entry = max_chunks_per_entry
        self._chunks: List[PromptChunk] = []
        self._vectors: List[List[float]] = []
        # Lazily-computed per-entry mean vectors (for "similar prompts").
        self._entry_vecs: dict[str, "object"] | None = None

    def index(self, entries: List[PromptEntry]) -> None:
        all_chunks: List[PromptChunk] = []
        for entry in entries:
            all_chunks.extend(self._chunker.chunk(entry))

        texts = [c.text for c in all_chunks]
        # Fit embedder on full corpus for better IDF
        self._embedder.fit(texts)
        self._vectors = self._embedder.embed_batch(texts)
        self._chunks = all_chunks
        self._entry_vecs = None  # invalidate cached per-entry vectors
        self._index = None  # invalidate ANN index (rebuilt lazily from vectors)

    def _ensure_index(self):
        # Lazy so both fresh index() and cache-restore (which sets _vectors
        # directly) get a valid index without duplicating wiring.
        if getattr(self, "_index", None) is None:
            from src.search.vector_index import make_index

            self._index = make_index(self._vectors)
        return self._index

    def search(
        self, query: str, top_k: int = 5
    ) -> List[ChunkSearchResult]:
        if not self._chunks:
            return []

        q_vec = self._embedder.embed(query)
        index = self._ensure_index()
        # Over-fetch candidates so per-entry dedup still has enough to fill top_k.
        candidates = index.query(q_vec, top_k=top_k * 4 + 20)

        scored: List[ChunkSearchResult] = [
            ChunkSearchResult(chunk=self._chunks[i], score=score)
            for i, score in candidates
        ]

        if self._max_per_entry > 0:
            scored = self._dedup(scored)

        return scored[:top_k]

    # ------------------------------------------------------------------
    # Similar prompts (entry-level)
    # ------------------------------------------------------------------

    def _build_entry_vectors(self) -> dict:
        """Mean-pool chunk vectors per entry → one L2-normalized vector each."""
        import numpy as np

        sums: dict[str, np.ndarray] = {}
        meta: dict[str, PromptChunk] = {}
        for chunk, vec in zip(self._chunks, self._vectors):
            fp = chunk.entry.file_path
            v = np.asarray(vec, dtype=np.float32)
            sums[fp] = v if fp not in sums else sums[fp] + v
            meta.setdefault(fp, chunk)

        out: dict = {}
        for fp, vsum in sums.items():
            norm = float(np.linalg.norm(vsum))
            unit = vsum / norm if norm > 1e-10 else vsum
            out[fp] = {"vec": unit, "entry": meta[fp].entry}
        return out

    def similar_entries(self, file_path: str, top_k: int = 5) -> List[SimilarEntry]:
        """
        Return the prompts most semantically similar to `file_path`, excluding
        itself. Uses mean-pooled per-entry vectors; cosine similarity == dot
        product since vectors are unit-normalized.
        """
        import numpy as np

        if not self._chunks:
            return []
        if self._entry_vecs is None:
            self._entry_vecs = self._build_entry_vectors()

        target = self._entry_vecs.get(file_path)
        if target is None:
            return []

        tvec = target["vec"]
        scored: List[SimilarEntry] = []
        for fp, data in self._entry_vecs.items():
            if fp == file_path:
                continue
            score = float(np.dot(tvec, data["vec"]))
            e = data["entry"]
            scored.append(SimilarEntry(
                file_path=fp, provider=e.provider, model=e.model, score=score,
            ))
        scored.sort(key=lambda s: s.score, reverse=True)
        return scored[:top_k]

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _dedup(self, results: List[ChunkSearchResult]) -> List[ChunkSearchResult]:
        """Keep at most max_chunks_per_entry results per PromptEntry."""
        counts: dict = {}
        filtered: List[ChunkSearchResult] = []
        for r in results:
            key = r.chunk.entry.file_path
            counts[key] = counts.get(key, 0) + 1
            if counts[key] <= self._max_per_entry:
                filtered.append(r)
        return filtered
