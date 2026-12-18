"""Cut an AI-generated asset sheet (grid of characters/icons on a plain background) into transparent PNGs.

python cut_sheets.py <sheet.jpg|png> <cols> <rows> <name1,name2,...> <outDir> [--tol 20] [--inset 30]
  --tol: colour distance treated as background (per channel). 20 suits characters; use ~6 for sheets with white
         paper objects, which are close to an off-white background and would otherwise get holes.
  --inset: pixels trimmed from each cell edge (drops slivers of neighbouring cells' shadows).
  --whole: treat the image as one asset (cols/rows ignored; names = the single output name); keeps only the
           largest connected shape (removes stray bits an upscaler may add).
Writes <outDir>/<name>.png (cropped to content) and <outDir>/preview.png on a dark checker to inspect edges.
Background removal = flood fill from the cell border over near-background pixels, then a 1.2 px soft edge. Soft
shadows stay opaque: put the parts on a stage of the same background colour so they blend.
"""
import os, sys
from collections import deque
try:
    from PIL import Image, ImageFilter, ImageChops, ImageDraw
except ImportError:
    sys.exit("cut_sheets: missing Pillow. Install: pip install pillow")

args = sys.argv[1:]
def opt(n, d):
    return type(d)(args[args.index(n) + 1]) if n in args else d
if len(args) < 5 and "--whole" not in args: sys.exit(__doc__)
pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--tol", "--inset"))]
whole = "--whole" in args
src, cols, rows, names, out = (pos[0], 1, 1, pos[1].split(","), pos[2]) if whole else (pos[0], int(pos[1]), int(pos[2]), pos[3].split(","), pos[4])
TOL, INSET = opt("--tol", 20), opt("--inset", 30 if not whole else 0)
if not whole and len(names) != cols * rows: sys.exit(f"cut_sheets: {cols}x{rows} grid needs {cols*rows} names, got {len(names)}: {names}")
if not os.path.exists(src): sys.exit(f"cut_sheets: not found: {src}")
os.makedirs(out, exist_ok=True)

def mask(img, tol):
    w, h = img.size; px = img.load()
    border = [px[x, 0] for x in range(0, w, 8)] + [px[x, h - 1] for x in range(0, w, 8)] + [px[0, y] for y in range(0, h, 8)] + [px[w - 1, y] for y in range(0, h, 8)]
    bg = tuple(sorted(c[i] for c in border)[len(border) // 2] for i in range(3))
    near = lambda c: abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2]) <= tol * 3
    seen = bytearray(w * h); m = Image.new("L", (w, h), 255); mp = m.load()
    q = deque([(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)])
    while q:
        x, y = q.popleft(); i = y * w + x
        if seen[i]: continue
        seen[i] = 1
        if not near(px[x, y]): continue
        mp[x, y] = 0
        if x > 0: q.append((x - 1, y))
        if x < w - 1: q.append((x + 1, y))
        if y > 0: q.append((x, y - 1))
        if y < h - 1: q.append((x, y + 1))
    return m.filter(ImageFilter.GaussianBlur(1.2))

def largest_only(rgba):
    a = rgba.getchannel("A").point(lambda v: 255 if v > 24 else 0); w, h = a.size; ap = a.load(); seen = set(); best = []
    for sy in range(0, h, 6):
        for sx in range(0, w, 6):
            if ap[sx, sy] == 255 and (sx, sy) not in seen:
                comp, q = [], deque([(sx, sy)]); seen.add((sx, sy))
                while q:
                    x, y = q.popleft(); comp.append((x, y))
                    for nx, ny in ((x + 6, y), (x - 6, y), (x, y + 6), (x, y - 6)):
                        if 0 <= nx < w and 0 <= ny < h and ap[nx, ny] == 255 and (nx, ny) not in seen: seen.add((nx, ny)); q.append((nx, ny))
                if len(comp) > len(best): best = comp
    keep = Image.new("L", (w, h), 0); d = ImageDraw.Draw(keep)
    for x, y in best: d.rectangle((x - 4, y - 4, x + 4, y + 4), fill=255)
    rgba.putalpha(ImageChops.multiply(rgba.getchannel("A"), keep.filter(ImageFilter.MaxFilter(9))))
    return rgba

img = Image.open(src).convert("RGB"); W, H = img.size; parts = []
for k, name in enumerate(names):
    c, r = k % cols, k // cols
    cell = img.crop((int(c * W / cols) + INSET, int(r * H / rows) + INSET, int((c + 1) * W / cols) - INSET, int((r + 1) * H / rows) - INSET))
    rgba = cell.copy(); rgba.putalpha(mask(cell, TOL))
    if whole: rgba = largest_only(rgba)
    bb = rgba.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if bb: rgba = rgba.crop((max(0, bb[0] - 12), max(0, bb[1] - 12), min(rgba.width, bb[2] + 12), min(rgba.height, bb[3] + 12)))
    rgba.save(os.path.join(out, f"{name}.png")); parts.append(rgba); print(f"{name}: {rgba.size[0]}x{rgba.size[1]}")
cell = 220; pc = min(6, len(parts)); prev = Image.new("RGB", (pc * cell, ((len(parts) + pc - 1) // pc) * cell), (60, 60, 70))
for i, p in enumerate(parts):
    t = p.copy(); t.thumbnail((cell - 20, cell - 20)); prev.paste(t, ((i % pc) * cell + (cell - t.width) // 2, (i // pc) * cell + (cell - t.height) // 2), t)
prev.save(os.path.join(out, "preview.png")); print(f"preview: {os.path.join(out, 'preview.png')} (check for holes and slivers)")
