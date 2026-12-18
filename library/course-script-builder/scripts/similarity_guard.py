"""Check the user's script for the source's sentences.

The skill's rule is that structure, method and facts transfer but the source's
wording does not (references/originality-and-ip.md). This makes
that rule checkable: it slides an n-word window over the normalized script and
over every source transcript and reports the passages that appear in both, with
the source lesson and timestamp.

What it catches: copied and lightly-reworded wording.
What it does NOT catch: copied structure, copied sequence, a paraphrase that
tracks the source sentence by sentence, or ideas. A pass is not a legal opinion
and is not a substitute for reading the script against the source.

Excluded from comparison, by design:
  - text inside a markdown blockquote that carries an attribution
    (an em-dash byline, a `file @ 00:00` citation, or the word "source:")
  - any line or block labelled SOURCE-VERBATIM
  - the `## SOURCE LEDGER` and `## REFERENCES + FACT-CHECK` sections (citations by definition)
  - fenced code blocks (commands and configs are facts, not prose)

Verdict: fail when any flagged passage reaches --fail-ngram words (default 12)
or when matched shingles exceed --fail-overlap percent of the script (default
5%). Warn when anything matches at all at n words. Exit 1 on fail, 0 otherwise
(2 on bad input); --strict makes warn exit 1 too.

Usage:
    python similarity_guard.py <script-file-or-folder> --sources <transcripts-folder> --out <folder>
    python similarity_guard.py <script-folder> --sources <transcripts> -n 8 --fail-ngram 12
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from extract_value import TEXT_EXTS, parse_timed_segments  # noqa: E402
from script_lint import OWN_OUTPUTS, parse_script_file, strip_to_speech  # noqa: E402

DEFAULT_N = 8
DEFAULT_FAIL_NGRAM = 12
DEFAULT_FAIL_OVERLAP = 5.0

# ---------------------------------------------------------------------------
# normalization — enough to see through cosmetic edits, not enough to make
# unrelated sentences collide
# ---------------------------------------------------------------------------

CONTRACTIONS = [
    (re.compile(r"\b(can)'?t\b", re.I), r"\1 not"),
    (re.compile(r"\bwon'?t\b", re.I), "will not"),
    (re.compile(r"\bshan'?t\b", re.I), "shall not"),
    (re.compile(r"n'?t\b", re.I), " not"),
    (re.compile(r"'ll\b", re.I), " will"),
    (re.compile(r"'re\b", re.I), " are"),
    (re.compile(r"'ve\b", re.I), " have"),
    (re.compile(r"'m\b", re.I), " am"),
    (re.compile(r"'d\b", re.I), " would"),
    (re.compile(r"'s\b", re.I), " is"),
    (re.compile(r"\bgonna\b", re.I), "going to"),
    (re.compile(r"\bwanna\b", re.I), "want to"),
    (re.compile(r"\bgotta\b", re.I), "got to"),
]

# only true speech noise — "so", "right", "like" and "okay" carry meaning and
# stripping them would let unrelated sentences line up
FILLER_PHRASES = re.compile(r"\b(you know|i mean|sort of|kind of)\b", re.I)
FILLER_WORDS = {"um", "uh", "erm", "uhh", "mm", "mmm", "hmm", "ah", "er", "basically",
                "actually", "literally"}

TOKEN = re.compile(r"[a-z0-9$%][a-z0-9'$%.-]*")


def normalize(text: str) -> list[str]:
    t = text.lower()
    for pattern, repl in CONTRACTIONS:
        t = pattern.sub(repl, t)
    t = FILLER_PHRASES.sub(" ", t)
    t = t.replace("&", " and ")
    tokens = []
    for m in TOKEN.finditer(t):
        word = m.group(0).strip(".-'")
        if not word or word in FILLER_WORDS:
            continue
        tokens.append(word)
    return tokens


# ---------------------------------------------------------------------------
# source index
# ---------------------------------------------------------------------------

@dataclass
class SourceHit:
    lesson: str
    timestamp: str


def build_source_index(files: list, root: Path, n: int) -> tuple[dict, dict]:
    index: dict[str, SourceHit] = {}
    stats: dict[str, int] = {}
    for path in files:
        name = str(path.relative_to(root)) if path.is_relative_to(root) else path.name
        tokens: list[str] = []
        stamps: list[str] = []
        for stamp, text in parse_timed_segments(path):
            words = normalize(text)
            tokens.extend(words)
            stamps.extend([stamp] * len(words))
        stats[name] = len(tokens)
        for i in range(len(tokens) - n + 1):
            key = " ".join(tokens[i:i + n])
            if key not in index:
                index[key] = SourceHit(lesson=name, timestamp=stamps[i])
    return index, stats


# ---------------------------------------------------------------------------
# script side
# ---------------------------------------------------------------------------

ATTRIBUTION = re.compile(
    r"(^\s*>?\s*(—|–|--|~)\s*\S)"                  # — Jane Doe, The Course
    r"|(@\s?\d{1,2}:\d{2})"                        # lesson-03.md @ 04:12
    r"|\b(source|attribution|quoted from|as quoted|via)\s*:", re.I)

VERBATIM_LABEL = re.compile(r"SOURCE-VERBATIM")


def excluded_lines(lesson) -> set:
    """Line numbers that are legitimately allowed to carry the source's words."""
    excluded: set[int] = set()
    numbered = lesson.raw_lines()

    for section in lesson.sections:
        if section.kind in ("ledger", "references"):
            excluded.add(section.start_line)
            excluded.update(lineno for lineno, _ in section.lines)

    # fenced code
    fenced = False
    for lineno, raw in numbered:
        if raw.lstrip().startswith("```"):
            excluded.add(lineno)
            fenced = not fenced
            continue
        if fenced:
            excluded.add(lineno)

    # contiguous blocks: a blockquote with an attribution, or anything labelled
    # SOURCE-VERBATIM, is excluded whole
    block: list = []

    def flush(block_lines: list, trailer: str = "") -> None:
        if not block_lines:
            return
        body = "\n".join(raw for _, raw in block_lines)
        is_quote = any(raw.lstrip().startswith(">") for _, raw in block_lines)
        attributed = bool(ATTRIBUTION.search(body)) or bool(ATTRIBUTION.search(trailer))
        if VERBATIM_LABEL.search(body) or (is_quote and attributed):
            excluded.update(lineno for lineno, _ in block_lines)

    for idx, (lineno, raw) in enumerate(numbered):
        if raw.strip():
            block.append((lineno, raw))
            continue
        trailer = ""
        for follow_lineno, follow_raw in numbered[idx + 1:]:
            if follow_raw.strip():
                trailer = follow_raw
                break
        flush(block, trailer)
        block = []
    flush(block)

    return excluded


