"""Hand-drawn diagrams: one description gives an inline SVG and an editable .excalidraw file.

Every recipe computes its own layout, so a course author supplies labels only. Seeds come from
the diagram name, so a rebuild gives the same drawing. Needs: python3 (stdlib only).
"""
import json
import math
import random
from html import escape

# name: Excalidraw hex fill. The page maps the same names to CSS variables.
FILLS = {
    "white": "#ffffff", "gray": "#e9ecef", "blue": "#a5d8ff", "green": "#b2f2bb",
    "yellow": "#ffec99", "red": "#ffc9c9", "violet": "#d0bfff",
}
INK = "#1e1e1e"
CHAR = 0.54  # average glyph width of the hand font, as a share of the font size

# Icons on a 24 x 24 grid: ("l", points) open line, ("p", points) closed shape, ("c", cx, cy, r) circle.
ICONS = {
    "person": [("c", 12, 8, 4), ("l", [(4, 21), (5, 16), (9, 14), (15, 14), (19, 16), (20, 21)])],
    "search": [("c", 10, 10, 6.5), ("l", [(15, 15), (21, 21)])],
    "robot": [("p", [(4, 8), (20, 8), (20, 20), (4, 20)]), ("l", [(12, 8), (12, 4)]), ("c", 12, 3, 1.2),
              ("c", 9, 13, 1.3), ("c", 15, 13, 1.3), ("l", [(9, 17), (15, 17)])],
    "page": [("p", [(5, 3), (15, 3), (19, 7), (19, 21), (5, 21)]), ("l", [(8, 11), (16, 11)]), ("l", [(8, 15), (16, 15)])],
    "link": [("l", [(9, 15), (15, 9)]), ("l", [(11, 7), (15, 3), (21, 9), (17, 13)]), ("l", [(7, 11), (3, 15), (9, 21), (13, 17)])],
    "star": [("p", [(12, 3), (14.6, 9), (21, 9.6), (16.2, 14), (17.6, 20.5), (12, 17), (6.4, 20.5), (7.8, 14), (3, 9.6), (9.4, 9)])],
    "pin": [("p", [(12, 22), (6, 13), (5, 9), (7, 5), (12, 3), (17, 5), (19, 9), (18, 13)]), ("c", 12, 9.5, 2.5)],
    "chart": [("l", [(3, 4), (3, 20), (21, 20)]), ("p", [(6, 13), (9, 13), (9, 20), (6, 20)]),
              ("p", [(11.5, 9), (14.5, 9), (14.5, 20), (11.5, 20)]), ("p", [(17, 5), (20, 5), (20, 20), (17, 20)])],
    "calendar": [("p", [(4, 5), (20, 5), (20, 21), (4, 21)]), ("l", [(4, 10), (20, 10)]), ("l", [(9, 3), (9, 7)]), ("l", [(15, 3), (15, 7)])],
    "check": [("l", [(4, 13), (9, 18), (20, 6)])],
    "cross": [("l", [(6, 6), (18, 18)]), ("l", [(18, 6), (6, 18)])],
    "megaphone": [("p", [(3, 10), (8, 10), (19, 4), (19, 18), (8, 14), (3, 14)]), ("l", [(7, 14), (9, 21), (12, 20)])],
    "bulb": [("c", 12, 9, 6.5), ("l", [(9, 18), (15, 18)]), ("l", [(10, 21), (14, 21)])],
    "flag": [("l", [(5, 22), (5, 3)]), ("p", [(5, 4), (19, 4), (15.5, 8.5), (19, 13), (5, 13)])],
    "warning": [("p", [(12, 3), (22, 20), (2, 20)]), ("l", [(12, 9), (12, 14)]), ("c", 12, 17, 0.7)],
    "target": [("c", 12, 12, 9), ("c", 12, 12, 5), ("c", 12, 12, 1.2)],
    "send": [("p", [(3, 11), (21, 3), (14, 21), (11, 13)]), ("l", [(11, 13), (21, 3)])],
    "loop": [("l", [(19, 8), (16, 5), (12, 4), (7, 5.5), (4.5, 9), (4, 13), (6, 17), (9, 19.5), (13, 20), (17, 18), (19.5, 15)]),
             ("l", [(20, 3), (19.5, 8.5), (14, 8)])],
    "terminal": [("p", [(3, 4), (21, 4), (21, 20), (3, 20)]), ("l", [(7, 9), (11, 12), (7, 15)]), ("l", [(13, 16), (17, 16)])],
    "lock": [("p", [(5, 11), (19, 11), (19, 21), (5, 21)]), ("l", [(8, 11), (8, 6), (12, 3), (16, 6), (16, 11)]), ("c", 12, 16, 1.3)],
    "database": [("p", [(4, 6), (8, 3.5), (16, 3.5), (20, 6), (16, 8.5), (8, 8.5)]),
                 ("l", [(4, 6), (4, 18), (8, 20.5), (16, 20.5), (20, 18), (20, 6)]), ("l", [(4, 12), (8, 14.5), (16, 14.5), (20, 12)])],
    "gear": [("c", 12, 12, 3.5), ("p", [(10, 2), (14, 2), (15, 6), (19, 5), (21, 9), (18, 12), (21, 15), (19, 19), (15, 18),
                                        (14, 22), (10, 22), (9, 18), (5, 19), (3, 15), (6, 12), (3, 9), (5, 5), (9, 6)])],
    "money": [("c", 12, 12, 9), ("l", [(15, 8.5), (10, 8.5), (9, 10.5), (10, 12), (14, 12), (15, 13.5), (14, 15.5), (9, 15.5)]),
              ("l", [(12, 6), (12, 18)])],
    "clock": [("c", 12, 12, 9), ("l", [(12, 7), (12, 12), (16, 14)])],
}


