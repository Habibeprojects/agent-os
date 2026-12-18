#!/usr/bin/env python3
"""
booklens v4 migration. Reshapes legacy chapter files into the digest-only format without
re-reading the book.

  python migrate.py "<book folder>"          dry run, prints what would change
  python migrate.py "<book folder>" --go     writes, backing each original up first

Converters, chosen per file:

  two-zone       `## A. Faithful Digest` + `## B. ...`  -> cut Zone B to end of file,
                 rename the A heading to `## Digest`, drop the zone italic line
  closing-note   `## Closing Note` at the end         -> cut it, gather the remaining `##`
                 sections under `## Digest` as `###` blocks
  sections       plain `##` sections, no Digest       -> same gathering; this is what a
                 Closing Note file looks like after the note was stripped
  chapter-content `## Chapter content`                -> rename to `## Digest`
  v2             already digest-only                  -> untouched

What migration never does: invent `**In short:**` lines, rename files, or edit numbering.
Those need a reading of the text, so the chapter gate reports them and a writing pass fixes
them. Originals go to `_audit/pre-migrate/<file>.bak`; the `.bak` extension keeps them out of
Obsidian's index.
"""
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vault import VaultError, chapter_files, read, require_shelf_book, write  # noqa: E402

ZONE_A = re.compile(r"^##\s+A\.\s+.*$", re.M)
ZONE_B = re.compile(r"^##\s+B[\.\s].*$", re.M)
CLOSING = re.compile(r"^#{2,4}\s+Closing Note.*$", re.M)
CONTENT = re.compile(r"^##\s+Chapter content\s*$", re.M)
ZONE_ITALIC = re.compile(r"^\*[^*\n]*(?:Zone B|Evaluation is reserved|extractive digest|attributed digest)[^*\n]*\*\s*\n", re.M)


def tidy(text):
    text = re.sub(r"(?:\n\s*(?:-{3,}|\*{3,})\s*)+\s*$", "", text.rstrip())
    return re.sub(r"\n{3,}", "\n\n", text).rstrip() + "\n"


def classify(text):
    if re.search(r"^##\s+Digest\s*$", text, re.M) and not ZONE_B.search(text) and not CLOSING.search(text):
        return "v2"
    if ZONE_A.search(text) or ZONE_B.search(text):
        return "two-zone"
    if CLOSING.search(text):
        return "closing-note"
    if CONTENT.search(text):
        return "chapter-content"
    # a Closing Note file after Tier 1 stripped the note: plain `##` sections, no Digest heading
    if re.search(r"^##\s+(?!#)\S", text, re.M):
        return "sections"
    return "unknown"


def convert(text, kind):
    if kind == "two-zone":
        m = ZONE_B.search(text)
        if m:
            text = text[:m.start()]
        text = ZONE_A.sub("## Digest", text, count=1)
        text = ZONE_ITALIC.sub("", text)
    elif kind in ("closing-note", "sections"):
        if kind == "closing-note":
            text = text[:CLOSING.search(text).start()]
        first = re.search(r"^##\s+(?!#)", text, re.M)
        if first:
            head, body = text[:first.start()], text[first.start():]
            body = re.sub(r"^##\s+(?!#)", "### ", body, flags=re.M)
            text = head + "## Digest\n\n" + body
    elif kind == "chapter-content":
        text = CONTENT.sub("## Digest", text, count=1)
        text = ZONE_ITALIC.sub("", text)
    return tidy(text)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    book, go = sys.argv[1], "--go" in sys.argv
    try:
        require_shelf_book(book)
    except VaultError as e:
        print(e)
        return 1
    tally = {}
    for f in chapter_files(book):
        path = os.path.join(book, f)
        before = read(path)
        kind = classify(before)
        tally[kind] = tally.get(kind, 0) + 1
        if kind in ("v2", "unknown"):
            if kind == "unknown":
                print("SKIP  %-48s unrecognised shape, left alone" % f)
            continue
        after = convert(before, kind)
        short = "yes" if "**In short:**" in after else "NO - backfill needed"
        print("%s %-48s %-15s %5d -> %5d chars   In short: %s"
              % ("WRITE" if go else "would", f, kind, len(before), len(after), short))
        if go:
            bak = os.path.join(book, "_audit", "pre-migrate", f + ".bak")
            os.makedirs(os.path.dirname(bak), exist_ok=True)
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
            write(path, after)
    print("\n%s: %s" % ("migrated" if go else "dry run", ", ".join("%s %d" % kv for kv in sorted(tally.items()))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
