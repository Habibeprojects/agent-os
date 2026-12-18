"""Assemble the final self-contained study guide from notes/, synthesis/ and (optionally) plan.json.

    python build_guide.py --project DIR [--out FILE]

Reads course.config.json for the title, stage labels, caveat text and output file name. Everything is
inline (CSS + JS), so the file opens offline. Missing optional inputs (synthesis, plan) are skipped.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).parent))
from common import NEED_FULL, load_config, load_notes as _load_notes, load_synthesis, parser, project_dir, utf8, video_id  # noqa: E402

HERE = Path(".")
OUT = Path("guide.html")
CFG: dict = {}
STAGE_LABEL: dict = {}
VERDICT_LABEL = {"must": "Must watch", "worth": "Worth watching", "optional": "Optional", "skip": "Skip"}
VERDICT_ORDER = {"must": 0, "worth": 1, "optional": 2, "skip": 3}


def e(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def secs(ts: str) -> int:
    """'1:02:03' or '2:03' -> seconds; anything else -> 0."""
    try:
        parts = [int(x) for x in str(ts).strip().split(":")]
    except ValueError:
        return 0
    if not 2 <= len(parts) <= 3:
        return 0
    total = 0
    for p in parts:
        total = total * 60 + p
    return total


def vid_of(url: str) -> str:
    return video_id(url)


LOCAL_MISSING: set[str] = set()


def source_root() -> Path:
    """Folder that local://<path> links are relative to: config source.root (relative to the project), else the
    project's parent, which is the default local layout <course>/_digest."""
    root = (CFG.get("source") or {}).get("root")
    return (HERE / root).resolve() if root else HERE.resolve().parent


def yt(url: str, ts: str = "") -> str:
    """Link for a lesson video, opening at ts when given.

    YouTube -> youtu.be/ID?t=S. Local intake writes local://<path from the course root>, which browsers cannot open:
    it becomes a path relative to the guide file plus #t=S, so a click plays the local video from that second."""
    if url.startswith("local://"):
        rel = url[len("local://"):]
        target = source_root() / rel
        if not target.exists():
            LOCAL_MISSING.add(rel)
        href = quote(Path(os.path.relpath(target, OUT.resolve().parent)).as_posix())
        return href + (f"#t={secs(ts)}" if ts and secs(ts) else "")
    vid = vid_of(url)
    if not vid:
        return url
    return f"https://youtu.be/{vid}" + (f"?t={secs(ts)}" if ts else "")


def hours(minutes: float) -> str:
    return f"{minutes / 60:.1f} h" if minutes >= 90 else f"{int(round(minutes))} min"


def load_notes() -> dict[int, dict]:
    return _load_notes(HERE)


def load_dir(name: str) -> list[dict]:
    d = HERE / name
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.json"))] if d.exists() else []


def ref_links(nums, index) -> str:
    links = []
    for n in nums or []:
        try:
            n = int(n)
        except (TypeError, ValueError):
            continue
        row = index.get(n)
        title = row["title"] if row else f"Lesson {n}"
        links.append(f'<a class="ref" href="#L{n:03d}" title="{e(title)}">L{n:03d}</a>')
    return " ".join(links)


def ul(items, cls="") -> str:
    items = [i for i in items if i]
    return f'<ul class="{cls}">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>" if items else ""


def stamp_link(url: str, ts: str) -> str:
    if not ts:
        return ""
    return f'<a class="ts" href="{e(yt(url, ts))}" target="_blank" rel="noopener">{e(ts)}</a>'


