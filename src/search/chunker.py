"""
SHADOWPROMPT v1.1 — Prompt Chunker

Splits a PromptEntry into overlapping token windows.
Used by ChunkSearchEngine for sub-prompt retrieval.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from src.models.prompt import PromptEntry


@dataclass
class PromptChunk:
    entry: "PromptEntry"
    chunk_idx: int
    text: str
    token_start: int   # index into the token list of the full prompt
    token_end: int

    def highlight(self, context: int = 30) -> str:
        """Return first `context` words as a preview excerpt."""
        words = self.text.split()
        return " ".join(words[:context]) + ("…" if len(words) > context else "")


class Chunker:
    """
    Sliding-window chunker over whitespace tokens.

    Args:
        window: max tokens per chunk (default 512)
        stride: step size between chunk starts (default 256 — 50% overlap)
    """

    def __init__(self, window: int = 512, stride: int = 256):
        if stride <= 0 or stride > window:
            raise ValueError("stride must be > 0 and <= window")
        self.window = window
        self.stride = stride

    def chunk(self, entry: "PromptEntry") -> List[PromptChunk]:
        tokens = entry.content.split()
        if not tokens:
            return [PromptChunk(entry=entry, chunk_idx=0, text="",
                                token_start=0, token_end=0)]

        chunks: List[PromptChunk] = []
        start = 0
        idx = 0

        while start < len(tokens):
            end = min(start + self.window, len(tokens))
            text = " ".join(tokens[start:end])
            chunks.append(PromptChunk(
                entry=entry,
                chunk_idx=idx,
                text=text,
                token_start=start,
                token_end=end,
            ))
            if end == len(tokens):
                break
            start += self.stride
            idx += 1

        return chunks
