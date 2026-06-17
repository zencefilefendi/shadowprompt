"""
Batch exporter for SHADOWPROMPT — produces JSON, JSONL, CSV, and Markdown bundles.

Supported formats:
  json    — single JSON array of all matching entries (with or without content)
  jsonl   — one JSON object per line (streaming-friendly)
  csv     — comma-separated, no content column (metadata only)
  csv_full— CSV with content column (may be large)
  markdown— one Markdown document per provider, concatenated

Filters (all optional):
  provider    — exact match (case-insensitive)
  after       — YYYY-MM-DD, entries extracted on or after this date
  before      — YYYY-MM-DD, entries extracted on or before this date
  min_words   — minimum word count
  max_words   — maximum word count
  include_content — whether to include full prompt text (default True for json/jsonl/md)
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from src.parsers.file_parser import parse_prompt_file

BASE = Path("/Users/dizdarnet/Desktop/CL4R1T4S-main")

PROVIDER_DIRS = {
    "OPENAI", "ANTHROPIC", "XAI", "GOOGLE", "CURSOR", "DEVIN",
    "MANUS", "REPLIT", "META", "MOONSHOT", "DIA", "LOVABLE",
    "PERPLEXITY", "MISTRAL", "BOLT", "BRAVE", "CLINE", "CLUELY",
    "FACTORY", "HUME", "MINIMAX", "MULTION", "SAMEDEV", "WINDSURF",
}

SUPPORTED_FORMATS = {"json", "jsonl", "csv", "csv_full", "markdown"}


def _load_entries(
    provider: Optional[str] = None,
    after: Optional[str] = None,
    before: Optional[str] = None,
    min_words: Optional[int] = None,
    max_words: Optional[int] = None,
) -> list[dict]:
    """Load and filter all prompt entries."""
    results = []
    target_dirs = (
        {provider.upper()} if provider and provider.upper() in PROVIDER_DIRS
        else PROVIDER_DIRS
    )

    for prov in target_dirs:
        d = BASE / prov
        if not d.is_dir():
            continue
        for suffix in ("*.txt", "*.md", "*.mkd"):
            for path in d.glob(suffix):
                try:
                    entry = parse_prompt_file(str(path.relative_to(BASE)), str(BASE))
                    # Date filters
                    if after and entry.extracted_date and entry.extracted_date < after:
                        continue
                    if before and entry.extracted_date and entry.extracted_date > before:
                        continue
                    # Word count filters
                    wc = entry.word_count
                    if min_words and wc < min_words:
                        continue
                    if max_words and wc > max_words:
                        continue
                    results.append({
                        "provider": entry.provider,
                        "model": entry.model,
                        "file_path": entry.file_path,
                        "extracted_date": entry.extracted_date,
                        "word_count": wc,
                        "hash": entry.hash,
                        "content": entry.content,
                    })
                except Exception:
                    continue

    results.sort(key=lambda x: (x["provider"], x["extracted_date"] or ""))
    return results


def export_json(entries: list[dict], include_content: bool = True) -> str:
    """Export as a pretty-printed JSON array."""
    out = []
    for e in entries:
        row = {k: v for k, v in e.items() if k != "content" or include_content}
        out.append(row)
    return json.dumps(out, ensure_ascii=False, indent=2)


def export_jsonl(entries: list[dict], include_content: bool = True) -> str:
    """Export as newline-delimited JSON (one object per line)."""
    lines = []
    for e in entries:
        row = {k: v for k, v in e.items() if k != "content" or include_content}
        lines.append(json.dumps(row, ensure_ascii=False))
    return "\n".join(lines)


def export_csv(entries: list[dict], include_content: bool = False) -> str:
    """Export as CSV. Content column excluded by default (too large)."""
    buf = io.StringIO()
    fields = ["provider", "model", "file_path", "extracted_date", "word_count", "hash"]
    if include_content:
        fields.append("content")
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(entries)
    return buf.getvalue()


def export_markdown(entries: list[dict]) -> str:
    """Export as a structured Markdown document, grouped by provider."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    lines = [
        "# SHADOWPROMPT — Full Export",
        "",
        f"> Generated: {now}  ",
        f"> Total prompts: {len(entries)}  ",
        "> *zencefilefendi / SHADOWPROMPT*",
        "",
        "---",
        "",
    ]

    # Group by provider
    by_provider: dict[str, list[dict]] = {}
    for e in entries:
        by_provider.setdefault(e["provider"], []).append(e)

    for provider, ps in sorted(by_provider.items()):
        lines.append(f"## {provider} ({len(ps)} prompt{'s' if len(ps) != 1 else ''})")
        lines.append("")
        for p in ps:
            lines.append(f"### {p['model']}")
            lines.append(f"- **File:** `{p['file_path']}`")
            lines.append(f"- **Date:** {p['extracted_date'] or 'unknown'}")
            lines.append(f"- **Words:** {p['word_count']:,}")
            lines.append(f"- **Hash:** `{p['hash']}`")
            lines.append("")
            lines.append("```")
            # Truncate very long prompts in markdown export
            content = p["content"]
            if len(content) > 8000:
                content = content[:8000] + f"\n\n[… truncated — {p['word_count']:,} words total]"
            lines.append(content)
            lines.append("```")
            lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("*SHADOWPROMPT · zencefilefendi*")
    return "\n".join(lines)


def export(
    fmt: str,
    provider: Optional[str] = None,
    after: Optional[str] = None,
    before: Optional[str] = None,
    min_words: Optional[int] = None,
    max_words: Optional[int] = None,
    include_content: bool = True,
) -> tuple[str, str, int]:
    """
    Main export function.

    Returns (content_string, mime_type, entry_count).
    Raises ValueError for unknown format.
    """
    if fmt not in SUPPORTED_FORMATS:
        raise ValueError(f"Unknown format '{fmt}'. Supported: {sorted(SUPPORTED_FORMATS)}")

    entries = _load_entries(provider=provider, after=after, before=before,
                            min_words=min_words, max_words=max_words)

    if fmt == "json":
        return export_json(entries, include_content), "application/json", len(entries)
    if fmt == "jsonl":
        return export_jsonl(entries, include_content), "application/x-ndjson", len(entries)
    if fmt == "csv":
        return export_csv(entries, include_content=False), "text/csv", len(entries)
    if fmt == "csv_full":
        return export_csv(entries, include_content=True), "text/csv", len(entries)
    if fmt == "markdown":
        return export_markdown(entries), "text/markdown", len(entries)

    raise ValueError(f"Unhandled format: {fmt}")
