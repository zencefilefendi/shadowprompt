from src.search.chunk_search_engine import ChunkSearchEngine, ChunkSearchResult
from src.models.prompt import PromptEntry

ENTRIES = [
    PromptEntry("OPENAI", "ChatGPT-5", "a.txt", "2025-08-07",
                "you should not discuss harmful dangerous weapons violence content policy guidelines "
                * 20),  # long enough for multiple chunks
    PromptEntry("ANTHROPIC", "Claude-4", "b.txt", "2025-06-01",
                "you are helpful harmless honest assistant safe ethical guidelines behavior trust "
                * 20),
    PromptEntry("XAI", "Grok-4", "c.txt", "2025-07-10",
                "you run execute python code function data process api service output request "
                * 20),
]


def test_chunk_search_finds_relevant():
    engine = ChunkSearchEngine()
    engine.index(ENTRIES)
    results = engine.search("harmful dangerous weapons policy", top_k=3)
    providers = [r.chunk.entry.provider for r in results]
    assert "OPENAI" in providers


def test_chunk_search_result_has_highlight():
    engine = ChunkSearchEngine()
    engine.index(ENTRIES)
    results = engine.search("harmful content policy", top_k=2)
    for r in results:
        assert isinstance(r.highlight, str)
        assert len(r.highlight) > 0


def test_chunk_search_sorted_descending():
    engine = ChunkSearchEngine()
    engine.index(ENTRIES)
    results = engine.search("python code execute", top_k=3)
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_multi_chunk_dedup_per_entry():
    """Same entry should not dominate all top_k slots via chunk duplication."""
    engine = ChunkSearchEngine(max_chunks_per_entry=1)
    engine.index(ENTRIES)
    results = engine.search("you are", top_k=3)
    seen_entries = [r.chunk.entry.file_path for r in results]
    assert len(seen_entries) == len(set(seen_entries)), "Duplicate entries in results"


def test_chunk_search_top_k_respected():
    engine = ChunkSearchEngine()
    engine.index(ENTRIES)
    results = engine.search("assistant", top_k=2)
    assert len(results) <= 2
