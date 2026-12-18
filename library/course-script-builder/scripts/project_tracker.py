"""Track a course project: which lessons and assets exist, their status, approvals, sign-offs.

Long projects lose consistency when nobody knows what is drafted, linted or approved.
This keeps `build/project.json` and writes `build/progress.md` for the user.

Statuses: planned → drafted → linted → approved → recorded → done, plus blocked.
Kinds:    lesson | asset | doc | experiment

Usage:
    python project_tracker.py init build --name "Integrative Rx for clinicians"
    python project_tracker.py add build M1.L1 --kind lesson --title "The interaction check"
    python project_tracker.py add build --from-scripts build/script          # register every script file
    python project_tracker.py set build M1.L1 linted --note "script_lint clean"
    python project_tracker.py approve build blueprint --by "Dr X" --date 2026-09-13
    python project_tracker.py signoff build clinical --by "Dr X" --date 2026-09-13 --scope "M1-M3 claims"
    python project_tracker.py status build
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

STATUSES = ["planned", "drafted", "linted", "approved", "recorded", "done", "blocked"]
KINDS = ["lesson", "asset", "doc", "experiment"]
PACKAGE = [
    "project brief", "intake summary", "assumptions and unresolved questions", "source inventory",
    "source coverage ledger", "extraction report", "evidence and verification report",
    "originality and synthesis matrix", "audience and positioning document", "course promise and scope",
    "curriculum blueprint", "module and lesson plans", "recording-ready scripts", "slide and visual directions",
    "student workbook", "exercises and checklists", "assessment or quiz system", "lead magnet", "HTML source",
    "PDF output", "offer ladder", "case-study tracking system", "content-repurposing plan",
    "medical, privacy and ethical review checklist", "final quality-assurance report",
]


def load(build: Path) -> dict:
    path = build / "project.json"
    if not path.exists():
        raise SystemExit(json.dumps({"status": "error", "error": f"No project.json in {build}. Run `init` first."}))
    return json.loads(path.read_text(encoding="utf-8"))


def save(build: Path, data: dict) -> None:
    data["updated"] = date.today().isoformat()
    (build / "project.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    write_progress(build, data)


def write_progress(build: Path, data: dict) -> None:
    items = data["items"]
    by_kind: dict[str, list[dict]] = {}
    for it in items.values():
        by_kind.setdefault(it["kind"], []).append(it)
    lines = [f"# Progress — {data['name']}", "", f"Updated {data.get('updated', '')}", ""]
    for kind in KINDS:
        rows = sorted(by_kind.get(kind, []), key=lambda x: natural(x["id"]))
        if not rows:
            continue
        counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
        summary = " · ".join(f"{s} {n}" for s, n in counts.items() if n)
        lines += [f"## {kind.title()}s ({len(rows)}) — {summary}", "", "| Id | Title | Status | Note |", "|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r['id']} | {r.get('title', '')} | `{r['status']}` | {r.get('note', '')} |")
        lines.append("")
    lines += ["## Approvals and sign-offs", ""]
    if data.get("approvals"):
        for k, v in data["approvals"].items():
            lines.append(f"- **{k}**: by {v['by']} on {v['date']}" + (f" — {v['scope']}" if v.get("scope") else ""))
    else:
        lines.append("- none yet (blueprint approval and clinical sign-off are required before publication)")
    lines += ["", "## Project package", ""]
    done = set(data.get("package_done", []))
    for i, name in enumerate(PACKAGE, start=1):
        lines.append(f"- [{'x' if name in done else ' '}] {i}. {name}")
    lines.append("")
    (build / "progress.md").write_text("\n".join(lines), encoding="utf-8")


def natural(s: str) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def summary(data: dict) -> dict:
    items = data["items"].values()
    out = {"name": data["name"], "updated": data.get("updated"), "items": len(list(items))}
    for kind in KINDS:
        rows = [i for i in data["items"].values() if i["kind"] == kind]
        if rows:
            out[kind] = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES if any(r["status"] == s for r in rows)}
    out["approvals"] = data.get("approvals", {})
    out["package_done"] = len(data.get("package_done", []))
    out["package_total"] = len(PACKAGE)
    out["blocked"] = [i["id"] for i in data["items"].values() if i["status"] == "blocked"]
    return out


def main(argv) -> int:
    p = argparse.ArgumentParser(description="Course project tracker.")
    subs = p.add_subparsers(dest="command", required=True)

    a = subs.add_parser("init"); a.add_argument("build"); a.add_argument("--name", required=True)
    b = subs.add_parser("add"); b.add_argument("build"); b.add_argument("id", nargs="?")
    b.add_argument("--kind", choices=KINDS, default="lesson"); b.add_argument("--title", default="")
    b.add_argument("--status", choices=STATUSES, default="planned")
    b.add_argument("--from-scripts", help="Folder of lesson scripts; registers each .md as a lesson")
    c = subs.add_parser("set"); c.add_argument("build"); c.add_argument("id"); c.add_argument("status", choices=STATUSES)
    c.add_argument("--note", default="")
    d = subs.add_parser("approve"); d.add_argument("build"); d.add_argument("what")
    d.add_argument("--by", required=True); d.add_argument("--date", default=date.today().isoformat()); d.add_argument("--scope", default="")
    e = subs.add_parser("signoff"); e.add_argument("build"); e.add_argument("what")
    e.add_argument("--by", required=True); e.add_argument("--date", default=date.today().isoformat()); e.add_argument("--scope", default="")
    f = subs.add_parser("package"); f.add_argument("build"); f.add_argument("item", type=int, help="1-25"); f.add_argument("--undo", action="store_true")
    g = subs.add_parser("status"); g.add_argument("build")

    args = p.parse_args(argv)
    build = Path(args.build).expanduser().resolve()

    if args.command == "init":
        build.mkdir(parents=True, exist_ok=True)
        data = {"name": args.name, "created": date.today().isoformat(), "items": {}, "approvals": {}, "package_done": []}
        save(build, data)
        print(json.dumps({"status": "ok", "project": str(build / "project.json"), "progress": str(build / "progress.md")}))
        return 0

    data = load(build)

    if args.command == "add":
        added = []
        if args.from_scripts:
            folder = Path(args.from_scripts).expanduser().resolve()
            for md in sorted(folder.rglob("*.md")):
                m = re.search(r"(M\d+\.L\d+|L\d+)", md.stem, re.I)
                sid = (m.group(1).upper() if m else md.stem)
                title = ""
                first = md.read_text(encoding="utf-8", errors="ignore").splitlines()[:3]
                for line in first:
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break
                if sid not in data["items"]:
                    data["items"][sid] = {"id": sid, "kind": "lesson", "title": title, "status": "drafted",
                                          "path": str(md), "note": "", "history": [[date.today().isoformat(), "drafted"]]}
                    added.append(sid)
        elif args.id:
            if args.id in data["items"]:
                print(json.dumps({"status": "error", "error": f"{args.id} already exists; use `set`"}))
                return 2
            data["items"][args.id] = {"id": args.id, "kind": args.kind, "title": args.title, "status": args.status,
                                      "note": "", "history": [[date.today().isoformat(), args.status]]}
            added.append(args.id)
        else:
            print(json.dumps({"status": "error", "error": "give an id or --from-scripts"}))
            return 2
        save(build, data)
        print(json.dumps({"status": "ok", "added": added, "summary": summary(data)}, ensure_ascii=False, indent=2))
        return 0

    if args.command == "set":
        it = data["items"].get(args.id)
        if not it:
            print(json.dumps({"status": "error", "error": f"Unknown item {args.id}"}))
            return 2
        it["status"] = args.status
        if args.note:
            it["note"] = args.note
        it.setdefault("history", []).append([date.today().isoformat(), args.status])
        save(build, data)
        print(json.dumps({"status": "ok", "item": it, "summary": summary(data)}, ensure_ascii=False, indent=2))
        return 0

    if args.command in ("approve", "signoff"):
        key = f"{args.command}:{args.what}"
        data.setdefault("approvals", {})[key] = {"by": args.by, "date": args.date, "scope": args.scope}
        save(build, data)
        print(json.dumps({"status": "ok", "recorded": {key: data["approvals"][key]},
                          "note": "Recorded as reported by the user. The skill never signs on a reviewer's behalf."}, indent=2))
        return 0

    if args.command == "package":
        if not 1 <= args.item <= len(PACKAGE):
            print(json.dumps({"status": "error", "error": "item must be 1-25"}))
            return 2
        name = PACKAGE[args.item - 1]
        done = set(data.get("package_done", []))
        (done.discard if args.undo else done.add)(name)
        data["package_done"] = [n for n in PACKAGE if n in done]
        save(build, data)
        print(json.dumps({"status": "ok", "package_done": data["package_done"]}, indent=2))
        return 0

    write_progress(build, data)
    print(json.dumps({"status": "ok", "progress": str(build / "progress.md"), "summary": summary(data)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
