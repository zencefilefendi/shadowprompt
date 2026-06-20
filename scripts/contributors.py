#!/usr/bin/env python3
"""
SHADOWPROMPT Contributors CLI — regenerate CONTRIBUTORS.md from community.db + git.

Usage:
    python scripts/contributors.py            # write CONTRIBUTORS.md
    python scripts/contributors.py --print    # print to stdout, don't write
    python scripts/contributors.py --no-git   # community.db only (no git commits)
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.paths import PROJECT_ROOT
from src.community.contributors import generate_contributors_md


def main():
    parser = argparse.ArgumentParser(description="Regenerate CONTRIBUTORS.md")
    parser.add_argument("--db", default=str(PROJECT_ROOT / "data" / "community.db"))
    parser.add_argument("--print", dest="to_stdout", action="store_true",
                        help="print to stdout instead of writing the file")
    parser.add_argument("--no-git", dest="include_git", action="store_false",
                        help="exclude git commit counts from the score")
    args = parser.parse_args()

    md = generate_contributors_md(db_path=args.db, include_git=args.include_git)
    if args.to_stdout:
        print(md)
    else:
        out = PROJECT_ROOT / "CONTRIBUTORS.md"
        out.write_text(md, encoding="utf-8")
        print(f"[contributors] wrote {out}")


if __name__ == "__main__":
    main()
