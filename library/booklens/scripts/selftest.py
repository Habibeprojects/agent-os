#!/usr/bin/env python3
"""
booklens v4 self-test. Builds throwaway vaults in a temp folder and checks that every gate
passes on a clean book and fails on the specific defect it exists to catch.

  python selftest.py

Nothing touches the real vault. Exit 0 only if every expectation holds.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
sys.path.insert(0, HERE)
from vault import DECLARATION, SHELF, SHELF_INDEX, read, write  # noqa: E402

BOOK = "Test Book"
FILLER = ("The author describes how attention moves between tasks and how people report the "
          "experience afterwards in interviews and diaries collected over several years. ")
SOURCE = ("Chapter One. Attention Budgets. " + FILLER * 60 +
          " Signal Load. " + FILLER * 60)
SHORT_SOURCE = "Preface. Attention Budgets. " + FILLER * 8 + " Signal Load. " + FILLER * 4   # < 350 words


def make_vault(root):
    os.makedirs(os.path.join(root, os.path.dirname(DECLARATION)))
    write(os.path.join(root, DECLARATION), "---\nvault-path: %s\n---\n" % os.path.abspath(root))
    shelf = os.path.join(root, SHELF)
    os.makedirs(shelf)
    return shelf


CHAPTER = """# 01 — Attention Budgets

> **Source span:** pages 1-10.
> **Sub-sections covered:** Attention Budgets; Signal Load.

## Digest

### Attention Budgets
**In short:** The author says each person carries a fixed daily supply of focus that tasks draw down unevenly.

- The author defines an **attention budget** as the fixed amount of focus available in one day.

### Signal Load
**In short:** The chapter argues that interruptions cost more focus than the task they interrupt.

