#!/usr/bin/env python3
"""
Draws the text-free-of-claims background for concept A1: a phone showing a tour page,
and the booking request that lands in the owner's chat. Everything is drawn by code
(no image model), with illustrative content only: "VOTRE AGENCE" is a placeholder,
not a real client. Headline, sub line and button are added later by text_overlay.py.

  python3 service_mock_example.py --size 4x5 --state 2 --out bg_4x5.png
state: 0 = page only, 1 = finger on the button, 2 = request arrived
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SKILL = Path(__file__).resolve().parents[1]


def pick(*names):
    """First font that exists: the skill's fonts/ folder, then macOS, Windows, Linux."""
    for n in names:
        for d in (SKILL / "fonts", Path.home() / "Library" / "Fonts", Path("C:/Windows/Fonts"),
                  Path("/System/Library/Fonts/Supplemental"), Path("/usr/share/fonts/truetype/dejavu")):
            if (d / n).exists():
                return str(d / n)
    raise SystemExit("No font found. Put Cairo-Bold/SemiBold/Regular.ttf in the skill's fonts/ folder.")


BOLD = pick("Cairo-Bold.ttf", "segoeuib.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf")
SEMI = pick("Cairo-SemiBold.ttf", "seguisb.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf")
REG = pick("Cairo-Regular.ttf", "segoeui.ttf", "Arial.ttf", "DejaVuSans.ttf")
SS = 2  # supersampling for smooth edges

BG_TOP, BG_BOT = (14, 46, 43), (9, 30, 34)
TERRA, GREEN, INK, MUTED = (196, 84, 36), (27, 150, 78), (22, 28, 32), (110, 118, 124)


def F(path, px):
    return ImageFont.truetype(path, int(px * SS))


def rr(d, box, r, **kw):
    d.rounded_rectangle([int(v * SS) for v in box], radius=int(r * SS), **kw)


def text(d, xy, s, font, fill, anchor="ls"):
    d.text((int(xy[0] * SS), int(xy[1] * SS)), s, font=font, fill=fill, anchor=anchor)