class DiagramError(Exception):
    pass


def icon_svg(name, size=24, cls="ico"):
    """A small hand-drawn icon for HTML. It takes the surrounding text colour."""
    if name not in ICONS:
        raise DiagramError(f"unknown icon '{name}'. Choose one of: {', '.join(sorted(ICONS))}")
    parts = []
    for prim in ICONS[name]:
        if prim[0] == "c":
            parts.append(f'<circle cx="{prim[1]}" cy="{prim[2]}" r="{prim[3]}"/>')
        else:
            pts = " ".join(f"{x},{y}" for x, y in prim[1])
            tag = "polygon" if prim[0] == "p" else "polyline"
            parts.append(f'<{tag} points="{pts}"/>')
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{"".join(parts)}</svg>')


def wrap(text, size, width):
    """Words per row for this width, or None when one word cannot fit."""
    limit = max(int(width / (size * CHAR)), 1)
    rows, cur = [], ""
    for word in str(text).split():
        cand = f"{cur} {word}".strip()
        if len(cand) <= limit:
            cur = cand
        else:
            if cur:
                rows.append(cur)
            cur = word
    if cur:
        rows.append(cur)
    return None if any(len(r) > limit for r in rows) else rows


def fit(lines, width, height, size, sub):
    """(text, size, weight) rows that fit the area, shrinking a little before giving up."""
    for shrink in range(5):
        rows = []
        for i, line in enumerate(lines):
            s = max((size if i == 0 else sub) - shrink, 12)
            wrapped = wrap(line, s, width)
            if wrapped is None:
                break
            rows += [(r, s, 700 if i == 0 else 500) for r in wrapped]
        else:
            if sum(s * 1.35 for _, s, _ in rows) <= height:
                return rows
    raise DiagramError(f"label too long for its box: {lines}. Shorten it to about "
                       f"{int(width / (sub * CHAR))} characters per row and {max(int(height / (sub * 1.35)), 1)} rows.")


