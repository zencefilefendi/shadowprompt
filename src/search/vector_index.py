"""
Pluggable approximate-nearest-neighbour index for chunk search.

Same philosophy as the embedder / rate-limit / billing backends: a brute-force
implementation is the **default** (numpy only, zero extra deps, exact results),
and an optional `hnswlib` backend kicks in only when it is both installed *and*
explicitly enabled via ``SHADOWPROMPT_ANN=hnsw``. If hnswlib is missing or fails
to build, we fall back to brute force — the product never crashes for an optional
dependency, and search behaviour is unchanged out of the box.

Vectors are L2-normalised by the embedder, so the inner product equals cosine
similarity; both backends rank by inner product and return ``(index, score)``
pairs sorted by descending score.
"""

from __future__ import annotations

import os
from typing import List, Sequence, Tuple


class BruteForceIndex:
    """Exact search via a single numpy matrix-vector product."""

    backend_id = "bruteforce"

    def __init__(self, vectors: Sequence[Sequence[float]]):
        import numpy as np

        self._matrix = (
            np.asarray(vectors, dtype=np.float32) if len(vectors) else None
        )
        self._count = len(vectors)

    def query(self, vector: Sequence[float], top_k: int) -> List[Tuple[int, float]]:
        if self._matrix is None or self._count == 0:
            return []
        import numpy as np

        q = np.asarray(vector, dtype=np.float32)
        scores = self._matrix @ q
        k = min(top_k, self._count) if top_k and top_k > 0 else self._count
        # argpartition for the top-k, then sort just those by score (desc).
        idx = np.argpartition(-scores, k - 1)[:k] if k < self._count else np.arange(self._count)
        idx = idx[np.argsort(-scores[idx])]
        return [(int(i), float(scores[i])) for i in idx]


class HnswIndex:
    """Approximate search via hnswlib (optional dependency)."""

    backend_id = "hnsw"

    def __init__(self, vectors: Sequence[Sequence[float]]):
        import hnswlib
        import numpy as np

        data = np.asarray(vectors, dtype=np.float32)
        self._count = len(data)
        dim = int(data.shape[1])
        # "ip" space ranks by inner product; with normalised vectors == cosine.
        self._index = hnswlib.Index(space="ip", dim=dim)
        self._index.init_index(max_elements=self._count, ef_construction=200, M=16)
        self._index.add_items(data, np.arange(self._count))
        self._index.set_ef(max(50, 0))

    def query(self, vector: Sequence[float], top_k: int) -> List[Tuple[int, float]]:
        if self._count == 0:
            return []
        import numpy as np

        k = min(top_k, self._count) if top_k and top_k > 0 else self._count
        self._index.set_ef(max(k * 2, 50))
        labels, distances = self._index.knn_query(np.asarray(vector, dtype=np.float32), k=k)
        # ip-space distance = 1 - inner_product → score = 1 - distance.
        return [(int(l), float(1.0 - d)) for l, d in zip(labels[0], distances[0])]


def make_index(vectors: Sequence[Sequence[float]]):
    """Pick the ANN backend: hnswlib when enabled+available, else brute force."""
    if os.environ.get("SHADOWPROMPT_ANN", "").lower() == "hnsw" and len(vectors):
        try:
            return HnswIndex(vectors)
        except Exception:  # pragma: no cover - optional dep / build issue
            pass
    return BruteForceIndex(vectors)
