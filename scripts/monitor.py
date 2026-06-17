#!/usr/bin/env python3
"""
SHADOWPROMPT Monitor CLI

Usage:
    python scripts/monitor.py                  # run all scrapers
    python scripts/monitor.py --providers OPENAI ANTHROPIC
    python scripts/monitor.py --dry-run        # scrape but don't write files
    python scripts/monitor.py --status         # show recent run history
"""

import argparse
import sys
import os

# Ensure repo root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.monitor.runner import MonitorRunner
from src.monitor.providers import ALL_SCRAPERS


def cmd_run(args):
    scrapers = ALL_SCRAPERS
    if args.providers:
        names = {p.upper() for p in args.providers}
        scrapers = [s for s in ALL_SCRAPERS if s.provider.upper() in names]  # type: ignore[attr-defined]
        if not scrapers:
            print(f"[error] no matching scrapers for: {args.providers}")
            sys.exit(1)

    runner = MonitorRunner(data_dir=args.data_dir, db_path=args.db)
    print(f"[monitor] running {len(scrapers)} scraper(s)…")
    result = runner.run()

    print(f"\n{'='*60}")
    print(f"  Run complete")
    print(f"  Scrapers : {result.scrapers_run}")
    print(f"  Checked  : {result.prompts_checked} prompts")
    print(f"  Changes  : {len(result.changes)}")
    print(f"  Errors   : {len(result.errors)}")
    print(f"{'='*60}")

    if result.changes:
        print("\n📋 Changes detected:")
        for ch in result.changes:
            tag = "🆕 NEW" if ch.is_new else f"⚠️  CHANGED (severity={ch.severity_score:.2f})"
            print(f"  {tag}  [{ch.provider}] {ch.model}")
            print(f"         +{ch.added_lines} / -{ch.removed_lines} lines")

    if result.errors:
        print("\n❌ Errors:")
        for e in result.errors:
            print(f"  {e}")

    sys.exit(0 if result.success else 1)


def cmd_status(args):
    from src.monitor.runner import MonitorDB
    db = MonitorDB(db_path=args.db)
    runs = db.recent_runs(limit=10)
    if not runs:
        print("No runs recorded yet.")
        return
    print(f"\n{'ID':>4}  {'Started':>25}  {'Checked':>7}  {'Changes':>7}  {'Errors':>6}")
    print("-" * 60)
    for r in runs:
        print(f"{r['id']:>4}  {r['started_at'][:25]}  {r['prompts_checked']:>7}  {r['change_count']:>7}  {r['error_count']:>6}")

    changes = db.recent_changes(days=30)
    if changes:
        print(f"\n📋 Last 30 days — {len(changes)} change(s):")
        for c in changes[:15]:
            tag = "NEW" if c["is_new"] else f"Δ {c['severity']:.2f}"
            print(f"  [{c['provider']}] {c['model']}  ({tag})  {c['detected_at'][:10]}")


def main():
    parser = argparse.ArgumentParser(description="SHADOWPROMPT monitor")
    parser.add_argument("--data-dir", default=".", help="repo data root")
    parser.add_argument("--db", default="data/monitor.db", help="monitor SQLite db path")
    sub = parser.add_subparsers(dest="cmd")

    run_p = sub.add_parser("run", help="Run scrapers (default)")
    run_p.add_argument("--providers", nargs="*", help="limit to specific providers")
    run_p.add_argument("--dry-run", action="store_true", help="don't write files")

    sub.add_parser("status", help="Show run history")

    args = parser.parse_args()
    if args.cmd == "status":
        cmd_status(args)
    else:
        # default: run
        if not hasattr(args, "providers"):
            args.providers = None
        if not hasattr(args, "dry_run"):
            args.dry_run = False
        cmd_run(args)


if __name__ == "__main__":
    main()
