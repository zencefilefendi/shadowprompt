#!/usr/bin/env python3
"""
SHADOWPROMPT Submission CLI

Commands:
  validate  <file> --provider OPENAI --filename gpt-4o-06-17-2026.txt
  queue     [--status pending|approved|rejected] [--provider OPENAI]
  approve   <id>   [--note "Looks good"]
  reject    <id>   [--note "Already in repo"]
  show      <id>
  stats
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.submit.validator import validate
from src.submit.queue import SubmissionQueue
from src.submit.writer import approve_submission, reject_submission

DB_PATH = str(Path(__file__).parent.parent / "data" / "community.db")


def cmd_validate(args):
    content = Path(args.file).read_text(encoding="utf-8")
    result = validate(content=content, provider=args.provider, filename=args.filename)
    print(result.summary)
    if result.errors:
        for e in result.errors:
            print(f"  ✗ {e}")
    if result.warnings:
        for w in result.warnings:
            print(f"  ⚠ {w}")
    sys.exit(0 if result.valid else 1)


def cmd_queue(args):
    q = SubmissionQueue(DB_PATH)
    subs = q.list(status=args.status or None, provider=args.provider or None)
    if not subs:
        print("No submissions found.")
        return
    print(f"{'ID':>4}  {'STATUS':10}  {'PROVIDER':12}  {'CONTRIBUTOR':16}  {'WC':>6}  FILENAME")
    print("-" * 80)
    for s in subs:
        proof = "✓" if s.has_proof else " "
        print(f"{s.id:>4}  {s.status:10}  {s.provider:12}  {s.contributor:16}  {s.word_count:>6}  {s.filename}  {proof}")


def cmd_stats(args):
    q = SubmissionQueue(DB_PATH)
    st = q.stats()
    print(f"Total: {st['total']}  Pending: {st['pending']}  Approved: {st['approved']}  Rejected: {st['rejected']}")


def cmd_approve(args):
    q = SubmissionQueue(DB_PATH)
    try:
        sub, path = approve_submission(q, args.id, review_note=args.note)
        print(f"✓ Approved #{sub.id} → {path}")
    except ValueError as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_reject(args):
    q = SubmissionQueue(DB_PATH)
    try:
        sub = reject_submission(q, args.id, review_note=args.note)
        print(f"✗ Rejected #{sub.id} ({sub.filename})")
    except ValueError as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_show(args):
    q = SubmissionQueue(DB_PATH)
    sub = q.get(args.id)
    if not sub:
        print(f"Submission #{args.id} not found.", file=sys.stderr)
        sys.exit(1)
    print(f"ID:          {sub.id}")
    print(f"Status:      {sub.status}")
    print(f"Provider:    {sub.provider}")
    print(f"Filename:    {sub.filename}")
    print(f"Contributor: {sub.contributor}")
    print(f"Method:      {sub.method or '—'}")
    print(f"Words:       {sub.word_count:,}")
    print(f"Hash:        {sub.content_hash}")
    print(f"Has proof:   {'yes' if sub.has_proof else 'no'}")
    print(f"Submitted:   {sub.submitted_at}")
    if sub.reviewed_at:
        print(f"Reviewed:    {sub.reviewed_at}")
    if sub.review_note:
        print(f"Review note: {sub.review_note}")
    if sub.note:
        print(f"Note:        {sub.note}")
    print()
    print("--- Content preview (first 300 chars) ---")
    print(sub.content[:300])


def main():
    parser = argparse.ArgumentParser(description="SHADOWPROMPT submission manager")
    sub = parser.add_subparsers(dest="cmd", required=True)

    # validate
    p_val = sub.add_parser("validate", help="Validate a prompt file without submitting")
    p_val.add_argument("file", help="Path to the .txt/.md file")
    p_val.add_argument("--provider", required=True, help="Provider name, e.g. OPENAI")
    p_val.add_argument("--filename", required=True, help="Target filename, e.g. gpt-4o-06-17-2026.txt")

    # queue
    p_q = sub.add_parser("queue", help="List submissions")
    p_q.add_argument("--status", choices=["pending", "approved", "rejected"])
    p_q.add_argument("--provider")

    # stats
    sub.add_parser("stats", help="Show submission queue statistics")

    # approve
    p_app = sub.add_parser("approve", help="Approve a submission and write to disk")
    p_app.add_argument("id", type=int, help="Submission ID")
    p_app.add_argument("--note", help="Review note")

    # reject
    p_rej = sub.add_parser("reject", help="Reject a submission")
    p_rej.add_argument("id", type=int, help="Submission ID")
    p_rej.add_argument("--note", help="Reason for rejection")

    # show
    p_show = sub.add_parser("show", help="Show submission details")
    p_show.add_argument("id", type=int, help="Submission ID")

    args = parser.parse_args()
    {
        "validate": cmd_validate,
        "queue": cmd_queue,
        "stats": cmd_stats,
        "approve": cmd_approve,
        "reject": cmd_reject,
        "show": cmd_show,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
