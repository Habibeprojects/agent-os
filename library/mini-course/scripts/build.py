"""Build a mini course page from one JSON file.

    python3 build.py course.json --out OUTPUT_FOLDER [--fragment PUBLISH_COPY.html]

Writes <slug>.html (opens in any browser) and diagrams/<name>.excalidraw. --fragment also writes the
page without the <html> wrapper, for artifact publishing. Every fault is listed, and nothing is
written until the file is clean. Needs: python3 (stdlib only).
"""
import argparse
import json
import re
import sys
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from draw import FILLS, DiagramError, draw, icon_svg  # noqa: E402

UI = {
    "kicker": "Mini course · {lessons} short lessons · about {minutes} minutes",
    "lesson": "Lesson {n} · {minutes} min", "mark": "Mark lesson {n} done", "done": "Lesson {n} done",
    "progress": "{done} of {total} lessons done", "start": "Mark a lesson done to track your progress.",
    "copy": "Copy", "copied": "Copied", "selected": "Selected", "correct": "Correct.", "retry": "Try again.",
    "quiz_meta": "Quick check · 1 min", "quiz_title": "Did it stick?", "swipe": "Swipe sideways to see the whole drawing.",
    "nav": "Lessons", "page": "Page", "channel": "Where you post it", "campaign": "Campaign name",
    "yes": "yes", "no": "no",
}
BADGES = ["blue", "violet", "green", "yellow", "red"]


