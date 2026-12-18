#!/usr/bin/env python3
"""Join many small record files into a few digest files for audit agents.

Each digest holds one block per file: a heading with the file path, then the
file text. Files are kept in sorted order, so related records stay together.

The pattern is resolved from the current directory, so run this from the
project root. Output files are named <name>-1.md, <name>-2.md and so on in the
--out folder. Existing files with those names are overwritten.

Usage:
    python3 batch_files.py "rules/*/*.yaml" --batches 3 --out audit-digests
    python3 batch_files.py "content/**/*.md" --batches 4 --out audit-digests --drop-lines "^approved_by:"

Standard library only.
"""

from __future__ import annotations

import argparse
import glob
import re
import sys
from pathlib import Path


def split_even(items: list[str], parts: int) -> list[list[str]]:
    """Split into parts of near equal size, keeping the order."""
    size, extra = divmod(len(items), parts)
    out, start = [], 0
    for i in range(parts):
        end = start + size + (1 if i < extra else 0)
        out.append(items[start:end])
        start = end
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pattern", help='glob for the record files, in quotes, for example "rules/*/*.yaml"')
    ap.add_argument("--batches", type=int, default=3, help="number of digest files (default 3)")
    ap.add_argument("--out", required=True, help="folder for the digest files (created if missing)")
    ap.add_argument("--drop-lines", action="append", default=[],
                    help="regular expression for lines to leave out. May be given several times")
    ap.add_argument("--name", default="batch", help="file name prefix (default: batch)")
    args = ap.parse_args(argv)

    if args.batches < 1:
        print("ERROR: --batches must be 1 or more.", file=sys.stderr)
        return 2
    files = sorted(f for f in glob.glob(args.pattern, recursive=True) if Path(f).is_file())
    if not files:
        print(f"ERROR: no file matches {args.pattern!r}. Run from the project root and quote the pattern.", file=sys.stderr)
        return 2
    if args.batches > len(files):
        print(f"ERROR: {args.batches} batches asked for, only {len(files)} files found.", file=sys.stderr)
        return 2
    try:
        drops = [re.compile(p) for p in args.drop_lines]
    except re.error as exc:
        print(f"ERROR: bad --drop-lines pattern: {exc}", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for number, group in enumerate(split_even(files, args.batches), start=1):
        blocks = []
        for f in group:
            try:
                text = Path(f).read_text(encoding="utf-8")
            except UnicodeDecodeError:
                print(f"ERROR: {f} is not UTF-8 text. Leave it out of the pattern.", file=sys.stderr)
                return 2
            lines = [ln for ln in text.splitlines() if not any(d.search(ln) for d in drops)]
            blocks.append(f"### {f}\n" + "\n".join(lines).strip())
        target = out_dir / f"{args.name}-{number}.md"
        target.write_text(f"# Batch {number}: {len(group)} files\n\n" + "\n\n".join(blocks) + "\n", encoding="utf-8")
        size = target.stat().st_size
        print(f"{target}  files={len(group)}  bytes={size}  about {size // 4} tokens")
    print(f"Done: {len(files)} files in {args.batches} batches.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
