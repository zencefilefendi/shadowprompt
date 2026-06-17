"""
Export API routes — v1.9

GET /export/                    — export all prompts (JSON by default)
GET /export/preview             — preview: metadata only, no download
GET /export/formats             — list supported formats + descriptions
GET /export/stats               — aggregate stats for filtered set
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from src.export.exporter import export, _load_entries, SUPPORTED_FORMATS

router = APIRouter()

FORMAT_INFO = {
    "json":      {"ext": "json",  "mime": "application/json",       "desc": "JSON array, full content"},
    "jsonl":     {"ext": "jsonl", "mime": "application/x-ndjson",   "desc": "Newline-delimited JSON, streaming-friendly"},
    "csv":       {"ext": "csv",   "mime": "text/csv",               "desc": "CSV metadata only (no content column)"},
    "csv_full":  {"ext": "csv",   "mime": "text/csv",               "desc": "CSV with full content column"},
    "markdown":  {"ext": "md",    "mime": "text/markdown",          "desc": "Structured Markdown document"},
}


@router.get("/formats")
def list_formats():
    """List all supported export formats."""
    return {
        "formats": [
            {"id": k, **v}
            for k, v in FORMAT_INFO.items()
        ]
    }


@router.get("/stats")
def export_stats(
    provider: Optional[str] = Query(None),
    after: Optional[str] = Query(None),
    before: Optional[str] = Query(None),
    min_words: Optional[int] = Query(None, ge=1),
    max_words: Optional[int] = Query(None, ge=1),
):
    """
    Return aggregate statistics for the filtered set — useful for
    knowing how many entries a given export will contain before downloading.
    """
    entries = _load_entries(
        provider=provider, after=after, before=before,
        min_words=min_words, max_words=max_words,
    )
    if not entries:
        return {"count": 0, "providers": [], "total_words": 0, "date_range": None}

    providers = sorted({e["provider"] for e in entries})
    total_words = sum(e["word_count"] for e in entries)
    dates = [e["extracted_date"] for e in entries if e["extracted_date"]]
    date_range = {"earliest": min(dates), "latest": max(dates)} if dates else None
    by_provider = {}
    for e in entries:
        by_provider[e["provider"]] = by_provider.get(e["provider"], 0) + 1

    return {
        "count": len(entries),
        "providers": providers,
        "by_provider": by_provider,
        "total_words": total_words,
        "avg_words": round(total_words / len(entries)),
        "date_range": date_range,
    }


@router.get("/preview")
def export_preview(
    provider: Optional[str] = Query(None),
    after: Optional[str] = Query(None),
    before: Optional[str] = Query(None),
    min_words: Optional[int] = Query(None, ge=1),
    max_words: Optional[int] = Query(None, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Preview: return metadata (no content) for the filtered set.
    Useful for verifying filters before triggering a large download.
    """
    entries = _load_entries(
        provider=provider, after=after, before=before,
        min_words=min_words, max_words=max_words,
    )
    preview = [
        {k: v for k, v in e.items() if k != "content"}
        for e in entries[:limit]
    ]
    return {
        "total": len(entries),
        "showing": len(preview),
        "entries": preview,
    }


@router.get("/")
def export_prompts(
    fmt: str = Query("json", description=f"Format: {', '.join(sorted(SUPPORTED_FORMATS))}"),
    provider: Optional[str] = Query(None, description="Filter by provider"),
    after: Optional[str] = Query(None, description="YYYY-MM-DD — only prompts on/after"),
    before: Optional[str] = Query(None, description="YYYY-MM-DD — only prompts on/before"),
    min_words: Optional[int] = Query(None, ge=1, description="Minimum word count"),
    max_words: Optional[int] = Query(None, ge=1, description="Maximum word count"),
    include_content: bool = Query(True, description="Include full prompt text (json/jsonl only)"),
    download: bool = Query(False, description="Set Content-Disposition: attachment"),
):
    """
    Export prompts in the requested format.

    Large exports (all providers, json with content) can be several MB.
    Use /export/stats first to check the size.
    """
    try:
        content, mime, count = export(
            fmt=fmt,
            provider=provider,
            after=after,
            before=before,
            min_words=min_words,
            max_words=max_words,
            include_content=include_content,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    info = FORMAT_INFO.get(fmt, {})
    ext = info.get("ext", "txt")

    headers: dict[str, str] = {}
    if download:
        fname_parts = ["shadowprompt"]
        if provider:
            fname_parts.append(provider.lower())
        fname_parts.append(fmt)
        headers["Content-Disposition"] = f'attachment; filename="{"-".join(fname_parts)}.{ext}"'

    headers["X-Entry-Count"] = str(count)

    return Response(
        content=content.encode("utf-8"),
        media_type=mime,
        headers=headers,
    )
