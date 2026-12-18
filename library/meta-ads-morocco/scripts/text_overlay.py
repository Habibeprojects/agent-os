#!/usr/bin/env python3
"""
Put ad text on an image with correct Arabic shaping, inside Meta's safe zones.

Why this exists: image models garble Arabic and often French. So the model makes
a text-free background and THIS script draws every word. Arabic letters are joined
and ordered right-to-left properly (Pillow's raqm engine if present, otherwise
arabic-reshaper + python-bidi). If neither can shape Arabic it stops instead of
drawing broken letters.

  python3 text_overlay.py --bg product.jpg --size 4x5 --out ad_4x5.png \
      --headline "بشرة مرطبة من أول استعمال" --sub "سيروم طبيعي 100 مل" \
      --cta "اطلب دابا" --badge "199 درهم"
  python3 text_overlay.py --size 9x16 --placement reels --transparent --out cap1.png --headline "..."

Sizes: 1x1 (1080x1080), 4x5 (1080x1350), 9x16 (1080x1920).
Writes <out>.json next to the image with text boxes, safe area and contrast
ratios; creative_qa.py reads it.
Needs: python3 -m pip install pillow arabic-reshaper python-bidi (or the skill's .venv, made by install.sh)
Fonts: --font / --font-bold, or drop .ttf files in the skill's fonts/ folder
(Cairo or Tajawal from Google Fonts are good free choices), else system fonts.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

def _use_skill_venv():
    """Pillow may live in the skill's own .venv (install.sh makes it): run again with that Python."""
    venv = Path(__file__).resolve().parent.parent / ".venv"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if py.exists() and Path(sys.prefix).resolve() != venv.resolve():
        import subprocess
        sys.exit(subprocess.call([str(py), *sys.argv]))


try:
    from PIL import Image, ImageDraw, ImageFont, features
except ImportError:
    _use_skill_venv()
    sys.exit("error: Pillow is required: python3 -m pip install pillow arabic-reshaper python-bidi (or run install.sh)")

SIZES = {"1x1": (1080, 1080), "4x5": (1080, 1350), "9x16": (1080, 1920)}
# fractions of the canvas that must stay free of text: (top, bottom, sides)
SAFE = {
    ("9x16", "reels"): (0.14, 0.35, 0.06),
    ("9x16", "stories"): (0.14, 0.20, 0.06),
    ("4x5", "feed"): (0.06, 0.06, 0.06),
    ("1x1", "feed"): (0.06, 0.06, 0.06),
}
ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
SKILL_DIR = Path(__file__).resolve().parent.parent
FONT_DIRS = [SKILL_DIR / "fonts", Path.home() / "Library" / "Fonts", Path("C:/Windows/Fonts"),
             Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts"), Path("/usr/share/fonts")]
BOLD_NAMES = ["Cairo-Bold.ttf", "Tajawal-Bold.ttf", "NotoSansArabic-Bold.ttf", "NotoKufiArabic-Bold.ttf",
              "segoeuib.ttf", "tahomabd.ttf", "arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"]
REG_NAMES = ["Cairo-Regular.ttf", "Tajawal-Regular.ttf", "NotoSansArabic-Regular.ttf", "NotoNaskhArabic-Regular.ttf",
             "segoeui.ttf", "tahoma.ttf", "arial.ttf", "Arial Unicode.ttf", "Arial.ttf", "DejaVuSans.ttf"]


def find_font(names):
    for d in FONT_DIRS:
        if not d.exists():
            continue
        for n in names:
            if (d / n).exists():
                return str(d / n)
        if d == SKILL_DIR / "fonts" or d == Path("/usr/share/fonts"):
            for n in names:
                hit = next(d.rglob(n), None)
                if hit:
                    return str(hit)
    return None


def has_glyph(font, ch):
    try:
        return bytes(font.getmask(ch)) != bytes(font.getmask("\uFFFE"))
    except Exception:
        return False


class Shaper:
    def __init__(self, engine):
        self.raqm = features.check("raqm")
        self.reshaper = None
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            self.reshaper = (arabic_reshaper, get_display)
        except ImportError:
            pass
        if engine == "raqm" and not self.raqm:
            sys.exit("error: --engine raqm requested but this Pillow build has no raqm support")
        if engine == "reshaper" and not self.reshaper:
            sys.exit("error: --engine reshaper needs: pip install arabic-reshaper python-bidi")
        self.engine = engine if engine != "auto" else ("raqm" if self.raqm else "reshaper" if self.reshaper else None)

    def prepare(self, text):
        """Return (string_to_draw, draw_kwargs)."""
        if not ARABIC.search(text):
            return text, {}
        if self.engine == "raqm":
            return text, {"direction": "rtl", "language": "ar"}
        if self.engine == "reshaper":
            rs, disp = self.reshaper
            return disp(rs.reshape(text)), {}
        sys.exit("error: this text contains Arabic but no shaping engine is available. "
                 "Run: pip install arabic-reshaper python-bidi   (refusing to draw broken letters)")


def load_font(path, size, engine):
    layout = ImageFont.Layout.RAQM if engine == "raqm" else ImageFont.Layout.BASIC
    return ImageFont.truetype(path, size, layout_engine=layout)


def wrap(text, font, max_w, shaper):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            trial = (cur + " " + w).strip()
            s, kw = shaper.prepare(trial)
            if font.getlength(s, **kw) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def measure(font, shaper, line):
    s, kw = shaper.prepare(line)
    return font.getlength(s, **kw)


def fit(text, font_path, start, min_size, max_w, max_lines, shaper):
    """Largest font size (stepping down from start) at which text fits max_w in max_lines."""
    size = start
    while True:
        font = load_font(font_path, size, shaper.engine)
        lines = wrap(text, font, max_w, shaper)
        widest = max(measure(font, shaper, ln) for ln in lines)
        if (len(lines) <= max_lines and widest <= max_w) or size - 4 < min_size:
            return font, lines
        size -= 4


def hex_rgba(h, alpha=255):
    h = h.lstrip("#")
    if len(h) == 8:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4, 6))
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def luminance(rgb):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(c1, c2):
    a, b = sorted((luminance(c1), luminance(c2)), reverse=True)
    return round((a + 0.05) / (b + 0.05), 2)


