from src.search.search_engine import SearchEngine
from src.models.prompt import PromptEntry

ENTRIES = [
    PromptEntry("OPENAI", "ChatGPT-5", "a.txt", "2025-08-07",
                "you should not discuss harmful dangerous weapons violence content policy guidelines"),
    PromptEntry("ANTHROPIC", "Claude-4", "b.txt", "2025-06-01",
                "you are helpful harmless honest assistant safe ethical guidelines behavior"),
    PromptEntry("XAI", "Grok-4", "c.txt", "2025-07-10",
                "you run execute python code function data process api service output"),
]


def test_search_finds_relevant():
    engine = SearchEngine()
    engine.index(ENTRIES)
    results = engine.search("harmful content safety policy", top_k=2)
    providers = [r.entry.provider for r in results]
    assert "OPENAI" in providers or "ANTHROPIC" in providers


def test_search_returns_scores():
    engine = SearchEngine()
    engine.index(ENTRIES)
    results = engine.search("weapons dangerous", top_k=3)
    # LSA cosine scores are in [-1, 1]; sorted descending
    assert all(-1.0 <= r.score <= 1.0 for r in results)
    assert results[0].score >= results[-1].score


def test_search_top_k_limit():
    engine = SearchEngine()
    engine.index(ENTRIES)
    results = engine.search("assistant", top_k=2)
    assert len(results) == 2