# ----------------------------------------------------------------------------- lesson card
def lesson_card(n: int, row: dict, note: dict | None) -> str:
    url = row["videoLink"]
    head = (f'<summary><span class="lnum">L{n:03d}</span><span class="ltitle">{e(row["title"])}</span>'
            f'<span class="lmeta">{hours(row["durationMin"])}</span>')
    if not note:
        return (f'<details class="lesson" id="L{n:03d}" data-verdict="none">{head}</summary>'
                f'<div class="lbody"><p class="muted">No notes for this lesson.</p></div></details>')
    w = note["watch"]
    head += f'<span class="badge v-{e(w["verdict"])}">{VERDICT_LABEL[w["verdict"]]}</span></summary>'
    stages = " ".join(f'<span class="chip">{e(STAGE_LABEL.get(s, s))}</span>' for s in note["stages"])
    haystack = " ".join([row["title"], note["oneLine"], note["summary"], " ".join(note["stages"])] +
                        [i["idea"] + " " + i["detail"] for i in note["keyIdeas"]] +
                        [a["action"] for a in note["actions"]]).lower()
    parts = [
        f'<p class="oneline">{e(note["oneLine"])}</p>',
        f'<p class="meta">{stages} <span class="muted">Speakers: {e(", ".join(note["speakers"]))} · '
        f'<a href="{e(yt(url))}" target="_blank" rel="noopener">open video</a></span></p>',
        f'<h5>Summary</h5><p>{e(note["summary"])}</p>',
    ]
    fit = note.get("fit")  # optional reader-fit block (see references/03-analysis.md, "Reader fit mode")
    if fit:
        new = ul([f'<strong>{e(p["point"])}</strong> <span class="muted">— {e(p.get("why", ""))}</span> {stamp_link(url, p.get("t", ""))}'
                  for p in fit.get("newToOwner", fit.get("newToReader", []))])
        waste = ul([f'{e(w_["what"])} <span class="fix">→ {e(w_.get("faster", ""))}</span> {stamp_link(url, w_.get("t", ""))}'
                    for w_ in fit.get("timeWaste", [])])
        known = e("; ".join(fit.get("alreadyKnown", [])))
        parts.append(f'<div class="fitbox rel-{e(fit.get("relevance", "none"))}"><strong>Fit for you: {e(fit.get("relevance", "?"))}</strong>'
                     f' <span class="muted">({e(fit.get("goal", ""))})</span>'
                     f'{"<h5>New for you</h5>" + new if new else "<p class=muted>Nothing new for you here.</p>"}'
                     f'{"<h5>Time-wasters</h5>" + waste if waste else ""}'
                     f'{"<p class=muted>Already known: " + known + "</p>" if known else ""}'
                     f'{"<p><strong>Client use:</strong> " + e(fit["clientUse"]) + "</p>" if fit.get("clientUse") else ""}</div>')
    if w["verdict"] in ("must", "worth", "optional") and (w["why"] or w["segments"]):
        segs = "".join(
            f'<li><a class="ts" href="{e(yt(url, s["from"]))}" target="_blank" rel="noopener">{e(s["from"])}–{e(s["to"])}</a>'
            f' {e(s["what"])} <span class="muted">({e(s["reason"])})</span></li>' for s in w["segments"])
        parts.append(f'<div class="watchbox"><strong>{VERDICT_LABEL[w["verdict"]]}:</strong> {e(w["why"])}'
                     f'{"<ul>" + segs + "</ul>" if segs else ""}</div>')
    elif w["verdict"] == "skip":
        parts.append(f'<div class="watchbox skip"><strong>Skip:</strong> {e(w["why"])}</div>')
    if note["keyIdeas"]:
        parts.append("<h5>Key ideas</h5>" + ul(
            [f'<strong>{e(i["idea"])}</strong> {e(i["detail"])} {stamp_link(url, i.get("t", ""))}' for i in note["keyIdeas"]]))
    for pb in note["playbooks"]:
        steps = "".join(f"<li>{e(s)}</li>" for s in pb["steps"])
        parts.append(f'<div class="playbook"><h5>Playbook: {e(pb["name"])} {stamp_link(url, pb.get("t", ""))}</h5>'
                     f'<p class="muted">Goal: {e(pb["goal"])}{" · Needs: " + e(pb["inputs"]) if pb.get("inputs") else ""}</p>'
                     f'<ol>{steps}</ol></div>')
    for sc in note["scripts"]:
        parts.append(f'<div class="script"><h5>Script: {e(sc["name"])} <span class="chip">{e(sc["channel"])}</span> '
                     f'{stamp_link(url, sc.get("t", ""))}</h5>{ul([e(x) for x in sc["structure"]], "tight")}'
                     f'{"<p class=keylines>" + " · ".join("“" + e(k) + "”" for k in sc["keyLines"]) + "</p>" if sc["keyLines"] else ""}</div>')
    if note["numbers"]:
        parts.append("<h5>Numbers</h5>" + ul(
            [f'<strong>{e(x["figure"])}</strong> {e(x["context"])} <span class="tag">{e(x["type"])}</span> '
             f'{stamp_link(url, x.get("t", ""))}' for x in note["numbers"]]))
    if note["tools"]:
        parts.append("<h5>Tools mentioned</h5>" + ul([f'<strong>{e(t["name"])}</strong> {e(t["use"])}' for t in note["tools"]]))
    if note["mistakes"]:
        parts.append("<h5>Mistakes to avoid</h5>" + ul([f'{e(m["mistake"])} <span class="fix">→ {e(m["fix"])}</span>' for m in note["mistakes"]]))
    if note["objections"]:
        parts.append("<h5>Objections and answers</h5>" + ul([f'<strong>{e(o["objection"])}</strong> {e(o["response"])}' for o in note["objections"]]))
    if note["actions"]:
        items = "".join(
            f'<li><label><input type="checkbox" data-key="a-{n:03d}-{i}"> <span><strong>{e(a["action"])}</strong> '
            f'<span class="muted">· {e(a["effort"])} · done when: {e(a["proof"])}</span></span></label></li>'
            for i, a in enumerate(note["actions"]))
        parts.append(f'<h5>Actions from this lesson</h5><ul class="checks">{items}</ul>')
    if note["hype"]:
        parts.append("<h5>Treat with caution</h5>" + ul([f'{e(h["claim"])} <span class="muted">— {e(h["concern"])}</span>' for h in note["hype"]], "hype"))
    if note["promo"] and note["promo"].lower() != "none":
        parts.append(f'<p class="muted promo">Upsell/CTA in this video: {e(note["promo"])}</p>')
    if note["captionIssues"]:
        parts.append(f'<p class="muted">Caption issues: {e("; ".join(note["captionIssues"]))}</p>')
    return (f'<details class="lesson" id="L{n:03d}" data-verdict="{e(w["verdict"])}" data-stages="{e(" ".join(note["stages"]))}" '
            f'data-text="{e(haystack)}">{head}<div class="lbody">{"".join(parts)}</div></details>')


