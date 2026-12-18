#!/usr/bin/env python3
"""
booklens v4 audit gate. Digest-only.

CHAPTER MODE, after writing each chapter:

  python audit.py --chapter "<book>/03-slug.md" --terms "<book>/_source/03-terms.txt"
                  --source "<book>/_source/03.txt" --lens critical

  Fails on: missing `## Digest`, any evaluation content, a committed term absent from the
  digest, a `###` block without `**In short:**`, a verdict word or rating glyph in the skill's
  own voice, a digest over 35% of the source span. On pass it writes `_audit/03.json`, a
  receipt holding the chapter's SHA-256. On fail it deletes any older receipt for that chapter.

  Short spans (a preface or a two-page interlude under 350 source words) pass on an absolute
  100-word digest limit instead of the ratio.

FINAL MODE, once per book, called by finish.py:

  python audit.py --final "<book>" --lens critical

  Fails on: missing receipt, receipt hash that no longer matches the file (edited after its
  gate), chapter count different from the table of contents recorded in
  `_source/manifest.json`, a gap in numbering, unticked or dangling index rows, missing
  glossary / synthesis / drill.yaml / lens extra file, template placeholders left in a
  companion file, evaluation content anywhere in the folder, a lead sentence shared with
  another book on the shelf, process artifacts left behind.

Exit code 0 = pass, 1 = fail.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vault import (HUB_PREFIX, VaultError, chapter_files, read,  # noqa: E402
                   require_shelf_book, write)

# The digest-only rule. None of these may appear in any file of a book.
EVALUATION = [
    ("Zone B section",     re.compile(r"^##\s+B[\.\s]", re.M)),
    ("rating table row",   re.compile(r"\|\s*(?:Core|Situational|Low|Sound|Contested|Unsupported)\s*\|")),
    ("advisor synthesis",  re.compile(r"Advisor synthesis", re.I)),
    ("Closing Note",       re.compile(r"^#{2,4}\s+Closing Note", re.M)),
    ("keep/leave line",    re.compile(r"^\*\*(?:Keep|Leave)\b", re.M)),
    ("keep/leave heading", re.compile(r"^##\s+(?:Keep|Leave)[- ]list", re.M | re.I)),
    ("execution claim",    re.compile(r"Tested against|\|\s*Runs(?: with changes)?\s*\|")),
]
GLYPHS = ["✅", "⚠", "❓", "❌"]
VERDICT_WORDS = [
    "manipulative", "corrosive", "overstated", "unsupported", "contested", "pseudoscience",
    "naive", "poisonous", "misogynist", "discard", "keep this", "worth keeping", "reject this",
    "nonsense", "brilliant", "excellent advice", "debunked", "cherry-picked", "hand-wavy",
    "definitive", "masterpiece", "seminal", "must-read", "gold standard", "indispensable",
    "game-changer", "life-changing", "overrated", "underrated", "scammy", "outdated advice",
]
SOFT_WORDS = ["good", "bad", "useful", "useless", "wrong", "sound", "right"]
LENS_FILES = {"critical": [], "science": ["argument.md"], "technical": ["decisions.md"]}
PLACEHOLDER = re.compile(r"\[(?:Term|definition|Chapter title|Book Title|one line[^\]]*|Point[^\]]*)\]")
ARTIFACTS = ["coverage", "spans", "board_generator.py", "source-map.txt"]
RATIO_LOW, RATIO_HIGH = 0.06, 0.35
SHORT_SOURCE_WORDS, SHORT_DIGEST_MAX = 350, 100
FENCE = re.compile(r"^[ \t]*```.*?^[ \t]*```", re.M | re.S)
QUOTED_SPAN = re.compile(r"[\"“‘][^\"”’\n]{0,120}[\"”’]")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def words(s):
    return len(re.findall(r"\w+", FENCE.sub(" ", s)))


def norm(s):
    return re.sub(r"\s+", " ", s.lower())


def evaluation_hits(text):
    return [(label, len(rx.findall(text))) for label, rx in EVALUATION if rx.search(text)]


def digest_of(text):
    m = re.search(r"^##\s+Digest\s*$", text, re.M)
    if not m:
        return None
    nxt = re.search(r"^##\s+(?!#)", text[m.end():], re.M)
    return text[m.end(): m.end() + nxt.start()] if nxt else text[m.end():]


def own_voice(line):
    """The part of a line that is the digest's own voice: a blockquote is all the author's,
    and quoted spans are attribution. What remains is scanned for verdicts. v3 skipped the
    whole line when it held any quote, which let an unquoted verdict ride alongside one."""
    if line.lstrip().startswith(">"):
        return ""
    return QUOTED_SPAN.sub(" ", line)


class Report:
    def __init__(self, title):
        self.lines, self.failed = ["", "=== " + title + " ==="], False

    def ok(self, msg):
        self.lines.append("PASS  " + msg)

    def fail(self, msg, items=()):
        self.failed = True
        self.lines.append("FAIL  " + msg)
        self.lines.extend("        - " + str(i) for i in list(items)[:15])

    def warn(self, msg, items=()):
        self.lines.append("WARN  " + msg)
        self.lines.extend("        - " + str(i) for i in list(items)[:8])

    def info(self, msg):
        self.lines.append("INFO  " + msg)

    def emit(self, verdict_pass, verdict_fail):
        self.lines.append("=== RESULT: " + (verdict_fail if self.failed else verdict_pass) + " ===")
        print("\n".join(self.lines))
        return 1 if self.failed else 0


# ------------------------------------------------------------------------- chapter gate
def run_chapter(chapter, terms_path, source_path, lens):
    rep = Report("booklens chapter gate [%s]: %s" % (lens, os.path.basename(chapter)))
    book = os.path.dirname(os.path.abspath(chapter))
    try:
        require_shelf_book(book)
    except VaultError as e:
        rep.fail(str(e))
        return rep.emit("", "FAIL - wrong location, nothing checked")

    text = read(chapter)
    receipt = os.path.join(book, "_audit", os.path.basename(chapter)[:2] + ".json")

    hits = evaluation_hits(text)
    if hits:
        rep.fail("digest-only: evaluation content present", ["%s x%d" % h for h in hits])
    else:
        rep.ok("digest-only: no evaluation content.")

    digest = digest_of(text)
    if digest is None:
        rep.fail("structure: no `## Digest` section.")
        digest = ""
    else:
        rep.ok("structure: `## Digest` present.")

    terms = [t.strip() for t in read(terms_path).splitlines() if t.strip() and not t.startswith("#")]
    missing = [t for t in terms if norm(t) not in norm(digest)]
    if not terms:
        rep.fail("coverage: the terms file is empty. Commit the chapter's terms before writing.")
    elif missing:
        rep.fail("coverage: %d of %d committed terms absent from the digest" % (len(missing), len(terms)), missing)
    else:
        rep.ok("coverage: all %d committed terms present." % len(terms))

    blocks = re.split(r"^###\s+", digest, flags=re.M)[1:]
    no_short = [b.splitlines()[0].strip() for b in blocks if "**in short:**" not in b.lower()]
    if not blocks:
        rep.fail("in-short: the digest has no `###` sub-sections.")
    elif no_short:
        rep.fail("in-short: %d of %d sub-sections lack `**In short:**`" % (len(no_short), len(blocks)), no_short)
    else:
        rep.ok("in-short: all %d sub-sections carry `**In short:**`." % len(blocks))

    hard, soft, fence = [], [], False
    for i, line in enumerate(digest.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        hard += ["line %d: rating glyph" % i for g in GLYPHS if g in line]
        low = own_voice(line).lower()
        if not low.strip():
            continue
        hard += ["line %d: verdict '%s' | %s" % (i, w, line.strip()[:70])
                 for w in VERDICT_WORDS if re.search(r"\b" + re.escape(w) + r"\b", low)]
        soft += ["line %d: '%s'" % (i, w) for w in SOFT_WORDS if re.search(r"\b" + w + r"\b", low)]
    if hard:
        rep.fail("voice: verdicts in the skill's own voice", hard)
    else:
        rep.ok("voice: no verdict words or rating glyphs.")
    if soft:
        rep.warn("voice: %d soft evaluative words to eyeball" % len(soft), soft)

    src_w, dig_w = words(read(source_path)), words(digest)
    ratio = dig_w / src_w if src_w else 0.0
    if src_w < SHORT_SOURCE_WORDS and dig_w <= SHORT_DIGEST_MAX:
        rep.ok("length: short source span (%d words), digest %d words within the %d-word limit."
               % (src_w, dig_w, SHORT_DIGEST_MAX))
    elif ratio > RATIO_HIGH:
        rep.fail("length: digest %d words / source %d = %.2f, over the %.2f ceiling" % (dig_w, src_w, ratio, RATIO_HIGH))
    elif ratio < RATIO_LOW:
        rep.warn("length: digest %d words / source %d = %.2f, under the %.2f floor" % (dig_w, src_w, ratio, RATIO_LOW))
    else:
        rep.ok("length: digest %d words / source %d = %.2f." % (dig_w, src_w, ratio))

    if rep.failed:
        if os.path.exists(receipt):
            os.remove(receipt)
            rep.info("stale receipt %s removed." % os.path.basename(receipt))
    else:
        os.makedirs(os.path.dirname(receipt), exist_ok=True)
        write(receipt, json.dumps({
            "chapter": os.path.basename(chapter), "sha256": sha(chapter), "lens": lens,
            "terms": len(terms), "digest_words": dig_w, "source_words": src_w,
            "ratio": round(ratio, 3), "source_sha256": sha(source_path),
            "gated": datetime.datetime.now().isoformat(timespec="seconds")}, indent=1))
        rep.info("receipt written: _audit/%s" % os.path.basename(receipt))
    return rep.emit("PASS - chapter clears the gate", "FAIL - fix the items above before the next chapter")


# ---------------------------------------------------------------------------- final gate
def lead_sentences(book_dir):
    out = set()
    for f in chapter_files(book_dir):
        for s in re.findall(r"\*\*[^*]{3,40}:\*\*\s*([A-Z][^\n]{60,200})", read(os.path.join(book_dir, f))):
            out.add(re.sub(r"\s+", " ", s).strip())
    return out


def run_final(book, lens, quiet=False):
    rep = Report("booklens finish gate [%s]: %s" % (lens, os.path.basename(os.path.abspath(book))))
    try:
        vault = require_shelf_book(book)
    except VaultError as e:
        rep.fail(str(e))
        return rep, None

    def p(*x):
        return os.path.join(book, *x)

    chs = chapter_files(book)

    man_path = p("_source", "manifest.json")
    if not os.path.exists(man_path):
        rep.fail("source: _source/manifest.json missing. The table of contents was never recorded.")
    else:
        toc = json.loads(read(man_path)).get("toc_chapters")
        if toc != len(chs):
            rep.fail("source: the table of contents lists %s chapters, %d files exist" % (toc, len(chs)))
        else:
            rep.ok("source: %d chapters match the recorded table of contents." % len(chs))
    nums = [int(f[:2]) for f in chs]
    if nums != list(range(1, len(nums) + 1)):
        rep.fail("numbering: chapter files do not run 01..%02d without gaps" % len(nums), chs)

    bad = []
    for f in chs:
        r = p("_audit", f[:2] + ".json")
        if not os.path.exists(r):
            bad.append("%s: no receipt, the chapter gate never passed" % f)
        elif json.loads(read(r))["sha256"] != sha(p(f)):
            bad.append("%s: edited after its gate passed, re-run the chapter gate" % f)
    if not chs:
        rep.fail("receipts: no chapter files.")
    elif bad:
        rep.fail("receipts: %d chapter(s) not cleared" % len(bad), bad)
    else:
        rep.ok("receipts: all %d chapters cleared and unchanged since." % len(chs))

    if not os.path.exists(p("00-index.md")):
        rep.fail("index: 00-index.md missing.")
    else:
        idx = read(p("00-index.md"))
        rows = re.findall(r"^\s*-\s*\[([ xX])\]\s*(.+)$", idx, re.M)
        unticked = [r[1].strip() for r in rows if r[0] == " "]
        dangling = sorted(set(l for l in re.findall(r"`(\d\d-[^`]+\.md)`", idx) if not os.path.exists(p(l))))
        if unticked:
            rep.fail("index: %d unticked row(s)" % len(unticked), unticked)
        if dangling:
            rep.fail("index: links to %d file(s) that do not exist" % len(dangling), dangling)
        if not unticked and not dangling:
            rep.ok("index: every row ticked, every link resolves.")

    for f in ("glossary.md", "synthesis.md", "drill.yaml"):
        if not os.path.exists(p(f)):
            rep.fail("companion: %s missing." % f)
        elif PLACEHOLDER.search(read(p(f))):
            rep.fail("companion: %s still holds template placeholders." % f)
    if os.path.exists(p("drill.yaml")):
        referenced = set(re.findall(r'chapter:\s*"?(\d\d-[^"\s]+\.md)', read(p("drill.yaml"))))
        uncovered = [c for c in chs if c not in referenced]
        if uncovered:
            rep.fail("drill: %d chapter(s) have no recall items" % len(uncovered), uncovered)
        else:
            rep.ok("drill: every chapter has recall items.")
    for f in LENS_FILES.get(lens, []):
        if not os.path.exists(p(f)):
            rep.fail("lens: the %s lens needs %s." % (lens, f))

    dirty = []
    for f in sorted(os.listdir(book)):
        if f.endswith((".md", ".yaml")):
            dirty += ["%s: %s x%d" % (f, lab, n) for lab, n in evaluation_hits(read(p(f)))]
    if dirty:
        rep.fail("digest-only: evaluation content in the folder", dirty)
    else:
        rep.ok("digest-only: no evaluation content anywhere in the folder.")

    shelf = os.path.dirname(os.path.abspath(book))
    mine, shared = lead_sentences(book), collections.defaultdict(list)
    for other in sorted(os.listdir(shelf)):
        o = os.path.join(shelf, other)
        if os.path.isdir(o) and os.path.abspath(o) != os.path.abspath(book):
            for s in mine & lead_sentences(o):
                shared[s].append(other)
    if shared:
        rep.fail("template: %d lead sentence(s) shared with other books" % len(shared),
                 ["%s... (also in %s)" % (s[:60], ", ".join(b[:30] for b in bs)) for s, bs in shared.items()])
    else:
        rep.ok("template: no lead sentence shared with another book.")

    left = [x for x in ARTIFACTS if os.path.exists(p(x))]
    if left:
        rep.fail("artifacts: process files left in the book folder", left)
    if not os.path.isdir(p("_source")):
        rep.fail("source: _source/ missing, so this book can never be re-audited.")

    if not quiet:
        print("\n".join(rep.lines))
    return rep, vault


def check_hub(book, lens):
    """Run after finish.py writes the hub."""
    rep = Report("booklens hub check: " + os.path.basename(os.path.abspath(book)))
    hubs = [f for f in os.listdir(book) if f.startswith(HUB_PREFIX) and f.endswith(".md")]
    if len(hubs) != 1:
        rep.fail("hub: expected exactly one hub note, found %d" % len(hubs))
        return rep
    text = read(os.path.join(book, hubs[0]))
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        rep.fail("hub: no frontmatter.")
        return rep
    fm, body = m.groups()
    need = ["type", "source-type", "title", "author", "category", "area", "summary", "evaluated",
            "status", "created", "audited", "tags"]
    gaps = [k for k in need if not re.search(r"^%s:" % k, fm, re.M)]
    if gaps:
        rep.fail("hub: frontmatter missing keys", gaps)
    if not re.search(r"^tags:.*\bbook\b", fm, re.M):
        rep.fail("hub: tags lack `book`, so the Bookshelf and Bases views will not show it.")
    # chapter-list lines carry the book's own chapter titles, which are not verdicts. Drop them
    # before scanning, then strip remaining wikilinks.
    pre = "\n".join(l for l in body.split("## Distill")[0].splitlines() if not l.lstrip().startswith("- [["))
    pre = re.sub(r"\[\[[^\]]*\]\]", "", pre).lower()
    verdicts = [w for w in VERDICT_WORDS if re.search(r"\b" + re.escape(w) + r"\b", pre)]
    if verdicts:
        rep.fail("hub: verdict language above the Distill line", verdicts)
    if "## Distill" not in body or "## Apply" not in body:
        rep.fail("hub: Distill and Apply sections required.")
    if not rep.failed:
        rep.ok("hub: frontmatter complete, visible to the Bookshelf, no generated verdicts.")
    return rep


def main():
    ap = argparse.ArgumentParser(description="booklens v4 gates")
    ap.add_argument("--chapter")
    ap.add_argument("--terms")
    ap.add_argument("--source")
    ap.add_argument("--final", metavar="BOOKDIR")
    ap.add_argument("--lens", default="critical", choices=["critical", "science", "technical"])
    a = ap.parse_args()
    if a.final:
        rep, _ = run_final(a.final, a.lens, quiet=True)
        return rep.emit("PASS - the book clears the finish gate", "FAIL - the book is not finished")
    if not (a.chapter and a.terms and a.source):
        ap.error("chapter mode needs --chapter, --terms and --source")
    return run_chapter(a.chapter, a.terms, a.source, a.lens)


if __name__ == "__main__":
    sys.exit(main())