- The author defines **signal load** as the focus spent re-orienting after an interruption.
"""

SYNTHESIS = ("# Synthesis — %s\n\n## The argument in one paragraph\nThe author holds that focus in %s is "
             "finite and that interruptions spend it faster than tasks do.\n\n## Chapter spine\n"
             "- `01-attention-budgets.md` — focus is a daily budget.\n")


def make_book(shelf, name=BOOK, chapter=CHAPTER, toc=1, source=SOURCE):
    b = os.path.join(shelf, name)
    os.makedirs(os.path.join(b, "_source"))
    write(os.path.join(b, "_source", "01.txt"), source)
    write(os.path.join(b, "_source", "01-terms.txt"), "Attention Budgets\nSignal Load\nattention budget\nsignal load\n")
    write(os.path.join(b, "_source", "manifest.json"), json.dumps({"toc_chapters": toc, "edition": "test"}))
    write(os.path.join(b, "01-attention-budgets.md"), chapter)
    write(os.path.join(b, "00-index.md"), "# %s\n\n## Contents\n- [x] 01 — Attention Budgets → `01-attention-budgets.md`\n" % name)
    write(os.path.join(b, "glossary.md"), "# Glossary\n\n- **attention budget** — fixed daily focus. `01-attention-budgets.md`\n")
    write(os.path.join(b, "synthesis.md"), SYNTHESIS % (name, name))
    write(os.path.join(b, "drill.yaml"), 'book: "%s"\nitems:\n  - id: 01-1\n    chapter: "01-attention-budgets.md"\n    q: >\n      Why does an interruption cost more than the task?\n    a: >\n      Re-orienting spends focus, per the author.\n    tag: mechanism\n    difficulty: 2\n' % name)
    return b


def run(*args):
    return subprocess.run([PY] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")


def gate(book, lens="critical"):
    return run(os.path.join(HERE, "audit.py"), "--chapter", os.path.join(book, "01-attention-budgets.md"),
               "--terms", os.path.join(book, "_source", "01-terms.txt"),
               "--source", os.path.join(book, "_source", "01.txt"), "--lens", lens)


def finish(book, lens="critical", category="habits"):
    return run(os.path.join(HERE, "finish.py"), book, "--lens", lens, "--title", BOOK,
               "--author", "A. Tester", "--category", category)


def case(name, expect_pass, fn):
    tmp = tempfile.mkdtemp(prefix="booklens-selftest-")
    try:
        ok, detail = fn(tmp)
        good = ok == expect_pass
        return good, "%s  %-62s expected %-4s got %-4s%s" % (
            "ok  " if good else "BAD ", name, "PASS" if expect_pass else "FAIL",
            "PASS" if ok else "FAIL", "" if good else "\n" + detail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def hub_path(b):
    return os.path.join(b, "\U0001F4D5 %s.md" % BOOK)


def t_clean_chapter(tmp):
    b = make_book(make_vault(tmp))
    r = gate(b)
    return r.returncode == 0 and os.path.exists(os.path.join(b, "_audit", "01.json")), r.stdout


def t_clean_finish(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    r = finish(b, category="productivity")
    return r.returncode == 0 and os.path.exists(hub_path(b)) and os.path.exists(os.path.join(b, "_audit", "receipt.json")), r.stdout


def with_chapter(text, source=SOURCE):
    def fn(tmp):
        b = make_book(make_vault(tmp), chapter=text, source=source)
        r = gate(b)
        return r.returncode == 0, r.stdout
    return fn


def t_receipt_revoked(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    write(os.path.join(b, "01-attention-budgets.md"), CHAPTER + "\n## B. Evaluation\n")
    gate(b)
    return os.path.exists(os.path.join(b, "_audit", "01.json")), "receipt survived a failing re-gate"


def t_edit_after_gate(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    write(os.path.join(b, "01-attention-budgets.md"), CHAPTER + "\n- An extra line added later.\n")
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


def t_toc_mismatch(tmp):
    b = make_book(make_vault(tmp), toc=3)
    gate(b)
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


def t_no_receipt(tmp):
    b = make_book(make_vault(tmp))
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


def t_drill_uncovered(tmp):
    b = make_book(make_vault(tmp))
    write(os.path.join(b, "drill.yaml"), 'book: "x"\nitems: []\n')
    gate(b)
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


def t_shared_lead(tmp):
    shelf = make_vault(tmp)
    make_book(shelf, name="Other Book")
    b = make_book(shelf)
    gate(b)
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


def t_wrong_vault(tmp):
    real = os.path.join(tmp, "real")
    b = make_book(make_vault(real))
    copy = os.path.join(tmp, "copy")
    shutil.copytree(real, copy)
    r = gate(os.path.join(copy, SHELF, BOOK))
    return r.returncode == 0, r.stdout


def t_no_declaration(tmp):
    shelf = os.path.join(tmp, SHELF)
    os.makedirs(shelf)
    b = make_book(shelf)
    r = gate(b)
    return r.returncode == 0, r.stdout


def t_keeps_owner(tmp):
    b = make_book(make_vault(tmp))
    write(hub_path(b), "---\nevaluated: true\n---\n\n## Distill — what I'm taking from it\nMy own take on budgets.\n\n"
                       "## Apply — where it attaches\nLinks to my focus protocol.\n")
    gate(b)
    r = finish(b, category="productivity")
    text = read(hub_path(b)) if os.path.exists(hub_path(b)) else ""
    kept = "My own take on budgets." in text and "Links to my focus protocol." in text and "evaluated: true" in text
    return r.returncode == 0 and kept, r.stdout + "\n--- hub ---\n" + text


def t_legacy_express(tmp):
    b = make_book(make_vault(tmp))
    write(hub_path(b), "---\nevaluated: false\n---\n\n## Distill\n\n## Express — where it attaches\nOld express text.\n")
    gate(b)
    r = finish(b, category="productivity")
    text = read(hub_path(b)) if os.path.exists(hub_path(b)) else ""
    ok = "## Apply" in text and "Old express text." in text and "## Express" not in text
    return r.returncode == 0 and ok, r.stdout + "\n--- hub ---\n" + text


def t_summary_lifted(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    r = finish(b, category="productivity")
    text = read(hub_path(b)) if os.path.exists(hub_path(b)) else ""
    return r.returncode == 0 and 'summary: "The author holds that focus in' in text, r.stdout + "\n--- hub ---\n" + text


def t_board_written(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    r = finish(b, category="productivity")
    board = os.path.join(tmp, "Excalidraw", "%s — Synthesis Map.excalidraw.md" % BOOK)
    hub = read(hub_path(b)) if os.path.exists(hub_path(b)) else ""
    ok = os.path.exists(board) and "Visual map" in hub and "Attention Budgets" in read(board)
    return r.returncode == 0 and ok, r.stdout


def t_board_no_padding(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    finish(b, category="productivity")
    board = os.path.join(tmp, "Excalidraw", "%s — Synthesis Map.excalidraw.md" % BOOK)
    text = read(board) if os.path.exists(board) else ""
    padded = "Section 2" in text or "Core conceptual models" in text
    return os.path.exists(board) and not padded, "board padded with invented cards"


def t_shelf_index(tmp):
    b = make_book(make_vault(tmp))
    gate(b)
    r = finish(b, category="sales")
    idx = os.path.join(tmp, SHELF, SHELF_INDEX)
    text = read(idx) if os.path.exists(idx) else ""
    ok = BOOK in text and "#sales" in text and "Finance and Income" in text
    return r.returncode == 0 and ok, r.stdout + "\n--- shelf ---\n" + text


def t_science_needs_argument(tmp):
    b = make_book(make_vault(tmp))
    gate(b, lens="science")
    r = finish(b, lens="science", category="ai")
    return r.returncode == 0, r.stdout


def t_placeholder_synthesis(tmp):
    b = make_book(make_vault(tmp))
    write(os.path.join(b, "synthesis.md"), "# Synthesis — [Book Title]\n\n## The argument in one paragraph\n[one line]\n")
    gate(b)
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


def t_migrate(tmp):
    b = make_book(make_vault(tmp), chapter=CHAPTER.replace("## Digest", "## A. Faithful Digest") +
                  "\n---\n\n## B. Evaluation\n\n| Lesson | Usefulness |\n|---|---|\n| x | Core |\n")
    run(os.path.join(HERE, "migrate.py"), b, "--go")
    r = gate(b)
    return r.returncode == 0, r.stdout


def t_migrate_sections(tmp):
    legacy = (CHAPTER.replace("## Digest\n\n", "")
              .replace("### Attention Budgets", "## Attention Budgets")
              .replace("### Signal Load", "## Signal Load"))
    b = make_book(make_vault(tmp), chapter=legacy)
    run(os.path.join(HERE, "migrate.py"), b, "--go")
    r = gate(b)
    return r.returncode == 0, r.stdout


def t_verdict_title(tmp):
    """A chapter called The Gold Standard: a title is the book's words, not a verdict."""
    b = make_book(make_vault(tmp), chapter=CHAPTER.replace("# 01 — Attention Budgets", "# 01 — The Gold Standard"))
    gate(b)
    r = finish(b, category="productivity")
    return r.returncode == 0, r.stdout


