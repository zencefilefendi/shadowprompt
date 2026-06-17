#!/usr/bin/env python3
"""
SHADOWPROMPT — Prompt Injection Scanner
Usage: python scripts/scan.py [base_dir]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.security.repo_scanner import RepoScanner

LEVEL_ICONS = {
    "safe": "✅",
    "low": "🟡",
    "medium": "🟠",
    "high": "🔴",
    "critical": "🚨",
}


def main():
    base_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    scanner = RepoScanner(base_dir)
    results = scanner.scan_all()

    if not results:
        print("✅  No threats detected.")
        return 0

    print(f"\n⚠️   {len(results)} suspicious file(s) found:\n")
    for r in results:
        icon = LEVEL_ICONS.get(r.report.threat_level.value, "?")
        print(f"  {icon} [{r.report.threat_level.upper()}] {r.file_path}")
        print(f"     Score : {r.report.score:.2f}")
        print(f"     Reason: {', '.join(r.report.reasons)}")
        print()

    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main())
