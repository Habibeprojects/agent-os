"""Validate a synthesis chapter.

    python validate_synthesis.py --project DIR synthesis/T1.json

Checks structure, priorities, integer sources within 1..N (N = highest lesson number), a usable script template
and enough principles / steps / actions to be worth a chapter.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import parser, project_dir, read_json, utf8  # noqa: E402

REQ = ["theme", "title", "headline", "principles", "playbook", "decisionPoints", "scripts", "benchmarks", "mistakes",
       "tools", "caveats", "actions"]


def main() -> int:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("file")
    args = ap.parse_args()
    project = project_dir(args)
    max_n = max(r["n"] for r in read_json(project / "lesson_index.json"))
    path = Path(args.file)
    path = path if path.is_absolute() else project / path
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print("INVALID JSON:", exc)
        return 1
    problems: list[str] = []

    def check(where: str, value) -> None:
        if not isinstance(value, list) or not value:
            problems.append(f"{where}: sources must be a non-empty list of integers")
            return
        for s in value:
            if not isinstance(s, int) or not 1 <= s <= max_n:
                problems.append(f"{where}: bad source {s!r}")

    for k in REQ:
        if k not in d:
            problems.append(f"missing {k}")
    for i, p in enumerate(d.get("principles", [])):
        check(f"principle {i}", p.get("sources"))
        if p.get("agreement") not in ("many", "some", "one"):
            problems.append(f"principle {i}: bad agreement")
    if len(d.get("principles", [])) < 6:
        problems.append("fewer than 6 principles")
    steps = (d.get("playbook") or {}).get("steps", [])
    if len(steps) < 6:
        problems.append("playbook has fewer than 6 steps")
    for i, s in enumerate(steps):
        check(f"step {i}", s.get("sources"))
    for i, b in enumerate(d.get("benchmarks", [])):
        check(f"benchmark {i}", b.get("sources"))
    for i, m in enumerate(d.get("mistakes", [])):
        check(f"mistake {i}", m.get("sources"))
    for i, s in enumerate(d.get("scripts", [])):
        check(f"script {i}", s.get("sources"))
        if len(str(s.get("template", "")).split()) < 15:
            problems.append(f"script {i}: template too short")
    acts = d.get("actions", [])
    if len(acts) < 6:
        problems.append("fewer than 6 actions")
    for i, a in enumerate(acts):
        check(f"action {i}", a.get("sources"))
        if a.get("priority") not in ("P1", "P2", "P3"):
            problems.append(f"action {i}: bad priority")
        for k in ("action", "why", "effort", "proof"):
            if not a.get(k):
                problems.append(f"action {i}: empty {k}")
    for i, dp in enumerate(d.get("decisionPoints", [])):
        for v in dp.get("views", []):
            check(f"decision {i}", v.get("sources"))
    if problems:
        print(f"{len(problems)} problems:")
        for p in problems[:40]:
            print(" -", p)
        return 1
    print(f"OK: {len(d['principles'])} principles, {len(steps)} steps, {len(d['scripts'])} scripts, "
          f"{len(d['benchmarks'])} benchmarks, {len(acts)} actions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
