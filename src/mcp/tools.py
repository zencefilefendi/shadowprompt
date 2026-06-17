"""
MCP Tool implementations for SHADOWPROMPT.

Each tool is registered in TOOL_REGISTRY as:
    {
        "description": str,
        "schema": JSON Schema dict (MCP inputSchema),
        "fn": callable(**kwargs) → str | dict | list,
    }

Tools wire directly into existing backend modules — no HTTP roundtrip.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}


class ToolError(Exception):
    """Raised by tool handlers for expected failures (bad input, not found)."""


# ── Lazy-loaded singletons ───────────────────────────────────────────────────

_engine = None
_all_entries = None
_categorizer = None
_comparator = None


def _get_engine():
    global _engine, _all_entries
    if _engine is None:
        from src.search.chunk_search_engine import ChunkSearchEngine
        from src.search.chunker import Chunker
        from src.search.embedder import Embedder
        from src.parsers.file_parser import parse_prompt_file

        entries = []
        for suffix in ("*.txt", "*.md", "*.mkd"):
            for path in BASE.rglob(suffix):
                if path.parts[len(BASE.parts)] in PROVIDER_DIRS:
                    try:
                        e = parse_prompt_file(str(path.relative_to(BASE)), str(BASE))
                        entries.append(e)
                    except Exception:
                        continue

        chunker = Chunker(window=512, stride=256)
        embedder = Embedder()
        all_chunks = []
        for entry in entries:
            all_chunks.extend(chunker.chunk(entry))

        texts = [c.text for c in all_chunks]
        embedder.fit(texts)
        vectors = [embedder.embed(t) for t in texts]

        engine = ChunkSearchEngine(window=512, stride=256, max_chunks_per_entry=2)
        engine._chunker = chunker
        engine._embedder = embedder
        engine._chunks = all_chunks
        engine._vectors = vectors

        _engine = engine
        _all_entries = entries
    return _engine, _all_entries


def _get_categorizer():
    global _categorizer
    if _categorizer is None:
        from src.analysis.categorizer import PromptCategorizer
        _categorizer = PromptCategorizer()
    return _categorizer


def _get_comparator():
    global _comparator
    if _comparator is None:
        from src.analysis.comparator import ProviderComparator
        _comparator = ProviderComparator(data_dir=str(BASE))
    return _comparator


# ── Tool: search_prompts ─────────────────────────────────────────────────────

def tool_search_prompts(
    query: str,
    top_k: int = 5,
    provider: Optional[str] = None,
    fuzzy: bool = False,
) -> list:
    """Search system prompts using semantic similarity or fuzzy matching."""
    if not query.strip():
        raise ToolError("query must not be empty")
    if top_k < 1 or top_k > 30:
        raise ToolError("top_k must be between 1 and 30")

    from src.search.filters import SearchFilter, apply_filters, fuzzy_search

    engine, all_entries = _get_engine()
    prov_filter = provider.upper() if provider else None

    filtered = apply_filters(all_entries, SearchFilter(provider=prov_filter))

    if fuzzy:
        results = fuzzy_search(query, filtered, top_k=top_k)
    else:
        results = engine.search(query, entries=filtered, top_k=top_k)

    return [
        {
            "provider": r.provider,
            "model": r.model,
            "file": r.file,
            "score": round(r.score, 4) if r.score is not None else None,
            "highlight": r.highlight[:300] if r.highlight else "",
            "match_type": r.match_type,
        }
        for r in results
    ]


# ── Tool: get_prompt ─────────────────────────────────────────────────────────

def tool_get_prompt(provider: str, filename: str) -> dict:
    """Retrieve the full content and metadata of a specific system prompt."""
    if provider.upper() not in PROVIDER_DIRS:
        raise ToolError(f"Unknown provider: {provider}. Valid providers: {sorted(PROVIDER_DIRS)}")

    path = BASE / provider.upper() / filename
    if not path.exists():
        raise ToolError(f"Prompt not found: {provider}/{filename}")

    from src.parsers.file_parser import parse_prompt_file
    try:
        entry = parse_prompt_file(f"{provider.upper()}/{filename}", str(BASE))
    except Exception as e:
        raise ToolError(f"Failed to parse prompt: {e}")

    return {
        "provider": entry.provider,
        "model": entry.model,
        "file_path": entry.file_path,
        "extracted_date": entry.extracted_date,
        "word_count": entry.word_count,
        "hash": entry.hash,
        "content": entry.content,
    }


# ── Tool: diff_prompts ───────────────────────────────────────────────────────

def tool_diff_prompts(old_content: str, new_content: str) -> dict:
    """Compare two prompt texts and return a diff with severity analysis."""
    if not old_content.strip() or not new_content.strip():
        raise ToolError("Both old_content and new_content must be non-empty")

    from src.diff.prompt_diff import diff_prompts
    result = diff_prompts(old_content, new_content)

    return {
        "added_lines": result.added_lines,
        "removed_lines": result.removed_lines,
        "severity_score": round(result.severity_score, 4),
        "severity_label": (
            "critical" if result.severity_score >= 0.7 else
            "high" if result.severity_score >= 0.4 else
            "medium" if result.severity_score >= 0.2 else
            "low"
        ),
        "added_text": result.added_text[:1000],
        "removed_text": result.removed_text[:1000],
        "unified_diff": result.unified_diff[:3000],
    }


# ── Tool: scan_for_injection ─────────────────────────────────────────────────

def tool_scan_for_injection(text: str) -> dict:
    """Analyze text for prompt injection attacks, role-override attempts, and encoded threats."""
    if not text.strip():
        raise ToolError("text must not be empty")

    from src.security.injection_detector import InjectionDetector
    detector = InjectionDetector()
    report = detector.analyze(text)

    return {
        "threat_level": report.threat_level.value,
        "score": round(report.score, 4),
        "reasons": report.reasons,
        "safe": report.threat_level.value in ("safe", "low"),
    }


# ── Tool: get_categories ─────────────────────────────────────────────────────

def tool_get_categories(provider: str, filename: str) -> dict:
    """Categorize a system prompt across 8 dimensions (safety, persona, jailbreak, etc.)."""
    if provider.upper() not in PROVIDER_DIRS:
        raise ToolError(f"Unknown provider: {provider}")

    path = BASE / provider.upper() / filename
    if not path.exists():
        raise ToolError(f"Prompt not found: {provider}/{filename}")

    from src.parsers.file_parser import parse_prompt_file
    try:
        entry = parse_prompt_file(f"{provider.upper()}/{filename}", str(BASE))
    except Exception as e:
        raise ToolError(f"Failed to parse: {e}")

    cat = _get_categorizer()
    result = cat.categorize(entry.content)

    return {
        "file_path": f"{provider.upper()}/{filename}",
        "model": entry.model,
        "top_categories": result.top_categories(3),
        "scores": {
            name: {
                "score": cs.score,
                "excerpt": cs.excerpt[:200],
            }
            for name, cs in result.scores.items()
        },
    }


# ── Tool: compare_providers ──────────────────────────────────────────────────

def tool_compare_providers(provider_a: str, provider_b: str) -> dict:
    """Compare two AI providers across all 8 category dimensions."""
    pa, pb = provider_a.upper(), provider_b.upper()
    for p in (pa, pb):
        if p not in PROVIDER_DIRS:
            raise ToolError(f"Unknown provider: {p}. Valid: {sorted(PROVIDER_DIRS)}")
    if pa == pb:
        raise ToolError("provider_a and provider_b must be different")

    comp = _get_comparator()
    result = comp.compare(pa, pb)
    if result is None:
        raise ToolError(f"Could not build profiles. Do both providers have prompt files in the data dir?")

    return {
        "insight": result.insight,
        "provider_a": {
            "provider": result.provider_a.provider,
            "prompt_count": result.provider_a.prompt_count,
            "scores": result.provider_a.scores,
            "top_categories": result.provider_a.top_categories,
        },
        "provider_b": {
            "provider": result.provider_b.provider,
            "prompt_count": result.provider_b.prompt_count,
            "scores": result.provider_b.scores,
            "top_categories": result.provider_b.top_categories,
        },
        "delta": result.delta,
    }


# ── Tool: list_providers ─────────────────────────────────────────────────────

def tool_list_providers() -> list:
    """List all providers with available system prompts and their file counts."""
    results = []
    for provider in sorted(PROVIDER_DIRS):
        d = BASE / provider
        if d.is_dir():
            files = list(d.glob("*.txt")) + list(d.glob("*.md"))
            if files:
                results.append({"provider": provider, "prompt_count": len(files)})
    return sorted(results, key=lambda x: x["prompt_count"], reverse=True)


# ── Registry ─────────────────────────────────────────────────────────────────

TOOL_REGISTRY: dict[str, dict] = {
    "search_prompts": {
        "description": (
            "Search AI system prompts using semantic similarity or fuzzy matching. "
            "Returns ranked results with highlighted matching excerpts."
        ),
        "schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query text"},
                "top_k": {"type": "integer", "description": "Number of results to return (1-30)", "default": 5},
                "provider": {"type": "string", "description": "Filter by provider (e.g. OPENAI, ANTHROPIC)"},
                "fuzzy": {"type": "boolean", "description": "Use fuzzy/typo-tolerant search instead of semantic", "default": False},
            },
            "required": ["query"],
        },
        "fn": tool_search_prompts,
    },
    "get_prompt": {
        "description": (
            "Retrieve the full content and metadata of a specific AI system prompt by provider and filename."
        ),
        "schema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider name (e.g. OPENAI, ANTHROPIC, XAI)"},
                "filename": {"type": "string", "description": "Filename within the provider directory (e.g. chatgpt-01-01-2025.txt)"},
            },
            "required": ["provider", "filename"],
        },
        "fn": tool_get_prompt,
    },
    "diff_prompts": {
        "description": (
            "Compare two prompt texts and return a unified diff with severity scoring. "
            "Useful for detecting what changed between versions of a system prompt."
        ),
        "schema": {
            "type": "object",
            "properties": {
                "old_content": {"type": "string", "description": "Original prompt text"},
                "new_content": {"type": "string", "description": "Updated prompt text"},
            },
            "required": ["old_content", "new_content"],
        },
        "fn": tool_diff_prompts,
    },
    "scan_for_injection": {
        "description": (
            "Analyze text for prompt injection attacks, role-override attempts, leetspeak encoding, "
            "and other manipulation techniques. Returns threat level and detected signals."
        ),
        "schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to scan for injection patterns"},
            },
            "required": ["text"],
        },
        "fn": tool_scan_for_injection,
    },
    "get_categories": {
        "description": (
            "Categorize a system prompt across 8 dimensions: safety_restrictions, persona_definition, "
            "tool_use, memory_policy, output_format, political_framing, copyright, jailbreak_resistance. "
            "Returns 0.0-1.0 scores and supporting excerpts."
        ),
        "schema": {
            "type": "object",
            "properties": {
                "provider": {"type": "string", "description": "Provider name (e.g. OPENAI)"},
                "filename": {"type": "string", "description": "Filename within provider directory"},
            },
            "required": ["provider", "filename"],
        },
        "fn": tool_get_categories,
    },
    "compare_providers": {
        "description": (
            "Compare two AI providers across all 8 category dimensions. "
            "Returns delta scores, an insight sentence, and radar chart data."
        ),
        "schema": {
            "type": "object",
            "properties": {
                "provider_a": {"type": "string", "description": "First provider (e.g. OPENAI)"},
                "provider_b": {"type": "string", "description": "Second provider (e.g. ANTHROPIC)"},
            },
            "required": ["provider_a", "provider_b"],
        },
        "fn": tool_compare_providers,
    },
    "list_providers": {
        "description": "List all AI providers with available system prompts and their file counts.",
        "schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "fn": tool_list_providers,
    },
}
