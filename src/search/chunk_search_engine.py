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
from src.search.embedder import Embedder


@dataclass
class ChunkSearchResult:
    chunk: PromptChunk
    score: float

    @property
    def highlight(self) -> str:
        return self.chunk.highlight(context=40)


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
        self._embedder = Embedder()
        self._max_per_entry = max_chunks_per_entry
        self._chunks: List[PromptChunk] = []
        self._vectors: List[List[float]] = []

    def index(self, entries: List[PromptEntry]) -> None:
        all_chunks: List[PromptChunk] = []
        for entry in entries:
            all_chunks.extend(self._chunker.chunk(entry))

        texts = [c.text for c in all_chunks]
        # Fit embedder on full corpus for better IDF
        self._embedder.fit(texts)
        self._vectors = self._embedder.embed_batch(texts)
        self._chunks = all_chunks

    def search(
        self, query: str, top_k: int = 5
    ) -> List[ChunkSearchResult]:
        if not self._chunks:
            return []

        q_vec = self._embedder.embed(query)
        import numpy as np
        q = np.array(q_vec, dtype=np.float32)

        scored: List[ChunkSearchResult] = []
        for chunk, vec in zip(self._chunks, self._vectors):
            v = np.array(vec, dtype=np.float32)
            score = float(np.dot(q, v))
            scored.append(ChunkSearchResult(chunk=chunk, score=score))

        scored.sort(key=lambda r: r.score, reverse=True)

        if self._max_per_entry > 0:
            scored = self._dedup(scored)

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
