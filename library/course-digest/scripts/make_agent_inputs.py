"""Build agent-readable transcripts and split the lessons into analyst groups.

    python make_agent_inputs.py --project DIR [--window 60] [--group-words 52000]

Writes agent_input/NNN.txt (one paragraph per ~60 s, each stamped [h:mm:ss], header carries course, title,
video link and the lesson description), lesson_index.json and groups.json, and prints the dispatch table.

Groups are runs of lessons inside ONE course, sized near --group-words (50k words is roughly 70k tokens of
reading, which leaves an analyst room to think and write ~10k words of notes). Lessons that have no transcript are
left out, so a group's lesson numbers can have gaps; groups.json is the source of truth for which lessons a
group holds, and validate_notes.py reads it.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import load_config, parser, project_dir, read_json, stamp, utf8, write_json  # noqa: E402


def paragraphs(raw: Path, window_ms: int) -> list[tuple[int, str]]:
    data = read_json(raw)
    paras: list[tuple[int, list[str]]] = []
    for ev in data.get("events", []):
        parts = ev.get("segs")
        if not parts:
            continue
        text = "".join(p.get("utf8", "") for p in parts).replace("\n", " ").strip()
        if not text:
            continue
        start = int(ev.get("tStartMs", 0))
        if not paras or start - paras[-1][0] >= window_ms:
            paras.append((start, []))
        paras[-1][1].append(text)
    return [(t, re.sub(r"\s+", " ", " ".join(c)).strip()) for t, c in paras]


def main() -> None:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("--window", type=int, default=60, help="seconds per paragraph")
    ap.add_argument("--group-words", type=int, default=52_000)
    args = ap.parse_args()
    project = project_dir(args)
    load_config(project)
    out = project / "agent_input"
    out.mkdir(exist_ok=True)
    lessons = read_json(project / "lessons.json")
    manifest = read_json(project / "transcripts_manifest.json")

    rows = []
    for n, (lesson, m) in enumerate(zip(lessons, manifest), start=1):
        assert lesson["title"] == m["title"], f"lessons.json and manifest disagree at {n}"
        if m["status"] not in ("ok", "cached"):
            print(f"  skipping L{n:03d} (no transcript): {m.get('error')}")
            continue
        # fetch_captions.py names raw files <videoId>.<lang>.json3 (--lang en by default, ar-orig for Arabic/Darija)
        raw = project / "_captions_raw" / f"{m['videoId']}.en.json3"
        if not raw.exists():
            raw = next(iter(sorted((project / "_captions_raw").glob(f"{m['videoId']}.*.json3"))), raw)
        paras = paragraphs(raw, args.window * 1000)
        words = sum(len(t.split()) for _, t in paras)
        head = [f"LESSON {n:03d}", f"COURSE: {lesson['course']}", f"TITLE: {lesson['title']}",
                f"VIDEO: {lesson['meta'].get('videoLink') or 'none (written lesson)'}  ({m['durationMin']} min)",
                "NOTE: auto-generated captions; no punctuation, names and tool names are often misheard."]
        if m.get("noTimestamps"):
            head.append("NO TIMESTAMPS: this source has no timing (text-only lesson or plain-text transcript). Use \"0:00:00\" for every t and give watch segments as 0:00:00-0:00:00.")
        body = (lesson.get("body") or "").strip()
        if body:
            head += ["", "LESSON DESCRIPTION (from the platform/YouTube; may hold chapter timestamps and promo links):", body]
        head += ["", "TRANSCRIPT (one paragraph per ~60 s, each starts with its timestamp):", ""]
        (out / f"{n:03d}.txt").write_text("\n".join(head) + "\n" + "\n\n".join(f"[{stamp(t)}] {x}" for t, x in paras) + "\n", encoding="utf-8")
        rows.append({"n": n, "course": lesson["course"], "title": lesson["title"], "words": words, "durationMin": m["durationMin"],
                     "file": f"agent_input/{n:03d}.txt", "videoLink": lesson["meta"]["videoLink"]})

    groups: list[dict] = []
    for course in dict.fromkeys(r["course"] for r in rows):
        items = [r for r in rows if r["course"] == course]
        total = sum(r["words"] for r in items)
        parts = max(1, round(total / args.group_words))
        target = total / parts
        cur: list[dict] = []
        acc = 0
        made = 0
        for r in items:
            if cur and acc + r["words"] / 2 > target and made < parts - 1:
                groups.append({"course": course, "lessons": cur})
                cur, acc, made = [], 0, made + 1
            cur.append(r)
            acc += r["words"]
        if cur:
            groups.append({"course": course, "lessons": cur})
    for i, g in enumerate(groups, start=1):
        g["id"] = f"g{i:02d}"
        g["words"] = sum(r["words"] for r in g["lessons"])
    write_json(project / "groups.json", groups)
    write_json(project / "lesson_index.json", rows)
    def ranges(ns: list[int]) -> str:
        out, start, prev = [], ns[0], ns[0]
        for x in ns[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            out.append(f"{start}" if start == prev else f"{start}-{prev}")
            start = prev = x if x is not None else prev
        return ",".join(out)

    print(f"{'group':5} {'lessons':>18} {'n':>3} {'words':>8}  course")
    for g in groups:
        ns = [r["n"] for r in g["lessons"]]
        flag = "  <- consider splitting" if g["words"] > args.group_words * 1.25 else ""
        print(f"{g['id']:5} {ranges(ns):>18} {len(ns):>3} {g['words']:>8,}  {g['course'][:40]}{flag}")
    print(f"total: {len(groups)} groups, {sum(r['words'] for r in rows):,} words, {len(rows)} lessons")


if __name__ == "__main__":
    main()
