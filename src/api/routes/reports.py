"""
/reports — the automated AI Transparency Report, in JSON or Markdown.

Reuses the comparator and prompt-content loader already wired up in the analysis
route, so there is a single source of truth for provider profiles and corpus
walking.
"""

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from src.api.routes.analysis import _comparator, _load_provider_contents
from src.reports.transparency import build_report, to_markdown

router = APIRouter()


@router.get("/transparency")
def transparency_report():
    """Structured AI Transparency Report (JSON)."""
    return build_report(_comparator, _load_provider_contents)


@router.get("/transparency.md", response_class=PlainTextResponse)
def transparency_report_markdown():
    """The same report rendered as a shareable Markdown document."""
    report = build_report(_comparator, _load_provider_contents)
    return PlainTextResponse(to_markdown(report), media_type="text/markdown")
