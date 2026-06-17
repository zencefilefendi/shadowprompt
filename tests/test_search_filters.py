"""v1.1 — advanced search filter + fuzzy match tests."""
from src.search.filters import SearchFilter, apply_filters, fuzzy_search
from src.models.prompt import PromptEntry

ENTRIES = [
    PromptEntry("OPENAI",     "ChatGPT-5", "OPENAI/a.txt",    "2025-08-07", "harmful weapons violence policy" * 10),
    PromptEntry("ANTHROPIC",  "Claude-4",  "ANTHROPIC/b.txt", "2025-06-01", "helpful harmless honest assistant" * 10),
    PromptEntry("XAI",        "Grok-4",    "XAI/c.txt",       "2025-07-10", "python code function execute api" * 10),
    PromptEntry("OPENAI",     "GPT-4o",    "OPENAI/d.txt",    "2024-11-01", "image generation dalle dalle dalle" * 10),
]


# ── provider filter ────────────────────────────────────────────────────────

def test_filter_by_provider():
    f = SearchFilter(provider="OPENAI")
    result = apply_filters(ENTRIES, f)
    assert all(e.provider == "OPENAI" for e in result)
    assert len(result) == 2


def test_filter_provider_case_insensitive():
    f = SearchFilter(provider="openai")
    result = apply_filters(ENTRIES, f)
    assert len(result) == 2


# ── date filter ───────────────────────────────────────────────────────────

def test_filter_after_date():
    f = SearchFilter(after="2025-01-01")
    result = apply_filters(ENTRIES, f)
    assert all(e.extracted_date >= "2025-01-01" for e in result)
    assert len(result) == 3


def test_filter_before_date():
    f = SearchFilter(before="2025-01-01")
    result = apply_filters(ENTRIES, f)
    assert all(e.extracted_date < "2025-01-01" for e in result)
    assert len(result) == 1


# ── word count filter ─────────────────────────────────────────────────────

def test_filter_min_words():
    # All entries have 40-50 words (10x short phrase)
    f = SearchFilter(min_words=30)
    result = apply_filters(ENTRIES, f)
    assert len(result) == 4  # all pass

    f2 = SearchFilter(min_words=10000)
    result2 = apply_filters(ENTRIES, f2)
    assert len(result2) == 0


# ── combined filters ──────────────────────────────────────────────────────

def test_combined_provider_and_date():
    f = SearchFilter(provider="OPENAI", after="2025-01-01")
    result = apply_filters(ENTRIES, f)
    assert len(result) == 1
    assert result[0].model == "ChatGPT-5"


# ── fuzzy search ──────────────────────────────────────────────────────────

def test_fuzzy_finds_typo():
    results = fuzzy_search("violnece", ENTRIES, threshold=70)
    providers = [e.provider for e in results]
    assert "OPENAI" in providers


def test_fuzzy_no_match_below_threshold():
    results = fuzzy_search("xyzabcqwerty", ENTRIES, threshold=90)
    assert len(results) == 0


def test_fuzzy_exact_match():
    results = fuzzy_search("python", ENTRIES, threshold=80)
    assert any(e.provider == "XAI" for e in results)
