"""
Analysis API routes — v1.4

GET /analysis/categories/{provider}/{filename:path}
    → CategorizationResult for a single prompt file

GET /analysis/compare?a=OPENAI&b=ANTHROPIC
    → ComparisonResult with radar_data, delta, insight

GET /analysis/profiles
    → All provider profiles (scores for each category)

GET /analysis/trends/{provider}?category=safety_restrictions&months=12
    → TrendResult with monthly data points
"""

from fastapi import APIRouter, HTTPException, Query
from pathlib import Path

from src.analysis.categorizer import get_categorizer
from src.analysis.comparator import ProviderComparator
from src.analysis.trends import TrendAnalyzer, CATEGORIES
from src.analysis.archaeology import find_shared_patterns
from src.parsers.file_parser import parse_prompt_file

router = APIRouter()

_SUFFIXES = {".txt", ".md", ".mkd"}

from src.paths import PROJECT_ROOT as BASE
PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}

_comparator = ProviderComparator(data_dir=str(BASE))
_trend_analyzer = TrendAnalyzer(db_path=str(BASE / "data" / "versions.db"))


@router.get("/categories/{provider}/{filename:path}")
def get_categories(provider: str, filename: str):
    """Categorize a single prompt and return scores + excerpts."""
    if provider.upper() not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail="Provider not found")

    path = BASE / provider / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Prompt not found")

    try:
        entry = parse_prompt_file(f"{provider}/{filename}", str(BASE))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    cat = get_categorizer()
    result = cat.categorize(entry.content)

    return {
        "file_path": f"{provider}/{filename}",
        "provider": provider.upper(),
        "model": entry.model,
        "categories": {
            name: {
                "score": cs.score,
                "excerpt": cs.excerpt,
                "matched_signals": cs.matched_signals,
            }
            for name, cs in result.scores.items()
        },
        "top_categories": result.top_categories(3),
    }


@router.get("/compare")
def compare_providers(
    a: str = Query(..., description="Provider A, e.g. OPENAI"),
    b: str = Query(..., description="Provider B, e.g. ANTHROPIC"),
):
    """Compare two providers across all 8 categories."""
    pa, pb = a.upper(), b.upper()
    if pa not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail=f"Provider not found: {a}")
    if pb not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail=f"Provider not found: {b}")

    result = _comparator.compare(pa, pb)
    if result is None:
        raise HTTPException(status_code=404, detail="Could not build profile for one or both providers (no prompt files found)")

    return {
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
        "radar_data": result.radar_data,
        "insight": result.insight,
    }


@router.get("/profiles")
def all_profiles():
    """Return category profiles for every provider found in data dir."""
    profiles = _comparator.all_profiles()
    return [
        {
            "provider": p.provider,
            "prompt_count": p.prompt_count,
            "scores": p.scores,
            "top_categories": p.top_categories,
        }
        for p in profiles
    ]


@router.get("/policy-matrix")
def policy_matrix():
    """
    Provider × category policy grid: "who restricts what". Each cell is a
    provider's average emphasis (0–1) on a category — a heatmap-ready comparison
    of how differently vendors instruct their models.
    """
    profiles = _comparator.all_profiles()
    profiles = sorted(profiles, key=lambda p: p.prompt_count, reverse=True)
    return {
        "categories": list(CATEGORIES),
        "providers": [
            {"provider": p.provider, "prompt_count": p.prompt_count, "scores": p.scores}
            for p in profiles
        ],
    }


def _load_provider_contents() -> list[tuple[str, str]]:
    """(provider, content) for every prompt — walks only provider dirs."""
    out: list[tuple[str, str]] = []
    for prov in PROVIDER_DIRS:
        d = BASE / prov
        if not d.is_dir():
            continue
        for path in d.rglob("*"):
            if path.is_file() and path.suffix in _SUFFIXES:
                try:
                    entry = parse_prompt_file(str(path.relative_to(BASE)), str(BASE))
                    out.append((entry.provider, entry.content))
                except Exception:
                    continue
    return out


@router.get("/archaeology")
def prompt_archaeology(
    min_providers: int = Query(2, ge=2, le=25,
                               description="Phrase must appear in at least this many providers"),
    min_words: int = Query(6, ge=3, le=30, description="Minimum phrase length in words"),
    limit: int = Query(30, ge=1, le=200),
):
    """
    Cross-provider pattern detection: phrases that appear near-identically across
    multiple vendors' system prompts — the shared scaffolding DNA.
    """
    entries = _load_provider_contents()
    patterns = find_shared_patterns(
        entries, min_providers=min_providers, min_words=min_words, limit=limit,
    )
    return {
        "count": len(patterns),
        "min_providers": min_providers,
        "total_prompts": len(entries),
        "patterns": [
            {"pattern": p.pattern, "providers": p.providers, "provider_count": p.provider_count}
            for p in patterns
        ],
    }


@router.get("/trends/{provider}")
def provider_trends(
    provider: str,
    category: str = Query(default="safety_restrictions", description=f"One of: {', '.join(CATEGORIES)}"),
    months: int = Query(default=12, ge=1, le=60),
):
    """Return monthly trend data for a provider + category."""
    if provider.upper() not in PROVIDER_DIRS:
        raise HTTPException(status_code=404, detail=f"Provider not found: {provider}")
    if category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Unknown category. Valid: {CATEGORIES}")

    result = _trend_analyzer.trend(provider.upper(), category, months)
    if result is None:
        raise HTTPException(status_code=404, detail="No trend data available")

    return {
        "provider": result.provider,
        "category": result.category,
        "months": months,
        "direction": result.direction,
        "delta_total": result.delta_total,
        "points": [
            {"date": p.date, "score": p.score, "version_count": p.version_count}
            for p in result.points
        ],
    }
