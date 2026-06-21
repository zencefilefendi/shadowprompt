"""
On-disk index cache (src/search/index_cache.py).

Verifies fingerprint stability/sensitivity and a save→load roundtrip that
preserves shared chunk.entry references, plus graceful handling of mismatches
and corruption.
"""

from pathlib import Path

import pytest

from src.models.prompt import PromptEntry
from src.search import index_cache as ic
from src.search.chunker import Chunker


def _entry(provider, fp, content):
    return PromptEntry(
        provider=provider, model="m", file_path=fp,
        extracted_date="2026-01-01", content=content, notes=None,
    )


@pytest.fixture
def entries():
    return [
        _entry("OPENAI", "OPENAI/a.txt", "you are a helpful assistant " * 20),
        _entry("ANTHROPIC", "ANTHROPIC/b.txt", "do not produce harmful content " * 20),
    ]


def test_fingerprint_stable(entries):
    fp1 = ic.fingerprint(entries, "lsa-256", 512, 256)
    fp2 = ic.fingerprint(entries, "lsa-256", 512, 256)
    assert fp1 == fp2


def test_fingerprint_changes_on_backend(entries):
    a = ic.fingerprint(entries, "lsa-256", 512, 256)
    b = ic.fingerprint(entries, "st-all-MiniLM-L6-v2", 512, 256)
    assert a != b


def test_fingerprint_changes_on_content(entries):
    a = ic.fingerprint(entries, "lsa-256", 512, 256)
    entries[0].content += " extra text changes the hash"
    b = ic.fingerprint(entries, "lsa-256", 512, 256)
    assert a != b


def test_fingerprint_changes_on_chunker_params(entries):
    a = ic.fingerprint(entries, "lsa-256", 512, 256)
    b = ic.fingerprint(entries, "lsa-256", 256, 128)
    assert a != b


def test_save_load_roundtrip(tmp_path, entries):
    path = tmp_path / "idx.pkl"
    chunker = Chunker(window=64, stride=32)
    chunks = []
    for e in entries:
        chunks.extend(chunker.chunk(e))
    vectors = [[0.1] * 4 for _ in chunks]
    fp = ic.fingerprint(entries, "lsa-256", 512, 256)

    assert ic.save(fp, "lsa-256", entries, chunks, vectors, embedder={"dummy": 1}, path=path) is True

    loaded = ic.load(fp, path=path)
    assert loaded is not None
    assert loaded.backend_id == "lsa-256"
    assert len(loaded.chunks) == len(chunks)
    # Shared references preserved: a reloaded chunk's entry is one of the
    # reloaded entries (same object), not a separate copy.
    assert loaded.chunks[0].entry in loaded.entries


def test_load_mismatch_returns_none(tmp_path, entries):
    path = tmp_path / "idx.pkl"
    fp = ic.fingerprint(entries, "lsa-256", 512, 256)
    ic.save(fp, "lsa-256", entries, [], [], embedder=None, path=path)
    assert ic.load("a-different-fingerprint", path=path) is None


def test_load_missing_returns_none(tmp_path):
    assert ic.load("whatever", path=tmp_path / "nope.pkl") is None


def test_load_corrupt_returns_none(tmp_path):
    path = tmp_path / "idx.pkl"
    path.write_bytes(b"not a pickle at all")
    assert ic.load("x", path=path) is None
