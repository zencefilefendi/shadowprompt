"""
Hall of Fame generator — showcases the most notable system prompts.

Categories:
  longest          — highest word count
  most_restricted  — highest safety_restrictions category score
  most_verified    — most community verifications
  most_commented   — most community comments
  jailbreak_proof  — highest jailbreak_resistance score
  most_discussed   — combined comments + verifications
  recently_changed — most monitor-detected changes in the last 30 days

Generates both a structured data dict and a Markdown document.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.paths import PROJECT_ROOT as BASE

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

    # Most commented (from DB)
    try:
        from src.community.comments import CommentsDB
        cdb = CommentsDB(db_path=db_path)
        for mc in cdb.most_commented(limit=limit_per_category):
            try:
                e = parse_prompt_file(mc["file_path"], str(BASE))
                hall.append(HallEntry(
                    category="most_commented",
                    category_label="💬 En Çok Yorumlanan",
                    file_path=mc["file_path"], provider=e.provider, model=e.model,
                    value=mc["count"], value_label=f"{mc['count']} yorum",
                    excerpt=e.content[:200].replace("\n", " ").strip(),
                ))
            except Exception:
                pass
    except Exception:
        pass

    # Most discussed (comments + verifications combined)
    try:
        for d in _most_discussed(db_path, limit_per_category):
            try:
                e = parse_prompt_file(d["file_path"], str(BASE))
                hall.append(HallEntry(
                    category="most_discussed",
                    category_label="🔥 En Çok Tartışılan",
                    file_path=d["file_path"], provider=e.provider, model=e.model,
                    value=d["total"],
                    value_label=f"{d['comments']} yorum + {d['verifications']} doğrulama",
                    excerpt=e.content[:200].replace("\n", " ").strip(),
                ))
            except Exception:
                pass
    except Exception:
        pass

    # Recently changed (from monitor.db, last 30 days)
    try:
        for ch in _recently_changed(db_path, limit_per_category):
            hall.append(HallEntry(
                category="recently_changed",
                category_label="🔄 Son Değişenler",
                file_path=ch["file_path"], provider=ch["provider"], model=ch["model"],
                value=ch["changes"], value_label=f"30 günde {ch['changes']} değişiklik",
                excerpt="",
            ))
    except Exception:
        pass

    return hall


def _most_discussed(db_path: str, limit: int) -> list[dict]:
    """Files ranked by (comments + verifications), highest first."""
    import sqlite3
    conn = sqlite3.connect(db_path)
    comments: dict[str, int] = {}
    verifs: dict[str, int] = {}
    try:
        for fp, c in conn.execute("SELECT file_path, COUNT(*) FROM comments GROUP BY file_path"):
            comments[fp] = c
    except sqlite3.OperationalError:
        pass
    try:
        for fp, c in conn.execute("SELECT file_path, COUNT(*) FROM verifications GROUP BY file_path"):
            verifs[fp] = c
    except sqlite3.OperationalError:
        pass
    conn.close()

    out = []
    for fp in set(comments) | set(verifs):
        cc, vc = comments.get(fp, 0), verifs.get(fp, 0)
        out.append({"file_path": fp, "comments": cc, "verifications": vc, "total": cc + vc})
    out.sort(key=lambda x: (-x["total"], x["file_path"]))
    return out[:limit]


def _recently_changed(db_path: str, limit: int) -> list[dict]:
    """Prompt files with the most monitor-detected changes in the last 30 days."""
    import sqlite3

    mon = Path(db_path).parent / "monitor.db"
    if not mon.exists():
        return []
    conn = sqlite3.connect(str(mon))
    try:
        rows = conn.execute(
            "SELECT file_path, provider, model, COUNT(*) as changes FROM monitor_changes "
            "WHERE detected_at >= datetime('now', '-30 days') "
            "GROUP BY file_path ORDER BY changes DESC, file_path ASC LIMIT ?",
            (limit,),
        ).fetchall()
    except sqlite3.OperationalError:
        rows = []
    conn.close()
    return [{"file_path": r[0], "provider": r[1], "model": r[2], "changes": r[3]} for r in rows]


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
