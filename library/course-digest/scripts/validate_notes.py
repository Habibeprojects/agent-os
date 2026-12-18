"""Validate an analyst notes file.

    python validate_notes.py --project DIR notes/g03.json            # expected lessons come from groups.json
    python validate_notes.py --project DIR notes/g03.json 9 14       # or give an explicit first/last range

Checks structure, required keys, enum values (stages come from course.config.json), timestamp format and minimum
substance. Minimums scale with the video length, so a 6-minute clip is not forced into padding. Analysts run this
themselves; the parent runs it again before trusting a report.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import NEED_FULL, load_config, parser, project_dir, read_json, utf8  # noqa: E402

REQUIRED = ["n", "title", "kind", "speakers", "oneLine", "summary", "stages", "keyIdeas", "playbooks", "scripts",
            "numbers", "tools", "mistakes", "objections", "actions", "watch", "hype", "promo", "captionIssues"]
KINDS = {"teaching", "live-build", "interview", "case-study", "q-and-a", "announcement"}
VERDICTS = {"must", "worth", "optional", "skip"}
TS = re.compile(r"^\d{1,2}:\d{2}:\d{2}$")


def minimums(minutes: int) -> tuple[int, int, int]:
    """(summary words, key ideas, actions) for a lesson of this length."""
    if minutes and minutes < 15:
        return 40, 2, 1
    if minutes and minutes < 30:
        return 60, 3, 2
    return 60, 4, 2


def main() -> int:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("notes")
    ap.add_argument("first", type=int, nargs="?")
    ap.add_argument("last", type=int, nargs="?")
    args = ap.parse_args()
    project = project_dir(args)
    stages = set(load_config(project, NEED_FULL)["stages"])
    path = Path(args.notes)
    path = path if path.is_absolute() else project / path
    minutes_by_n = {r["n"]: r["durationMin"] for r in read_json(project / "lesson_index.json")} if (project / "lesson_index.json").exists() else {}
    if args.first is not None and args.last is not None:
        want = list(range(args.first, args.last + 1))
    else:
        gid = re.match(r"(g\d+)", path.stem)
        groups = read_json(project / "groups.json") if (project / "groups.json").exists() else []
        match = next((g for g in groups if gid and g["id"] == gid.group(1)), None)
        if not match:
            print(f"no group {gid.group(1) if gid else path.stem} in groups.json: give FIRST and LAST explicitly")
            return 1
        want = [r["n"] for r in match["lessons"]]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print("INVALID JSON:", exc)
        return 1
    problems: list[str] = []
    lessons = data.get("lessons", [])
    got = [l.get("n") for l in lessons]
    if got != want:
        problems.append(f"lesson numbers {got} != expected {want}")
    for l in lessons:
        n = l.get("n")
        for key in REQUIRED:
            if key not in l:
                problems.append(f"{n}: missing key {key}")
        if l.get("kind") not in KINDS:
            problems.append(f"{n}: bad kind {l.get('kind')!r}")
        for s in l.get("stages", []):
            if s not in stages:
                problems.append(f"{n}: stage {s!r} is not in course.config.json stages")
        if not l.get("stages"):
            problems.append(f"{n}: no stages")
        min_summary, min_ideas, min_actions = minimums(minutes_by_n.get(n, 0))
        if len(str(l.get("summary", "")).split()) < min_summary:
            problems.append(f"{n}: summary under {min_summary} words")
        if len(l.get("keyIdeas", [])) < min_ideas:
            problems.append(f"{n}: fewer than {min_ideas} keyIdeas")
        if len(l.get("actions", [])) < min_actions:
            problems.append(f"{n}: fewer than {min_actions} actions")
        w = l.get("watch") or {}
        if w.get("verdict") not in VERDICTS:
            problems.append(f"{n}: bad watch verdict {w.get('verdict')!r}")
        if w.get("verdict") in ("must", "worth") and not w.get("segments"):
            problems.append(f"{n}: {w.get('verdict')} without segments")
        for bucket in ("keyIdeas", "playbooks", "scripts", "numbers", "mistakes", "objections", "actions"):
            for item in l.get(bucket, []):
                t = item.get("t")
                if t and not TS.match(str(t)):
                    problems.append(f"{n}: bad timestamp {t!r} in {bucket}")
        for seg in w.get("segments", []):
            for k in ("from", "to"):
                if not TS.match(str(seg.get(k, ""))):
                    problems.append(f"{n}: bad segment {k} {seg.get(k)!r}")
    if problems:
        print(f"{len(problems)} problems:")
        for p in problems[:40]:
            print(" -", p)
        return 1
    print(f"OK: {len(lessons)} lessons, ~{len(json.dumps(data, ensure_ascii=False).split()):,} words of notes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
