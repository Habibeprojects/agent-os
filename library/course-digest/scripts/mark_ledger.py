"""Close Gate 1 (coverage ledger) once every lesson has validated notes.

    python mark_ledger.py --project DIR

Expects `build/coverage_ledger.json|md` from course-script-builder's `source_ledger.py inventory agent_input --out build`.
Marks each row processed and points it at the notes file that holds that lesson. A lesson without notes
stays `todo`, so `source_ledger.py validate build/coverage_ledger.md` fails loudly instead of hiding a gap.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import parser, project_dir, read_json, utf8, write_json  # noqa: E402


def main() -> None:
    utf8()
    args = parser(__doc__).parse_args()
    project = project_dir(args)
    build = project / "build"
    dest: dict[str, str] = {}
    for f in sorted((project / "notes").glob("g[0-9][0-9].json")):
        for lesson in read_json(f).get("lessons", []):
            dest[f"{int(lesson['n']):03d}.txt"] = f"notes/{f.name}"
    data = read_json(build / "coverage_ledger.json")
    marked = 0
    for row in data["rows"]:
        if row["file"] in dest:
            row["status"], row["destination"] = "processed", dest[row["file"]]
            marked += 1
    # lessons that never got a transcript have no agent_input file, so the inventory never listed them: add them as
    # skipped with the reason, so Gate 1 stays honest instead of passing over a hole
    manifest_path = project / "transcripts_manifest.json"
    have = {row["file"] for row in data["rows"]}
    extra_md = []
    if manifest_path.exists():
        for m in read_json(manifest_path):
            name = f"{int(m['n']):03d}.txt"
            if m["status"] not in ("ok", "cached") and name not in have:
                reason = str(m.get("error") or m["status"]).replace("|", "/")
                data["rows"].append({"file": name, "words": 0, "status": "skipped", "reason": reason, "destination": ""})
                extra_md.append(f"| {name} | 0 | skipped | {reason} |  |")
    write_json(build / "coverage_ledger.json", data)
    md = (build / "coverage_ledger.md").read_text(encoding="utf-8")
    md = re.sub(r"^\| (\d{3}\.txt) \| (\d+) \| todo \|  \|  \|$",
                lambda m: f"| {m.group(1)} | {m.group(2)} | processed |  | {dest[m.group(1)]} |" if m.group(1) in dest else m.group(0),
                md, flags=re.M)
    if extra_md:
        md = md.rstrip("\n") + "\n" + "\n".join(extra_md) + "\n"
    (build / "coverage_ledger.md").write_text(md, encoding="utf-8")
    if extra_md:
        print(f"{len(extra_md)} lesson(s) without a transcript recorded as skipped: report them to the user")
    left = md.count("| todo |")
    print(f"rows marked processed: {marked} of {len(data['rows'])}; todo left: {left}")
    if left:
        print("Some lessons have no notes. Analyse them or record them as skipped with a reason before Gate 1 can pass.")


if __name__ == "__main__":
    main()
