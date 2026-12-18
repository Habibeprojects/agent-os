"""Write the course into an Obsidian vault as linked notes.

    python export_to_vault.py --project DIR [--dry-run]

Layout (names come from course.config.json -> vault):
  <folder>/<hubName>.md                    hub / map of content
  <folder>/<watchName>.md                  watch list
  <folder>/Chapters/<chapterPrefix><chapterName>.md   one per synthesis theme
  <folder>/Lessons/<lessonPrefix> Lnnn - <title>.md   one per lesson
  <projects>/<planNote>.md                 personal action plan (only if plan.json exists)
Existing notes listed in vault.backlinks get a "## Related" bullet added (idempotent). Every [[wikilink]]
is checked against the vault afterwards; the script reports unresolved ones. Re-running overwrites only
the notes this script owns.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import (NEED_FULL, load_config, load_notes, load_synthesis, parser, project_dir, read_json, safe_name, utf8, yt_link)  # noqa: E402

VERDICT = {"must": "Must watch", "worth": "Worth watching", "optional": "Optional", "skip": "Skip"}


def fm(**kw) -> str:
    lines = ["---"]
    for k, v in kw.items():
        lines.append(f"{k}: [{', '.join(v)}]" if isinstance(v, list) else f"{k}: {v}")
    return "\n".join(lines + ["---"]) + "\n\n"


def q(text: str) -> str:
    return '"' + str(text).replace('"', "'") + '"'


def bullets(items, prefix="- ") -> str:
    items = [i for i in items if i]
    return "\n".join(prefix + i for i in items) + "\n" if items else ""


class Ctx:
    def __init__(self, project: Path, cfg: dict):
        self.project, self.cfg = project, cfg
        self.v = cfg["vault"]
        self.root = Path(self.v["root"])
        self.folder = self.root / self.v["folder"]
        self.today = cfg.get("guide", {}).get("generated") or __import__("datetime").date.today().isoformat()
        self.index = {r["n"]: r for r in read_json(project / "lesson_index.json")}
        self.themes = {t["id"]: t for t in cfg["themes"]}
        self.hub = self.v.get("hubName", f"{cfg['title']} Course - Hub")
        self.watch = self.v.get("watchName", f"{cfg['title']} Course - Watch List")
        self.prefix = self.v.get("lessonPrefix", "L")
        self.chapter_prefix = self.v.get("chapterPrefix", f"{cfg['title']} - ")
        self.tags = self.v.get("tags", [cfg["slug"], "course"])
        self.plan_name = self.v.get("planNote")
        self.existing = {p.stem for p in self.root.rglob("*.md") if "graphify-out" not in p.parts and ".obsidian" not in p.parts}

    def lesson_name(self, n: int) -> str:
        return f"{self.prefix} L{n:03d} - {safe_name(self.index[n]['title'])}"

    def chapter_name(self, tid: str) -> str:
        return f"{self.chapter_prefix}{self.themes[tid].get('chapterName') or self.themes[tid]['title']}"

    def link(self, n: int) -> str:
        return f"[[{self.lesson_name(n)}]]"

    def refs(self, nums) -> str:
        return " ".join(self.link(int(n)) for n in nums or [] if int(n) in self.index)

    def chapters_for(self, n: int, stages: list[str]) -> list[str]:
        out = []
        for tid, t in self.themes.items():
            if n in (t.get("lessons") or []) or (set(stages) & set(t.get("stages") or [])):
                out.append(tid)
        return out

    def related(self) -> list[str]:
        return [x for x in self.v.get("related", []) if x in self.existing]


def lesson_note(c: Ctx, n: int, x: dict) -> str:
    row = c.index[n]
    url = row["videoLink"]
    w = x["watch"]
    chapters = c.chapters_for(n, x["stages"])
    out = [fm(type="course-lesson", status="reference", source=q(c.cfg.get("source", {}).get("label", c.cfg["title"])),
              course=q(row["course"]), lesson=n, video=url, duration_min=row["durationMin"], watch=w["verdict"],
              tags=c.tags + x["stages"], created=c.today)]
    out.append(f"# {c.prefix} L{n:03d} - {row['title']}\n\n**{x['oneLine']}**\n\n")
    out.append(f"- Course: {row['course']} ({row['durationMin']} min) · [Video]({url})\n- Speakers: {', '.join(x['speakers'])}\n")
    out.append(f"- Hub: [[{c.hub}]] · Chapters: " + ", ".join(f"[[{c.chapter_name(t)}]]" for t in chapters) + "\n")
    out.append(f"- Watch verdict: **{VERDICT[w['verdict']]}** ([[{c.watch}]])\n\n## Summary\n{x['summary']}\n\n")
    out.append(f"## Watch or skip\n{w['why']}\n" + "".join(
        f"- [{s['from']}-{s['to']}]({yt_link(url, s['from'])}) {s['what']} ({s['reason']})\n" for s in w["segments"]) + "\n")
    if x["keyIdeas"]:
        out.append("## Key ideas\n" + bullets([f"**{i['idea']}** {i['detail']} `{i.get('t', '')}`" for i in x["keyIdeas"]]) + "\n")
    for p in x["playbooks"]:
        out.append(f"## Playbook: {p['name']}\nGoal: {p['goal']}" + (f" · Needs: {p['inputs']}" if p.get("inputs") else "") + f" `{p.get('t', '')}`\n\n")
        out.append("\n".join(f"{k}. {s}" for k, s in enumerate(p["steps"], start=1)) + "\n\n")
    for s in x["scripts"]:
        out.append(f"## Script: {s['name']} ({s['channel']}) `{s.get('t', '')}`\n" + bullets(s["structure"]))
        if s["keyLines"]:
            out.append("Key lines: " + " / ".join(f"“{k}”" for k in s["keyLines"]) + "\n")
        out.append("\n")
    if x["numbers"]:
        out.append("## Numbers (speakers' claims)\n" + bullets([f"**{f['figure']}** {f['context']} ({f['type']}) `{f.get('t', '')}`" for f in x["numbers"]]) + "\n")
    if x["tools"]:
        out.append("## Tools\n" + bullets([f"**{t['name']}** {t['use']}" for t in x["tools"]]) + "\n")
    if x["mistakes"]:
        out.append("## Mistakes to avoid\n" + bullets([f"{m['mistake']} -> {m['fix']}" for m in x["mistakes"]]) + "\n")
    if x["objections"]:
        out.append("## Objections and answers\n" + bullets([f"**{o['objection']}** {o['response']}" for o in x["objections"]]) + "\n")
    if x["actions"]:
        out.append("## Actions\n" + bullets([f"[ ] {a['action']} ({a['effort']}; done when: {a['proof']})" for a in x["actions"]]) + "\n")
    if x["hype"]:
        out.append("## Treat with caution\n" + bullets([f"{h['claim']} - {h['concern']}" for h in x["hype"]]) + "\n")
    if x["promo"] and x["promo"].lower() != "none":
        out.append(f"## Promo in this video\n{x['promo']}\n\n")
    if x["captionIssues"]:
        out.append("## Caption issues\n" + bullets(x["captionIssues"]) + "\n")
    return "".join(out)


def chapter_note(c: Ctx, t: dict) -> str:
    out = [fm(type="course-chapter", status="reference", source=q(c.cfg["title"]), tags=c.tags + ["playbook"], created=c.today)]
    out.append(f"# {c.chapter_name(t['theme'])}\n\n{t['headline']}\n\nHub: [[{c.hub}]]. Cross-lesson synthesis; each point links to the lessons behind it. Figures are speakers' claims, not verified.\n\n")
    if t.get("cases"):
        out.append("## The cases as the videos state them\n")
        for k in t["cases"]:
            out.append(f"- **{k.get('name', '')}**: " + "; ".join(f"{f} {k[f]}" for f in ("niche", "offer", "price", "guarantee", "timeline", "results") if k.get(f)) + f" {c.refs(k.get('sources'))}\n")
        out.append("\n")
    out.append("## What the course agrees on\n" + "".join(f"- **{p['principle']}** ({p['agreement']}) {p['detail']} {c.refs(p['sources'])}\n" for p in t["principles"]))
    pb = t["playbook"]
    out.append(f"\n## Playbook: {pb['name']}\n" + "".join(f"{k}. **{s['step']}** {s.get('detail', '')} {c.refs(s['sources'])}\n" for k, s in enumerate(pb["steps"], start=1)))
    if t.get("decisionPoints"):
        out.append("\n## Where speakers disagree\n")
        for d in t["decisionPoints"]:
            out.append(f"- **{d['question']}**\n" + "".join(f"  - {v['position']} {c.refs(v['sources'])}\n" for v in d["views"]) + f"  - How to choose: {d.get('howToChoose', '')}\n")
    if t.get("scripts"):
        out.append("\n## Templates\n")
        for s in t["scripts"]:
            body = "\n".join("> " + ln for ln in str(s["template"]).splitlines())
            out.append(f"### {s['name']} ({s['channel']})\n{body}\n\n{s.get('notes', '')} {c.refs(s['sources'])}\n\n")
    if t.get("benchmarks"):
        out.append("## Benchmarks quoted\n" + bullets([f"**{b['metric']}**: {b['value']} ({b.get('claimType', '')}) {c.refs(b['sources'])}" for b in t["benchmarks"]]) + "\n")
    out.append("## Mistakes that recur\n" + bullets([f"{m['mistake']} -> {m['fix']} {c.refs(m['sources'])}" for m in t["mistakes"]]) + "\n")
    if t.get("tools"):
        out.append("## Tools named\n" + bullets([f"**{x['name']}** {x['use']} {c.refs(x['sources'])}" for x in t["tools"]]) + "\n")
    if t.get("caveats"):
        out.append("## Caveats\n" + bullets(t["caveats"]) + "\n")
    out.append("## Actions\n" + bullets([f"[ ] **{a['priority']}** {a['action']} ({a['effort']}; done when: {a['proof']}) {c.refs(a['sources'])}" for a in t["actions"]]) + "\n")
    return "".join(out)


def watch_note(c: Ctx, notes: dict) -> str:
    out = [fm(type="course-index", status="reference", tags=c.tags + ["watch-list"], created=c.today)]
    out.append(f"# {c.watch}\n\nBack to [[{c.hub}]]. Only videos where the picture or delivery carries something the notes cannot. Everything else is covered by the lesson notes.\n\n")
    for verdict in ("must", "worth"):
        out.append(f"## {VERDICT[verdict]}\n\n")
        for n, x in sorted(notes.items()):
            if x["watch"]["verdict"] == verdict:
                row = c.index[n]
                out.append(f"### {c.link(n)} ({row['durationMin']} min)\n{x['watch']['why']}\n" + "".join(
                    f"- [{s['from']}-{s['to']}]({yt_link(row['videoLink'], s['from'])}) {s['what']} ({s['reason']})\n" for s in x["watch"]["segments"]) + "\n")
    out.append("## Safe to skip\n" + ", ".join(c.link(n) for n, x in sorted(notes.items()) if x["watch"]["verdict"] == "skip") + "\n")
    return "".join(out)


def hub_note(c: Ctx, notes: dict, themes: list[dict], locked: list[dict]) -> str:
    verdicts: dict[str, int] = defaultdict(int)
    for x in notes.values():
        verdicts[x["watch"]["verdict"]] += 1
    total = sum(r["durationMin"] for r in c.index.values())
    courses = list(dict.fromkeys(r["course"] for r in c.index.values()))
    out = [fm(type="moc", status="reference", source=q(c.cfg.get("source", {}).get("label", c.cfg["title"])), tags=c.tags + ["moc"], created=c.today)]
    out.append(f"# {c.hub}\n\n{c.cfg['title']}, digested {c.today} from captions. {len(notes)} lessons, {total / 60:.1f} hours of video, all read in full and rewritten as notes.\n\n")
    out.append("## How agents and you use this\n"
               "1. Query the graph first: `py -m graphify query \"<question>\" --budget 400` from the vault root.\n"
               "2. Open the chapter note for the topic (below); each point links to the lessons behind it.\n"
               f"3. Open a lesson note (`{c.prefix} Lnnn`) for the mechanics, scripts and numbers of one video.\n"
               "4. Everything here is the creator's and guests' position, attributed and unverified. It is not your view.\n\n## Chapters\n")
    for t in themes:
        out.append(f"- [[{c.chapter_name(t['theme'])}]] - {t['headline'].split('. ')[0].rstrip('.')}.\n")
    out.append("\n## Courses covered\n")
    for course in courses:
        rows = [r for r in c.index.values() if r["course"] == course]
        out.append(f"- **{course}**: {len(rows)} lessons, {sum(r['durationMin'] for r in rows) / 60:.1f} h (L{rows[0]['n']:03d}-L{rows[-1]['n']:03d})\n")
    if locked:
        out.append("\n## Not covered\n" + "".join(f"- **{k['title']}**: {len(k['lessons'])} lesson(s), locked. Not fetched.\n" for k in locked))
    out.append(f"\n## Watch list\n{verdicts['must']} must-watch, {verdicts['worth']} worth-watching, {verdicts['optional']} optional, {verdicts['skip']} skip. See [[{c.watch}]].\n\n")
    out.append(f"## Files\n- Study guide: `{c.project / c.cfg.get('guide', {}).get('output', c.cfg['slug'] + '-digest.html')}`\n- Raw material and rebuild scripts: `{c.project}`\n\n")
    out.append("## Related\n" + bullets([f"[[{n}]]" for n in c.related()]) + (f"- [[{c.plan_name}]]\n" if c.plan_name and (c.project / "plan.json").exists() else ""))
    return "".join(out)


def plan_note(c: Ctx, plan: dict) -> str:
    out = [fm(type="project", status="active", tags=c.tags + ["action-plan"], created=c.today)]
    out.append(f"# {c.plan_name}\n\n## Location\nSource digest: [[{c.hub}]].\n\n## What this is\n{plan['intro']}\n\n## {plan['title']}\n")
    for w in plan["weeks"]:
        out.append(f"\n### {w['week']}\n{w['focus']}\n\n" + bullets([f"[ ] {t}" for t in w["tasks"]]) + f"\nMilestone: {w['milestone']}\n")
    out.append("\n## Related\n" + bullets([f"[[{n}]]" for n in c.related()]) + f"- [[{c.hub}]]\n")
    return "".join(out)


def add_backlinks(c: Ctx, dry: bool) -> list[str]:
    done = []
    wanted = [f"[[{c.hub}]]"] + ([f"[[{c.plan_name}]]"] if c.plan_name and (c.project / "plan.json").exists() else [])
    for rel in c.v.get("backlinks", []):
        p = c.root / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        missing = [w for w in wanted if w not in text]
        if not missing:
            continue
        add = "".join(f"- {w}\n" for w in missing)
        text = (text.rstrip("\n") + "\n" + add) if "## Related" in text else (text.rstrip("\n") + "\n\n## Related\n" + add)
        if not dry:
            p.write_text(text, encoding="utf-8")
        done.append(rel)
    return done


def main() -> None:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("--dry-run", action="store_true", help="report what would be written, write nothing")
    args = ap.parse_args()
    project = project_dir(args)
    cfg = load_config(project, NEED_FULL)
    if "vault" not in cfg:
        sys.exit("course.config.json has no 'vault' section")
    c = Ctx(project, cfg)
    notes, themes = load_notes(project), load_synthesis(project)
    locked = read_json(project / "locked.json") if (project / "locked.json").exists() else []
    plan = read_json(project / "plan.json") if (project / "plan.json").exists() else None
    files: dict[Path, str] = {}
    for n, x in notes.items():
        files[c.folder / "Lessons" / f"{c.lesson_name(n)}.md"] = lesson_note(c, n, x)
    for t in themes:
        files[c.folder / "Chapters" / f"{c.chapter_name(t['theme'])}.md"] = chapter_note(c, t)
    files[c.folder / f"{c.watch}.md"] = watch_note(c, notes)
    files[c.folder / f"{c.hub}.md"] = hub_note(c, notes, themes, locked)
    if plan and c.plan_name:
        files[c.root / c.v.get("projects", "10 Projects") / f"{c.plan_name}.md"] = plan_note(c, plan)
    names = [p.stem for p in files]
    assert len(names) == len(set(names)), "duplicate note names"
    if not args.dry_run:
        for p, text in files.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    back = add_backlinks(c, args.dry_run)
    known = c.existing | set(names)
    bad = set()
    for p, text in files.items():
        for m in re.finditer(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]", text):
            if m.group(1).strip() not in known:
                bad.add((p.name, m.group(1)))
    mode = "DRY RUN, nothing written" if args.dry_run else "written"
    print(f"{mode}: {len(notes)} lessons, {len(themes)} chapters, hub, watch list{', plan' if plan else ''}; backlinks added to {len(back)} note(s); unresolved wikilinks: {len(bad)}")
    for b in sorted(bad)[:15]:
        print("  unresolved:", b)


if __name__ == "__main__":
    main()