BAD_B = CHAPTER + "\n## B. Evaluation\n\n| Lesson | Usefulness | Soundness |\n|---|---|---|\n| budgets | Core | Sound |\n"
BAD_TESTED = CHAPTER.replace("## Digest\n", "## Digest\n\n**Tested against:** Python 3.12, September 2026\n")
BAD_SHORT = CHAPTER.replace("**In short:** The chapter argues", "The chapter argues")
# the term must leave the heading too: coverage is case-insensitive, so "### Signal Load"
# alone still satisfies both committed spellings
BAD_TERM = CHAPTER.replace("**signal load**", "**interruption cost**").replace("### Signal Load", "### Interruptions")
BAD_VERDICT = CHAPTER.replace("The author defines an **attention budget**", "This definitive framework defines an **attention budget**")
QUOTED = CHAPTER.replace("The author defines an **attention budget**", 'The author calls it "the definitive framework" and defines an **attention budget**')
QUOTE_SMUGGLED = CHAPTER.replace("The author defines an **attention budget**",
                                 'The author calls it "a budget" and this seminal chapter defines an **attention budget**')
BAD_LONG = CHAPTER + "\n".join("- The author adds a further remark about focus number %d in detail." % i for i in range(400))
SHORT_OK = CHAPTER          # ~70 digest words against a <350-word preface
SHORT_TOO_LONG = CHAPTER + "\n".join("- The author adds a remark about focus number %d." % i for i in range(30))

CASES = [
    ("clean chapter passes and writes a receipt", True, t_clean_chapter),
    ("clean book finishes, hub and receipt written", True, t_clean_finish),
    ("Zone B with ratings fails", False, with_chapter(BAD_B)),
    ("'Tested against' claim fails", False, with_chapter(BAD_TESTED)),
    ("sub-section without In short fails", False, with_chapter(BAD_SHORT)),
    ("committed term missing from digest fails", False, with_chapter(BAD_TERM)),
    ("verdict word in the skill's own voice fails", False, with_chapter(BAD_VERDICT)),
    ("same word quoted from the author passes", True, with_chapter(QUOTED)),
    ("verdict next to a quote on the same line still fails", False, with_chapter(QUOTE_SMUGGLED)),
    ("digest over the 35% ceiling fails", False, with_chapter(BAD_LONG)),
    ("short preface: 100-word digest limit passes", True, with_chapter(SHORT_OK, source=SHORT_SOURCE)),
    ("short preface: digest over 100 words and over ratio fails", False, with_chapter(SHORT_TOO_LONG, source=SHORT_SOURCE)),
    ("failing re-gate revokes the old receipt", False, t_receipt_revoked),
    ("chapter edited after its gate blocks finish", False, t_edit_after_gate),
    ("chapter count short of the TOC blocks finish", False, t_toc_mismatch),
    ("finish with no chapter receipt is refused", False, t_no_receipt),
    ("chapter without drill items blocks finish", False, t_drill_uncovered),
    ("lead sentence shared with another book blocks finish", False, t_shared_lead),
    ("copied vault with stale declaration is refused", False, t_wrong_vault),
    ("vault without a declaration is refused", False, t_no_declaration),
    ("science lens without argument.md blocks finish", False, t_science_needs_argument),
    ("synthesis with template placeholders blocks finish", False, t_placeholder_synthesis),
    ("finish keeps the user's Distill, Apply, evaluated", True, t_keeps_owner),
    ("legacy Express section is carried into Apply", True, t_legacy_express),
    ("hub summary is lifted from synthesis.md", True, t_summary_lifted),
    ("finish writes the Excalidraw map and links it", True, t_board_written),
    ("board never pads with invented cards", True, t_board_no_padding),
    ("finish rebuilds Bookshelf.md with the book listed", True, t_shelf_index),
    ("migrate turns a two-zone file into a passing digest", True, t_migrate),
    ("migrate turns a stripped Closing Note file into a passing digest", True, t_migrate_sections),
    ("chapter titled with a verdict phrase still finishes", True, t_verdict_title),
]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    results = [case(*c) for c in CASES]
    for _, line in results:
        print(line)
    bad = sum(1 for good, _ in results if not good)
    print("\n%d of %d expectations held." % (len(results) - bad, len(results)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
