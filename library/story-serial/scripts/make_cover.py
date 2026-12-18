"""Put the title, the episode label and the call to action on the two cover pictures (start and end thumbnail).

Run:  python3 make_cover.py <episode.json>
Reads "covers" in episode.json and the art drawn from prompts/covers.json:
  covers/start.(jpeg|jpg|png)   covers/end.(jpeg|jpg|png)       the art, with NO text in it
Writes covers/start_final.png and covers/end_final.png (1080x1920), plus covers/*_small.jpg (what a profile grid
shows). build_edit.py picks the finals up: the start cover becomes the first frames of the film (the frame the
platform shows in the grid), the end cover replaces the plain end card. Upload start_final.png as the custom cover
too where the platform allows it.
Two layouts per cover ("layout"): "top" = title and label at the top (art with an empty top third);
"split" = label at the top, title at the bottom over clothes or a table (close-up art whose heads reach the top).
The page draws every letter, never the image model: titles from a model come out misspelled.
All text sits between y 240 and 1680, the part a 3:4 profile grid keeps of a 9:16 cover.
LOOK at the four files afterwards: no letter over a face, every word spelled right and readable at grid size.

Needs: Node 18+ with Playwright (cover_shot.mjs), ffmpeg on PATH (or FFMPEG set). A sandboxed agent shell usually
cannot start Chromium: run this in a normal terminal.
"""
import glob
import html
import json
import os
import re
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")
HERE = os.path.dirname(os.path.abspath(__file__))
INK = "12,6,14"

PAGE = """<!doctype html><html lang="{lang}" dir="{dir}"><meta charset="utf-8"><style>
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000}}
.art{{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover;object-position:{focus};filter:saturate(1.1) contrast(1.04)}}
.shade{{position:absolute;inset:0;background:{shade}}}
.block{{position:absolute;left:0;right:0;{block_pos};text-align:center}}
.title{{position:relative;display:inline-block;font-family:{tfont};font-weight:{tweight};font-size:{tsize}px;line-height:{tlh};
  white-space:nowrap;padding:0 30px;filter:drop-shadow(0 7px 0 #2b1203) drop-shadow(0 0 26px rgba(0,0,0,.85))}}
.title .edge{{position:absolute;left:30px;top:0;color:#3b1a05;-webkit-text-stroke:{stroke}px #3b1a05;z-index:0}}
.title .gold{{position:relative;z-index:1;background:linear-gradient(to bottom,#fff9cf 18%,#ffd95a 44%,#f0a81c 62%,#a65a0a 86%);
  -webkit-background-clip:text;background-clip:text;color:transparent}}
.label{{display:flex;align-items:center;justify-content:center;gap:30px;font-family:{xfont};font-weight:700;
  font-size:{lsize}px;color:#fff;text-shadow:0 4px 0 #1c0d05,0 0 18px rgba(0,0,0,.9);white-space:nowrap}}
.label:before,.label:after{{content:"";width:150px;height:5px;border-radius:3px;background:linear-gradient(90deg,#f7c43e,#fff3b0,#f7c43e);
  box-shadow:0 2px 6px rgba(0,0,0,.7)}}
.block .label{{margin-top:{gap}px}}
.label.alone{{position:absolute;left:0;right:0;top:{label_top}px}}
.cta{{position:absolute;left:60px;right:60px;top:{cta_y}px;text-align:center;font-family:{xfont};font-weight:700;font-size:{csize}px;
  line-height:1.35;color:#fff;text-shadow:0 4px 0 #1c0d05,0 0 20px rgba(0,0,0,.95)}}
.cta span{{display:inline-block;padding:14px 44px;border:4px solid #f7c43e;border-radius:60px;background:rgba(20,10,6,.6)}}
</style><img class="art" src="{art}"><div class="shade"></div>{label_alone}
<div class="block"><div class="title" id="t"><span class="edge">{title}</span><span class="gold">{title}</span></div>
{label_in}</div>{cta}
<script>window.fit=()=>{{const t=document.getElementById('t');let s={tsize};
while(t.getBoundingClientRect().width>960&&s>60){{s-=6;t.style.fontSize=s+'px';}}
const cWrap=document.querySelector('.cta'),cSpan=document.querySelector('.cta span');
let cs={csize};
if(cWrap&&cSpan){{
  while((cSpan.getBoundingClientRect().height>cs*2.15+36||cSpan.getBoundingClientRect().width>960)&&cs>34){{
    cs-=2;cWrap.style.fontSize=cs+'px';
  }}
  let cb=cSpan.getBoundingClientRect().bottom;
  if(cb>1660){{const curTop=parseFloat(getComputedStyle(cWrap).top)||1510;cWrap.style.top=Math.max(1200,curTop-(cb-1660))+'px';}}
}}
let top=1920,bottom=0;for(const e of document.querySelectorAll('.block,.label,.cta span')){{const b=e.getBoundingClientRect();
top=Math.min(top,b.top);bottom=Math.max(bottom,b.bottom);}}
return {{title_px:s,cta_px:cs,text_top:Math.round(top),text_bottom:Math.round(bottom)}};}};</script></html>
"""