class Scene:
    def __init__(self, slug, width, height, title, desc):
        self.slug, self.w, self.h, self.title, self.desc = slug, width, height, title, desc
        self.rng = random.Random(sum(ord(c) * (i + 1) for i, c in enumerate(slug)))
        self.svg, self.ex, self.n = [], [], 0
        self.boxes, self.arrows, self.loose = [], [], []

    # ---------- low level ----------
    def _j(self, amp):
        return self.rng.uniform(-amp, amp)

    def _seg(self, a, b, amp):
        (x1, y1), (x2, y2) = a, b
        c1 = (x1 + (x2 - x1) / 3 + self._j(amp), y1 + (y2 - y1) / 3 + self._j(amp))
        c2 = (x1 + 2 * (x2 - x1) / 3 + self._j(amp), y1 + 2 * (y2 - y1) / 3 + self._j(amp))
        return f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {x2:.1f} {y2:.1f}"

    def _rounded(self, pts, radius, closed, amp):
        """Path through pts with rounded corners and a little wobble."""
        def toward(p, q, d):
            length = math.dist(p, q) or 1
            t = min(d / length, 0.5)
            return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

        def wob(p):
            return (p[0] + self._j(amp * 0.6), p[1] + self._j(amp * 0.6))

        n = len(pts)
        if closed:
            start = wob(toward(pts[0], pts[1], radius))
            d, cur = [f"M{start[0]:.1f} {start[1]:.1f}"], start
            for i in range(1, n + 1):
                v, nxt = pts[i % n], pts[(i + 1) % n]
                a, b = wob(toward(v, pts[(i - 1) % n], radius)), wob(toward(v, nxt, radius))
                d.append(self._seg(cur, a, amp))
                d.append(f"Q{v[0]:.1f} {v[1]:.1f} {b[0]:.1f} {b[1]:.1f}")
                cur = b
            return "".join(d)
        cur = wob(pts[0])
        d = [f"M{cur[0]:.1f} {cur[1]:.1f}"]
        for i in range(1, n - 1):
            v = pts[i]
            a, b = wob(toward(v, pts[i - 1], radius)), wob(toward(v, pts[i + 1], radius))
            d.append(self._seg(cur, a, amp))
            d.append(f"Q{v[0]:.1f} {v[1]:.1f} {b[0]:.1f} {b[1]:.1f}")
            cur = b
        d.append(self._seg(cur, wob(pts[-1]), amp))
        return "".join(d)

    def _stroke(self, d, color="ink", width=1.7, dashed=False, opacity=1):
        dash = "stroke-dasharray:7 6;" if dashed else ""
        self.svg.append(f'<path d="{d}" style="fill:none;stroke:var(--s-{color});stroke-width:{width};{dash}'
                        f'stroke-linecap:round;stroke-linejoin:round;opacity:{opacity}"/>')

    def _el(self, kind, x, y, w, h, **extra):
        self.n += 1
        el = {
            "id": f"{self.slug}-{self.n}", "type": kind, "x": round(x, 1), "y": round(y, 1),
            "width": round(w, 1), "height": round(h, 1), "angle": 0, "strokeColor": INK,
            "backgroundColor": "transparent", "fillStyle": "solid", "strokeWidth": 2, "strokeStyle": "solid",
            "roughness": 1, "opacity": 100, "groupIds": [], "frameId": None, "roundness": None,
            "seed": self.rng.randint(1, 2 ** 31), "version": 1, "versionNonce": self.rng.randint(1, 2 ** 31),
            "isDeleted": False, "boundElements": [], "updated": 1, "link": None, "locked": False,
        }
        el.update(extra)
        self.ex.append(el)

    # ---------- primitives ----------
    def text(self, x, y, text, size=16, anchor="middle", weight=500, color="ink", group=None):
        """y is the vertical centre of the line."""
        width = len(text) * size * CHAR
        left = {"middle": x - width / 2, "start": x, "end": x - width}[anchor]
        if group is None:
            self.loose.append((left, width, text))
        self.svg.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="central" '
                        f'style="font-family:var(--hand);font-size:{size}px;font-weight:{weight};fill:var(--t-{color})">'
                        f'{escape(text)}</text>')
        align = {"middle": "center", "start": "left", "end": "right"}[anchor]
        self._el("text", left, y - size * 0.625, width, size * 1.25, text=text, originalText=text, fontSize=size,
                 fontFamily=1, textAlign=align, verticalAlign="middle", containerId=None, lineHeight=1.25,
                 groupIds=[group] if group else [])

    def para(self, x, y, text, width, size=16, anchor="middle", weight=500, color="ink", rows_max=3):
        rows = wrap(text, size, width)
        if rows is None or len(rows) > rows_max:
            raise DiagramError(f"text too long here: '{text}'. Keep it under about "
                               f"{int(width / (size * CHAR)) * rows_max} characters.")
        for i, row in enumerate(rows):
            self.text(x, y + i * size * 1.4, row, size, anchor, weight, color)

    def icon(self, name, x, y, size=26, color="ink", group=None):
        if name not in ICONS:
            raise DiagramError(f"unknown icon '{name}'. Choose one of: {', '.join(sorted(ICONS))}")
        k = size / 24
        groups = [group] if group else []
        for prim in ICONS[name]:
            if prim[0] == "c":
                _, cx, cy, r = prim
                px, py, pr = x + cx * k, y + cy * k, r * k
                self.svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{pr:.1f}" '
                                f'style="fill:none;stroke:var(--s-{color});stroke-width:1.6"/>')
                self._el("ellipse", px - pr, py - pr, pr * 2, pr * 2, strokeWidth=1, groupIds=groups)
            else:
                pts = [(x + a * k, y + b * k) for a, b in prim[1]]
                if prim[0] == "p":
                    pts = pts + [pts[0]]
                d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}" + "".join(self._seg(pts[i - 1], pts[i], 0.7) for i in range(1, len(pts)))
                self._stroke(d, color, 1.6)
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                self._el("line", pts[0][0], pts[0][1], max(xs) - min(xs), max(ys) - min(ys), strokeWidth=1,
                         points=[[round(a - pts[0][0], 1), round(b - pts[0][1], 1)] for a, b in pts],
                         startBinding=None, endBinding=None, startArrowhead=None, endArrowhead=None,
                         lastCommittedPoint=None, groupIds=groups)

    def box(self, x, y, w, h, lines=(), color="white", shape="rect", icon=None, dashed=False, size=17, sub=14, layer=False):
        if color not in FILLS:
            raise DiagramError(f"unknown color '{color}'. Choose one of: {', '.join(FILLS)}")
        self.boxes.append((x, y, w, h, layer))
        group = f"{self.slug}-g{self.n}"
        if shape == "ellipse":
            cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
            ring = [(cx + rx * math.cos(t / 20 * math.tau), cy + ry * math.sin(t / 20 * math.tau)) for t in range(20)]

            def outline(amp):
                return self._rounded(ring, 18, True, amp)
        else:
            corners = ([(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)] if shape == "diamond"
                       else [(x, y), (x + w, y), (x + w, y + h), (x, y + h)])

            def outline(amp):
                return self._rounded(corners, 12 if shape == "diamond" else 14, True, amp)
        self.svg.append(f'<g data-box="{x:.1f} {y:.1f} {w:.1f} {h:.1f}">')
        self.svg.append(f'<path d="{outline(0.4)}" style="fill:var(--f-{color});stroke:none"/>')
        self._stroke(outline(1.6), "ink", 1.6, dashed)
        if not dashed:
            self._stroke(outline(1.8), "ink", 0.9, False, 0.55)
        kind = {"rect": "rectangle"}.get(shape, shape)
        self._el(kind, x, y, w, h, backgroundColor=FILLS[color], groupIds=[group],
                 strokeStyle="dashed" if dashed else "solid", roundness={"type": 3 if shape == "rect" else 2})
        lines = [str(t) for t in lines if t]
        side_icon = icon and shape == "rect" and w >= 200
        area_w = {"rect": w - 18, "ellipse": w * 0.74, "diamond": w * 0.6}[shape] - (40 if side_icon else 0)
        area_h = {"rect": h - 8, "ellipse": h * 0.8, "diamond": h * 0.62}[shape] - (32 if icon and not side_icon else 0)
        rows = fit(lines, area_w, area_h, size, sub) if lines else []
        total = sum(s * 1.35 for _, s, _ in rows)
        top = y + h / 2 - total / 2
        tx = x + w / 2
        if icon:
            if side_icon:
                self.icon(icon, x + 14, y + h / 2 - 14, 28, group=group)
                tx = x + (w + 40) / 2
            else:
                self.icon(icon, x + w / 2 - 13, top - 15, 26, group=group)
                top += 15
        for label, s, wt in rows:
            self.text(tx, top + s * 0.675, label, s, "middle", wt, "ink", group)
            top += s * 1.35
        self.svg.append("</g>")

    def arrow(self, pts, dashed=False, color="ink"):
        self.arrows.append(pts)
        self._stroke(self._rounded(pts, 12, False, 1.1), color, 1.8, dashed)
        (px, py), (ex, ey) = pts[-2], pts[-1]
        ang = math.atan2(ey - py, ex - px)
        for side in (-1, 1):
            a = ang + math.pi - side * 0.48
            self._stroke(self._rounded([(ex + 12 * math.cos(a), ey + 12 * math.sin(a)), (ex, ey)], 0, False, 0.5), color, 1.8)
        x0, y0 = pts[0]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self._el("arrow", x0, y0, max(xs) - min(xs), max(ys) - min(ys),
                 points=[[a - x0, b - y0] for a, b in pts], startBinding=None, endBinding=None,
                 startArrowhead=None, endArrowhead="arrow", lastCommittedPoint=None,
                 strokeStyle="dashed" if dashed else "solid", elbowed=False)

    def line(self, pts):
        self._stroke(self._rounded(pts, 0, False, 1.2), "ink", 1.8)
        x0, y0 = pts[0]
        self._el("line", x0, y0, abs(pts[-1][0] - x0), abs(pts[-1][1] - y0),
                 points=[[a - x0, b - y0] for a, b in pts], startBinding=None, endBinding=None,
                 startArrowhead=None, endArrowhead=None, lastCommittedPoint=None)

    # ---------- checks and output ----------
    def check(self):
        """Geometry faults that would make the drawing look broken."""
        faults = []
        for x, y, w, h, _ in self.boxes:
            if x < 0 or y < 0 or x + w > self.w or y + h > self.h:
                faults.append(f"box at {x:.0f},{y:.0f} leaves the {self.w}x{self.h} canvas")
        for i, a in enumerate(self.boxes):
            for b in self.boxes[i + 1:]:
                if not (a[4] or b[4]) and a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]:
                    faults.append(f"boxes overlap at {a[0]:.0f},{a[1]:.0f} and {b[0]:.0f},{b[1]:.0f}")
        for pts in self.arrows:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if abs(x1 - x2) > 0.5 and abs(y1 - y2) > 0.5:
                    faults.append(f"slanted arrow {x1:.0f},{y1:.0f} to {x2:.0f},{y2:.0f}: use right angles")
                for x, y, w, h, _ in self.boxes:
                    if min(x1, x2) < x + w - 3 and max(x1, x2) > x + 3 and min(y1, y2) < y + h - 3 and max(y1, y2) > y + 3:
                        faults.append(f"arrow {x1:.0f},{y1:.0f} to {x2:.0f},{y2:.0f} runs through the box at {x:.0f},{y:.0f}")
        for left, width, text in self.loose:
            if left < -2 or left + width > self.w + 2:
                faults.append(f"text leaves the canvas: '{text}'")
        return faults

    def to_svg(self):
        return (f'<svg id="{self.slug}" viewBox="0 0 {self.w} {self.h:.0f}" role="img" '
                f'aria-labelledby="{self.slug}-title {self.slug}-desc">'
                f'<title id="{self.slug}-title">{escape(self.title)}</title><desc id="{self.slug}-desc">{escape(self.desc)}</desc>'
                f'{"".join(self.svg)}</svg>')

    def to_excalidraw(self):
        return json.dumps({
            "type": "excalidraw", "version": 2, "source": "mini-course",
            "elements": self.ex, "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {},
        }, indent=1, ensure_ascii=False)


