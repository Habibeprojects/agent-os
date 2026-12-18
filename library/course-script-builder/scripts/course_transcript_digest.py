"""Build a compact lesson-by-lesson digest from transcript_manifest.json.

The digest is the map of the course: one block per lesson with a short summary
and the lines most likely to carry value. Use it to decide which transcripts to
read in full; use extract_value.py for the detailed mining pass.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Lines worth pulling out of a lesson without knowing the subject in advance:
# numbers, sequences, named methods, tools, warnings, and exact instructions.
VALUE_SIGNALS = [
    r"\$\s?\d|\b\d+(\.\d+)?\s?(%|percent|x|dollars?|hours?|minutes?|days?|weeks?|months?)\b",
    r"\b(step\s+(one|two|three|four|five|\d+)|first|second|third|then|next|finally)\b,?\s+(you|we|i)\b",
    r"\b(i call (it|this)|what i call|the (\w+\s){0,2}(framework|method|system|model|rule|formula|process))\b",
    r"\b(never|always|don'?t|avoid|make sure|be careful|the (biggest )?mistake)\b",
    r"\b(open|click|type|paste|run|install|go to|select|export|upload)\b.{0,50}\b(then|and then|after)\b",
    r"\b(the (key|point|trick|secret|reason) (is|here is))\b",
    r"\b(you (need|have) to|what you want to do is|here'?s how)\b",
]
COMPILED = [re.compile(p, re.I) for p in VALUE_SIGNALS]

STRIP_SUFFIX = re.compile(r"\s*[-–—|]\s*[^-–—|]{0,60}$")


def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Build a compact course transcript digest from transcript_manifest.json"
    )
    p.add_argument("manifest", help="Path to transcript_manifest.json")
    p.add_argument("--output", help="Optional output markdown path")
    p.add_argument("--goal", help="What the user's own course is about — highlights on-target lines")
    p.add_argument("--points", type=int, default=6, help="Max key points per lesson (default 6)")
    p.add_argument(
        "--strip-suffix",
        help="Repeated title suffix to strip, e.g. ' - Course Name'. Detected automatically when omitted",
    )
    return p.parse_args(argv)


def detect_common_suffix(names: list[str]) -> str | None:
    """Course exports often append the same course name to every lesson title."""
    candidates = [STRIP_SUFFIX.search(n) for n in names]
    suffixes = [c.group(0).strip() for c in candidates if c]
    if len(suffixes) < max(3, len(names) * 0.6):
        return None
    first = suffixes[0]
    return first if all(s == first for s in suffixes) else None


def clean_title(path_str: str, suffix: str | None) -> str:
    name = Path(path_str).stem
    if suffix:
        name = re.sub(re.escape(suffix) + r"$", "", name, flags=re.I)
    return name.strip(" -–—|") or Path(path_str).stem


def read_transcript_summary(md_path: Path, goal_words: list[str], max_points: int):
    if not md_path.exists():
        return "[transcript file missing]", []
    text = md_path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"## Full transcript\n\n(.*?)\n\n## Timestamped segments", text, flags=re.S)
    body = m.group(1).strip() if m else text[:2000]
    body = re.sub(r"\s+", " ", body).strip()

    summary = body[:900]
    if len(body) > 900:
        cut = summary.rfind(" ")
        summary = summary[: cut if cut > 300 else 900] + "..."

    points: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", body):
        s = sentence.strip()
        if len(s) < 25:
            continue
        on_goal = any(g in s.lower() for g in goal_words)
        if on_goal or any(r.search(s) for r in COMPILED):
            points.append(("⭐ " if on_goal else "") + s)
        if len(points) >= max_points:
            break
    return summary, points


def goal_terms(goal: str | None) -> list[str]:
    if not goal:
        return []
    stop = {"the", "and", "for", "with", "how", "you", "your", "from", "that", "this", "own"}
    out = []
    for w in re.findall(r"[a-z][a-z'-]{3,}", goal.lower()):
        if w in stop:
            continue
        out.append(w[:-1] if len(w) > 4 and w.endswith("s") else w)
    return out


def main(argv):
    args = parse_args(argv)
    manifest_path = Path(args.manifest)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    out = Path(args.output) if args.output else manifest_path.parent / "course_digest.md"

    results = data.get("results", [])
    suffix = args.strip_suffix or detect_common_suffix([Path(r["source"]).stem for r in results])
    gw = goal_terms(args.goal)

    lines = [
        f"# Course digest: {Path(data['input']).name}",
        "",
        f"- Input: `{data['input']}`",
        f"- Transcript output: `{data['output']}`",
        f"- Model: `{data['model']}`",
        f"- Files processed: `{data['file_count']}`",
    ]
    if args.goal:
        lines.append(f"- Target course: **{args.goal}** (⭐ marks on-target lines)")
    lines += ["", "## Lessons", ""]

    total_seconds = 0.0
    errors = []
    for item in results:
        if item.get("status") != "ok":
            errors.append(f"{Path(item['source']).name}: {item.get('error')}")
            continue
        title = clean_title(item["source"], suffix)
        md_path = Path(item["transcript_path"])
        total_seconds += float(item.get("duration_seconds") or 0.0)
        summary, points = read_transcript_summary(md_path, gw, args.points)
        minutes = round(float(item.get("duration_seconds") or 0.0) / 60, 1)
        lines += [
            f"### {title}",
            f"- Length: `{minutes} min` · Segments: `{item.get('segment_count')}`",
            f"- Transcript: `{item.get('transcript_path')}`",
            "",
            summary,
            "",
        ]
        if points:
            lines.append("Key points:")
            lines += [f"- {b}" for b in points]
            lines.append("")

    lines += [
        "## Totals",
        "",
        f"- Lessons: `{len([r for r in results if r.get('status') == 'ok'])}`",
        f"- Total runtime: `{round(total_seconds / 3600, 2)} hours` ({round(total_seconds / 60, 1)} min)",
        "",
    ]
    if errors:
        lines += ["## Failed transcriptions", ""] + [f"- {e}" for e in errors] + [""]

    out.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "status": "ok",
        "output": str(out),
        "lessons": len([r for r in results if r.get("status") == "ok"]),
        "failed": len(errors),
        "hours": round(total_seconds / 3600, 2),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
