#!/usr/bin/env python3
"""
SHADOWPROMPT Export CLI

Commands:
  export  --fmt json|jsonl|csv|csv_full|markdown
          [--provider OPENAI]
          [--after YYYY-MM-DD]
          [--before YYYY-MM-DD]
          [--min-words N]
          [--max-words N]
          [--no-content]
          [--out FILE]   (default: stdout or auto-named file)

  stats   [--provider ...] [--after ...] [--before ...]
          Show counts before exporting.

  formats
          List supported formats.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.export.exporter import export, _load_entries, SUPPORTED_FORMATS, FORMAT_INFO


def cmd_formats(args):
    for fmt, info in FORMAT_INFO.items():
        print(f"  {fmt:<12} {info['ext']:<6}  {info['desc']}")


def cmd_stats(args):
    entries = _load_entries(
        provider=args.provider or None,
        after=args.after or None,
        before=args.before or None,
        min_words=args.min_words or None,
        max_words=args.max_words or None,
    )
    if not entries:
        print("0 entries match the given filters.")
        return

    from collections import Counter
    by_prov = Counter(e["provider"] for e in entries)
    total_words = sum(e["word_count"] for e in entries)
    dates = [e["extracted_date"] for e in entries if e["extracted_date"]]

    print(f"Entries:      {len(entries)}")
    print(f"Total words:  {total_words:,}")
    print(f"Avg words:    {round(total_words / len(entries)):,}")
    if dates:
        print(f"Date range:   {min(dates)} → {max(dates)}")
    print(f"Providers ({len(by_prov)}):")
    for prov, count in sorted(by_prov.items(), key=lambda x: -x[1]):
        print(f"  {prov:<16} {count}")


def cmd_export(args):
    fmt = args.fmt
    if fmt not in SUPPORTED_FORMATS:
        print(f"Unknown format '{fmt}'. Use: {', '.join(sorted(SUPPORTED_FORMATS))}", file=sys.stderr)
        sys.exit(1)

    include_content = not args.no_content
    content, mime, count = export(
        fmt=fmt,
        provider=args.provider or None,
        after=args.after or None,
        before=args.before or None,
        min_words=args.min_words or None,
        max_words=args.max_words or None,
        include_content=include_content,
    )

    if args.out:
        out_path = Path(args.out)
        out_path.write_text(content, encoding="utf-8")
        print(f"✓ Exported {count} entries → {out_path} ({out_path.stat().st_size:,} bytes)", file=sys.stderr)
    else:
        # Auto-name if writing to file not stdout
        if sys.stdout.isatty() and count > 10:
            ext = FORMAT_INFO.get(fmt, {}).get("ext", "txt")
            parts = ["shadowprompt"]
            if args.provider:
                parts.append(args.provider.lower())
            parts.append(fmt)
            auto_name = f"{'-'.join(parts)}.{ext}"
            Path(auto_name).write_text(content, encoding="utf-8")
            print(f"✓ Exported {count} entries → {auto_name}", file=sys.stderr)
        else:
            sys.stdout.write(content)


def main():
    parser = argparse.ArgumentParser(description="SHADOWPROMPT export tool")
    sub = parser.add_subparsers(dest="cmd", required=True)

    # formats
    sub.add_parser("formats", help="List supported export formats")

    # stats
    p_stats = sub.add_parser("stats", help="Show entry counts before exporting")
    p_stats.add_argument("--provider")
    p_stats.add_argument("--after", metavar="YYYY-MM-DD")
    p_stats.add_argument("--before", metavar="YYYY-MM-DD")
    p_stats.add_argument("--min-words", type=int, metavar="N", dest="min_words")
    p_stats.add_argument("--max-words", type=int, metavar="N", dest="max_words")

    # export
    p_exp = sub.add_parser("export", help="Export prompts to file or stdout")
    p_exp.add_argument("--fmt", default="json", choices=sorted(SUPPORTED_FORMATS))
    p_exp.add_argument("--provider")
    p_exp.add_argument("--after", metavar="YYYY-MM-DD")
    p_exp.add_argument("--before", metavar="YYYY-MM-DD")
    p_exp.add_argument("--min-words", type=int, metavar="N", dest="min_words")
    p_exp.add_argument("--max-words", type=int, metavar="N", dest="max_words")
    p_exp.add_argument("--no-content", action="store_true", help="Exclude prompt content (metadata only)")
    p_exp.add_argument("--out", metavar="FILE", help="Output file path (default: auto-named)")

    args = parser.parse_args()
    {"formats": cmd_formats, "stats": cmd_stats, "export": cmd_export}[args.cmd](args)


if __name__ == "__main__":
    main()