def draw(size, state):
    W, H = {"4x5": (1080, 1350), "9x16": (1080, 1920)}[size]
    im = Image.new("RGB", (W * SS, H * SS))
    px = im.load()
    for y in range(H * SS):                       # vertical gradient
        t = y / (H * SS)
        c = tuple(round(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        for x in range(W * SS):
            px[x, y] = c
    d = ImageDraw.Draw(im, "RGBA")

    # layout: where the mock sits (below the headline zone, above the button zone)
    if size == "4x5":
        ph_x, ph_y, ph_w, ph_h = 96, 516, 372, 596
        bub = (520, 640, 992, 868)
    else:
        ph_x, ph_y, ph_w, ph_h = 110, 708, 300, 410
        bub = (462, 770, 986, 986)
    k = ph_w / 372                                 # scale of phone contents

    # soft shadow under the phone
    for i in range(10):
        rr(d, (ph_x - 6 + i, ph_y + 10 + i, ph_x + ph_w + 6 - i, ph_y + ph_h + 22 - i), 50 * k, fill=(0, 0, 0, 14))

    # phone
    rr(d, (ph_x, ph_y, ph_x + ph_w, ph_y + ph_h), 46 * k, fill=(8, 10, 12))
    sx0, sy0, sx1, sy1 = ph_x + 11 * k, ph_y + 11 * k, ph_x + ph_w - 11 * k, ph_y + ph_h - 11 * k
    rr(d, (sx0, sy0, sx1, sy1), 36 * k, fill=(250, 249, 246))
    rr(d, (ph_x + ph_w / 2 - 44 * k, sy0 + 9 * k, ph_x + ph_w / 2 + 44 * k, sy0 + 27 * k), 9 * k, fill=(8, 10, 12))

    pad = 22 * k
    cx0, cx1 = sx0 + pad, sx1 - pad
    y = sy0 + 46 * k
    # site bar
    d.ellipse([int(cx0 * SS), int(y * SS), int((cx0 + 24 * k) * SS), int((y + 24 * k) * SS)], fill=TERRA)
    text(d, (cx0 + 34 * k, y + 19 * k), "VOTRE AGENCE", F(BOLD, 16 * k), INK)
    y += 40 * k
    # hero picture: sky, sun, two ridges
    hero_h = (150 if size == "4x5" else 96) * k
    hx0, hy0, hx1, hy1 = cx0, y, cx1, y + hero_h
    hero = Image.new("RGB", (int((hx1 - hx0) * SS), int(hero_h * SS)))
    hp = hero.load()
    for yy in range(hero.height):
        t = yy / hero.height
        col = (round(248 - 30 * t), round(196 - 40 * t), round(140 - 20 * t))
        for xx in range(hero.width):
            hp[xx, yy] = col
    hd = ImageDraw.Draw(hero)
    hw, hh = hero.size
    hd.ellipse([hw * 0.66, hh * 0.14, hw * 0.66 + hh * 0.34, hh * 0.48], fill=(255, 236, 190))
    hd.polygon([(0, hh), (0, hh * 0.62), (hw * 0.22, hh * 0.36), (hw * 0.45, hh * 0.66), (hw * 0.62, hh * 0.46), (hw, hh * 0.74), (hw, hh)], fill=(150, 92, 60))
    hd.polygon([(0, hh), (0, hh * 0.82), (hw * 0.30, hh * 0.66), (hw * 0.58, hh * 0.86), (hw * 0.80, hh * 0.70), (hw, hh * 0.84), (hw, hh)], fill=(64, 104, 78))
    mask = Image.new("L", hero.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, hw - 1, hh - 1], radius=int(16 * k * SS), fill=255)
    im.paste(hero, (int(hx0 * SS), int(hy0 * SS)), mask)
    y = hy1 + 34 * k
    text(d, (cx0, y), "Vallée de l'Ourika", F(BOLD, 25 * k), INK)
    y += 28 * k
    text(d, (cx0, y), "Journée complète, guide inclus", F(REG, 15.5 * k), MUTED)
    y += 22 * k
    # chips
    chip_f = F(SEMI, 15 * k)
    x = cx0
    for label in ("14 mars", "2 personnes"):
        w = chip_f.getlength(label) / SS + 26 * k
        rr(d, (x, y, x + w, y + 34 * k), 17 * k, outline=(200, 204, 208), width=int(1.6 * SS), fill=(255, 255, 255))
        text(d, (x + 13 * k, y + 23.5 * k), label, chip_f, INK)
        x += w + 10 * k
    y += 76 * k
    text(d, (cx0, y), "350 MAD", F(BOLD, 24 * k), INK)
    text(d, (cx0 + F(BOLD, 24 * k).getlength("350 MAD ") / SS + 4 * k, y), "/ personne", F(REG, 15.5 * k), MUTED)
    if size == "4x5":                              # two detail rows fill the page naturally
        for row in ("Transport aller-retour", "Départ 9h00, retour 17h00"):
            y += 30 * k
            d.ellipse([int(cx0 * SS), int((y - 11 * k) * SS), int((cx0 + 8 * k) * SS), int((y - 3 * k) * SS)], fill=TERRA)
            text(d, (cx0 + 18 * k, y), row, F(REG, 15 * k), (70, 78, 84))
    # button pinned near the bottom of the screen
    bh = 52 * k
    by0 = sy1 - pad - bh - 6 * k
    btn_col = (20, 122, 62) if state == 1 else GREEN
    rr(d, (cx0, by0, cx1, by0 + bh), bh / 2, fill=btn_col)
    bf = F(BOLD, 16.5 * k)
    label = "Réserver sur WhatsApp"
    lw = bf.getlength(label) / SS
    text(d, ((cx0 + cx1) / 2 - lw / 2, by0 + bh / 2 + 6 * k), label, bf, (255, 255, 255))
    btn_c = ((cx0 + cx1) / 2, by0 + bh / 2)

    if state == 1:                                 # tap rings
        for r_, a_ in ((46, 70), (66, 40), (86, 20)):
            r_ *= k
            d.ellipse([int((btn_c[0] + 70 * k - r_) * SS), int((btn_c[1] - r_) * SS), int((btn_c[0] + 70 * k + r_) * SS), int((btn_c[1] + r_) * SS)],
                      outline=(255, 255, 255, a_ + 90), width=int(3 * SS))
        d.ellipse([int((btn_c[0] + 58 * k) * SS), int((btn_c[1] - 12 * k) * SS), int((btn_c[0] + 82 * k) * SS), int((btn_c[1] + 12 * k) * SS)], fill=(255, 255, 255, 235))

    if state >= 2:
        bx0, by0b, bx1, by1b = bub
        # label above the bubble
        text(d, (bx0 + 4, by0b - 22), "SUR VOTRE TÉLÉPHONE", F(BOLD, 19), (158, 206, 190))
        rr(d, (bx0, by0b, bx1, by1b), 30, fill=(224, 250, 210))
        d.polygon([(int((bx0 + 2) * SS), int((by1b - 44) * SS)), (int((bx0 - 26) * SS), int((by1b - 6) * SS)), (int((bx0 + 40) * SS), int((by1b - 14) * SS))], fill=(224, 250, 210))
        ty = by0b + 54
        text(d, (bx0 + 30, ty), "Bonjour, je souhaite réserver :", F(REG, 25), (44, 62, 50))
        ty += 52
        text(d, (bx0 + 30, ty), "Vallée de l'Ourika", F(BOLD, 34), (18, 40, 28))
        ty += 46
        text(d, (bx0 + 30, ty), "14 mars · 2 personnes", F(SEMI, 27), (18, 40, 28))
        tf = F(REG, 18)
        text(d, (bx1 - 26 - tf.getlength("10:42") / SS, by1b - 20), "10:42", tf, (96, 128, 104))
        # arrow from the phone to the bubble
        ax0, ay = ph_x + ph_w + 10, (by0b + by1b) / 2 + 6
        ax1 = bx0 - 34
        d.line([int(ax0 * SS), int(ay * SS), int(ax1 * SS), int(ay * SS)], fill=TERRA, width=int(7 * SS))
        d.polygon([(int((ax1 + 22) * SS), int(ay * SS)), (int((ax1 - 4) * SS), int((ay - 17) * SS)), (int((ax1 - 4) * SS), int((ay + 17) * SS))], fill=TERRA)
        # note under the bubble
        nf = F(REG, 22)
        text(d, (bx0 + 4, by1b + 50), "Excursion, date et nombre de", nf, (214, 226, 220))
        text(d, (bx0 + 4, by1b + 82), "personnes : déjà dans le message.", nf, (214, 226, 220))

    return im.resize((W, H), Image.LANCZOS)


def draw_tall(state, y0=650):
    """9:16 layout: phone-sized details would be unreadable, so the same story is told
    with three large blocks stacked inside the Reels safe zone: tour card, button, message.
    y0 = top of the tour card (set it just under the headline block)."""
    W, H = 1080, 1920
    im = Image.new("RGB", (W * SS, H * SS))
    px = im.load()
    for y in range(H * SS):
        t = y / (H * SS)
        c = tuple(round(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        for x in range(W * SS):
            px[x, y] = c
    d = ImageDraw.Draw(im, "RGBA")
    x0, x1 = 90, 990
    # tour card
    cy0, cy1 = y0, y0 + 140
    rr(d, (x0, cy0, x1, cy1), 28, fill=(250, 249, 246))
    tw, th = 150, 100
    thumb = Image.new("RGB", (tw * SS, th * SS))
    tp = thumb.load()
    for yy in range(thumb.height):
        t = yy / thumb.height
        col = (round(248 - 30 * t), round(196 - 40 * t), round(140 - 20 * t))
        for xx in range(thumb.width):
            tp[xx, yy] = col
    td = ImageDraw.Draw(thumb)
    w_, h_ = thumb.size
    td.ellipse([w_ * 0.62, h_ * 0.12, w_ * 0.62 + h_ * 0.36, h_ * 0.48], fill=(255, 236, 190))
    td.polygon([(0, h_), (0, h_ * 0.6), (w_ * 0.25, h_ * 0.36), (w_ * 0.5, h_ * 0.66), (w_ * 0.68, h_ * 0.46), (w_, h_ * 0.74), (w_, h_)], fill=(150, 92, 60))
    td.polygon([(0, h_), (0, h_ * 0.82), (w_ * 0.3, h_ * 0.66), (w_ * 0.58, h_ * 0.86), (w_ * 0.8, h_ * 0.7), (w_, h_ * 0.84), (w_, h_)], fill=(64, 104, 78))
    m = Image.new("L", thumb.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=18 * SS, fill=255)
    im.paste(thumb, ((x0 + 20) * SS, (cy0 + 20) * SS), m)
    tx = x0 + 20 + tw + 26
    text(d, (tx, cy0 + 40), "VOTRE AGENCE", F(BOLD, 18), TERRA)
    text(d, (tx, cy0 + 82), "Vallée de l'Ourika", F(BOLD, 38), INK)
    text(d, (tx, cy0 + 118), "14 mars · 2 personnes · 350 MAD / pers.", F(SEMI, 24), (78, 86, 92))
    # button
    by0, by1 = y0 + 156, y0 + 230
    rr(d, (x0, by0, x1, by1), 37, fill=(20, 122, 62) if state == 1 else GREEN)
    bf = F(BOLD, 30)
    label = "Réserver sur WhatsApp"
    text(d, ((x0 + x1) / 2 - bf.getlength(label) / SS / 2, by0 + 48), label, bf, (255, 255, 255))
    if state == 1:
        cx, cyc = x1 - 150, (by0 + by1) / 2
        for r_, a_ in ((50, 170), (74, 110), (98, 60)):
            d.ellipse([int((cx - r_) * SS), int((cyc - r_) * SS), int((cx + r_) * SS), int((cyc + r_) * SS)], outline=(255, 255, 255, a_), width=int(4 * SS))
        d.ellipse([int((cx - 16) * SS), int((cyc - 16) * SS), int((cx + 16) * SS), int((cyc + 16) * SS)], fill=(255, 255, 255, 240))
    if state >= 2:
        ax = 150
        d.line([ax * SS, (y0 + 238) * SS, ax * SS, (y0 + 262) * SS], fill=TERRA, width=int(8 * SS))
        d.polygon([(ax * SS, (y0 + 280) * SS), ((ax - 18) * SS, (y0 + 258) * SS), ((ax + 18) * SS, (y0 + 258) * SS)], fill=TERRA)
        text(d, (ax + 36, y0 + 270), "SUR VOTRE TÉLÉPHONE", F(BOLD, 22), (158, 206, 190))
        my0, my1 = y0 + 290, y0 + 412
        rr(d, (x0, my0, x1, my1), 30, fill=(224, 250, 210))
        text(d, (x0 + 32, my0 + 46), "Bonjour, je souhaite réserver :", F(REG, 27), (44, 62, 50))
        text(d, (x0 + 32, my0 + 96), "Vallée de l'Ourika · 14 mars · 2 personnes", F(BOLD, 34), (18, 40, 28))
        tf = F(REG, 19)
        text(d, (x1 - 28 - tf.getlength("10:42") / SS, my0 + 44), "10:42", tf, (96, 128, 104))
    return im.resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--size", choices=["4x5", "9x16"], default="4x5")
    p.add_argument("--state", type=int, choices=[0, 1, 2], default=2)
    p.add_argument("--y0", type=int, default=650, help="9x16 only: top of the tour card")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    (draw_tall(a.state, a.y0) if a.size == "9x16" else draw(a.size, a.state)).save(a.out)
    print("saved", a.out)
