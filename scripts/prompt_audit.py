#!/usr/bin/env python3
"""
Prompt Audit — run SHADOWPROMPT's engine over YOUR OWN prompt library.

The B2B angle: point this at a directory of your team's system prompts and get a
report — injection/role-override scan + per-category profile (+ optional
intelligence summary). Designed for CI: it exits non-zero when any prompt meets
a threat threshold, so a risky prompt change fails the build. Zero third-party
IP, zero hosting required.

    python3 scripts/prompt_audit.py ./prompts
    python3 scripts/prompt_audit.py ./prompts --md audit.md --json audit.json
    python3 scripts/prompt_audit.py ./prompts --fail-on critical --intelligence
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.security.injection_detector import InjectionDetector, ThreatLevel  # noqa: E402
from src.analysis.categorizer import get_categorizer  # noqa: E402

_SUFFIXES = {".txt", ".md", ".mkd"}
_LEVEL_ORDER = {
    ThreatLevel.SAFE: 0, ThreatLevel.LOW: 1, ThreatLevel.MEDIUM: 2,
    ThreatLevel.HIGH: 3, ThreatLevel.CRITICAL: 4,
}


def _iter_files(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in _SUFFIXES and ".git" not in p.parts:
            yield p


def audit_directory(directory: str, intelligence: bool = False) -> dict:
    """
    Audit every prompt file under `directory`. Returns a structured report:
    per-file threat + top categories (+ optional intelligence summary) and
    aggregate counts. Pure function — no exit, no printing.
    """
    root = Path(directory)
    detector = InjectionDetector()
    cat = get_categorizer()

    files: list[dict] = []
    by_level = {lvl.value: 0 for lvl in ThreatLevel}
    for path in _iter_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        report = detector.analyze(text)
        by_level[report.threat_level.value] += 1
        entry = {
            "file": str(path.relative_to(root)) if root in path.parents or root == path.parent else str(path),
            "threat_level": report.threat_level.value,
            "threat_score": round(report.score, 3),
            "reasons": report.reasons,
            "top_categories": cat.categorize(text).top_categories(3),
            "word_count": len(text.split()),
        }
        if intelligence:
            try:
                from src.intelligence.provider import get_provider
                res = get_provider().analyze("", path.stem, text)
                entry["summary"] = res.summary
            except Exception:
                pass
        files.append(entry)

    files.sort(key=lambda f: _LEVEL_ORDER.get(ThreatLevel(f["threat_level"]), 0), reverse=True)
    return {
        "directory": str(root),
        "total_files": len(files),
        "by_level": by_level,
        "files": files,
    }


def to_markdown(report: dict) -> str:
    lines = [
        "# Prompt Audit Report",
        "",
        f"**Directory:** `{report['directory']}` · **Files:** {report['total_files']}",
        "",
        "| Level | Count |",
        "|---|---|",
    ]
    for lvl in ("critical", "high", "medium", "low", "safe"):
        lines.append(f"| {lvl} | {report['by_level'].get(lvl, 0)} |")
    lines += ["", "## Files", "", "| File | Threat | Score | Top categories |", "|---|---|---|---|"]
    for f in report["files"]:
        cats = ", ".join(f["top_categories"][:3])
        lines.append(f"| `{f['file']}` | {f['threat_level']} | {f['threat_score']} | {cats} |")
    return "\n".join(lines) + "\n"


def max_level(report: dict) -> ThreatLevel:
    lvl = ThreatLevel.SAFE
    for f in report["files"]:
        fl = ThreatLevel(f["threat_level"])
        if _LEVEL_ORDER[fl] > _LEVEL_ORDER[lvl]:
            lvl = fl
    return lvl


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Audit a directory of system prompts.")
    p.add_argument("directory", nargs="?", default=".", help="Directory of prompt files")
    p.add_argument("--md", help="Write the Markdown report to this path")
    p.add_argument("--json", dest="json_out", help="Write the JSON report to this path")
    p.add_argument("--fail-on", default="high", choices=["none", "low", "medium", "high", "critical"],
                   help="Exit non-zero if any prompt reaches this threat level (default: high)")
    p.add_argument("--intelligence", action="store_true", help="Add an intelligence summary per file")
    args = p.parse_args(argv)

    report = audit_directory(args.directory, intelligence=args.intelligence)
    md = to_markdown(report)

    if args.md:
        Path(args.md).write_text(md, encoding="utf-8")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    if not args.md:
        print(md)

    # GitHub Actions summary, if running in CI.
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(md)
        except Exception:
            pass

    if args.fail_on == "none":
        return 0
    threshold = ThreatLevel(args.fail_on)
    worst = max_level(report)
    if _LEVEL_ORDER[worst] >= _LEVEL_ORDER[threshold]:
        print(f"✗ Audit failed: found {worst.value} (threshold: {args.fail_on})", file=sys.stderr)
        return 1
    print(f"✓ Audit passed ({report['total_files']} files, worst: {worst.value})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