# ======================= recipes =======================

def _need(spec, key):
    if key not in spec or spec[key] in (None, "", []):
        raise DiagramError(f"missing '{key}'")
    return spec[key]


def _list(spec, key, low, high):
    value = _need(spec, key)
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise DiagramError(f"'{key}' needs {low} to {high} entries")
    return value


def _lines(node):
    if "lines" in node:
        return node["lines"]
    return [_need(node, "title"), node.get("text", "")]


def _node(s, x, y, w, h, node, color="white", **kw):
    s.box(x, y, w, h, _lines(node), node.get("color", color), icon=node.get("icon"), dashed=node.get("dashed", False), **kw)


def _scene(slug, spec, width, height):
    return Scene(slug, width, height, _need(spec, "title"), _need(spec, "desc"))


def steps(slug, spec):
    items = _list(spec, "items", 2, 8)
    cols = len(items) if len(items) <= 4 else math.ceil(len(items) / 2)
    gap, h = 44, 112
    w = min((848 - gap * (cols - 1)) / cols, 250)
    left = (880 - (w * cols + gap * (cols - 1))) / 2
    s = _scene(slug, spec, 880, 152 if len(items) <= 4 else 314)
    colors = ["blue", "yellow", "green", "violet"]
    spots = []
    for i, item in enumerate(items):
        col = i if i < cols else cols - 1 - (i - cols)  # the second row runs back to the left
        spots.append((left + col * (w + gap), 20 if i < cols else 182))
        _node(s, spots[i][0], spots[i][1], w, h, item, colors[i % 4], size=17, sub=14)
    for (x1, y1), (x2, y2) in zip(spots, spots[1:]):
        if y1 != y2:
            s.arrow([(x1 + w / 2, y1 + h), (x2 + w / 2, y2)])
        elif x2 > x1:
            s.arrow([(x1 + w, y1 + h / 2), (x2, y2 + h / 2)])
        else:
            s.arrow([(x1, y1 + h / 2), (x2 + w, y2 + h / 2)])
    return s