# ----------------------------------------------------------------------------- sections
def theme_section(t: dict, index) -> str:
    out = [f'<section class="theme" id="theme-{e(t["theme"])}"><h3>{e(t["title"])}</h3><p class="lede">{e(t["headline"])}</p>']
    if t.get("principles"):
        out.append("<h4>What the course agrees on</h4><div class='grid'>" + "".join(
            f'<div class="card"><strong>{e(p["principle"])}</strong><p>{e(p["detail"])}</p>'
            f'<p class="muted">{e(p.get("agreement", ""))} · {ref_links(p.get("sources"), index)}</p></div>' for p in t["principles"]) + "</div>")
    if t.get("cases"):
        out.append("<h4>The cases, as the videos state them</h4><div class='grid'>" + "".join(
            f'<div class="card"><strong>{e(c.get("name", ""))}</strong>' +
            ul([f'<span class="muted">{k}:</span> {e(c.get(k, ""))}' for k in ("niche", "offer", "price", "guarantee", "timeline", "results") if c.get(k)]) +
            f'<p class="muted">{ref_links(c.get("sources"), index)}</p></div>' for c in t["cases"]) + "</div>")
    pb = t.get("playbook") or {}
    if pb.get("steps"):
        out.append(f'<h4>Consolidated playbook: {e(pb["name"])}</h4><ol class="steps">' + "".join(
            f'<li><strong>{e(s["step"])}</strong> {e(s.get("detail", ""))} <span class="muted">{ref_links(s.get("sources"), index)}</span></li>'
            for s in pb["steps"]) + "</ol>")
    if t.get("decisionPoints"):
        out.append("<h4>Where speakers disagree (you decide)</h4>" + "".join(
            f'<div class="card"><strong>{e(d["question"])}</strong>' +
            ul([f'{e(v["position"])} <span class="muted">{ref_links(v.get("sources"), index)}</span>' for v in d["views"]]) +
            f'<p class="muted">How to choose: {e(d.get("howToChoose", ""))}</p></div>' for d in t["decisionPoints"]))
    if t.get("scripts"):
        out.append("<h4>Templates</h4>" + "".join(
            f'<div class="card script"><strong>{e(s["name"])}</strong> <span class="chip">{e(s["channel"])}</span>'
            f'<pre>{e(s["template"])}</pre><p class="muted">{e(s.get("notes", ""))} {ref_links(s.get("sources"), index)}</p></div>'
            for s in t["scripts"]))
    if t.get("benchmarks"):
        out.append("<h4>Benchmarks quoted</h4><table><thead><tr><th>Metric</th><th>Figure</th><th>Type</th><th>From</th></tr></thead><tbody>" +
                   "".join(f'<tr><td>{e(b["metric"])}</td><td>{e(b["value"])}</td><td>{e(b.get("claimType", ""))}</td>'
                           f'<td>{ref_links(b.get("sources"), index)}</td></tr>' for b in t["benchmarks"]) + "</tbody></table>")
    if t.get("mistakes"):
        out.append("<h4>Mistakes that recur</h4>" + ul(
            [f'{e(m["mistake"])} <span class="fix">→ {e(m["fix"])}</span> <span class="muted">{ref_links(m.get("sources"), index)}</span>' for m in t["mistakes"]]))
    if t.get("tools"):
        out.append("<h4>Tools named</h4>" + ul(
            [f'<strong>{e(x["name"])}</strong> {e(x["use"])} <span class="muted">{ref_links(x.get("sources"), index)}</span>' for x in t["tools"]]))
    if t.get("caveats"):
        out.append('<div class="watchbox skip"><strong>Caveats for this chapter</strong>' + ul([e(c) for c in t["caveats"]]) + "</div>")
    out.append("</section>")
    return "".join(out)


def verdict_section(project: Path, notes: dict, index) -> tuple[str, str]:
    """Optional 'Verdict for you' section from <project>/verdict.json (reader fit mode). Returns (html, tab link)."""
    path = project / "verdict.json"
    if not path.exists():
        return "", ""
    v = json.loads(path.read_text(encoding="utf-8"))
    who = v.get("reader", "you")
    mark = {"helps": "v-must", "partly": "v-worth", "no": "v-skip"}
    score = "".join(
        f'<tr><td>{e(s["goal"])}</td><td><span class="badge {mark.get(s["verdict"], "v-optional")}">{e(s["verdict"])}</span></td>'
        f'<td>{e(s["why"])} {ref_links(s.get("refs"), index)}</td></tr>' for s in v.get("scorecard", []))

    def cards(key, fields):
        out = []
        for i in v.get(key, []):
            body = "".join(f'<p><span class="muted">{e(lbl)}:</span> {e(i[f])}</p>' for f, lbl in fields if i.get(f))
            out.append(f'<div class="card"><strong>{e(i.get("what") or i.get("offer"))}</strong>{body}'
                       f'<p>{ref_links(i.get("refs"), index)}</p></div>')
        return "".join(out)

    rel_order = {"high": 0, "medium": 1, "low": 2, "none": 3}
    fit_rows = sorted(((rel_order.get(x["fit"].get("relevance"), 4), n, x) for n, x in notes.items() if x.get("fit")))
    fit_table = "".join(
        f'<tr><td><a href="#L{n:03d}">L{n:03d}</a></td><td>{e(index[n]["title"])}</td><td>{hours(index[n]["durationMin"])}</td>'
        f'<td>{e(x["fit"].get("relevance", ""))}</td><td>{len(x["fit"].get("newToOwner", x["fit"].get("newToReader", [])))}</td>'
        f'<td>{e(x["watch"]["verdict"])}</td></tr>' for _, n, x in fit_rows)
    html = (f'<section id="verdict"><h2>Verdict for {e(who)}</h2>'
            f'<div class="card bottomline"><p class="lede">{e(v.get("bottomLine", ""))}</p>'
            f'{"<p class=muted>" + e(v["hoursSaved"]) + "</p>" if v.get("hoursSaved") else ""}</div>'
            f'{"<h3>Does it serve your goals?</h3><table><thead><tr><th>Goal</th><th>Verdict</th><th>Why</th></tr></thead><tbody>" + score + "</tbody></table>" if score else ""}'
            f'{"<h3>Learn these from the creator</h3>" + cards("learn", [("why", "Why it matters"), ("effort", "Effort")]) if v.get("learn") else ""}'
            f'{"<h3>Sell or deliver this to clients</h3>" + cards("clientIdeas", [("forWho", "For"), ("how", "How")]) if v.get("clientIdeas") else ""}'
            f'{"<h3>Time-wasters in the creator's methods</h3>" + cards("timeWaste", [("cost", "Cost"), ("faster", "Faster route")]) if v.get("timeWaste") else ""}'
            f'{"<h3>Skip: you already know this</h3>" + cards("skip", [("why", "Why skip")]) if v.get("skip") else ""}'
            f'<h3>Every lesson ranked by fit</h3><table><thead><tr><th>#</th><th>Lesson</th><th>Length</th><th>Fit</th><th>New points</th><th>Watch</th></tr></thead>'
            f'<tbody>{fit_table}</tbody></table></section>')
    return html, '<a href="#verdict">Verdict</a>'