def find(folder, stem):
    hits = [p for ext in ("jpeg", "jpg", "png") for p in glob.glob(os.path.join(folder, f"{stem}.{ext}"))]
    return hits[0] if hits else None


def build(root, which, C, S, card):
    art = find(os.path.join(root, "covers"), which)
    if not art:
        print(f"covers/{which}.(jpeg|png) is missing: draw it from prompts/covers.json first; skipped")
        return None
    spec = C.get(which, {})
    arabic = bool(re.search(r"[؀-ۿ]", S["title"]))
    # the first font the machine has wins; set covers.title_font / text_font to a font you have to change the look
    tfont = C.get("title_font") or ("'Diwan Thuluth','Aref Ruqaa','Amiri','Noto Naskh Arabic','Times New Roman',serif"
                                    if arabic else "'Playfair Display',Georgia,'Times New Roman',serif")
    xfont = C.get("text_font") or ("'Geeza Pro','Noto Naskh Arabic','Arial',sans-serif" if arabic
                                   else "'Helvetica Neue',Arial,sans-serif")
    label = spec.get("label", card.get("part", ""))
    split = spec.get("layout", "top") == "split"
    cta = "" if split else spec.get("cta", card.get("cta", "") if which == "end" else "")
    if split and spec.get("cta"):
        print(f"covers.{which}: the \"split\" layout has no room for a call to action; it was left out")
    opt = lambda key, default: spec.get(key, C.get(key, default))  # per cover first, then for both
    top = int(opt("title_top", 240))
    label_html = f'<div class="label{" alone" if split else ""}">{html.escape(label)}</div>' if label else ""
    if split:
        shade = (f"linear-gradient(to bottom,rgba({INK},.62) 0,rgba({INK},0) 560px),"
                 f"linear-gradient(to top,rgba({INK},.66) 0,rgba({INK},.34) 430px,rgba({INK},0) 800px)")
        block_pos = "bottom:255px"
    else:
        shade = f"linear-gradient(to bottom,rgba({INK},.74) 0,rgba({INK},.46) {top + 330}px,rgba({INK},0) {top + 640}px)"
        if cta:
            shade += f",linear-gradient(to top,rgba({INK},.70) 0,rgba({INK},.40) 420px,rgba({INK},0) 700px)"
        block_pos = f"top:{top}px"
    page = PAGE.format(
        lang="ar" if arabic else "en", dir="rtl" if arabic else "ltr", art=os.path.basename(art),
        focus=spec.get("focus", "50% 50%"), shade=shade, block_pos=block_pos,
        tfont=tfont, tweight=400 if arabic else 800, tlh=1.25 if arabic else 1.05,
        tsize=int(opt("title_size", 270 if split else 260)), stroke=int(opt("title_stroke", 16)),
        gap=-24 if arabic else 26, xfont=xfont, lsize=int(opt("label_size", 80)), label_top=int(opt("label_top", 262)),
        title=html.escape(S["title"]), label_in="" if split else label_html, label_alone=label_html if split else "",
        cta=f'<div class="cta"><span>{html.escape(cta)}</span></div>' if cta else "",
        cta_y=int(opt("cta_y", 1510)), csize=int(opt("cta_size", 58)))
    page_path = os.path.join(root, "covers", which + ".html")
    open(page_path, "w", encoding="utf-8").write(page)
    out = os.path.join(root, "covers", which + "_final.png")
    r = subprocess.run(["node", os.path.join(HERE, "cover_shot.mjs"), page_path, out], capture_output=True, text=True)
    if r.returncode:
        sys.exit("cover_shot.mjs failed (Playwright missing, or Chromium blocked by a sandbox: use a normal "
                 "terminal):\n" + r.stderr[-900:])
    info = json.loads(r.stdout.strip().splitlines()[-1])
    subprocess.run([FF, "-v", "error", "-y", "-i", out, "-vf", "crop=1080:1440:0:240,scale=270:-1", "-frames:v", "1",
                    os.path.join(root, "covers", which + "_small.jpg")], check=True)
    safe = 240 <= info["text_top"] and info["text_bottom"] <= 1680
    print(f"covers/{which}_final.png: title {info['title_px']} px, text from y {info['text_top']} to "
          f"{info['text_bottom']}" + ("" if safe else " (OUTSIDE 240-1680: a profile grid will cut it)")
          + (f", label \"{label}\"" if label else "") + (f", call to action \"{cta}\"" if cta else ""))
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ep = os.path.abspath(sys.argv[1])
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    C = E.get("covers")
    if not C:
        sys.exit("episode.json has no \"covers\": add it (references/episode-schema.md), then run make_prompts.py")
    made = [build(root, w, C, E["series"], E.get("card", {})) for w in ("start", "end") if C.get(w)]
    if not any(made):
        sys.exit(1)
    print("LOOK  covers/*_final.png: no letter over a face, every word spelled right. covers/*_small.jpg: the title "
          "still reads at grid size. Then run build_edit.py again so the film gets them.")


if __name__ == "__main__":
    main()