def doors(slug, spec):
    lanes = _list(spec, "lanes", 2, 2)
    start, end = _need(spec, "start"), _need(spec, "end")
    s = _scene(slug, spec, 880, 380)
    s.box(16, 144, 168, 96, _lines(start), start.get("color", "yellow"))
    if start.get("icon"):
        s.icon(start["icon"], 86, 104, 30)
    for lane, y, color in zip(lanes, (32, 262), ("blue", "violet")):
        _node(s, 260, y, 190, 90, _need(lane, "first"), lane.get("color", color), size=16, sub=13)
        _node(s, 510, y, 170, 90, _need(lane, "second"), "white", size=16, sub=13)
        s.arrow([(450, y + 45), (510, y + 45)])
    s.box(722, 144, 142, 96, _lines(end), end.get("color", "green"))
    s.arrow([(60, 144), (60, 77), (260, 77)])
    s.arrow([(100, 240), (100, 307), (260, 307)])
    s.arrow([(680, 77), (793, 77), (793, 144)])
    s.arrow([(680, 307), (793, 307), (793, 240)])
    for lane, y, color in zip(lanes, (160, 208), ("blue", "violet")):
        if lane.get("caption"):
            tint = lane.get("color", color)
            s.para(450, y, lane["caption"], 500, 18, weight=700, rows_max=1,
                   color=tint if tint in ("red", "blue", "violet", "green") else "ink")
    return s