def cover(img, size, focus):
    W, H = size
    r = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
    x = (img.width - W) // 2
    y = {"top": 0, "center": (img.height - H) // 2, "bottom": img.height - H}[focus]
    return img.crop((x, y, x + W, y + H))


def scrim(size, edge_to_text_end, fade, color, from_top):
    """Band that is solid behind the text block and fades out over `fade` px.
    from_top: band covers y=0..edge_to_text_end then fades. Otherwise it covers
    y=H-edge_to_text_end..H and fades upward."""
    W, H = size
    solid = max(0, min(edge_to_text_end, H))
    total = min(H, solid + fade)
    r, g, b, a = color
    ramp = [a] * solid + [int(a * (1 - (i + 1) / fade)) for i in range(total - solid)]
    if not from_top:
        ramp = ramp[::-1]
    col = Image.new("L", (1, total))
    col.putdata(ramp)
    band = Image.new("RGBA", size, (0, 0, 0, 0))
    band.paste(Image.new("RGBA", (W, total), (r, g, b, 255)), (0, 0 if from_top else H - total), col.resize((W, total)))
    return band


def line_height(font, text):
    """Line advance from the font SIZE, not its metrics: display fonts such as Cairo carry
    very tall ascent/descent values that would push lines far apart."""
    return round(font.size * (1.5 if ARABIC.search(text) else 1.2))


def draw_lines(draw, lines, font, shaper, box_x, box_w, y, color):
    boxes = []
    for ln in lines:
        s, kw = shaper.prepare(ln)
        w = font.getlength(s, **kw)
        x = box_x + (box_w - w) / 2
        l, t, r, btm = draw.textbbox((x, y), s, font=font, anchor="ls", **kw)
        asc_gap = round(font.size * (1.05 if ARABIC.search(ln) else 0.92))   # baseline below line top
        draw.text((x, y + asc_gap), s, font=font, fill=color, anchor="ls", **kw)
        l, t, r, btm = draw.textbbox((x, y + asc_gap), s, font=font, anchor="ls", **kw)
        boxes.append([round(l), round(t), round(r), round(btm)])
        y += line_height(font, ln)
    return y, boxes


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bg", help="background image (text-free). Omit for a solid colour or with --transparent")
    p.add_argument("--bg-color", default="#F4EFE6")
    p.add_argument("--size", choices=SIZES, default="4x5")
    p.add_argument("--placement", choices=["feed", "reels", "stories"], help="default: feed for 1x1/4x5, reels for 9x16")
    p.add_argument("--focus", choices=["top", "center", "bottom"], default="center", help="which part of the photo to keep when cropping")
    p.add_argument("--headline"); p.add_argument("--sub"); p.add_argument("--cta"); p.add_argument("--badge")
    p.add_argument("--position", choices=["top", "bottom"], default="top", help="where headline + sub go")
    p.add_argument("--theme", choices=["dark", "light"], default="dark", help="dark = dark scrim, white text")
    p.add_argument("--accent", default="#B5121B", help="colour of the CTA pill and badge")
    p.add_argument("--font"); p.add_argument("--font-bold")
    p.add_argument("--engine", choices=["auto", "raqm", "reshaper"], default="auto")
    p.add_argument("--transparent", action="store_true", help="RGBA overlay only (for video captions)")
    p.add_argument("--scrim", choices=["auto", "off"], default="auto", help="off = no gradient band (use on designed, already-dark backgrounds)")
    p.add_argument("--headline-size", type=int, default=92, help="largest headline size tried; it shrinks to fit")
    p.add_argument("--headline-lines", type=int, default=3)
    p.add_argument("--sub-size", type=int, default=48)
    p.add_argument("--cta-size", type=int, default=52)
    p.add_argument("--out", required=True)
    a = p.parse_args()

    if not any([a.headline, a.sub, a.cta, a.badge]):
        sys.exit("error: nothing to draw; give at least one of --headline --sub --cta --badge")
    W, H = SIZES[a.size]
    placement = a.placement or ("reels" if a.size == "9x16" else "feed")
    if (a.size, placement) not in SAFE:
        sys.exit(f"error: placement '{placement}' does not apply to size {a.size}")
    st, sb, ss = SAFE[(a.size, placement)]
    safe = [round(W * ss), round(H * st), round(W * (1 - ss)), round(H * (1 - sb))]
    sx, sy, ex, ey = safe
    sw = ex - sx

    shaper = Shaper(a.engine)
    bold = a.font_bold or a.font or find_font(BOLD_NAMES)
    reg = a.font or find_font(REG_NAMES) or bold
    if not bold:
        sys.exit("error: no usable font found. Pass --font path/to/font.ttf or put a .ttf in the skill's fonts/ folder")
    all_text = " ".join(t for t in [a.headline, a.sub, a.cta, a.badge] if t)
    if ARABIC.search(all_text):
        probe = ImageFont.truetype(bold, 40)
        if not has_glyph(probe, "ع"):
            sys.exit(f"error: font {bold} has no Arabic letters. Use --font with an Arabic font "
                     "(Cairo, Tajawal, Noto Sans Arabic, Tahoma, Segoe UI).")

    if a.transparent:
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    elif a.bg:
        if not os.path.exists(a.bg):
            sys.exit(f"error: background {a.bg} not found")
        base = cover(Image.open(a.bg).convert("RGBA"), (W, H), a.focus)
    else:
        base = Image.new("RGBA", (W, H), hex_rgba(a.bg_color))

    dark = a.theme == "dark"
    text_col = (255, 255, 255, 255) if dark else (20, 20, 20, 255)
    sub_col = (232, 232, 226, 255) if dark else (60, 60, 60, 255)
    scrim_col = (0, 0, 0, 185) if dark else (255, 255, 255, 215)
    accent = hex_rgba(a.accent)
    on_accent = (255, 255, 255, 255) if luminance(accent) < 0.45 else (20, 20, 20, 255)

    # measure everything first
    hfont = hlines = sfont = slines = None
    block_h = 0
    if a.headline:
        hfont, hlines = fit(a.headline, bold, a.headline_size, 40, sw, a.headline_lines, shaper)
        block_h += sum(line_height(hfont, ln) for ln in hlines)
    if a.sub:
        sfont, slines = fit(a.sub, reg, a.sub_size, 28, sw, 3, shaper)
        block_h += 18 + sum(line_height(sfont, ln) for ln in slines)
    cta_h = 0
    if a.cta:
        cfont, clines = fit(a.cta, bold, a.cta_size, 30, sw - 120, 1, shaper)
        cta_h = round(cfont.size * 1.2) + 52

    text_at_top = a.position == "top"
    block_y = sy + 10 if text_at_top else ey - block_h - (cta_h + 30 if a.cta else 0) - 10
    fade = 160
    if a.scrim == "off":
        pass
    elif block_h:
        if text_at_top:
            base.alpha_composite(scrim((W, H), block_y + block_h + 20, fade, scrim_col, True))
            if a.cta and not a.transparent:
                base.alpha_composite(scrim((W, H), H - (ey - cta_h - 30), fade, scrim_col, False))
        else:
            base.alpha_composite(scrim((W, H), H - (block_y - 20), fade, scrim_col, False))
    elif a.cta and not a.transparent:
        base.alpha_composite(scrim((W, H), H - (ey - cta_h - 30), fade, scrim_col, False))

    sample = base.convert("RGB")
    draw = ImageDraw.Draw(base)
    report = {"size": a.size, "pixels": [W, H], "placement": placement, "safe_area": safe,
              "engine": shaper.engine, "font_bold": bold, "font_regular": reg, "elements": []}

    def record(role, text, boxes, fg, bg_boxes=None):
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
        if bg_boxes is None:
            region = sample.crop((max(0, x0), max(0, y0), min(W, x1), min(H, y1))).resize((1, 1), Image.BOX)
            bg = region.getpixel((0, 0))
        else:
            bg = bg_boxes
        inside = x0 >= sx and x1 <= ex and y0 >= sy and y1 <= ey
        report["elements"].append({"role": role, "text": text, "box": [x0, y0, x1, y1],
                                   "inside_safe_area": inside,
                                   "contrast_ratio": None if a.transparent and bg_boxes is None else contrast(fg, bg)})

    y = block_y
    if a.headline:
        y, boxes = draw_lines(draw, hlines, hfont, shaper, sx, sw, y, text_col)
        record("headline", a.headline, boxes, text_col)
    if a.sub:
        y += 18
        y, boxes = draw_lines(draw, slines, sfont, shaper, sx, sw, y, sub_col)
        record("sub", a.sub, boxes, text_col)

    if a.cta:
        st, kw = shaper.prepare(clines[0])
        tw = cfont.getlength(st, **kw)
        ph = cta_h
        pw = tw + 120
        px = sx + (sw - pw) / 2
        py = ey - ph - 6
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=ph / 2, fill=accent)
        base_y = py + ph / 2 + cfont.size * (0.30 if ARABIC.search(clines[0]) else 0.34)
        draw.text((px + 60, base_y), st, font=cfont, fill=on_accent, anchor="ls", **kw)
        record("cta", a.cta, [[round(px), round(py), round(px + pw), round(py + ph)]], on_accent, accent)

    if a.badge:
        bfont, blines = fit(a.badge, bold, 56, 32, 420, 2, shaper)
        widths = [measure(bfont, shaper, ln) for ln in blines]
        lh = max(line_height(bfont, ln) for ln in blines)
        bw = max(widths) + 70
        bh = len(blines) * lh + 36
        bx = ex - bw
        by = (block_y + block_h + 40) if text_at_top else sy + 10
        draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=28, fill=accent)
        ty = by + 18
        for ln, wln in zip(blines, widths):
            st, kw = shaper.prepare(ln)
            asc_gap = round(bfont.size * (1.05 if ARABIC.search(ln) else 0.92))
            draw.text((bx + (bw - wln) / 2, ty + asc_gap), st, font=bfont, fill=on_accent, anchor="ls", **kw)
            ty += lh
        record("badge", a.badge, [[round(bx), round(by), round(bx + bw), round(by + bh)]], on_accent, accent)

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.transparent or out.suffix.lower() == ".png":
        base.save(out)
    else:
        base.convert("RGB").save(out, quality=92)
    problems = [e["role"] for e in report["elements"] if not e["inside_safe_area"]]
    low = [e["role"] for e in report["elements"] if e["contrast_ratio"] is not None and e["contrast_ratio"] < 4.5]
    report["problems"] = ([f"outside safe area: {problems}"] if problems else []) + \
                         ([f"contrast under 4.5:1: {low}"] if low else [])
    Path(str(out) + ".json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"saved {out} ({W}x{H}, {placement}, engine={shaper.engine})")
    for pr in report["problems"]:
        print(f"  ! {pr}")


if __name__ == "__main__":
    main()
