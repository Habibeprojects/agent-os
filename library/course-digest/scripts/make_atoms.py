"""Flatten notes/gNN.json into atoms.md: one line per note item, prefixed with lesson id, kind and stages.

    python make_atoms.py --project DIR

Synthesis agents cannot read ~190k words of notes, and slicing the notes by stage tag does not work either
(broad tags such as mindset or scaling cover most lessons). Instead they Grep this flat file by keyword and
read every matching line, so each point keeps its lesson id and they can count how many lessons agree.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import load_notes, parser, project_dir, utf8  # noqa: E402


def one(text) -> str:
    return " ".join(str(text or "").split())


def main() -> None:
    utf8()
    args = parser(__doc__).parse_args()
    project = project_dir(args)
    notes = load_notes(project)
    lines: list[str] = []
    for n in sorted(notes):
        l = notes[n]
        pre = f"L{n:03d} [{l['kind']}] [{','.join(l['stages'])}]"
        lines.append(f"{pre} TITLE: {l['title']} | SPEAKERS: {one(', '.join(l['speakers']))} | {one(l['oneLine'])}")
        for i in l["keyIdeas"]:
            lines.append(f"{pre} IDEA: {one(i['idea'])} - {one(i['detail'])} (t={i.get('t', '')})")
        for p in l["playbooks"]:
            steps = " > ".join(f"{k}) {one(s)}" for k, s in enumerate(p["steps"], start=1))
            lines.append(f"{pre} PLAYBOOK {one(p['name'])} | goal: {one(p['goal'])} | needs: {one(p.get('inputs', ''))} | {steps} (t={p.get('t', '')})")
        for s in l["scripts"]:
            lines.append(f"{pre} SCRIPT[{s['channel']}] {one(s['name'])} | {' > '.join(one(x) for x in s['structure'])} | lines: "
                         f"{' / '.join(one(x) for x in s['keyLines'])} (t={s.get('t', '')})")
        for x in l["numbers"]:
            lines.append(f"{pre} NUMBER[{x['type']}] {one(x['figure'])} - {one(x['context'])} (t={x.get('t', '')})")
        for m in l["mistakes"]:
            lines.append(f"{pre} MISTAKE: {one(m['mistake'])} | fix: {one(m['fix'])} (t={m.get('t', '')})")
        for o in l["objections"]:
            lines.append(f"{pre} OBJECTION: {one(o['objection'])} | answer: {one(o['response'])} (t={o.get('t', '')})")
        for a in l["actions"]:
            lines.append(f"{pre} ACTION[{a['stage']}]: {one(a['action'])} | effort: {one(a['effort'])} | done when: {one(a['proof'])} (t={a.get('t', '')})")
        for t in l["tools"]:
            lines.append(f"{pre} TOOL: {one(t['name'])} - {one(t['use'])}")
        for h in l["hype"]:
            lines.append(f"{pre} HYPE: {one(h['claim'])} | concern: {one(h['concern'])}")
    (project / "atoms.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"atoms.md: {len(lines):,} lines, {sum(len(x.split()) for x in lines):,} words from {len(notes)} lessons")


if __name__ == "__main__":
    main()