class Course:
    def __init__(self, data):
        self.data, self.faults, self.scenes, self.ids = data, [], {}, 0
        self.ui = {**UI, **data.get("ui", {})}

    # ---------- helpers ----------
    def md(self, text):
        """Escape text, then allow **bold**, `code` and [label](https://... or #anchor)."""
        out = escape(str(text))
        codes = []

        def keep(m):
            codes.append(m[1])
            return f"\x00{len(codes) - 1}\x00"

        out = re.sub(r"`([^`]+)`", keep, out)
        out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
        out = re.sub(r"\[([^\]]+)\]\(((?:https://|#)[^)\s]+)\)", r'<a href="\2">\1</a>', out)
        return re.sub("\x00(\\d+)\x00", lambda m: f"<code>{codes[int(m[1])]}</code>", out)

    def uid(self, prefix):
        self.ids += 1
        return f"{prefix}{self.ids}"

    def color(self, value, default):
        value = value or default
        if value not in FILLS:
            raise DiagramError(f"unknown color '{value}'. Choose one of: {', '.join(FILLS)}")
        return value

    def need(self, node, *keys):
        missing = [k for k in keys if node.get(k) in (None, "", [])]
        if missing:
            raise DiagramError(f"missing {', '.join(repr(k) for k in missing)}")

    def heading(self, title, icon):
        return f'<h3>{icon_svg(icon or "bulb")} {self.md(title)}</h3>' if title else ""

    # ---------- blocks ----------
    def block(self, b, lesson, number):
        kind = b.get("type")
        method = getattr(self, f"b_{kind}", None)
        if not method:
            names = sorted(m[2:] for m in dir(self) if m.startswith("b_"))
            raise DiagramError(f"unknown block type '{kind}'. Choose one of: {', '.join(names)}")
        return self.heading(b.get("heading"), b.get("heading_icon")) + method(b, lesson, number)

    def b_diagram(self, b, lesson, number):
        self.need(b, "diagram")
        spec = b["diagram"]
        slug = re.sub(r"[^a-z0-9-]+", "-", str(spec.get("name") or f"l{lesson}-{number}-{spec.get('recipe')}").lower()).strip("-")
        if slug in self.scenes:
            raise DiagramError(f"two diagrams are named '{slug}'")
        if spec.get("recipe") == "decision":
            spec = {**spec, "labels": {"yes": self.ui["yes"], "no": self.ui["no"]}}
        self.scenes[slug] = scene = draw(slug, spec)
        caption = self.md(b["caption"]) + " " if b.get("caption") else ""
        return (f'<figure><div class="board">{scene.to_svg()}</div><figcaption>{caption}'
                f'<span class="swipe">{escape(self.ui["swipe"])}</span></figcaption></figure>')

    def b_text(self, b, *_):
        self.need(b, "text")
        attr = ' class="small muted"' if b.get("small") else ""
        return f'<p{attr}>{self.md(b["text"])}</p>'

    def b_heading(self, b, *_):
        self.need(b, "text")
        return self.heading(b["text"], b.get("icon"))

    def b_terms(self, b, *_):
        self.need(b, "items")
        cards = "".join(f'<div class="card {self.color(t.get("color"), BADGES[i % 5])}"><h4>{self.md(t["term"])}</h4>'
                        f'<p>{self.md(t["meaning"])}</p></div>' for i, t in enumerate(b["items"]))
        return f'<div class="grid tight">{cards}</div>'

    def b_cards(self, b, *_):
        self.need(b, "items")
        out = []
        for i, c in enumerate(b["items"]):
            self.need(c, "title")
            body = ("<ul>" + "".join(f"<li>{self.md(x)}</li>" for x in c["bullets"]) + "</ul>") if c.get("bullets") else f'<p>{self.md(c.get("text", ""))}</p>'
            ico = icon_svg(c["icon"]) + " " if c.get("icon") else ""
            out.append(f'<div class="card {self.color(c.get("color"), BADGES[i % 5])}"><h4>{ico}{self.md(c["title"])}</h4>{body}</div>')
        return f'<div class="grid">{"".join(out)}</div>'

    def b_note(self, b, *_):
        self.need(b, "title", "text")
        color = self.color(b.get("color"), "yellow")
        icon = b.get("icon") or {"red": "warning", "green": "check", "blue": "flag"}.get(color, "bulb")
        return (f'<div class="note {color}">{icon_svg(icon)}<div><strong class="hand">{self.md(b["title"])}</strong>'
                f'<p>{self.md(b["text"])}</p></div></div>')

    def b_table(self, b, *_):
        self.need(b, "head", "rows")
        if any(len(r) != len(b["head"]) for r in b["rows"]):
            raise DiagramError("every table row needs as many cells as the head")
        head = "".join(f"<th>{self.md(h)}</th>" for h in b["head"])
        rows = "".join("<tr>" + "".join(f"<td>{self.md(c)}</td>" for c in r) + "</tr>" for r in b["rows"])
        return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'

    def b_checklist(self, b, *_):
        self.need(b, "items")
        items = []
        for item in b["items"]:
            self.need(item, "text")
            when = f'<span class="when">{self.md(item["when"])}</span>' if item.get("when") else ""
            bold = f'<b>{self.md(item["bold"])}</b> ' if item.get("bold") else ""
            items.append(f'<li><label><input type="checkbox" id="{self.uid("c")}"><span>{when}{bold}{self.md(item["text"])}</span></label></li>')
        return f'<ul class="checks">{"".join(items)}</ul>'

    def b_moves(self, b, *_):
        self.need(b, "items")
        items = "".join(f'<li><span class="num">{i}</span><span>{self.md(t)}</span></li>' for i, t in enumerate(b["items"], 1))
        return f'<ol class="moves">{items}</ol>'

    def b_copy(self, b, *_):
        self.need(b, "items")
        out = []
        for item in b["items"]:
            self.need(item, "text")
            ident = self.uid("p")
            intro = f'<p>{self.md(item["intro"])}</p>' if item.get("intro") else ""
            out.append(f'{intro}<div class="cmd"><code id="{ident}">{escape(item["text"])}</code>'
                       f'<button data-copy="{ident}">{escape(self.ui["copy"])}</button></div>')
        return "".join(out)

    def b_linkbuilder(self, b, *_):
        self.need(b, "base", "pages", "channels")
        if not b["base"].startswith("https://"):
            raise DiagramError("'base' must start with https://")
        pages = "".join(f'<option value="{escape(p["path"])}">{escape(p["label"])}</option>' for p in b["pages"])
        channels = "".join(f'<option value="{escape(json.dumps([c["source"], c["medium"]]))}">{escape(c["label"])}</option>' for c in b["channels"])
        ident = self.uid("u")
        note = f'<p class="small muted" style="margin:0">{self.md(b["note"])}</p>' if b.get("note") else ""
        return (f'<div class="sketch builder" data-base="{escape(b["base"])}"><div class="fields">'
                f'<label>{escape(self.ui["page"])}<select data-k="page">{pages}</select></label>'
                f'<label>{escape(self.ui["channel"])}<select data-k="channel">{channels}</select></label>'
                f'<label>{escape(self.ui["campaign"])}<input type="text" data-k="campaign" value="{escape(b.get("campaign", "campaign"))}"></label>'
                f'</div><div class="cmd"><code id="{ident}"></code><button data-copy="{ident}">{escape(self.ui["copy"])}</button></div>{note}</div>')

    # ---------- page ----------
    def guard(self, where, fn):
        try:
            return fn()
        except DiagramError as e:
            self.faults.append(f"{where}: {e}")
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            self.faults.append(f"{where}: wrong or missing field ({type(e).__name__}: {e})")
        return ""

    def header(self, lessons):
        d = self.data
        self.need(d, "title", "headline", "lead", "stats", "start", "sources")
        headline = escape(d["headline"])
        if d.get("highlight"):
            if d["highlight"] not in d["headline"]:
                raise DiagramError("'highlight' must be a piece of 'headline'")
            mark = escape(d["highlight"])
            headline = headline.replace(mark, f'<span class="mark">{mark}</span>', 1)
        if not 2 <= len(d["stats"]) <= 4:
            raise DiagramError("'stats' needs 2 to 4 entries")
        stats = []
        for i, s in enumerate(d["stats"]):
            if not s.get("source"):
                raise DiagramError(f"stat '{s.get('label')}' has no 'source' (where and when it was read)")
            self.need(s, "value", "label")
            stats.append(f'<div class="stat {self.color(s.get("color"), ["green", "blue", "violet", "yellow"][i])}"><b>{self.md(s["value"])}</b>'
                         f'<span>{self.md(s["label"])}</span><small>{self.md(s["source"])}</small></div>')
        start = d["start"]
        self.need(start, "title", "moves")
        if not 1 <= len(start["moves"]) <= 3:
            raise DiagramError("'start.moves' needs 1 to 3 moves")
        moves = "".join(f'<li><span class="num">{i}</span><span><b>{self.md(m["bold"])}</b> {self.md(m.get("text", ""))}</span></li>'
                        for i, m in enumerate(start["moves"], 1))
        minutes = sum(int(x.get("minutes", 2)) for x in lessons)
        kicker = self.ui["kicker"].format(lessons=len(lessons), minutes=minutes)
        return (f'<header><div class="kicker">{icon_svg("bulb")} {escape(kicker)}</div><h1>{headline}</h1>'
                f'<p class="lead">{self.md(d["lead"])}</p><div class="scores">{"".join(stats)}</div>'
                f'<div class="note blue">{icon_svg("flag")}<div><strong class="hand">{self.md(start["title"])}</strong>'
                f'<ol class="moves">{moves}</ol></div></div></header>')

    def lesson(self, n, lesson):
        self.need(lesson, "title", "nav", "lead", "blocks")
        if not any(b.get("type") == "diagram" for b in lesson["blocks"]):
            self.faults.append(f"lesson {n}: has no diagram. Every lesson shows one.")
        color = self.color(lesson.get("color"), BADGES[(n - 1) % 5])
        body = "".join(self.guard(f"lesson {n}, block {i} ({b.get('type')})", lambda b=b, i=i: self.block(b, n, i))
                       for i, b in enumerate(lesson["blocks"], 1))
        meta = self.ui["lesson"].format(n=n, minutes=lesson.get("minutes", 2))
        return (f'<section id="l{n}"><div class="head"><div class="badge {color}">{icon_svg(lesson.get("icon", "bulb"), 30)}</div>'
                f'<div><div class="meta">{escape(meta)}</div><h2>{self.md(lesson["title"])}</h2></div></div>'
                f'<p class="lead">{self.md(lesson["lead"])}</p>{body}'
                f'<button class="done-btn" data-lesson="l{n}" aria-pressed="false">{icon_svg("check", 18)} '
                f'<span>{escape(self.ui["mark"].format(n=n))}</span></button></section>')

    def quiz(self):
        questions = self.data.get("quiz") or []
        if not 3 <= len(questions) <= 8:
            raise DiagramError("'quiz' needs 3 to 8 questions")
        out = []
        for i, q in enumerate(questions, 1):
            self.need(q, "q", "options", "why")
            if not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(q["options"]):
                raise DiagramError(f"question {i}: 'answer' is the position of the right option, starting at 0")
            opts = "".join(f"<button>{escape(o)}</button>" for o in q["options"])
            out.append(f'<div class="q" data-answer="{q["answer"]}" data-why="{escape(q["why"])}"><p>{self.md(q["q"])}</p>'
                       f'<div class="opts">{opts}</div><output></output></div>')
        return (f'<section id="quiz"><div class="head"><div class="badge yellow">{icon_svg("star", 30)}</div><div>'
                f'<div class="meta">{escape(self.ui["quiz_meta"])}</div><h2>{escape(self.ui["quiz_title"])}</h2></div></div>{"".join(out)}</section>')

    def footer(self):
        s = self.data.get("sources") or {}
        self.need(s, "intro", "items")
        items = "".join(f"<li>{self.md(x)}</li>" for x in s["items"])
        return f'<footer><p>{self.md(s["intro"])}</p><ul>{items}</ul></footer>'

    def body(self):
        lessons = self.data.get("lessons") or []
        if not 3 <= len(lessons) <= 8:
            self.faults.append("'lessons' needs 3 to 8 entries")
        head = self.guard("header", lambda: self.header(lessons))
        sections = "".join(self.guard(f"lesson {n}", lambda x=x, n=n: self.lesson(n, x)) for n, x in enumerate(lessons, 1))
        nav = "".join(self.guard(f"lesson {n}", lambda x=x, n=n: f'<li><a href="#l{n}">{icon_svg(x.get("icon", "bulb"))} {n} {escape(x.get("nav", ""))}</a></li>')
                      for n, x in enumerate(lessons, 1))
        tail = self.guard("quiz", self.quiz) + self.guard("sources", self.footer)
        return (f'{head}<nav aria-label="{escape(self.ui["nav"])}"><ol>{nav}</ol><div class="progress" id="progress" aria-live="polite"></div></nav>'
                f"{sections}{tail}")


