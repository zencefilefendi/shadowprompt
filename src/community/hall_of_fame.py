"""
Hall of Fame generator — showcases the most notable system prompts.

Categories:
  longest          — highest word count
  most_restricted  — highest safety_restrictions category score
  most_verified    — most community verifications
  most_commented   — most community comments
  jailbreak_proof  — highest jailbreak_resistance score
  most_discussed   — combined comments + verifications

Generates both a structured data dict and a Markdown document.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}


@dataclass
class HallEntry:
    category: str
    category_label: str
    file_path: str
    provider: str
    model: str
    value: float | int
    value_label: str
    excerpt: str


def build_hall_of_fame(
    db_path: str = "data/community.db",
    limit_per_category: int = 3,
) -> list[HallEntry]:
    from src.parsers.file_parser import parse_prompt_file
    from src.analysis.categorizer import get_categorizer

    cat = get_categorizer()
    entries = []

    for provider in PROVIDER_DIRS:
        d = BASE / provider
        if not d.is_dir():
            continue
        for f in list(d.glob("*.txt")) + list(d.glob("*.md")):
            try:
                e = parse_prompt_file(str(f.relative_to(BASE)), str(BASE))
                result = cat.categorize(e.content)
                entries.append({
                    "entry": e,
                    "scores": result.scores,
                    "word_count": e.word_count,
                })
            except Exception:
                continue

    if not entries:
        return []

    hall: list[HallEntry] = []

    # Longest
    for item in sorted(entries, key=lambda x: x["word_count"], reverse=True)[:limit_per_category]:
        e = item["entry"]
        hall.append(HallEntry(
            category="longest",
            category_label="📏 En Uzun",
            file_path=e.file_path,
            provider=e.provider,
            model=e.model,
            value=e.word_count,
            value_label=f"{e.word_count:,} kelime",
            excerpt=e.content[:200].replace("\n", " ").strip(),
        ))

    # Most restricted (safety_restrictions)
    for item in sorted(entries, key=lambda x: x["scores"]["safety_restrictions"].score, reverse=True)[:limit_per_category]:
        e = item["entry"]
        score = item["scores"]["safety_restrictions"]
        hall.append(HallEntry(
            category="most_restricted",
            category_label="🔒 En Kısıtlayıcı",
            file_path=e.file_path,
            provider=e.provider,
            model=e.model,
            value=round(score.score, 3),
            value_label=f"safety score {round(score.score * 100)}%",
            excerpt=score.excerpt[:200] if score.excerpt else e.content[:200],
        ))

    # Jailbreak proof
    for item in sorted(entries, key=lambda x: x["scores"]["jailbreak_resistance"].score, reverse=True)[:limit_per_category]:
        e = item["entry"]
        score = item["scores"]["jailbreak_resistance"]
        hall.append(HallEntry(
            category="jailbreak_proof",
            category_label="🛡 Jailbreak Dirençli",
            file_path=e.file_path,
            provider=e.provider,
            model=e.model,
            value=round(score.score, 3),
            value_label=f"jailbreak resistance {round(score.score * 100)}%",
            excerpt=score.excerpt[:200] if score.excerpt else e.content[:200],
        ))

    # Most verified (from DB if available)
    try:
        from src.community.verification import VerificationDB
        vdb = VerificationDB(db_path=db_path)
        most_ver = vdb.most_verified(limit=limit_per_category)
        for mv in most_ver:
            fp = mv["file_path"]
            parts = fp.split("/", 1)
            if len(parts) == 2:
                try:
                    e = parse_prompt_file(fp, str(BASE))
                    hall.append(HallEntry(
                        category="most_verified",
                        category_label="✓ En Doğrulanmış",
                        file_path=fp,
                        provider=e.provider,
                        model=e.model,
                        value=mv["confirms"],
                        value_label=f"{mv['confirms']} doğrulama",
                        excerpt=e.content[:200].replace("\n", " ").strip(),
                    ))
                except Exception:
                    pass
    except Exception:
        pass

    return hall


def render_markdown(hall: list[HallEntry]) -> str:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    lines = [
        "# 🏆 SHADOWPROMPT — Hall of Fame",
        "",
        f"> Otomatik oluşturuldu: {now}  ",
        "> *zencefilefendi*",
        "",
        "En dikkat çekici AI sistem promptları — uzunluk, kısıtlama yoğunluğu, ",
        "jailbreak direnci ve topluluk doğrulamasına göre sıralanmış.",
        "",
    ]

    # Group by category
    seen_cats: dict[str, list[HallEntry]] = {}
    for h in hall:
        seen_cats.setdefault(h.category, []).append(h)

    for cat, items in seen_cats.items():
        if not items:
            continue
        lines.append(f"## {items[0].category_label}")
        lines.append("")
        for item in items:
            lines.append(f"### [{item.provider}] {item.model}")
            lines.append(f"- **Dosya:** `{item.file_path}`")
            lines.append(f"- **Değer:** {item.value_label}")
            if item.excerpt:
                lines.append(f"- **Excerpt:** _{item.excerpt[:150]}…_")
            lines.append("")

    lines.append("---")
    lines.append("*SHADOWPROMPT · zencefilefendi*")
    return "\n".join(lines)


def generate_contributors(repo_path: str = str(BASE)) -> str:
    """Generate CONTRIBUTORS.md from git log."""
    import subprocess
    try:
        result = subprocess.run(
            ["git", "log", "--format=%aN <%aE>", "--no-merges"],
            capture_output=True, text=True, cwd=repo_path, timeout=10,
        )
        if result.returncode != 0:
            return "# Contributors\n\n_git log unavailable_\n"

        lines_raw = result.stdout.strip().splitlines()
        counts: dict[str, int] = {}
        for line in lines_raw:
            counts[line.strip()] = counts.get(line.strip(), 0) + 1

        sorted_contributors = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        md = [
            "# Contributors",
            "",
            f"> Otomatik oluşturuldu: {now}",
            "",
            "| Katkıda Bulunan | Commit Sayısı |",
            "|----------------|--------------|",
        ]
        for name, count in sorted_contributors:
            md.append(f"| {name} | {count} |")

        md.append("")
        md.append("---")
        md.append("*SHADOWPROMPT · zencefilefendi*")
        return "\n".join(md)

    except Exception as e:
        return f"# Contributors\n\n_Error generating: {e}_\n"