def source_map(slug, spec):
    rows = _list(spec, "rows", 2, 6)
    source = _need(spec, "source")
    height = len(rows) * 86 - 14
    s = _scene(slug, spec, 900, 46 + height + 20)
    for x, head in zip((96, 420, 765), _list(spec, "headers", 3, 3)):
        s.para(x, 22, head, 210, 17, weight=700, rows_max=1)
    _node(s, 16, 46, 160, height, source, "yellow", size=18, sub=15)
    colors = ["blue", "green", "violet", "red", "gray", "yellow"]
    for i, row in enumerate(rows):
        y = 46 + i * 86
        dashed = row.get("dashed", False)
        mid, right = dict(_need(row, "middle")), dict(_need(row, "right"))
        mid["dashed"] = right["dashed"] = dashed
        _node(s, 250, y, 340, 72, mid, "white", size=17, sub=14)
        _node(s, 650, y, 232, 72, right, colors[i], size=17, sub=14)
        s.arrow([(176, y + 36), (250, y + 36)], dashed)
        s.arrow([(590, y + 36), (650, y + 36)], dashed)
    return s


def layers(slug, spec):
    items = _list(spec, "layers", 2, 4)  # listed from the top layer down
    n = len(items)
    s = _scene(slug, spec, 880, 26 + n * 128 + (26 if spec.get("footnote") else 0))
    colors = ["red", "yellow", "green", "blue"] if n < 4 else ["red", "yellow", "blue", "green"]
    for i, item in enumerate(items):
        w = 336 + (704 - 336) * i / (n - 1)
        s.box((880 - w) / 2, 26 + i * 128, w, 104,
              [_need(item, "title"), item.get("text", ""), item.get("status", "")],
              item.get("color", colors[i]), size=21, sub=15)
    if spec.get("callout"):
        s.para(112, 52, spec["callout"], 150, 18, weight=700, color="red", rows_max=2)
        s.arrow([(192, 64), (262, 64)], color="red")
        s.icon("flag", 624, 40, 40, "red")
    if spec.get("footnote"):
        s.para(440, 26 + n * 128 - 4, spec["footnote"], 780, 15, rows_max=1)
    return s


def bars(slug, spec):
    rows = _list(spec, "rows", 2, 7)
    s = _scene(slug, spec, 880, 24 + len(rows) * 70 + (30 if spec.get("footnote") else 4))
    for i, row in enumerate(rows):
        y = 24 + i * 70
        label, value, top = _need(row, "label"), row.get("value"), row.get("max")
        if not isinstance(value, (int, float)) or not isinstance(top, (int, float)) or top <= 0 or not 0 <= value <= top:
            raise DiagramError(f"bar '{label}' needs numbers with 0 <= value <= max")
        size = 18 if len(label) * 18 * CHAR <= 290 else 15
        s.para(300, y + 24, label, 292, size, "end", 700, rows_max=1)
        s.box(320, y, 420, 48, [], "gray", dashed=True, layer=True)
        if value:
            s.box(320, y, max(420 * value / top, 14), 48, [], row.get("color", "green"), layer=True)
        else:
            s.icon("cross", 332, y + 11, 26, "red")
        s.para(758, y + 24, row.get("text", f"{value:g} of {top:g}"), 118, 18, "start", 700, rows_max=1)
    if spec.get("footnote"):
        s.para(440, 24 + len(rows) * 70 + 8, spec["footnote"], 820, 15, rows_max=1)
    return s


