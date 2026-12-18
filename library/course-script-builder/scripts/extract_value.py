"""Mine course transcripts for transferable value candidates.

This is a candidate generator, not a judgement. It sweeps every transcript for
the things that are easy to miss by eye — numbers, sequenced procedures, tool
names, exact inputs, conditionals, failure modes, objections — and keeps the
timestamp for each so nothing ends up in a script uncited.

Reads .md (from course_transcript_tool.py), .txt, .srt and .vtt.

Usage:
    python extract_value.py <transcripts-folder> --goal "my course topic" --out <build-folder>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path

TEXT_EXTS = {".md", ".txt", ".srt", ".vtt"}

# ---------------------------------------------------------------------------
# signal patterns — each hit becomes a candidate for a human pass
# ---------------------------------------------------------------------------

PATTERNS: dict[str, list[str]] = {
    "number": [
        r"\$\s?\d[\d,.]*\s?(k|m|million|billion)?\b",
        r"\b\d+(\.\d+)?\s?(%|percent|percentage points?)\b",
        r"\b\d+\s?(x|times)\b",
        r"\b\d+\s?(hours?|minutes?|days?|weeks?|months?|years?)\b",
        r"\b(price|pricing|charge|cost|fee|retainer|budget|margin|revenue|profit)\b.{0,40}?\d",
        r"\b\d+\s?(dollars?|euros?|usd|eur)\b",
    ],
    "mechanic": [
        r"\b(step\s+(one|two|three|four|five|six|\d+))\b",
        r"\b(first|second|third|next|then|after that|finally),?\s+(you|we|i)\b",
        r"\b(what you (do|want to do) is|here'?s (how|what) (i|you|we))\b",
        r"\b(the (process|workflow|system|method|formula|framework|sequence)) (is|goes|works)\b",
        r"\b(open|click|type|paste|run|install|navigate to|go to|select|upload|export|import)\b.{0,60}\b(then|and then|after)\b",
    ],
    "conditional": [
        r"\bif\b.{0,70}\b(then|you'?ll|it will|make sure|don'?t)\b",
        r"\b(unless|except when|only if|as long as|provided that)\b",
        r"\b(make sure|be careful|never|always|must)\b.{0,60}\b(before|after|otherwise|or else)\b",
    ],
    "failure": [
        r"\b(the (mistake|problem|issue)|what goes wrong|this breaks|it fails|doesn'?t work)\b",
        r"\b(common(ly)? mistake|biggest mistake|people (get|do) (this )?wrong)\b",
        r"\bif you (see|get|hit|run into)\b.{0,50}\b(error|warning|message|issue|problem|fail\w*|blocked)\b",
        r"\b(gotcha|pitfall|trap|edge case)\b",
    ],
    "tool": [
        r"\b(chatgpt|claude|gpt-?\d|gemini|midjourney|zapier|make\.com|n8n|airtable|notion|figma|canva|"
        r"webflow|wordpress|shopify|stripe|gumroad|kajabi|teachable|skool|calendly|hubspot|"
        r"google (ads|analytics|sheets|docs|drive)|meta ads|facebook ads|tiktok|semrush|ahrefs|"
        r"screaming frog|python|javascript|react|next\.?js|supabase|firebase|github|vercel)\b",
        r"\b[a-z0-9-]+\.(com|io|ai|app|dev|co)\b",
    ],
    "exact_input": [
        r"\b(prompt|template|script|formula|query|command|snippet)\b.{0,40}\b(is|goes|says|looks like|use)\b",
        r"\b(copy (and )?paste|verbatim|word for word|exactly (this|like this))\b",
    ],
    "objection": [
        r"\b(you might (be )?(think|thinking|say|wonder)|some(one|body) (will|might) say)\b",
        r"\b(but what (if|about)|the objection|people (always )?ask|you'?re probably (thinking|wondering))\b",
        r"\b(i know what you'?re thinking|\"?but i don'?t have)\b",
    ],
    "framework": [
        r"\b(i call (it|this)|what i call|the (\w+\s){0,2}(framework|method|model|system|rule|principle|law|matrix|formula))\b",
        r"\bthe\s+\d+\s?-?\s?(step|part|pillar|phase|stage|day)\b",
        r"\b(rule (number )?\d+|principle \d+)\b",
    ],
    "anti_pattern": [
        r"\b(don'?t|do not|never|stop|avoid)\b\s+\w+",
        r"\b(this is why .{0,40} fails|the reason (it|this) (doesn'?t|never) works?)\b",
    ],
    "hype": [
        r"\b(billion|trillion)[- ]dollar (industry|market|opportunity)\b",
        r"\b(\$\d[\d,.]*\s?(k|m)?\s?(a|per)\s?(month|week|day|year))\b",
        r"\b(everyone is|nobody is|this is (going to )?(explode|blow up)|goldmine|game[- ]?changer)\b",
        r"\b(guarantee(d)?|easiest money|passive income|overnight|in just \d+ days)\b",
        r"\b(the market is worth|tam is|market size is)\b",
    ],
    "story": [
        r"\b(one of my (clients?|students?)|a client of mine|last (week|month|year) i|when i (started|was))\b",
        r"\b(true story|let me tell you about|for example, i)\b",
    ],
}

COMPILED = {k: [re.compile(p, re.I) for p in v] for k, v in PATTERNS.items()}

FILLER = re.compile(
    r"^\s*(um|uh|okay|ok|so|right|alright|yeah|you know|i mean|like)[\s,.]*$", re.I
)


@dataclass
class Candidate:
    lesson: str
    timestamp: str
    type: str
    text: str
    goal_hit: bool = False


@dataclass
class LessonReport:
    lesson: str
    path: str
    words: int
    duration_hint: str | None
    density: float
    counts: dict = field(default_factory=dict)
    top_terms: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# parsing
# ---------------------------------------------------------------------------

def parse_timed_segments(path: Path) -> list[tuple[str, str]]:
    """Return [(timestamp, text)]. Timestamp is '' when unknown."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    suffix = path.suffix.lower()

    if suffix in (".srt", ".vtt"):
        out: list[tuple[str, str]] = []
        blocks = re.split(r"\n\s*\n", text)
        for block in blocks:
            lines = [l for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            stamp = ""
            body: list[str] = []
            for line in lines:
                m = re.match(r"(\d{1,2}:\d{2}:\d{2})[.,]\d+\s*-->", line.strip())
                if m:
                    stamp = m.group(1)
                    continue
                if re.fullmatch(r"\d+", line.strip()) or line.strip().upper() == "WEBVTT":
                    continue
                body.append(line.strip())
            if body:
                out.append((stamp, " ".join(body)))
        return out

    # markdown from course_transcript_tool.py carries timestamped segments
    seg = re.findall(r"^- `(\d+\.\d+)` → `(\d+\.\d+)`: (.*)$", text, flags=re.M)
    if seg:
        return [(seconds_to_stamp(float(start)), body.strip()) for start, _end, body in seg]

    # plain text / md without segments — split into sentences, no timestamps
    body = text
    m = re.search(r"## Full transcript\n\n(.*?)(\n\n## |\Z)", text, flags=re.S)
    if m:
        body = m.group(1)
    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", body).strip())
    return [("", s.strip()) for s in sentences if s.strip()]


def seconds_to_stamp(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}"


def merge_segments(segments: list[tuple[str, str]], max_words: int = 45) -> list[tuple[str, str]]:
    """Group tiny whisper segments into sentence-ish units, keeping the first stamp."""
    merged: list[tuple[str, str]] = []
    buf: list[str] = []
    stamp = ""
    for ts, text in segments:
        if not buf:
            stamp = ts
        buf.append(text.strip())
        joined = " ".join(buf)
        if len(joined.split()) >= max_words or re.search(r"[.!?]\"?$", text.strip()):
            merged.append((stamp, re.sub(r"\s+", " ", joined).strip()))
            buf = []
    if buf:
        merged.append((stamp, re.sub(r"\s+", " ", " ".join(buf)).strip()))
    return [(s, t) for s, t in merged if t and not FILLER.match(t)]


# ---------------------------------------------------------------------------
# analysis
# ---------------------------------------------------------------------------

STOPWORDS = set(
    """the a an and or but if then so to of in on at for with from by is are was were be been being
    this that these those it its you your we our i me my he she they them there here what which who
    how when where why do does did doing done have has had having will would can could should may
    might just really very much more most some any all no not don't want going get got go goes make
    makes made like okay right yeah know think see say says said thing things way ways lot lots
    actually basically literally gonna wanna kind sort stuff""".split()
)


def top_terms(text: str, n: int = 12) -> list[str]:
    words = re.findall(r"[a-z][a-z'-]{2,}", text.lower())
    freq: dict[str, int] = {}
    for w in words:
        if w in STOPWORDS:
            continue
        freq[w] = freq.get(w, 0) + 1
    return [w for w, _ in sorted(freq.items(), key=lambda kv: -kv[1])[:n]]


def goal_terms(goal: str | None) -> list[str]:
    """Loose stems of the goal's content words, so 'audits' also matches 'audit'."""
    if not goal:
        return []
    out = []
    for w in re.findall(r"[a-z][a-z'-]{2,}", goal.lower()):
        if w in STOPWORDS:
            continue
        out.append(w[:-1] if len(w) > 4 and w.endswith("s") else w)
    return out


def classify(text: str) -> list[str]:
    hits = []
    for kind, regexes in COMPILED.items():
        if any(r.search(text) for r in regexes):
            hits.append(kind)
    return hits


def analyze_file(path: Path, root: Path, goal_words: list[str]) -> tuple[LessonReport, list[Candidate]]:
    segments = merge_segments(parse_timed_segments(path))
    lesson = str(path.relative_to(root)) if path.is_relative_to(root) else path.name
    full_text = " ".join(t for _, t in segments)
    words = len(full_text.split())

    candidates: list[Candidate] = []
    counts: dict[str, int] = {}
    for stamp, text in segments:
        kinds = classify(text)
        if not kinds:
            continue
        hit = any(g in text.lower() for g in goal_words)
        for kind in kinds:
            counts[kind] = counts.get(kind, 0) + 1
            candidates.append(
                Candidate(lesson=lesson, timestamp=stamp, type=kind, text=text, goal_hit=hit)
            )

    signal = sum(v for k, v in counts.items() if k not in ("hype", "story"))
    density = round(signal / max(words / 100, 1), 2)

    duration = None
    md_text = path.read_text(encoding="utf-8", errors="ignore")[:1500]
    dm = re.search(r"Duration seconds: `([\d.]+)`", md_text)
    if dm:
        duration = seconds_to_stamp(float(dm.group(1)))

    report = LessonReport(
        lesson=lesson,
        path=str(path),
        words=words,
        duration_hint=duration,
        density=density,
        counts=counts,
        top_terms=top_terms(full_text),
    )
    return report, candidates


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------

TYPE_ORDER = [
    "framework", "mechanic", "exact_input", "number", "conditional",
    "failure", "anti_pattern", "tool", "objection", "story", "hype",
]

TYPE_TITLES = {
    "framework": "Frameworks and named models",
    "mechanic": "Mechanics and procedures",
    "exact_input": "Exact inputs (prompts, templates, commands)",
    "number": "Numbers, prices and thresholds",
    "conditional": "Conditionals and exceptions",
    "failure": "Failure modes",
    "anti_pattern": "Anti-patterns (what not to do)",
    "tool": "Tools and platforms named",
    "objection": "Objections pre-empted",
    "story": "Stories (do NOT transfer — replace with the user's own)",
    "hype": "HYPE — unverified claims, quarantine before use",
}


def write_markdown(out_dir: Path, reports: list[LessonReport], cands: list[Candidate], goal: str | None) -> Path:
    lines = [
        "# Value bank — machine pass",
        "",
        "Candidates only. Judge each one against `references/source-analysis.md` before it",
        "reaches a script. Every line carries `lesson @ timestamp` so it can be verified.",
        "",
    ]
    if goal:
        lines += [f"**Target course:** {goal}", ""]

    lines += [
        "## Coverage ledger",
        "",
        "Fill in Status and Destination by hand. `dropped` requires a reason.",
        "",
        "| Lesson | Words | Duration | Signal density | Status | Destination / why dropped |",
        "|---|---|---|---|---|---|",
    ]
    for r in sorted(reports, key=lambda x: -x.density):
        lines.append(
            f"| {r.lesson} | {r.words} | {r.duration_hint or '—'} | {r.density} | `todo` |  |"
        )
    lines += ["", "Read the top-density lessons in full. Skim the rest with the no-skip rules loaded.", ""]

    if goal:
        on_goal = [c for c in cands if c.goal_hit and c.type not in ("hype", "story")]
        if on_goal:
            lines += ["## On-target hits (match the stated course topic)", ""]
            for c in on_goal[:60]:
                lines.append(f"- `{c.lesson} @ {c.timestamp or '--'}` — **{c.type}** — {c.text}")
            lines.append("")

    lines += ["## Candidates by type", ""]
    for kind in TYPE_ORDER:
        items = [c for c in cands if c.type == kind]
        if not items:
            continue
        lines += [f"### {TYPE_TITLES[kind]} ({len(items)})", ""]
        for c in items:
            mark = " ⭐" if c.goal_hit else ""
            lines.append(f"- `{c.lesson} @ {c.timestamp or '--'}`{mark} — {c.text}")
        lines.append("")

    lines += [
        "## Per-lesson vocabulary",
        "",
        "Recurring terms per lesson — useful for spotting the real subject of a lesson",
        "whose title lies, and for catching tool names Whisper may have mangled.",
        "",
    ]
    for r in reports:
        lines.append(f"- **{r.lesson}**: {', '.join(r.top_terms) or '—'}")
    lines.append("")

    path = out_dir / "value_bank.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv) -> int:
    p = argparse.ArgumentParser(description="Mine transcripts for transferable value candidates.")
    p.add_argument("input", help="Folder of transcripts (or a single transcript file)")
    p.add_argument("--goal", help="What the user's own course is about — used to mark on-target hits")
    p.add_argument("--out", help="Output folder. Defaults to <input>/../build")
    p.add_argument("--min-density", type=float, default=0.0, help="Skip lessons below this signal density")
    args = p.parse_args(argv)

    root = Path(args.input).expanduser().resolve()
    if not root.exists():
        print(json.dumps({"status": "error", "error": f"Not found: {root}"}))
        return 2

    files = (
        [root]
        if root.is_file()
        else sorted(f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXTS)
    )
    files = [f for f in files if f.name not in ("value_bank.md", "course_digest.md")]
    if not files:
        print(json.dumps({"status": "error", "error": f"No .md/.txt/.srt/.vtt files under {root}"}))
        return 3

    out_dir = Path(args.out).expanduser().resolve() if args.out else (root.parent / "build")
    out_dir.mkdir(parents=True, exist_ok=True)

    gw = goal_terms(args.goal)
    reports: list[LessonReport] = []
    cands: list[Candidate] = []
    search_root = root if root.is_dir() else root.parent
    for f in files:
        report, found = analyze_file(f, search_root, gw)
        if report.density < args.min_density:
            continue
        reports.append(report)
        cands.extend(found)

    # de-duplicate identical text under the same type (whisper repeats a lot)
    seen: set[tuple[str, str]] = set()
    deduped: list[Candidate] = []
    for c in cands:
        key = (c.type, re.sub(r"\W+", "", c.text.lower())[:120])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(c)

    payload = {
        "status": "ok",
        "input": str(root),
        "goal": args.goal,
        "lesson_count": len(reports),
        "candidate_count": len(deduped),
        "by_type": {k: sum(1 for c in deduped if c.type == k) for k in TYPE_ORDER},
        "coverage_ledger": [
            {**asdict(r), "status": "todo", "destination": ""}
            for r in sorted(reports, key=lambda x: -x.density)
        ],
        "candidates": [asdict(c) for c in deduped],
    }
    json_path = out_dir / "value_bank.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path = write_markdown(out_dir, reports, deduped, args.goal)

    print(json.dumps({
        "status": "ok",
        "json": str(json_path),
        "markdown": str(md_path),
        "lessons": len(reports),
        "candidates": len(deduped),
        "by_type": payload["by_type"],
        "densest_lessons": [r.lesson for r in sorted(reports, key=lambda x: -x.density)[:5]],
        "next": "Read the densest lessons in full, then judge every candidate against references/source-analysis.md",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
