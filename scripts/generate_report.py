#!/usr/bin/env python3
"""
Generate the AI Transparency Report as a static Markdown file.

Run periodically (e.g. a weekly GitHub Action) to produce shareable, SEO-friendly
content straight from the archive:

    python3 scripts/generate_report.py            # → REPORT.md
    python3 scripts/generate_report.py out.md     # custom path

Uses the same comparator + corpus walker as the live /reports endpoint.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.analysis.comparator import ProviderComparator
from src.api.routes.analysis import _load_provider_contents
from src.paths import PROJECT_ROOT
from src.reports.transparency import build_report, to_markdown


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out_path = argv[0] if argv else str(PROJECT_ROOT / "REPORT.md")

    comparator = ProviderComparator(data_dir=str(PROJECT_ROOT))
    report = build_report(comparator, _load_provider_contents)
    markdown = to_markdown(report)

    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(markdown + "\n")

    t = report["totals"]
    print(f"✓ Wrote {out_path} — {t['providers']} providers, {t['prompts']} prompts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
