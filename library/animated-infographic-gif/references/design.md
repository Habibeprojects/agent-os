# Design rules for an animated X-vs-Y infographic

Learned on "AI Assistant vs AI Agent: who pays?" (19 Nov 2026, posted on LinkedIn, worked example in
`animation videos/who-pays-gif/`). Defaults, not law: change them when the brief needs it and say why.

## Story shape (13 s loop, 1080 x 1350)
| t (s) | Beat | What it means |
|---|---|---|
| 0 | Tag (context + date), title "X vs Y", sub-question, both panels, first poses | Frame 0 is the thumbnail: never empty |
| 1-3 | Left story: X does its thing, one card, one action, pose change | How X behaves |
| 3-5.5 | Right story: Y does its thing, the twist, pose change | How Y behaves, and the risk |
| 6-9 | Comparison rows, one every 0.8 s, a black centre label per row | The difference, row by row |
| 9-10 | Payoff row, stamped | The answer to the sub-question |
| 10-12.4 | Sourced footer + brand; hold | Why the viewer should believe it |
| 12.45-13 | Loop out: fade the story, poses back to frame 0 | Seamless restart |

One meaning per move. A move that means nothing is cut (same rule as motion films).

## Text
- Things meant to be read: 30 px or more at 1080 wide (title 82, sub 36, rows 30, labels 24). The feed shows the
  GIF at about a third of its size.
- Fine print (source line, brand) may be 15-16 px: it is there for people who zoom.
- Each row cell holds 1-4 words. If a label wraps to three lines, shorten the words, not the font.
- Check at least 3 stills: during each story beat and at the full state. Wrapped labels, a toast covering a
  button and a character clipped by the panel were all found this way.

## Facts
- The GIF makes at most one factual claim, quoted word for word from a primary source, with the document,
  section and version date in the footer.
- Example amounts, names and companies are illustrations: say so in the footer ("The $480 payment is an
  illustration.").
- Press-only claims (other companies "moving the same way") go in the caption, worded as press reports, never in the GIF.

## Characters (Google Flow, 0 credits for Nano Banana images)
- One 2x2 pose sheet per cast in one image prompt: both characters, two poses each (start pose, end pose).
- Ask for the page background colour as a flat background (give the hex). The poses then blend into the panel and
  a radial mask (`.bot` in the template) hides the square edge. This looked better than keying out a magenta background.
- Cut the sheet into 4 square images with ffmpeg `crop`; check the 4 cuts side by side before using them.
- Our own cast and colours, never a copied creator's mascots, layout or palette.

## Encoding
- 12 fps, palette of 192 colours with `stats_mode=diff`, `sierra2_4a` dither, `diff_mode=rectangle`, `-loop 0`.
  The worked example: 156 frames, 2.0 MB.
- Over 9 MB: drop to 10 fps or 128 colours. X takes GIFs up to 15 MB; the browser upload tool refuses 10 MB or more.
- `cover.png` (1 s before the end, full state) is the still for places that do not autoplay.

## Machine notes
- Claude's Bash sandbox on the Mac cannot start headless Chromium ("mach port Permission denied"). Run
  `make_gif.sh` in the user's terminal panel (`run_in_terminal`) and read the outputs afterwards.
- The built-in browser pane shows file:// pages as snapshots without relative images: preview `out/preview.html`
  made by `inline_images.py`. `window.seek(t)` pauses the live loop so a preview can be held at one time.
