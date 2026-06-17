from dataclasses import dataclass
from typing import List
from src.models.prompt import PromptEntry
from src.search.embedder import Embedder


@dataclass
class SearchResult:
    entry: PromptEntry
    score: float


class SearchEngine:
    def __init__(self):
        self._embedder = Embedder()
        self._entries: List[PromptEntry] = []
        self._vectors: List[List[float]] = []

    def index(self, entries: List[PromptEntry]):
        self._entries = entries
        texts = [e.content[:2000] for e in entries]
        self._vectors = self._embedder.embed_batch(texts)

    def search(self, query: str, top_k: int = 5) -> List[SearchResult]:
        q_vec = self._embedder.embed(query)
        scores = [
            SearchResult(entry=entry, score=sum(a * b for a, b in zip(q_vec, vec)))
            for vec, entry in zip(self._vectors, self._entries)
        ]
        scores.sort(key=lambda r: r.score, reverse=True)
        return scores[:top_k]