def build(data, shell):
    """Returns (fragment, course). Raises DiagramError with every fault listed."""
    course = Course(data)
    slug = re.sub(r"[^a-z0-9-]+", "-", str(data.get("slug") or data.get("title", "course")).lower()).strip("-") or "course"
    course.slug = slug
    body = course.body()
    if course.faults:
        raise DiagramError("\n".join(dict.fromkeys(course.faults)))
    parts = {"TITLE": escape(data["title"]), "BODY": body, "SLUG": slug,
             "UI": json.dumps(course.ui, ensure_ascii=False).replace("</", "<\\/")}
    return re.sub(r"@@(TITLE|BODY|SLUG|UI)@@", lambda m: parts[m[1]], shell), course


def main():
    parser = argparse.ArgumentParser(description="Build a mini course from a JSON file.")
    parser.add_argument("course")
    parser.add_argument("--out", required=True, help="folder for the page and the .excalidraw files")
    parser.add_argument("--fragment", help="also write the page without <html>, for publishing")
    args = parser.parse_args()
    try:
        data = json.loads(Path(args.course).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read {args.course}: {e}")
    shell = (HERE.parent / "assets" / "shell.html").read_text(encoding="utf-8")
    try:
        fragment, course = build(data, shell)
    except DiagramError as e:
        sys.exit("NOT BUILT. Fix these and run again:\n- " + str(e).replace("\n", "\n- "))

    out = Path(args.out)
    (out / "diagrams").mkdir(parents=True, exist_ok=True)
    for scene in course.scenes.values():
        (out / "diagrams" / f"{scene.slug}.excalidraw").write_text(scene.to_excalidraw(), encoding="utf-8")
    head, body = fragment.split('<main class="wrap">', 1)
    page = (f'<!doctype html>\n<html lang="{escape(data.get("lang", "en"))}">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            f'<style>body{{margin:0}}</style>\n{head}</head>\n<body>\n<main class="wrap">{body}\n</body>\n</html>\n')
    target = out / f"{course.slug}.html"
    target.write_text(page, encoding="utf-8")
    if args.fragment:
        Path(args.fragment).parent.mkdir(parents=True, exist_ok=True)
        Path(args.fragment).write_text(fragment, encoding="utf-8")
    print(f"built {target} · {len(data['lessons'])} lessons · {len(course.scenes)} diagrams")
    gaps = sorted(set(re.findall(r"\[(?:GAP|VERIFY)[^\]]*\]", json.dumps(data, ensure_ascii=False))))
    if gaps:
        print("open gaps to report to the user:\n- " + "\n- ".join(gaps))


if __name__ == "__main__":
    main()
