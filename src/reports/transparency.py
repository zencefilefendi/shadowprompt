"""
Automated "AI Transparency Report" — a single, shareable digest of what the
archive reveals about how major vendors instruct their models.

It is a *composition* layer: it does no new analysis of its own, it stitches
together signals the platform already computes — provider category profiles
(`ProviderComparator`) and cross-provider shared phrasing (`find_shared_patterns`)
— into one structured report plus a Markdown rendering suitable for a web page,
an SEO landing doc, or a social post.

The comparator and the prompt-content loader are injected, so the report can be
built against fixtures in tests without touching the data directory.
"""

from __future__ import annotations

import time
from typing import Callable, List, Optional, Sequence, Tuple

from src.analysis.trends import CATEGORIES
from src.analysis.archaeology import find_shared_patterns


def build_report(
    comparator,
    content_loader: Optional[Callable[[], Sequence[Tuple[str, str]]]] = None,
    *,
    top_patterns: int = 8,
    min_pattern_providers: int = 3,
) -> dict:
    """Assemble the transparency report as a structured dict."""
    profiles = list(comparator.all_profiles())
    profiles.sort(key=lambda p: p.prompt_count, reverse=True)

    total_prompts = sum(p.prompt_count for p in profiles)

    # Per-category landscape: average emphasis across providers + the leader.
    landscape = []
    for cat in CATEGORIES:
        scored = [(p.provider, p.scores.get(cat, 0.0)) for p in profiles]
        avg = round(sum(s for _, s in scored) / len(scored), 4) if scored else 0.0
        leader, leader_score = max(scored, key=lambda t: t[1], default=("—", 0.0))
        landscape.append({
            "category": cat,
            "avg": avg,
            "leader": leader,
            "leader_score": round(leader_score, 4),
        })

    # Overall "instruction density": mean score across all categories.
    def _density(p) -> float:
        vals = [p.scores.get(c, 0.0) for c in CATEGORIES]
        return round(sum(vals) / len(vals), 4) if vals else 0.0

    ranking = sorted(
        ({"provider": p.provider, "prompt_count": p.prompt_count, "density": _density(p)}
         for p in profiles),
        key=lambda r: r["density"],
        reverse=True,
    )

    # Shared scaffolding DNA across vendors (optional — only if a loader is given).
    shared_dna: List[dict] = []
    if content_loader is not None:
        try:
            entries = content_loader()
            patterns = find_shared_patterns(
                entries, min_providers=min_pattern_providers, limit=top_patterns,
            )
            shared_dna = [
                {"pattern": p.pattern, "provider_count": p.provider_count,
                 "providers": p.providers}
                for p in patterns
            ]
        except Exception:
            shared_dna = []

    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "totals": {
            "providers": len(profiles),
            "prompts": total_prompts,
            "categories": len(CATEGORIES),
        },
        "category_landscape": landscape,
        "instruction_density_ranking": ranking,
        "shared_dna": shared_dna,
    }


def to_markdown(report: dict) -> str:
    """Render the report as a self-contained Markdown document."""
    t = report["totals"]
    lines: List[str] = []
    lines.append("# AI Transparency Report")
    lines.append("")
    lines.append(f"*Generated {report['generated_at']} by SHADOWPROMPT.*")
    lines.append("")
    lines.append(
        f"Across **{t['providers']} providers** and **{t['prompts']} system prompts**, "
        f"analysed over **{t['categories']} behavioural categories**."
    )
    lines.append("")

    lines.append("## Instruction-density ranking")
    lines.append("")
    lines.append("Which vendors pack the most behavioural instruction into their prompts.")
    lines.append("")
    lines.append("| Rank | Provider | Prompts | Density |")
    lines.append("|---|---|---|---|")
    for i, r in enumerate(report["instruction_density_ranking"], 1):
        lines.append(f"| {i} | {r['provider']} | {r['prompt_count']} | {r['density']:.3f} |")
    lines.append("")

    lines.append("## Category landscape")
    lines.append("")
    lines.append("Average emphasis per category, and the provider that leans on it most.")
    lines.append("")
    lines.append("| Category | Avg | Leader | Leader score |")
    lines.append("|---|---|---|---|")
    for c in report["category_landscape"]:
        lines.append(
            f"| {c['category']} | {c['avg']:.3f} | {c['leader']} | {c['leader_score']:.3f} |"
        )
    lines.append("")

    if report["shared_dna"]:
        lines.append("## Shared scaffolding DNA")
        lines.append("")
        lines.append("Phrases appearing near-identically across multiple vendors' prompts.")
        lines.append("")
        for d in report["shared_dna"]:
            lines.append(f"- _{d['pattern']}_ — {d['provider_count']} providers "
                         f"({', '.join(d['providers'])})")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("Data: [SHADOWPROMPT](https://github.com/zencefilefendi/shadowprompt) — "
                 "AI system-prompt transparency database.")
    return "\n".join(lines)
