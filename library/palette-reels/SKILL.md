---
name: palette-reels
description: Makes "palette reels" - 22-30 s vertical reels where three brands (a category such as hotels, riads, restaurants or shops) each get three colours sampled from a real photo, a concept website builds in those colours inside a browser window, an eyedropper picks each colour, the third colour (the accent) lands last, and a Comment-keyword CTA offers a free page with the palettes, hex codes and prompts. Built with the studio kit kits/palette-reel (data in palettes.json, hand-designed 1440x900 sites with a stage contract, Playwright frames, word-timed captions, free Kokoro or ElevenLabs Jake voice, licensed music cut). Use when the user wants a palette reel, a colour or "third colour" design reel, a reel like the SmartDuke palette reel, the next category in the palette series, or concept redesigns of Moroccan brands shown as a reel.
model: opus
---

# Palette reels

- **Never post, never publish the free page**: both are the user's call. Real brands shown (v3 hotels) = concept
  redesigns: say "Concept redesign, not affiliated" on screen and in the caption, credit their photos, and leave
  publishing to the user. Made-up brands: say so in the caption.
- **Real facts only.** Every fact on screen (year, record, "first in Africa") has a source in BRIEF.md; colours are
  sampled from the photo (`reel.sh sample`), never invented. No source -> the fact stays off the reel.
- **Spending gate:** voice is free (Kokoro `am_puck`) unless the user picks ElevenLabs Jake (~392 credits per take:
  call `account_get_usage` first); Flow stills for made-up brands are free. State any cost first.
- **Design bar (the user, 3 Dec):** v1 was "AI slop"; it must look "like a UI/UX designer spent a lot of time on it".
  Each site is a real designed hero in the brand's own type and layout: use `taste-skill` / `frontend-design` and
  look at `site/example-mamounia.html` before writing one. v2 feedback: voice good, copy and design weak; v3 answer:
  famous real brands, a checked fact each, their own photos.

Kit: [kits/palette-reel/reel.sh](../../../all%20projects/animation%20videos/kits/palette-reel/reel.sh) (run from the
studio root `animation videos/`; command list at its top). Worked project and history: `palette-reels/` (PROGRESS.md,
REFERENCE.md = the SmartDuke structure we keep and the parts we never take, v3 = the kit's source).

## Needs
The studio's `tools/env.sh` (ffmpeg, venv with faster-whisper, Pillow, kokoro-onnx), `tools/kokoro_tts.py`,
`kits/fenn-explainer/lib/align_voice.py`, Playwright (`PLAYWRIGHT_MODULE`) with a Chromium headless shell in
`~/Library/Caches/ms-playwright`, the music file `website-reels/assets/music/vaitsez-arabic-trap-beat-620133.mp3`
(Pixabay licence). Chromium steps (`stills`, `render`, `shoot`) fail in Claude's sandbox: `run_in_terminal`.

## Workflow
Copy and tick:
```
- [ ] 1. Category + 3 brands with the user (real or made up); BRIEF.md: each fact with its source, each photo with its
         owner. Say the hard truth when it applies (famous brands have agencies: a portfolio piece, not a lead)
- [ ] 2. bash kits/palette-reel/reel.sh new <name>; photos into site/img (brand's own, Commons, or a Flow still)
- [ ] 3. Per brand: reel.sh sample <photo> u,v u,v u,v -> 2 bases + 1 accent from the photo; fill palettes.json
         (sw, pick = the same u,v, trig, fact, factWord); script.json lines hook, s1, s2, s3, cta (~22-30 s spoken)
- [ ] 4. One site/<brand>.html per section, 1440x900, data-b1/b2/acc on <html>, .photo slot, [data-b] build order,
         stage.js included (contract at the top of stage.js)  -> open it alone: must look finished and designed
- [ ] 5. Voice: reel.sh voice-free <reel> (hard names -> script_tts.json with phonetic spellings, captions keep
         script.json) or reel.sh voice-file <reel> <jake.mp3>
- [ ] 6. reel.sh check <reel>  -> FAIL names the missing word/file: fix words.js spelling or palettes.json, back to 5
- [ ] 7. reel.sh stills <reel> <one time per section> (terminal panel); look at them   -> off: fix the site, back to 4
- [ ] 8. reel.sh render <reel> <version> (terminal panel); reel.sh review <reel> <version>; open the contact sheet
- [ ] 9. Free page (freebie/: reel.sh shoot for the hero shots) and CAPTION.md draft; deliver both cuts with
         SendUserFile; PROGRESS.md: files, spend, what the user decides (post, publish page, voice)
```
Finish only when check passes and the contact sheet shows every section built with its accent.

## Lessons (measured on v1-v3)
- Small text takes the accent only at 3:1 contrast or more on base 1 (`check` warns); otherwise use a darkened
  base as ink (v3 La Mamounia `--ink`).
- Whisper mishears brand names ("Amanjena"): fix those word times by hand in words.js, then re-run check.
- `flow_new_project` switches the shared Flow window for every session: check the URL before a batch.
- zsh reads `$D[m]` as an array subscript in one-off ffmpeg lines: write `${D}` (reel.sh runs in bash).

## Examples
- "Next category: riads" -> step 1 with three riads, facts sourced, photos owned or licensed; the rest of the kit.
- "Swap the voice to Jake" -> account_get_usage, one take, voice-file, check, render. No other step changes.
- "Make it for a client's three branches" -> client work: their own photos and facts, their approval before posting.