@dataclass
class Run:
    tokens: list
    lines: list


def script_runs(lesson) -> list:
    """Token runs from the spoken script. Runs break at section and exclusion
    boundaries so a shingle can never straddle a legitimate quote."""
    skip = excluded_lines(lesson)
    runs: list[Run] = []
    current = Run(tokens=[], lines=[])
    for section in lesson.sections:
        if section.kind in ("ledger", "references", "clips"):
            continue
        if current.tokens:
            runs.append(current)
            current = Run(tokens=[], lines=[])
        for lineno, raw in section.lines:
            if lineno in skip or raw.lstrip().startswith("#"):
                if current.tokens:
                    runs.append(current)
                    current = Run(tokens=[], lines=[])
                continue
            words = normalize(strip_to_speech(raw))
            if not words:
                continue
            current.tokens.extend(words)
            current.lines.extend([lineno] * len(words))
    if current.tokens:
        runs.append(current)
    return runs


@dataclass
class Match:
    words: int
    text: str
    script_file: str
    lesson: str
    start_line: int
    end_line: int
    source_lesson: str
    source_start: str
    source_end: str


def compare_lesson(lesson, index: dict, n: int) -> tuple[list, int, int]:
    matches: list[Match] = []
    total = 0
    matched = 0
    for run in script_runs(lesson):
        shingles = len(run.tokens) - n + 1
        if shingles <= 0:
            continue
        total += shingles
        hits = [i for i in range(shingles) if " ".join(run.tokens[i:i + n]) in index]
        matched += len(hits)
        group: list[int] = []
        for i in hits + [None]:
            if group and (i is None or i != group[-1] + 1):
                start, end = group[0], group[-1]
                first = index[" ".join(run.tokens[start:start + n])]
                last = index[" ".join(run.tokens[end:end + n])]
                matches.append(Match(
                    words=end - start + n,
                    text=" ".join(run.tokens[start:end + n]),
                    script_file=lesson.file,
                    lesson=lesson.title,
                    start_line=run.lines[start],
                    end_line=run.lines[min(end + n - 1, len(run.lines) - 1)],
                    source_lesson=first.lesson,
                    source_start=first.timestamp or "--",
                    source_end=last.timestamp or "--",
                ))
                group = []
            if i is not None:
                group.append(i)
    matches.sort(key=lambda m: -m.words)
    return matches, matched, total


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------

