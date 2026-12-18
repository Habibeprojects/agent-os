"""Tests for the build script. Run:  python3 -B evals/test_build.py

Checks that the example builds, that every recipe holds its geometry at each allowed size, and
that bad input is refused with a message that says what to fix. Writes nothing. Needs: python3.
"""
import copy
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build import build  # noqa: E402
from draw import RECIPES, DiagramError, draw  # noqa: E402

example = json.loads((ROOT / "examples" / "course.json").read_text(encoding="utf-8"))
shell = (ROOT / "assets" / "shell.html").read_text(encoding="utf-8")
failed = []


def check(name, ok, detail=""):
    print(("pass " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        failed.append(name)


def refused(name, change, expect):
    data = copy.deepcopy(example)
    change(data)
    try:
        build(data, shell)
        check(name, False, "it built")
    except DiagramError as e:
        check(name, expect in str(e), str(e)[:200])


page, course = build(example, shell)
used = {d["diagram"]["recipe"] for l in example["lessons"] for d in l["blocks"] if d["type"] == "diagram"}
check("example builds with no placeholder left", "@@" not in page)
check("example uses every named recipe", used == set(RECIPES) - {"custom"}, str(set(RECIPES) - used))
check("drawings are valid excalidraw", all(json.loads(s.to_excalidraw())["elements"] for s in course.scenes.values()))
check("same input gives the same page", build(example, shell)[0] == page)

N = {"title": "Label", "text": "second line"}
sizes = {
    "steps": [{"items": [N] * n} for n in range(2, 9)],
    "map": [{"headers": ["a", "b", "c"], "source": N, "rows": [{"middle": N, "right": N}] * n} for n in range(2, 7)],
    "layers": [{"layers": [N] * n, "callout": "Look here", "footnote": "note"} for n in range(2, 5)],
    "bars": [{"rows": [{"label": "Row", "value": v, "max": 7} for v in range(n)]} for n in range(2, 8)],
    "columns": [{"groups": [{"title": "T", "bars": [{"label": "21 Oct", "value": i} for i in range(n)]}] * g}
                for g in (1, 2) for n in range(2, 7)],
    "decision": [{"questions": [{"ask": "Ready?", "exit": N}] * n, "final": N, "aside": "Ask first"} for n in range(2, 5)],
    "merge": [{"inputs": [N] * n, "hub": N, "result": N, "footnote": "One wrong fact spreads"} for n in range(2, 5)],
    "fan": [{"source": N, "items": [N] * n, "result": N} for n in range(2, 6)],
    "loop": [{"steps": [N] * n, "center": N} for n in range(3, 7)],
    "doors": [{"start": N, "end": N, "lanes": [{"first": N, "second": N, "caption": "caption"}] * 2}],
}
for recipe, variants in sizes.items():
    faults = []
    for i, spec in enumerate(variants):
        try:
            draw(f"{recipe}-{i}", {"recipe": recipe, "title": "t", "desc": "d", **spec})
        except DiagramError as e:
            faults.append(f"variant {i}: {e}")
    check(f"{recipe}: {len(variants)} sizes hold their geometry", not faults, " | ".join(faults[:3]))


def first_diagram(d):
    return next(b for b in d["lessons"][0]["blocks"] if b["type"] == "diagram")["diagram"]


refused("stat without a source", lambda d: d["stats"][0].pop("source"), "no 'source'")
refused("label too long", lambda d: first_diagram(d)["items"][0].update(title="An extremely long label " * 6), "too long")
refused("unknown recipe", lambda d: first_diagram(d).update(recipe="pie"), "unknown recipe")
refused("lesson without a drawing", lambda d: d["lessons"][0].update(blocks=[{"type": "text", "text": "x"}]), "has no diagram")
refused("quiz answer out of range", lambda d: d["quiz"][0].update(answer=9), "'answer'")
try:
    draw("c", {"recipe": "custom", "title": "t", "desc": "d", "height": 200, "boxes": [{"x": 10, "y": 10, "w": 100, "h": 50, "title": "a"}],
               "arrows": [{"points": [[120, 20], [300, 150]]}]})
    check("slanted custom arrow", False, "it drew")
except DiagramError as e:
    check("slanted custom arrow", "slanted" in str(e), str(e))

french = copy.deepcopy(example)
french["ui"] = {"yes": "oui", "no": "non"}
fr_page, fr_course = build(french, shell)
fr_texts = {e.get("text") for s in fr_course.scenes.values() if "decision" in s.slug
            for e in json.loads(s.to_excalidraw())["elements"]}
check("decision arrows use the ui yes/no words", {"oui", "non"} <= fr_texts and not {"yes", "no"} & fr_texts,
      str(sorted(t for t in fr_texts if t)[:12]))
check("english decision arrows unchanged", ">yes<" in page and ">no<" in page)

evil = copy.deepcopy(example)
evil["lead"] = '<script>alert(1)</script> [x](javascript:alert(1))'
out = build(evil, shell)[0]
check("markup in content is escaped", "<script>alert(1)" not in out and 'href="javascript:' not in out)

print(f"\n{len(failed)} failed" if failed else "\nall passed")
sys.exit(1 if failed else 0)