def action_item(a: dict, key: str, index) -> str:
    return (f'<li class="act p-{e(a["priority"])}" data-priority="{e(a["priority"])}"><label>'
            f'<input type="checkbox" data-key="{e(key)}"> <span><strong>{e(a["action"])}</strong>'
            f'<span class="muted"> · {e(a.get("effort", ""))}</span>'
            f'<span class="why">{e(a.get("why", ""))}</span>'
            f'<span class="muted">Done when: {e(a.get("proof", ""))} · {ref_links(a.get("sources"), index)}</span></span></label></li>')


def main() -> None:
    global HERE, OUT, CFG, STAGE_LABEL
    utf8()
    ap = parser(__doc__)
    ap.add_argument("--out", help="output HTML path (default: guide.output in the config, else <slug>-digest.html)")
    args = ap.parse_args()
    HERE = project_dir(args)
    CFG = load_config(HERE, NEED_FULL)
    STAGE_LABEL = dict(CFG["stages"])
    guide = CFG.get("guide", {})
    OUT = Path(args.out) if args.out else HERE / guide.get("output", f"{CFG['slug']}-digest.html")
    index = {r["n"]: r for r in json.loads((HERE / "lesson_index.json").read_text(encoding="utf-8"))}
    notes = load_notes()
    themes = load_synthesis(HERE)
    plan = json.loads((HERE / "plan.json").read_text(encoding="utf-8")) if (HERE / "plan.json").exists() else None
    locked = json.loads((HERE / "locked.json").read_text(encoding="utf-8")) if (HERE / "locked.json").exists() else []
    courses = list(dict.fromkeys(r["course"] for r in index.values()))
    total_min = sum(r["durationMin"] for r in index.values())
    verdicts = Counter(n_["watch"]["verdict"] for n_ in notes.values())
    watch_min = sum(index[n]["durationMin"] for n, x in notes.items() if x["watch"]["verdict"] in ("must", "worth"))
    seg_min = sum(max(0, secs(s["to"]) - secs(s["from"])) for x in notes.values()
                  if x["watch"]["verdict"] in ("must", "worth") for s in x["watch"]["segments"]) / 60

    # --- watch list
    watch_rows = []
    for n, x in notes.items():
        if x["watch"]["verdict"] in ("must", "worth"):
            watch_rows.append((VERDICT_ORDER[x["watch"]["verdict"]], n, x))
    watch_rows.sort()
    watch_html = []
    for _, n, x in watch_rows:
        row = index[n]
        segs = "".join(
            f'<li><a class="ts" href="{e(yt(row["videoLink"], s["from"]))}" target="_blank" rel="noopener">{e(s["from"])}–{e(s["to"])}</a> '
            f'{e(s["what"])} <span class="muted">({e(s["reason"])})</span></li>' for s in x["watch"]["segments"])
        watch_html.append(
            f'<div class="card watch v-{e(x["watch"]["verdict"])}"><div class="wh"><span class="badge v-{e(x["watch"]["verdict"])}">{VERDICT_LABEL[x["watch"]["verdict"]]}</span> '
            f'<a href="#L{n:03d}"><strong>L{n:03d} · {e(row["title"])}</strong></a> <span class="muted">{e(row["course"])} · {hours(row["durationMin"])}</span></div>'
            f'<p>{e(x["watch"]["why"])}</p><ul class="tight">{segs}</ul>'
            f'<p><a href="{e(yt(row["videoLink"]))}" target="_blank" rel="noopener">Open full video</a></p></div>')

    # --- actions (synthesis first, then per-lesson)
    act_html = []
    for t in themes:
        acts = sorted(t.get("actions", []), key=lambda a: a["priority"])
        if acts:
            items = "".join(action_item(a, f"s-{t['theme']}-{i}", index) for i, a in enumerate(acts))
            act_html.append(f'<div class="actgroup"><h4>{e(t["title"])}</h4><ul class="checks">{items}</ul></div>')

    # --- plan
    plan_html = ""
    if plan:
        weeks = "".join(
            f'<div class="card"><h4>{e(w["week"])}</h4><p class="muted">{e(w.get("focus", ""))}</p><ul class="checks">' +
            "".join(f'<li><label><input type="checkbox" data-key="plan-{i}-{j}"> <span>{e(t)}</span></label></li>' for j, t in enumerate(w["tasks"])) +
            f'</ul><p class="muted">Milestone: {e(w.get("milestone", ""))}</p></div>' for i, w in enumerate(plan["weeks"]))
        plan_html = f'<h3>{e(plan["title"])}</h3><p class="lede">{e(plan["intro"])}</p><div class="grid">{weeks}</div>'

    # --- library
    lib = []
    for c in courses:
        rows = [r for r in index.values() if r["course"] == c]
        c_min = sum(r["durationMin"] for r in rows)
        cards = "".join(lesson_card(r["n"], r, notes.get(r["n"])) for r in rows)
        lib.append(f'<section class="course" id="course-{re.sub(r"[^a-z0-9]+", "-", c.lower())}"><h3>{e(c)} '
                   f'<span class="muted">{len(rows)} lessons · {hours(c_min)}</span></h3>{cards}</section>')

    # --- scripts vault and numbers
    scripts_by = defaultdict(list)
    numbers = []
    hype = []
    for n, x in sorted(notes.items()):
        for s in x["scripts"]:
            scripts_by[s["channel"]].append((n, s))
        for f in x["numbers"]:
            numbers.append((n, f))
        for h in x["hype"]:
            hype.append((n, h))
    vault = ""
    for ch, items in sorted(scripts_by.items()):
        vault += f'<h4>{e(ch.title())} <span class="muted">({len(items)})</span></h4>' + "".join(
            f'<details class="mini"><summary>{e(s["name"])} <span class="muted">{ref_links([n], index)}</span></summary>'
            f'{ul([e(x) for x in s["structure"]], "tight")}'
            f'{"<p class=keylines>" + " · ".join("“" + e(k) + "”" for k in s["keyLines"]) + "</p>" if s["keyLines"] else ""}</details>'
            for n, s in items)
    num_rows = "".join(
        f'<tr data-type="{e(f["type"])}"><td>{e(f["figure"])}</td><td>{e(f["context"])}</td><td>{e(f["type"])}</td><td>{ref_links([n], index)}</td></tr>'
        for n, f in numbers)
    hype_rows = "".join(f'<tr><td>{e(h["claim"])}</td><td>{e(h["concern"])}</td><td>{ref_links([n], index)}</td></tr>' for n, h in hype)

    # --- coverage
    lessons_all = json.loads((HERE / "lessons.json").read_text(encoding="utf-8")) if (HERE / "lessons.json").exists() else []
    manifest = {m["n"]: m for m in json.loads((HERE / "transcripts_manifest.json").read_text(encoding="utf-8"))} if (HERE / "transcripts_manifest.json").exists() else {}
    all_rows = []
    for n, l in enumerate(lessons_all, start=1):
        r = index.get(n)
        m = manifest.get(n, {})
        all_rows.append({"n": n, "course": l["course"], "title": l["title"], "minutes": round((l["meta"].get("videoLenMs") or 0) / 60000),
                         "words": (r or {}).get("words", 0),
                         "status": "read in full" if n in notes else f"NOT ANALYSED: {m.get('error') or m.get('status') or 'no transcript'}"})
    if not all_rows:
        all_rows = [{"n": r["n"], "course": r["course"], "title": r["title"], "minutes": r["durationMin"], "words": r["words"], "status": "read in full" if r["n"] in notes else "NOT ANALYSED"} for r in index.values()]
    missing_n = sum(1 for r in all_rows if not r["status"].startswith("read"))
    cov_rows = "".join(
        # lessons without notes get their anchor here, so chapter refs to them (text-only, Loom, locked) still resolve
        f'<tr{"" if r["n"] in notes else " id=\"L%03d\"" % r["n"]}><td>L{r["n"]:03d}</td><td>{e(r["course"])}</td><td>{('<a href="#L%03d">%s</a>' % (r["n"], e(r["title"]))) if r["n"] in notes else e(r["title"])}</td>'
        f'<td>{hours(r["minutes"])}</td><td>{r["words"]:,}</td><td>{e(r["status"])}</td></tr>' for r in all_rows)
    locked_html = "".join(
        f'<li><strong>{e(c["title"])}</strong> — {"needs a paid membership tier" if c.get("lock") == 1 else "access-restricted"}; '
        f'lessons not fetched: {e("; ".join(c["lessons"]))}</li>' for c in locked)

    stage_chips = "".join(f'<button class="chip filter" data-stage="{s}">{e(l)}</button>' for s, l in STAGE_LABEL.items())
    generated = guide.get("generated") or date.today().isoformat()
    title = CFG["title"]
    heading = guide.get("heading") or (f"Everything {title} teaches, without watching {total_min / 60:.0f} hours" if not missing_n else
                                       f"What {title} teaches, without watching {total_min / 60:.0f} hours ({missing_n} lessons not covered)")
    eyebrow = guide.get("eyebrow") or f"{title} \u00b7 digest built {generated}"
    caveat = guide.get("caveat") or ("Income, client and result claims come from the speakers and are not verified. Creators often sell "
                                     "training or services and their guests promote their own businesses. Treat guarantees and "
                                     "'anyone can' statements as marketing.")
    source_note = guide.get("source") or f"Source: the {title} course, scraped on {generated}."
    headline_cards = "".join(
        f'<a class="card jump" href="#theme-{e(t["theme"])}"><strong>{e(t["title"])}</strong><p>{e(t["headline"])}</p></a>' for t in themes)
    theme_html = "".join(theme_section(t, index) for t in themes)
    verdict_html, verdict_tab = verdict_section(HERE, notes, index)

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}: Course Digest</title>
<style>{CSS}</style></head><body>
<header class="hero"><div class="wrap">
<p class="eyebrow">{e(eyebrow)}</p>
<h1>{e(heading)}</h1>
<p class="sub">{len(notes)} of {len(all_rows)} open lessons read in full from their transcripts. This page holds the knowledge, the
actions to take and the few videos that are worth your eyes.</p>
<div class="stats">
<div><b>{len(index)}</b><span>videos analysed</span></div>
<div><b>{total_min / 60:.1f} h</b><span>of video covered</span></div>
<div><b>{verdicts.get("must", 0)} + {verdicts.get("worth", 0)}</b><span>must / worth watching</span></div>
<div><b>~{seg_min / 60:.1f} h</b><span>if you watch only the flagged parts</span></div>
</div></div></header>
<nav class="tabs" id="tabs"><div class="wrap">
{verdict_tab}<a href="#start">Start here</a><a href="#playbook">Playbook</a><a href="#actions">Actions</a><a href="#watch">Watch list</a>
<a href="#library">Lesson library</a><a href="#vault">Scripts</a><a href="#numbers">Numbers</a><a href="#caveats">Caveats</a><a href="#coverage">Coverage</a>
<button id="theme-toggle" aria-label="Toggle theme">◐</button></div></nav>
<main class="wrap">
{verdict_html}
<section id="start"><h2>Start here</h2>
<p class="lede">Read <a href="#playbook">Playbook</a> for the method (about 40 minutes), do <a href="#actions">Actions</a> in priority order, and open only the
videos in the <a href="#watch">Watch list</a>. Everything else is reference in the <a href="#library">Lesson library</a>: search it when a question comes up.</p>
<div class="grid">{headline_cards}</div>
{plan_html}
<div class="progress"><div id="bar"></div></div><p class="muted" id="progresstext"></p>
</section>
<section id="playbook"><h2>Playbook</h2><p class="muted">Consolidated across all lessons. L-numbers link to the lesson that supports each point.</p>{theme_html}</section>
<section id="actions"><h2>Actions</h2><p class="muted">Tick items off; your progress is saved in this browser. P1 first.</p>
<div class="filters"><button class="chip filter on" data-prio="all">All</button><button class="chip filter" data-prio="P1">P1</button><button class="chip filter" data-prio="P2">P2</button><button class="chip filter" data-prio="P3">P3</button></div>
{"".join(act_html)}</section>
<section id="watch"><h2>Watch list</h2><p class="lede">{verdicts.get("must", 0)} must-watch and {verdicts.get("worth", 0)} worth-watching videos out of {len(index)}.
Segment links open YouTube at the right second. Everything not listed is covered by the notes: {verdicts.get("optional", 0)} optional, {verdicts.get("skip", 0)} safe to skip.</p>
{"".join(watch_html)}</section>
<section id="library"><h2>Lesson library</h2>
<div class="tools"><input id="q" type="search" placeholder="Search all lessons (title, ideas, actions)…" aria-label="Search lessons">
<button class="chip filter" id="expand">Expand all</button><button class="chip filter" id="collapse">Collapse all</button></div>
<div class="filters" id="stagefilters">{stage_chips}</div>
<p class="muted" id="count"></p>{"".join(lib)}</section>
<section id="vault"><h2>Scripts and templates</h2><p class="muted">Every script, opener and sequence taught, grouped by channel.</p>{vault}</section>
<section id="numbers"><h2>Numbers quoted in the course</h2><p class="muted">Recorded as the speakers' claims with their type. Benchmarks and prices are reference points, not verified facts.</p>
<div class="filters" id="numfilters"></div>
<table id="numtable"><thead><tr><th>Figure</th><th>Context</th><th>Type</th><th>From</th></tr></thead><tbody>{num_rows}</tbody></table></section>
<section id="caveats"><h2>Caveats and hype check</h2>
<div class="card"><strong>Read this before you act on any number.</strong><p>{e(caveat)}</p></div>
<table><thead><tr><th>Claim</th><th>Why to be careful</th><th>From</th></tr></thead><tbody>{hype_rows}</tbody></table></section>
<section id="coverage"><h2>Coverage and method</h2>
<p>{e(source_note)} Captions: auto-generated tracks (no punctuation; names and tool names are sometimes wrong, flagged where noticed).
Each lesson was read in full from its caption file by an analyst and returned as structured notes; the playbook layer was then synthesised across lessons.</p>
<div class="card"><strong>Not covered ({sum(len(c["lessons"]) for c in locked)} lessons in {len(locked)} courses)</strong><ul>{locked_html}</ul></div>
<p class="muted">Not captured either way: anything shown on screen but not spoken (that is what the watch list is for), and live community posts outside the classroom.</p>
<table><thead><tr><th>#</th><th>Course</th><th>Lesson</th><th>Length</th><th>Words</th><th>Status</th></tr></thead><tbody>{cov_rows}</tbody></table></section>
</main>
<footer class="wrap muted">Personal study digest of third-party course content. Paraphrased notes, not a copy of the course.</footer>
<script>{JS}</script></body></html>"""
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT.name}: {len(page) / 1024:.0f} KB · lessons with notes {len(notes)}/{len(index)} · themes {len(themes)}")
    if LOCAL_MISSING:
        print(f"WARNING: {len(LOCAL_MISSING)} local video(s) not found under {source_root()}; their links will not open. "
              "Set source.root in course.config.json (relative to the project) and rebuild:")
        for rel in sorted(LOCAL_MISSING)[:10]:
            print("  MISSING", rel)


CSS = """
:root{--bg:#fbfaf7;--fg:#1c1b19;--muted:#6b675f;--card:#fff;--line:#e6e2d8;--accent:#1f5eff;--must:#c0392b;--worth:#b7791f;--opt:#5b7083;--skip:#8a8a8a;--ok:#1e8e5a;--chip:#f0ede4}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#15161a;--fg:#ecebe6;--muted:#a09d94;--card:#1e2026;--line:#2e3038;--accent:#7ea6ff;--chip:#272a32}}
:root[data-theme=dark]{--bg:#15161a;--fg:#ecebe6;--muted:#a09d94;--card:#1e2026;--line:#2e3038;--accent:#7ea6ff;--chip:#272a32}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;overflow-x:clip}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
a{color:var(--accent)}.card,pre,code,li,p{overflow-wrap:anywhere}h1{font-size:clamp(1.9rem,4.5vw,3rem);line-height:1.1;margin:.2em 0}h2{font-size:1.8rem;margin:2.2em 0 .3em;border-bottom:2px solid var(--line);padding-bottom:.2em}
h3{font-size:1.35rem;margin:1.8em 0 .3em}h4{font-size:1.05rem;margin:1.4em 0 .4em}h5{font-size:.82rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:1.2em 0 .3em}
.hero{background:linear-gradient(135deg,#10203f,#1f5eff);color:#fff;padding:48px 0 32px}.hero .sub{max-width:720px;opacity:.92}
.eyebrow{text-transform:uppercase;letter-spacing:.12em;font-size:.75rem;opacity:.8;margin:0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;margin-top:24px}
.stats div{background:rgba(255,255,255,.12);border-radius:12px;padding:12px 14px}.stats b{display:block;font-size:1.6rem}.stats span{font-size:.82rem;opacity:.9}
.tabs{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);z-index:20}.tabs .wrap{display:flex;gap:4px;overflow-x:auto;align-items:center}
.tabs a{padding:12px 12px;text-decoration:none;color:var(--fg);white-space:nowrap;font-size:.92rem}.tabs a:hover,.tabs a.on{color:var(--accent)}
#theme-toggle{margin-left:auto;background:none;border:1px solid var(--line);color:var(--fg);border-radius:8px;padding:4px 10px;cursor:pointer}
.lede{font-size:1.08rem;max-width:760px}.muted{color:var(--muted);font-size:.9rem}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px;margin:12px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:10px 0}.grid .card{margin:0}.card p{margin:.4em 0}
a.jump{text-decoration:none;color:inherit}a.jump:hover{border-color:var(--accent)}
.chip{display:inline-block;background:var(--chip);border:1px solid var(--line);color:var(--fg);border-radius:999px;padding:2px 10px;font-size:.78rem;margin:2px}
button.chip{cursor:pointer}button.chip.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.badge{display:inline-block;border-radius:6px;padding:1px 8px;font-size:.74rem;font-weight:600;color:#fff}.badge.v-must{background:var(--must)}.badge.v-worth{background:var(--worth)}.badge.v-optional{background:var(--opt)}.badge.v-skip{background:var(--skip)}
details.lesson{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:8px 0}details.lesson>summary{display:flex;gap:10px;align-items:center;padding:10px 14px;cursor:pointer;flex-wrap:wrap}
.lnum{font:600 .8rem ui-monospace,monospace;color:var(--muted)}.ltitle{font-weight:600;flex:1;min-width:200px}.lmeta{color:var(--muted);font-size:.85rem}
.lbody{padding:2px 18px 16px;border-top:1px solid var(--line)}.oneline{font-weight:600;margin:.8em 0 .2em}
.watchbox{background:var(--chip);border-left:4px solid var(--worth);padding:8px 12px;border-radius:6px;margin:10px 0}.watchbox.skip{border-color:var(--skip)}
.fitbox{background:var(--chip);border-left:4px solid var(--opt);padding:8px 12px;border-radius:6px;margin:10px 0}.fitbox.rel-high{border-color:var(--ok)}.fitbox.rel-medium{border-color:var(--worth)}.fitbox.rel-none,.fitbox.rel-low{border-color:var(--skip)}
.bottomline{border-left:5px solid var(--accent)}
.card.watch.v-must{border-left:5px solid var(--must)}.card.watch.v-worth{border-left:5px solid var(--worth)}
ul.tight{margin:.3em 0;padding-left:1.2em}ul.checks{list-style:none;padding:0}ul.checks li{margin:8px 0}ul.checks label{display:flex;gap:10px;align-items:flex-start;cursor:pointer}
ul.checks input{margin-top:.4em;width:18px;height:18px;flex:none}ul.checks label>span{min-width:0;flex:1}ul.checks input:checked+span{opacity:.5;text-decoration:line-through}
.act .why{display:block;color:var(--fg);font-size:.92rem}.act.p-P1{border-left:3px solid var(--must);padding-left:8px}.act.p-P2{border-left:3px solid var(--worth);padding-left:8px}.act.p-P3{border-left:3px solid var(--line);padding-left:8px}
.playbook,.script{background:var(--chip);border-radius:8px;padding:2px 14px 10px;margin:12px 0}pre{white-space:pre-wrap;overflow-x:auto;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px;font:.88rem/1.5 ui-monospace,Consolas,monospace}
.ts{font:600 .78rem ui-monospace,monospace;text-decoration:none;background:var(--chip);border:1px solid var(--line);border-radius:6px;padding:0 6px}.ref{font:600 .75rem ui-monospace,monospace;text-decoration:none}
.tag{font-size:.72rem;color:var(--muted);border:1px solid var(--line);border-radius:5px;padding:0 5px}.fix{color:var(--ok)}.keylines{font-style:italic}
table{width:100%;border-collapse:collapse;font-size:.9rem;margin:10px 0}th,td{text-align:left;border-bottom:1px solid var(--line);padding:6px 8px;vertical-align:top;overflow-wrap:anywhere}th{color:var(--muted);font-weight:600}
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center}#q{flex:1;min-width:220px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--fg);font:inherit}
.progress{height:8px;background:var(--line);border-radius:6px;margin-top:24px;overflow:hidden}#bar{height:100%;width:0;background:var(--ok);transition:width .3s}
details.mini{margin:4px 0;padding:6px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px}footer{padding:40px 20px}
.hidden{display:none!important}ol.steps li{margin:8px 0}
@media print{.tabs,.tools,.filters,#theme-toggle{display:none}details.lesson{break-inside:avoid}details[open]>summary{font-weight:700}body{background:#fff;color:#000}.hero{background:#fff;color:#000}}
@media (max-width:640px){.wrap{padding:0 14px}h2{font-size:1.5rem}table{display:block;overflow-x:auto}}
"""

JS = """
(function(){
var root=document.documentElement;
try{var t=localStorage.getItem('theme');if(t)root.dataset.theme=t;}catch(e){}
document.getElementById('theme-toggle').onclick=function(){var d=root.dataset.theme==='dark'||(!root.dataset.theme&&matchMedia('(prefers-color-scheme:dark)').matches);root.dataset.theme=d?'light':'dark';try{localStorage.setItem('theme',root.dataset.theme)}catch(e){}};
var boxes=[].slice.call(document.querySelectorAll('input[type=checkbox][data-key]'));
var saved={};try{saved=JSON.parse(localStorage.getItem('ao-checks')||'{}')}catch(e){}
var tracked=boxes.filter(function(b){return /^(s-|plan-)/.test(b.dataset.key)});
function progress(){var done=tracked.filter(function(b){return b.checked}).length;var pct=tracked.length?Math.round(done*100/tracked.length):0;
var bar=document.getElementById('bar');if(bar)bar.style.width=pct+'%';var tx=document.getElementById('progresstext');if(tx)tx.textContent=done+' of '+tracked.length+' priority actions and plan tasks done ('+pct+'%)';}
boxes.forEach(function(b){if(saved[b.dataset.key])b.checked=true;b.addEventListener('change',function(){saved[b.dataset.key]=b.checked;try{localStorage.setItem('ao-checks',JSON.stringify(saved))}catch(e){};progress();});});progress();
// lesson search + stage filter
var lessons=[].slice.call(document.querySelectorAll('details.lesson')),q=document.getElementById('q'),stage='';
function apply(){var s=(q.value||'').toLowerCase().trim(),n=0;lessons.forEach(function(l){var ok=(!s||(l.dataset.text||l.textContent.toLowerCase()).indexOf(s)>-1)&&(!stage||(l.dataset.stages||'').split(' ').indexOf(stage)>-1);l.classList.toggle('hidden',!ok);if(ok)n++;});
document.getElementById('count').textContent=n+' of '+lessons.length+' lessons shown';}
q.addEventListener('input',apply);
[].slice.call(document.querySelectorAll('#stagefilters .chip')).forEach(function(c){c.onclick=function(){var was=c.classList.contains('on');[].forEach.call(document.querySelectorAll('#stagefilters .chip'),function(x){x.classList.remove('on')});if(!was){c.classList.add('on');stage=c.dataset.stage}else stage='';apply();};});
document.getElementById('expand').onclick=function(){lessons.forEach(function(l){if(!l.classList.contains('hidden'))l.open=true})};
document.getElementById('collapse').onclick=function(){lessons.forEach(function(l){l.open=false})};apply();
// open a lesson when linked
function openHash(){var h=location.hash;if(h&&h.indexOf('#L')===0){var el=document.querySelector(h);if(el&&el.tagName==='DETAILS'){el.open=true;el.classList.remove('hidden');el.scrollIntoView();}}}
addEventListener('hashchange',openHash);openHash();
// priority filter
[].slice.call(document.querySelectorAll('[data-prio]')).forEach(function(c){c.onclick=function(){[].forEach.call(document.querySelectorAll('[data-prio]'),function(x){x.classList.remove('on')});c.classList.add('on');var p=c.dataset.prio;[].forEach.call(document.querySelectorAll('li.act'),function(li){li.classList.toggle('hidden',p!=='all'&&li.dataset.priority!==p)});};});
// number type filters
var types={};[].forEach.call(document.querySelectorAll('#numtable tbody tr'),function(r){types[r.dataset.type]=1});
var nf=document.getElementById('numfilters');['all'].concat(Object.keys(types)).forEach(function(t){var b=document.createElement('button');b.className='chip filter'+(t==='all'?' on':'');b.textContent=t;b.onclick=function(){[].forEach.call(nf.children,function(x){x.classList.remove('on')});b.classList.add('on');[].forEach.call(document.querySelectorAll('#numtable tbody tr'),function(r){r.classList.toggle('hidden',t!=='all'&&r.dataset.type!==t)});};nf.appendChild(b);});
// active tab highlight
var links=[].slice.call(document.querySelectorAll('.tabs a'));var secs=links.map(function(a){return document.querySelector(a.getAttribute('href'))});
addEventListener('scroll',function(){var y=scrollY+90,cur=0;secs.forEach(function(s,i){if(s&&s.offsetTop<=y)cur=i});links.forEach(function(a,i){a.classList.toggle('on',i===cur)});},{passive:true});
})();
"""

if __name__ == "__main__":
    main()
