#!/usr/bin/env python3
"""
Bootstrap an admin API key for SHADOWPROMPT.

Privileged endpoints (key administration, webhook management, audit log) require
either an is_admin-flagged API key or the SHADOWPROMPT_ADMIN_TOKEN env var. Use
this script once after deployment to mint the first admin key — the raw secret
is printed exactly once and stored only as a SHA-256 hash.

    python3 scripts/create_admin.py "ops-laptop"
    python3 scripts/create_admin.py "ci-bot" --tier research

To grant admin on an existing key instead:

    python3 scripts/create_admin.py --promote 7
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.auth import keys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create or promote a SHADOWPROMPT admin key.")
    parser.add_argument("name", nargs="?", help="Human-readable label for the new admin key")
    parser.add_argument("--tier", default="research", choices=list(keys.TIERS),
                        help="Rate-limit tier for the new key (default: research)")
    parser.add_argument("--promote", type=int, metavar="KEY_ID",
                        help="Grant admin on an existing key id instead of creating one")
    args = parser.parse_args(argv)

    if args.promote is not None:
        if keys.set_admin(args.promote, True):
            print(f"✓ Key #{args.promote} is now an admin key.")
            return 0
        print(f"✗ No key with id {args.promote}.", file=sys.stderr)
        return 1

    if not args.name:
        parser.error("provide a name for the new admin key, or use --promote KEY_ID")

    raw, key = keys.create_key(name=args.name.strip(), tier=args.tier, is_admin=True)
    print("✓ Admin key created.\n")
    print(f"  id:    {key.id}")
    print(f"  name:  {key.name}")
    print(f"  tier:  {key.tier} ({key.rpm} req/min)")
    print(f"  admin: yes\n")
    print(f"  SECRET (shown once — store it now):\n\n    {raw}\n")
    print("  Use it as the X-SHADOWPROMPT-KEY header on admin endpoints.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
