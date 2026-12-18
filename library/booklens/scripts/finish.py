#!/usr/bin/env python3
"""
booklens v4 finish. The only way a book reaches the shelf.

  python finish.py "<book folder>" --lens critical --title "Never Split the Difference"
                   --author "Chris Voss" --category negotiation [--area "Finance and Income"]
                   [--created 2026-09-15]

Order, and each step stops the run on failure:

  1. The book must sit in 30 Resources/Book Notes of the canonical vault.
  2. Legacy process folders (`coverage/`, `spans/`) are moved into `_source/`, never deleted.
  3. The finish gate runs. It refuses without a receipt per chapter whose hash still matches.
  4. The hub note is generated from assets/hub-template.md. The model never writes it.
     If a hub already exists with Distill or Apply text in it, that text is carried over
     verbatim and `evaluated` keeps its value. A legacy `Express` section is carried into Apply.
     The hub's `summary:` is lifted from synthesis.md's "argument in one paragraph".
  5. The Excalidraw synthesis map is generated (a failure is reported, never hidden).
  6. The hub is checked: full frontmatter, no verdict language above the Distill line.
  7. `_audit/receipt.json` is written and `Bookshelf.md` is rebuilt.
  8. The graph refresh command is printed. finish.py does not run graphify itself: that is an
     LLM extraction pass with a cost, so it stays a separate, visible step.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vault import HUB_PREFIX, VaultError, chapter_files, read, require_shelf_book, write  # noqa: E402
import audit  # noqa: E402
import board as board_gen  # noqa: E402
import shelf as shelf_gen  # noqa: E402

# Categories the reader reads in, mapped to the area notes that already exist in `20 Areas/`.
# `--area` overrides. Add a category here when a book does not fit; do not invent an area note.
AREA_FOR = {
    "communication": "Personal and Professional Profile",
    "negotiation": "Finance and Income",
    "sales": "Finance and Income",
    "marketing": "Finance and Income",
    "business": "Finance and Income",
    "money": "Finance and Income",
    "investing": "Finance and Income",
    "ai": "Education and Learning",
    "technical": "Education and Learning",
    "learning": "Education and Learning",
    "productivity": "Working Preferences",
    "psychology": "Personal and Professional Profile",
    "mindset": "Personal and Professional Profile",
    "leadership": "Career and Government Jobs",
    "career": "Career and Government Jobs",
    "relationships": "Relationships and Social Life",
    "health": "Health and Habits",
    "writing": "Personal and Professional Profile",
    "knowledge": "Knowledge Management",
}
LEGACY = ["coverage", "spans"]
LOOSE_JUNK = ["board_generator.py", "source-map.txt"]
SUMMARY_MAX = 700


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sweep(book):
    moved = []
    src = os.path.join(book, "_source")
    for d in LEGACY:
        p = os.path.join(book, d)
        if os.path.isdir(p):
            os.makedirs(src, exist_ok=True)
            for f in os.listdir(p):
                shutil.move(os.path.join(p, f), os.path.join(src, f))
            os.rmdir(p)
            moved.append(d + "/ -> _source/")
    for f in LOOSE_JUNK:
        p = os.path.join(book, f)
        if os.path.isfile(p):
            dst = os.path.join(book, "_audit", "pre-finish", f + ".bak")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(p, dst)
            moved.append(f + " -> _audit/pre-finish/")
    return moved


def chapter_title(book, f):
    for line in read(os.path.join(book, f)).splitlines():
        if line.startswith("# "):
            return re.sub(r"^#\s+(?:\d+\s*[—.\-:]\s*)?", "", line).strip()
    return f[3:-3].replace("-", " ")


def summary_from_synthesis(book):
    """First paragraph under `## The argument in one paragraph`, flattened to one line."""
    path = os.path.join(book, "synthesis.md")
    if not os.path.exists(path):
        return ""
    m = re.search(r"^##\s+The argument in one paragraph\s*\n(.*?)(?=^##\s|\Z)", read(path), re.M | re.S)
    if not m:
        return ""
    paras = [p for p in re.split(r"\n\s*\n", m.group(1).strip()) if p.strip() and not p.strip().startswith(("*", "<!--", "["))]
    if not paras:
        return ""
    text = re.sub(r"\s+", " ", paras[0]).strip()
    text = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda mm: mm.group(2) or mm.group(1), text)
    text = text.replace('"', "'")
    if len(text) > SUMMARY_MAX:
        text = text[:SUMMARY_MAX].rsplit(" ", 1)[0] + " …"
    return text


def carried_sections(existing):
    """Return (distill, apply, evaluated) from an existing hub, if the user or an agent wrote anything."""
    if not existing:
        return None, None, None
    text = read(existing)
    generated = re.compile(r"^(?:\*Not yet written\.\*|- Area: \[\[[^\]]+\]\]|"
                           r"- Compare in \[\[Comparative Study[^\]]*\]\]|\*\*Lives in:\*\*.*)$", re.M)

    def section(name):
        m = re.search(r"^## %s[^\n]*\n(.*?)(?=^## |^\*\*Lives in:\*\*|\Z)" % name, text, re.M | re.S)
        if not m:
            return None
        kept = generated.sub("", m.group(1)).strip()
        written = re.sub(r"<!--.*?-->", "", kept, flags=re.S).strip()
        return kept if written else None
    ev = re.search(r"^evaluated:\s*(\S+)", text, re.M)
    apply_text = section("Apply")
    if apply_text is None:
        apply_text = section("Express")   # legacy hub layout
    return section("Distill"), apply_text, (ev.group(1) if ev else None)


def build_hub(book, vault, a):
    tpl = read(os.path.join(os.path.dirname(HERE), "assets", "hub-template.md"))
    folder = os.path.basename(os.path.abspath(book))
    hub_path = os.path.join(book, "%s %s.md" % (HUB_PREFIX, folder))
    distill, apply_text, evaluated = carried_sections(hub_path if os.path.exists(hub_path) else None)

    base = "30 Resources/Book Notes/%s" % folder
    chapters = "\n".join("- [[%s/%s|%s — %s]]" % (base, f[:-3], f[:2], chapter_title(book, f))
                         for f in chapter_files(book))
    extras = ["[[%s/00-index|index]]" % base, "[[%s/glossary|glossary]]" % base,
              "[[%s/synthesis|synthesis]]" % base, "`drill.yaml`"]
    for f in ("argument", "decisions"):
        if os.path.exists(os.path.join(book, f + ".md")):
            extras.append("[[%s/%s|%s]]" % (base, f, f))

    board_name, board_note = None, ""
    try:
        board_name = board_gen.generate_board(book, vault, a.title, a.author)
        if not board_name:
            board_note = "WARN  board: no **In short:** lines found, no map drawn."
    except Exception as e:  # report, never hide
        board_note = "WARN  board: generation failed (%s: %s). Hub says no map yet." % (type(e).__name__, e)
    board_line = "- [[%s|Visual map]]" % board_name[:-3] if board_name else "- No visual map yet."

    fills = {
        "{{title}}": a.title.replace('"', "'"), "{{author}}": a.author.replace('"', "'"),
        "{{category}}": a.category, "{{area}}": a.area or AREA_FOR[a.category],
        "{{summary}}": summary_from_synthesis(book),
        "{{evaluated}}": evaluated if evaluated in ("true", "false") else "false",
        "{{created}}": a.created, "{{audited}}": datetime.date.today().isoformat(),
        "{{lens}}": a.lens, "{{book}}": folder, "{{chapters}}": chapters,
        "{{supporting}}": " · ".join(extras), "{{board}}": board_line,
        "{{distill}}": distill or "<!-- the user writes this, or asks an agent for a draft labelled `Draft by <agent>, <date>`. -->",
        "{{apply}}": apply_text or "<!-- Where this book plugs into the user's projects, offers, scripts or habits. Same rule: their words, or a labelled draft. -->",
    }
    for k, v in fills.items():
        tpl = tpl.replace(k, v)
    if os.path.exists(hub_path):
        bak = os.path.join(book, "_audit", "pre-finish", os.path.basename(hub_path) + ".bak")
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(hub_path, bak)
    for f in os.listdir(book):
        if f.startswith(HUB_PREFIX) and f.endswith(".md") and f != os.path.basename(hub_path):
            os.makedirs(os.path.join(book, "_audit", "pre-finish"), exist_ok=True)
            shutil.move(os.path.join(book, f), os.path.join(book, "_audit", "pre-finish", f + ".bak"))
    write(hub_path, tpl)
    return hub_path, bool(distill or apply_text), board_note


def main():
    ap = argparse.ArgumentParser(description="booklens v4 finish")
    ap.add_argument("book")
    ap.add_argument("--lens", required=True, choices=["critical", "science", "technical"])
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--category", required=True, choices=sorted(AREA_FOR))
    ap.add_argument("--area", choices=sorted(set(AREA_FOR.values())))
    ap.add_argument("--created", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    book = os.path.abspath(a.book)

    try:
        require_shelf_book(book)
    except VaultError as e:
        print(e)
        return 1
    for line in sweep(book):
        print("SWEEP " + line)

    rep, vault = audit.run_final(book, a.lens, quiet=True)
    print("\n".join(rep.lines))
    if rep.failed:
        print("=== RESULT: FAIL - no hub written, the book stays off the shelf ===")
        return 1

    hub, carried, board_note = build_hub(book, vault, a)
    print("HUB   written: %s%s" % (os.path.basename(hub), "  (Distill/Apply carried over)" if carried else ""))
    if board_note:
        print(board_note)
    hrep = audit.check_hub(book, a.lens)
    print("\n".join(hrep.lines[1:]))
    if hrep.failed:
        print("=== RESULT: FAIL - hub check failed ===")
        return 1

    chs = chapter_files(book)
    write(os.path.join(book, "_audit", "receipt.json"), json.dumps({
        "book": os.path.basename(book), "lens": a.lens, "category": a.category,
        "chapters": len(chs),
        "chapter_sha256": {f[:2]: sha(os.path.join(book, f)) for f in chs},
        "hub_sha256": sha(hub), "finished": datetime.datetime.now().isoformat(timespec="seconds"),
    }, indent=1))
    path, n = shelf_gen.rebuild(vault)
    print("SHELF %s rebuilt: %d finished book(s)." % (os.path.relpath(path, vault), n))
    print("=== RESULT: PASS - receipt written, the book is on the shelf ===")
    print("NEXT  refresh the vault graph so agents can query this book:")
    print('      cd "%s" && py -m graphify . --update' % vault)
    print("      (or run /graphify --update from the vault in Claude Code)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