def columns(slug, spec):
    groups = _list(spec, "groups", 1, 2)
    s = _scene(slug, spec, 880, 322)
    span = 360 if len(groups) == 2 else 760
    for g, group in enumerate(groups):
        left = 40 + g * 440 if len(groups) == 2 else 60
        data = _list(group, "bars", 2, 6 if len(groups) == 2 else 10)
        s.para(left + span / 2, 20, _need(group, "title"), span, 19, weight=700, rows_max=1)
        values = [b.get("value") for b in data]
        if any(not isinstance(v, (int, float)) or v < 0 for v in values) or max(values) <= 0:
            raise DiagramError("every column needs a value of 0 or more, and one above 0")
        slot = (span - 20) / len(data)
        width = min(70, slot * 0.66)
        for i, (bar, v) in enumerate(zip(data, values)):
            height = max(190 * v / max(values), 8)
            x = left + 10 + i * slot + (slot - width) / 2
            s.box(x, 270 - height, width, height, [], group.get("color", "green" if g == 0 else "blue"), layer=True)
            s.para(x + width / 2, 270 - height - 16, str(bar.get("text", f"{v:g}")), slot + 8, 17, weight=700, rows_max=1)
            s.para(x + width / 2, 294, _need(bar, "label"), slot + 4, 14, rows_max=2)
        s.line([(left + 4, 270), (left + span - 4, 270)])
    return s


def decision(slug, spec):
    questions = _list(spec, "questions", 2, 4)
    final_y = 104 + len(questions) * 140
    s = _scene(slug, spec, 880, final_y + 78)
    say = {"yes": "yes", "no": "no", **spec.get("labels", {})}  # shown words; 'pass' stays yes/no
    s.box(200, 12, 200, 56, [spec.get("start", "New idea")], "yellow", shape="ellipse", size=19)
    s.arrow([(300, 68), (300, 100)])
    for i, q in enumerate(questions):
        y = 100 + i * 140
        go = q.get("pass", "yes")
        if go not in ("yes", "no"):
            raise DiagramError("'pass' is 'yes' or 'no'")
        stop = "no" if go == "yes" else "yes"
        exit_node = _need(q, "exit")
        s.box(166, y, 268, 108, [_need(q, "ask")], "white", shape="diamond", size=17)
        good = exit_node.get("good", False)
        s.box(560, y + 18, 300, 72, _lines(exit_node), "green" if good else "gray", icon="check" if good else "cross")
        s.arrow([(434, y + 54), (560, y + 54)])
        s.text(496, y + 38, say[stop], 16, weight=700, color="green" if stop == "yes" else "red")
        end_y = y + 140 if i < len(questions) - 1 else final_y
        s.arrow([(300, y + 108), (300, end_y)])
        s.text(330, y + 122, say[go], 15, weight=700, color="green" if go == "yes" else "red")
    s.box(166, final_y, 268, 66, _lines(_need(spec, "final")), spec["final"].get("color", "violet"))
    if spec.get("aside"):
        s.para(16, 136, spec["aside"], 138, 15, "start", rows_max=5)
    return s


def merge(slug, spec):
    inputs = _list(spec, "inputs", 2, 4)
    hub, result = _need(spec, "hub"), _need(spec, "result")
    n = len(inputs)
    mid = 70 + (n - 1) * 55
    hub_top = max(mid - 70, 8)
    height = max(30 + n * 110 + 4, hub_top + 140 + (74 if spec.get("footnote") else 20))
    s = _scene(slug, spec, 880, height)
    colors = ["blue", "green", "yellow", "violet"]
    for i, item in enumerate(inputs):
        _node(s, 16, 30 + i * 110, 238, 80, item, colors[i], size=16, sub=14)
    s.box(356, hub_top, 218, 140, _lines(hub), hub.get("color", "white"), size=19, sub=17)
    s.box(664, hub_top, 200, 140, _lines(result), result.get("color", "violet"), size=19, sub=16)
    for i in range(n):
        cy, ay = 70 + i * 110, hub_top + 140 * (i + 1) / (n + 1)
        if abs(cy - ay) < 6:
            s.arrow([(254, ay), (356, ay)])
        else:
            rank = int(abs(i - (n - 1) / 2) - (0.5 if n % 2 == 0 else 1))  # 0 is nearest the middle
            vx = 292 + 26 * max(rank, 0)
            s.arrow([(254, cy), (vx, cy), (vx, ay), (356, ay)])
    s.arrow([(574, hub_top + 70), (664, hub_top + 70)])
    if spec.get("footnote"):
        s.para(520, hub_top + 170, spec["footnote"], 280, 16, weight=700, color="red", rows_max=2)
    return s


