#!/usr/bin/env python3
"""
booklens v4 board. Generates an Excalidraw synthesis map for a finished book from the first
`**In short:**` line of each chapter, one card per chapter, four cards per row, arrows left to
right within a row.

The board draws only from the chapter files. If a book has no `**In short:**` lines yet there
is nothing to draw and `generate_board` returns None; it never pads the map with invented
cards. Called by finish.py; can also run alone:

  python board.py "<book folder>" [--title "..."] [--author "..."]
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vault import chapter_files, read, require_shelf_book, write  # noqa: E402

TEMPLATE = """---
excalidraw-plugin: raw
tags:
  - excalidraw
  - book
---

%%
# Excalidraw Data

## Text Elements

## Drawing
```json
{payload}
```
%%
"""

PALETTE = [
    ("#1971c2", "#a5d8ff"),
    ("#2f9e44", "#b2f2bb"),
    ("#e8590c", "#ffd8a8"),
    ("#6741d9", "#d0bfff"),
    ("#f08c00", "#ffec99"),
]
CARD_W, CARD_H, GAP_X, GAP_Y, START_X, START_Y, PER_ROW = 300, 170, 40, 40, 60, 150, 4
MAX_CARDS = 12


def _base(el_id, kind, x, y, w, h, seed, **extra):
    el = {
        "id": el_id, "type": kind, "x": x, "y": y, "width": w, "height": h, "angle": 0,
        "strokeColor": "#1e1e1e", "backgroundColor": "transparent", "fillStyle": "solid",
        "strokeWidth": 1, "strokeStyle": "solid", "roughness": 1, "opacity": 100,
        "groupIds": [], "frameId": None, "roundness": None, "seed": seed, "version": 1,
        "versionNonce": seed + 1, "isDeleted": False, "boundElements": None, "updated": 1,
        "link": None, "locked": False,
    }
    el.update(extra)
    return el


def _text(el_id, x, y, w, h, seed, text, size, color="#1e1e1e", container=None, auto=True):
    return _base(el_id, "text", x, y, w, h, seed, strokeColor=color, text=text,
                 originalText=text, fontSize=size, fontFamily=2, textAlign="left",
                 verticalAlign="top", containerId=container, lineHeight=1.25, autoResize=auto)


def _wrap(s, width=34, max_lines=5):
    lines, cur = [], []
    for w in s.split():
        cur.append(w)
        if len(" ".join(cur)) > width:
            lines.append(" ".join(cur))
            cur = []
    if cur:
        lines.append(" ".join(cur))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;") + " …"
    return "\n".join(lines)


def chapter_points(book_dir):
    points = []
    for f in chapter_files(book_dir):
        text = read(os.path.join(book_dir, f))
        shorts = re.findall(r"\*\*In short:\*\*\s*([^\n]+)", text)
        if not shorts:
            continue
        title = None
        for line in text.splitlines():
            if line.startswith("# "):
                title = re.sub(r"^#\s+(?:\d+\s*[—.\-:]\s*)?", "", line).strip()
                break
        points.append((title or f[3:-3].replace("-", " ").title(), shorts[0].strip(), f[:-3]))
    return points[:MAX_CARDS]


def generate_board(book_dir, vault_dir, title=None, author=None):
    """Write `<vault>/Excalidraw/<title> — Synthesis Map.excalidraw.md`. Returns the file name,
    or None when the book has no `**In short:**` lines to draw from."""
    title = title or os.path.basename(os.path.abspath(book_dir))
    author = author or ""
    points = chapter_points(book_dir)
    if not points:
        return None

    elements = [
        _text("title", 60, 40, 900, 40, 1001, "%s — Synthesis Map" % title, 28),
        _text("subtitle", 60, 85, 900, 25, 1003,
              ("%s · " % author if author else "") + "one card per chapter, from each chapter's In short line",
              16, color="#495057"),
    ]
    for idx, (p_title, p_desc, slug) in enumerate(points):
        row, col = divmod(idx, PER_ROW)
        x = START_X + col * (CARD_W + GAP_X)
        y = START_Y + row * (CARD_H + GAP_Y)
        stroke, fill = PALETTE[idx % len(PALETTE)]
        rect_id, text_id = "rect_%d" % idx, "text_%d" % idx
        elements.append(_base(rect_id, "rectangle", x, y, CARD_W, CARD_H, 2000 + idx * 2,
                              strokeColor=stroke, backgroundColor=fill, strokeWidth=2,
                              groupIds=["grp_%d" % idx], roundness={"type": 3},
                              boundElements=[{"type": "text", "id": text_id}],
                              link="[[%s]]" % slug))
        card = "%s\n\n%s" % (p_title, _wrap(p_desc))
        t = _text(text_id, x + 15, y + 15, CARD_W - 30, CARD_H - 30, 3000 + idx * 2, card, 14,
                  container=rect_id, auto=False)
        t["groupIds"] = ["grp_%d" % idx]
        elements.append(t)
        if col > 0:
            x1 = x - GAP_X
            elements.append(_base("arrow_%d" % idx, "arrow", x1, y + CARD_H / 2, GAP_X, 0,
                                  4000 + idx * 2, strokeColor="#495057", strokeWidth=2,
                                  roundness={"type": 2}, points=[[0, 0], [GAP_X, 0]],
                                  lastCommittedPoint=None,
                                  startBinding={"elementId": "rect_%d" % (idx - 1), "focus": 0, "gap": 1},
                                  endBinding={"elementId": rect_id, "focus": 0, "gap": 1},
                                  startArrowhead=None, endArrowhead="arrow"))

    payload = {
        "type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
        "elements": elements,
        "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"},
        "files": {},
    }
    exc_dir = os.path.join(vault_dir, "Excalidraw")
    os.makedirs(exc_dir, exist_ok=True)
    name = "%s — Synthesis Map.excalidraw.md" % title
    write(os.path.join(exc_dir, name), TEMPLATE.format(payload=json.dumps(payload, indent=2)))
    return name


def main():
    ap = argparse.ArgumentParser(description="booklens v4 board")
    ap.add_argument("book")
    ap.add_argument("--title")
    ap.add_argument("--author")
    a = ap.parse_args()
    vault = require_shelf_book(a.book)
    name = generate_board(a.book, vault, a.title, a.author)
    print("BOARD " + (name if name else "nothing to draw: no **In short:** lines yet"))
    return 0 if name else 1


if __name__ == "__main__":
    sys.exit(main())
