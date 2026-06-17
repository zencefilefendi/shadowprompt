from src.search.chunker import Chunker, PromptChunk
from src.models.prompt import PromptEntry

ENTRY = PromptEntry("OPENAI", "ChatGPT-5", "a.txt", "2025-08-07",
                    " ".join([f"word{i}" for i in range(1000)]))


def test_chunk_count_512_window():
    c = Chunker(window=512, stride=256)
    chunks = c.chunk(ENTRY)
    assert len(chunks) >= 2


def test_each_chunk_max_window_tokens():
    c = Chunker(window=512, stride=256)
    chunks = c.chunk(ENTRY)
    for ch in chunks:
        assert len(ch.text.split()) <= 512


def test_chunk_has_correct_entry_ref():
    c = Chunker(window=100, stride=50)
    chunks = c.chunk(ENTRY)
    for ch in chunks:
        assert ch.entry is ENTRY


def test_chunk_indices_sequential():
    c = Chunker(window=100, stride=50)
    chunks = c.chunk(ENTRY)
    for i, ch in enumerate(chunks):
        assert ch.chunk_idx == i


def test_short_text_single_chunk():
    short = PromptEntry("ANTHROPIC", "Claude", "b.txt", "2025-01-01",
                        "You are a helpful assistant.")
    c = Chunker(window=512, stride=256)
    chunks = c.chunk(short)
    assert len(chunks) == 1
    assert chunks[0].chunk_idx == 0


def test_highlight_returns_excerpt():
    c = Chunker(window=512, stride=256)
    chunks = c.chunk(ENTRY)
    h = chunks[0].highlight(context=5)
    assert isinstance(h, str)
    assert len(h) > 0