def fan(slug, spec):
    items = _list(spec, "items", 2, 5)
    source, result = _need(spec, "source"), _need(spec, "result")
    n = len(items)
    height = max(20 + n * 100 - 16, 184)
    mid = 20 + ((n - 1) * 100 + 64) / 2
    top = mid - ((n - 1) * 100 + 64) / 2
    s = _scene(slug, spec, 880, max(height, mid + 92))
    s.box(16, mid - 50, 200, 100, _lines(source), source.get("color", "yellow"), icon=source.get("icon"))
    colors = ["blue", "green", "yellow", "violet", "red"]
    for i, item in enumerate(items):
        _node(s, 356, top + i * 100, 240, 64, item, colors[i], size=16, sub=13)
    s.box(694, mid - 66, 170, 132, _lines(result), result.get("color", "green"), size=19, sub=15)
    for i in range(n):
        cy = top + i * 100 + 32
        sy, ry = mid - 50 + 100 * (i + 1) / (n + 1), mid - 66 + 132 * (i + 1) / (n + 1)
        depth = min(i, n - 1 - i)  # 0 is the outermost branch
        if n % 2 and i == n // 2:
            s.arrow([(216, mid), (356, mid)])
            s.arrow([(596, mid), (694, mid)])
        else:
            vx, wx = 270 + 28 * depth, 662 - 26 * depth
            s.arrow([(216, sy), (vx, sy), (vx, cy), (356, cy)])
            s.arrow([(596, cy), (wx, cy), (wx, ry), (694, ry)])
    return s


# slot: (side, x, y, width). Steps run clockwise from the top.
_LOOP = {
    3: [("T", 330, 14, 220), ("R", 620, 300, 244), ("L", 16, 300, 244)],
    4: [("T", 330, 14, 220), ("R", 620, 200, 244), ("B", 330, 386, 220), ("L", 16, 200, 244)],
    5: [("T", 330, 14, 220), ("R", 620, 128, 244), ("R", 620, 316, 244), ("L", 16, 316, 244), ("L", 16, 128, 244)],
    6: [("T", 330, 14, 220), ("R", 620, 108, 244), ("R", 620, 292, 244), ("B", 330, 386, 220), ("L", 16, 292, 244), ("L", 16, 108, 244)],
}


def loop(slug, spec):
    items = _list(spec, "steps", 3, 6)
    slots = _LOOP[len(items)]
    h = 72
    s = _scene(slug, spec, 880, max(y for _, _, y, _ in slots) + h + 14)
    colors = ["blue", "yellow", "green", "violet", "blue", "red"]
    for i, (item, (_, x, y, w)) in enumerate(zip(items, slots)):
        _node(s, x, y, w, h, item, colors[i], size=17, sub=14)
    for i, (sa, ax, ay, aw) in enumerate(slots):
        sb, bx, by, bw = slots[(i + 1) % len(slots)]
        acx, acy, bcx, bcy = ax + aw / 2, ay + h / 2, bx + bw / 2, by + h / 2
        if sa == "T":
            s.arrow([(ax + aw, acy), (bcx, acy), (bcx, by)])
        elif sa == "R" and sb == "R":
            s.arrow([(acx, ay + h), (bcx, by)])
        elif sa == "R" and sb == "B":
            s.arrow([(acx, ay + h), (acx, bcy), (bx + bw, bcy)])
        elif sa == "R":
            s.arrow([(ax, acy), (bx + bw, bcy)])
        elif sa == "B":
            s.arrow([(ax, acy), (bcx, acy), (bcx, by + h)])
        elif sb == "L":
            s.arrow([(acx, ay), (bcx, by + h)])
        else:
            s.arrow([(acx, ay), (acx, bcy), (bx, bcy)])
    center = _need(spec, "center")
    cy = (14 + max(y for _, _, y, _ in slots) + h) / 2
    s.box(322, cy - 59, 236, 118, _lines(center), center.get("color", "white"), shape="ellipse", size=20, sub=17)
    return s


def custom(slug, spec):
    """Escape hatch: place boxes, arrows and text by hand."""
    s = _scene(slug, spec, spec.get("width", 880), _need(spec, "height"))
    for b in _need(spec, "boxes"):
        s.box(b["x"], b["y"], b["w"], b["h"], _lines(b), b.get("color", "white"), b.get("shape", "rect"),
              b.get("icon"), b.get("dashed", False))
    for a in spec.get("arrows", []):
        s.arrow([tuple(p) for p in a["points"]], a.get("dashed", False))
    for t in spec.get("texts", []):
        s.text(t["x"], t["y"], t["text"], t.get("size", 16), t.get("anchor", "middle"), t.get("weight", 500))
    return s


RECIPES = {"steps": steps, "doors": doors, "map": source_map, "layers": layers, "bars": bars, "columns": columns,
           "decision": decision, "merge": merge, "fan": fan, "loop": loop, "custom": custom}


def draw(slug, spec):
    kind = spec.get("recipe")
    if kind not in RECIPES:
        raise DiagramError(f"unknown recipe '{kind}'. Choose one of: {', '.join(RECIPES)}")
    scene = RECIPES[kind](slug, spec)
    faults = scene.check()
    if faults:
        raise DiagramError("; ".join(faults[:4]))
    return scene