def write_markdown(out_dir: Path, lessons: list, config: dict, verdict: str) -> Path:
    lines = [
        "# Similarity guard",
        "",
        "Word-level overlap between the script and the source transcripts. The rule it",
        "enforces: structure, method and facts transfer — the source's sentences do not.",
        "",
        f"**Verdict: {verdict.upper()}** · window {config['n']} words · "
        f"fail at {config['fail_ngram']}-word match or {config['fail_overlap']:g}% overlap",
        "",
        "| Lesson | Shingles | Matched | Overlap | Longest match | Source | Verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    for lesson in lessons:
        longest = lesson["matches"][0] if lesson["matches"] else None
        lines.append(
            "| {lesson} | {total} | {matched} | {pct:.1f}% | {longest} | {src} | {verdict} |".format(
                lesson=lesson["lesson"],
                total=lesson["shingles"],
                matched=lesson["matched"],
                pct=lesson["overlap_pct"],
                longest=f"{longest['words']} words" if longest else "—",
                src=f"{longest['source_lesson']} @ {longest['source_start']}" if longest else "—",
                verdict=lesson["verdict"].upper(),
            ))
    lines.append("")

    flagged = [(lesson, m) for lesson in lessons for m in lesson["matches"]]
    flagged.sort(key=lambda pair: -pair[1]["words"])

    if flagged:
        lines += ["## Flagged passages, longest first", ""]
        for lesson, m in flagged:
            lines += [
                f"### {m['words']} words — `{Path(m['script_file']).name}:{m['start_line']}"
                f"-{m['end_line']}` ({lesson['lesson']})",
                "",
                f"> {m['text']}",
                "",
                f"- **Source:** `{m['source_lesson']} @ {m['source_start']}"
                f"{'' if m['source_start'] == m['source_end'] else ' – ' + m['source_end']}`",
                f"- **Fix:** rewrite the passage from the mechanic, not from the sentence. "
                "Change the example, the order of the clauses and the verbs. If the line has to "
                "be the source's, put it in a blockquote with attribution, or label it "
                "`SOURCE-VERBATIM` and keep it in the value bank.",
                "",
            ]
    else:
        lines += ["## Flagged passages", "",
                  f"None. No {config['n']}-word run of the script appears in any source transcript.",
                  ""]

    lines += [
        "## How to read this",
        "",
        f"- A match is {config['n']} or more consecutive words that survive normalization "
        "(lowercased, contractions expanded, filler and punctuation dropped) and appear in "
        "both the script and a source transcript.",
        "- Normalization is deliberately shallow. It sees through 'you'll' vs 'you will' and "
        "'um', not through genuine rewriting — two people teaching the same method in their "
        "own words do not collide at this window size.",
        "- Excluded from comparison: attributed blockquotes, anything labelled "
        "`SOURCE-VERBATIM`, the `## SOURCE LEDGER` section, and fenced code blocks.",
        "",
        "## What this does not catch",
        "",
        "- Copied **structure**: the same lessons in the same order with different words.",
        "- A paraphrase that tracks the source sentence by sentence — still copying, and "
        "invisible here. Restructure at the section level, not the sentence level.",
        "- Anything the source said that is not in the transcripts you pointed this at.",
        "- A pass is not a legal opinion.",
        "",
    ]

    path = out_dir / "similarity.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv) -> int:
    p = argparse.ArgumentParser(description="Check a script for the source's wording.")
    p.add_argument("input", help="A script .md file or a folder of them")
    p.add_argument("--sources", required=True,
                   help="Folder (or file) of source transcripts: .md/.txt/.srt/.vtt")
    p.add_argument("--out", help="Output folder. Defaults to <input>/qa (or <file-parent>/qa)")
    p.add_argument("-n", "--ngram", type=int, default=DEFAULT_N,
                   help=f"Window size in words (default {DEFAULT_N})")
    p.add_argument("--fail-ngram", type=int, default=DEFAULT_FAIL_NGRAM,
                   help=f"A match this long fails the run (default {DEFAULT_FAIL_NGRAM})")
    p.add_argument("--fail-overlap", type=float, default=DEFAULT_FAIL_OVERLAP,
                   help=f"Matched-shingle percentage that fails the run (default {DEFAULT_FAIL_OVERLAP})")
    p.add_argument("--strict", action="store_true", help="Exit 1 on warn as well as fail")
    args = p.parse_args(argv)

    root = Path(args.input).expanduser().resolve()
    sources = Path(args.sources).expanduser().resolve()
    if not root.exists():
        print(json.dumps({"status": "error", "error": f"Not found: {root}"}))
        return 2
    if not sources.exists():
        print(json.dumps({"status": "error", "error": f"Sources not found: {sources}"}))
        return 2
    if args.ngram < 4:
        print(json.dumps({"status": "error", "error": "-n below 4 collides on ordinary English"}))
        return 2

    if root.is_file():
        script_files = [root]
        default_out = root.parent / "qa"
    else:
        script_files = sorted(f for f in root.rglob("*.md")
                              if f.is_file() and f.name not in OWN_OUTPUTS)
        default_out = root / "qa"
    if not script_files:
        print(json.dumps({"status": "error", "error": f"No .md scripts under {root}"}))
        return 3

    source_root = sources if sources.is_dir() else sources.parent
    source_files = ([sources] if sources.is_file() else
                    sorted(f for f in sources.rglob("*")
                           if f.is_file() and f.suffix.lower() in TEXT_EXTS
                           and f.name not in OWN_OUTPUTS))
    if not source_files:
        print(json.dumps({"status": "error", "error": f"No transcripts under {sources}"}))
        return 3

    out_dir = Path(args.out).expanduser().resolve() if args.out else default_out
    out_dir.mkdir(parents=True, exist_ok=True)

    index, source_stats = build_source_index(source_files, source_root, args.ngram)

    lessons: list = []
    for path in script_files:
        for lesson in parse_script_file(path):
            matches, matched, total = compare_lesson(lesson, index, args.ngram)
            pct = round(matched / total * 100, 2) if total else 0.0
            longest = matches[0].words if matches else 0
            if longest >= args.fail_ngram or pct >= args.fail_overlap:
                verdict = "fail"
            elif matches:
                verdict = "warn"
            else:
                verdict = "pass"
            lessons.append({
                "file": str(path),
                "lesson": lesson.title,
                "shingles": total,
                "matched": matched,
                "overlap_pct": pct,
                "longest_match_words": longest,
                "verdict": verdict,
                "matches": [asdict(m) for m in matches],
            })

    verdict = ("fail" if any(l["verdict"] == "fail" for l in lessons)
               else "warn" if any(l["verdict"] == "warn" for l in lessons)
               else "pass")

    config = {"n": args.ngram, "fail_ngram": args.fail_ngram,
              "fail_overlap": args.fail_overlap, "strict": args.strict}

    md_path = write_markdown(out_dir, lessons, config, verdict)
    json_path = out_dir / "similarity.json"
    json_path.write_text(json.dumps({
        "status": "ok",
        "verdict": verdict,
        "config": config,
        "script_files": [str(f) for f in script_files],
        "source_files": [str(f) for f in source_files],
        "source_words": source_stats,
        "lessons": lessons,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    worst = max((m for l in lessons for m in l["matches"]),
                key=lambda m: m["words"], default=None)
    print(json.dumps({
        "status": "ok",
        "verdict": verdict,
        "json": str(json_path),
        "markdown": str(md_path),
        "lessons": len(lessons),
        "flagged_passages": sum(len(l["matches"]) for l in lessons),
        "max_overlap_pct": max((l["overlap_pct"] for l in lessons), default=0.0),
        "longest": None if not worst else {
            "words": worst["words"],
            "script": f"{Path(worst['script_file']).name}:{worst['start_line']}",
            "source": f"{worst['source_lesson']} @ {worst['source_start']}",
            "text": worst["text"][:160],
        },
        "note": "Catches copied wording, not copied structure. A pass is not a legal opinion.",
    }, ensure_ascii=False, indent=2))

    if verdict == "fail":
        return 1
    if verdict == "warn" and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
