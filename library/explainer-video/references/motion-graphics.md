# Motion-graphics films (path D)

## Contents
- Every movement must mean something
- The four film rules from the 2026-10-17 audit
- Voice timing: no dead air, words on the film clock
- Art and clips: the google-flow skill
- Two ways to build the page
- Flow clips in the page (flow-layer.js)
- Vertical 9:16 from the same page
- When to use this path instead of Flute
- Studying a reference video
- What the reference does, beat by beat
- The starter: story.js + engine
- Story fields and card kinds
- Render, cues, mix
- Looping GIFs (LinkedIn image posts)
- Techniques (for new moves)
- QA loop

## Every movement must mean something (a house rule)
Decoration reads as filler: bobbing mascots, a tunnel of random words, a wall of windows, a particle burst and
toggles used as "rounds" were all called out. Before animating, write a meaning table and get it approved:
| Line | What moves | What it means |
|---|---|---|
| "I built an AI council" | (Flow clip) six members hop in and sit; the chair taps the gavel | the council forms |
| "recruits 57 agents" | 57 tokens leave the chair's seat, coloured by their real role counts | deploying agents |
| "read 3,000 posts" | (Flow clip) a scout fetches a stack through a glowing door; counter runs to 3,018; then one door per source with its real count | collecting |
| "tag every complaint" | cards fly into a jar per pain; fill = pain score; coins = people already paying | tagging and money |
| "the skeptic tries to kill every one" | (Flow clip) the skeptic stamps a red cross on idea cards; round box 7 → 4 → 3 and its real quote on top | elimination |
Rules: motion maps to a step, a number or a decision in the real data; animate on the exact spoken word; use the
camera to frame what the line is about; dim what isn't the subject; no move without a row in the table. Characters
acting = a Flow clip; anything with exact text or numbers = the page (on top of the clip when both apply).
Worked example: `<your-studio>/idea-council-film/motion/src/chamber3.js` (square + vertical).

## The four film rules from the 2026-10-17 audit
Three films looked finished to their builder and failed a fresh reviewer. The rules that came out of it (details and
the full checklist: `review-checklist.md`):
1. **Hook:** frame 0 is finished; the payoff or the strongest real number is on screen in the first 1.5 s.
2. **The world stays:** build one scene (the room, the split, the courtyard) and hang every number on it, the way the
   Idea Council film keeps the table on screen; blur or dim it behind data, never drop to a blank page with icons.
3. **Readable:** 34 px floor at 1080 width (44+ for the key line); the stills command prints anything smaller.
4. **Vertical is its own layout:** under `.vert`, scale the scene up, move numbers and titles into the top third,
   captions to ~y 1440, characters larger; keep the top 150 px and bottom 300 px clear. `verticalStage` alone only
   letterboxes the square: it is the starting point, not the layout.

## Voice timing: no dead air, words on the film clock
- **No dead air (a house rule).** Pauses of 2-3.6 s between lines were called out as silence. Keep
  `pauseBefore` at 0.5-1.5 s (1.8 s only where a move must finish) and `"outro"` about 2.0 s. When a move needs longer,
  start it during the previous line or make it faster. `vo_mix.mjs` fails the build ("no dead air") when a voice gap is
  over `maxSilence` (1.8 s default); sound effects do not count as filling a gap. Measured, accepted (Idea Council v3,
  61 s → 51 s): 0.5 after a short line, 0.9-1.3 before a scene change, 1.5-1.8 before the payoff.
- **Word times:** after the voice timing exists, `python $HOME/.claude/skills/explainer-video/scripts/word_times.py
  voiceover/timing.json voiceover/ voiceover/words.json` (faster-whisper: `pip install faster-whisper`). Re-run it
  after every pause change: the times are absolute. When only pauses changed, shifting each line's words by its new
  start minus its old start gives the same result without re-transcribing.
- Animate with `W(line, word)` from the starter's `src/words.js` (`import WORDS from "@words"` reads
  `voiceover/words.json`; `const W = makeW(timing, WORDS)`), never with fixed seconds: a re-timed voice then moves the
  picture on the next render. A word whisper did not hear throws and lists what it heard (numbers come back as
  digits: "3", "000"); pick one of those, or pass `{ frac }` on purpose.

## Art and clips: the google-flow skill
Unique illustrations (character sheet, icon and prop sheets, a scene image) and animated clips come from the
`google-flow` skill: API (Gemini key, per-use cost gate) or the Flow web app (plan credits). From it the film needs:
1. Cut PNG parts in `motion/public/art/` (its `cut_sheets.py`), on a page background of the same colour.
2. Clips as frame folders `motion/public/flow/<id>/001.jpg...` (its `clip_tools.mjs frames --aspect 1:1`).
3. Each clip's action times (its `clip_tools.mjs sheet` legend): landings, hits, the cheer, for cues and windows.
Ask google-flow for the shortest clip each beat needs, started from a saved frame so the characters match.

## Two ways to build the page
- **Starter (story.js):** the fixed Hermes-style beat order (hook, tunnel, prompt, reply, list, cards, montage,
  finale). Fast when the story fits those beats. Square only.
- **Custom scene page:** when the story is its own world (a council room, a kitchen, a map), scaffold the starter, keep
  its `vite.config.js` (the `@timing` and `@words` aliases), point `index.html`'s script at `/src/film.js`, and write
  it: one paused GSAP timeline, a `world` layer moved by a camera object, screen layers (meter, round box, title,
  captions, pill) on top, `cue(name, t, vol)` calls, and `window.__MOTION__ = { duration, width, height, ready, cues,
  clips, timingPath: __TIMING_PATH__, seek }` (`timingPath` makes motion_render print the timing used; `clips` makes
  it print the clip windows). Data comes from a script that reads the real run (`make_data.mjs` → `film-data.json`),
  never typed by hand. Clips and vertical: `src/flow-layer.js` + `src/flow-layer.css`. The worked example
  (`chamber3.js`) uses exactly these modules and renders square and vertical.

## Flow clips in the page (flow-layer.js)
`templates/motion-starter/src/flow-layer.js` (copied by `motion_new.mjs`):
```js
import "./flow-layer.css";
import { createFlowLayer, flowCueFilter, verticalStage } from "./flow-layer.js";
import { makeW } from "./words.js"; import timing from "@timing"; import WORDS from "@words";
const { vertical, stage } = verticalStage(document.querySelector("#stage"));   // build the scene into `stage`
const W = makeW(timing, WORDS), L = Object.fromEntries(timing.lines.map((l) => [l.id, l]));
const c3t0 = W("v8", "kill") - 1.38;                       // first stamp (1.38 s into the clip) lands on "kill"
const CLIPS = [ { id: "c1", t0: 0, t1: L.v2.start - 0.15, n: 144 }, { id: "c3", t0: c3t0, t1: c3t0 + 3.6, n: 96 } ];
const keep = flowCueFilter(CLIPS);
const cue = (name, at, vol, clipSound = false) => { if (keep(at, clipSound)) CUES.push({ name, at, volume: vol }); };
const flow = createFlowLayer({ parent: stage, clips: CLIPS });   // in frame(t): flow.draw(t); add flow.ready to ready
```
`n` = `manifest.json` → `n` of each frame folder; `fps` defaults to 24 (Flow/Omni/Veo clips). Missing frames fail
`ready` with the file name; a frame Chrome declines to pre-decode is fine (drawImage decodes it on use).
- Windows: `t0` from a spoken word minus the clip's action time; `t1` = the next scene's start. `validateClips` throws
  on overlaps and on windows longer than the clip.
- Stacking (`flow-layer.css`): the canvas (`.flow-layer`) is `z-index: 5`; give numbers, round box, quotes, title,
  captions and pill the class `on-top` (or `z-index: 6`). Everything without a z-index (the scene) stays under the clip.
- Sound: scene cues inside a clip window are dropped; add clip cues on the action times (`cue(..., true)`).
- Text over a clip: keep it in the clip's empty areas (top band, the lower third). A clip element that rises into the
  title area: draw the clip lower with `dy: 70`, or move the title (vertical puts titles in the band).
- Dissolves: 0.2 s in, 0.25 s out; a clip at t0 = 0 starts at full opacity.

## Vertical 9:16 from the same page
Call `verticalStage(root)` before building: with `?vertical` in the URL it adds `#sq` (the 1080 square at y 330 of a
1080×1920 stage) and the `vert` class; build the scene into the returned `stage`. After building, append the meter,
round box, title, captions and pill to `root` and position them under `.vert` in CSS (meter/title top ~140-150 px,
captions top 1440 px, pill top 1590 px; leave the bottom ~300 px for platform buttons). `flow-layer.css` already
soft-masks the clip canvas top and bottom under `.vert`. Render with `--url "{url}/?vertical"`. Timelines: run
`--cues` on the square timeline first, then copy it to `timeline_vertical.json` and change `video`, `output` and
`outDir` (e.g. `voiceover_vertical`, so the two reports don't overwrite each other); the voice is the same.

## When to use this path instead of Flute
Flute moves a camera over still pages: good for "premium product page" films. It cannot type text, scroll a list,
fly through a tunnel, pop characters in, or burst particles. When the user says "cinematic like this" about a
motion-graphics post (mascots, chat prompts, fast reveals), use this path. Worked example (2026-10-08):
`<your-studio>/hermes-linkedin/` (a 56 s film, 11 lines, 47 effects).

## Studying a reference video
- **Local file:** `ffmpeg -i ref.mp4 -vf "fps=2,scale=270:-1,tile=6x5" -frames:v 1 grid%02d.png` (one sheet per 15 s;
  repeat with `-ss`), then read the sheets.
- **LinkedIn/X post that cannot be downloaded:** open it in the browser pane, then in the page run JS that pauses the
  `<video>`, seeks in 0.5 s steps (await `seeked`), draws each frame into a canvas grid and returns it as a data URL
  to screenshot. Public posts only; never sign in for the user.
- Write the beat sheet (time, beat, technique) before designing; copy structure and pacing, never the brand,
  mascots or wording.

## What the reference does, beat by beat
A creator's "Hire an AI bot as your SEO agency" post (71 s, 1:1), studied frame by frame:
| Time | Beat | Technique |
|---|---|---|
| 0-1 s | One black mascot pops in on off-white | scale 0→1.15→1, back-out |
| 1-2 s | Headline words blur in one by one; the mascot shrinks into the logo spot inside the headline | per-word blur 14→0 + y, stagger 70 ms |
| 2-4.5 s | Five coloured mascots pop in, bob | back-out stagger 130 ms, sine yoyo |
| 4.5-6 s | Headline rushes at the camera; camera flies down a white corridor past words, mascots, UI scraps | CSS 3D corridor, camera translateZ, depth blur |
| 6-12 s | Chat input; the prompt types itself; send; bot replies; status lines tick | typed text, caret, ticks |
| 13-20 s | Vertical list of agents; active card sharp, neighbours faded and blurred; list steps up | focus-pull list |
| 21-23 s | Recap card "Your SEO agency / 5 bots" | blur-in text + pop row |
| 23-26 s | Desktop app window rises from below, blurred to sharp; camera pushes in | window rise + zoom |
| 26-59 s | Each agent posts a rich card (table, fanned page stack, checklist, approvals) | one card per 5-6 s, previous slides up and blurs |
| 59-62 s | Zoom out to a wall of windows; hundreds of mascots spiral out | montage grid + particle spiral |
| 63-71 s | Payoff line → logos + offer button | loop-friendly end |
Persistent "Comment X to get the guide" pill throughout. A new beat every 2-4 s is what holds attention.

## The starter: story.js + engine
`node $HOME/.claude/skills/explainer-video/scripts/motion_new.mjs <project>/motion --install` copies
`templates/motion-starter/` (Vite + GSAP + fonts + Playwright 1.58.2). Put it beside the project's `timeline.json`:
its `vite.config.js` reads `<project>/voiceover/timing.json` directly, so a re-voiced line moves the picture on the
next render (fallback: the example timing in `src/timing.json`; override with `MOTION_TIMING`).
- `src/story.js` (**default template**, the Hermes film as the example): all words, colours, helpers, cards, CTA. A new
  film edits only this file. Every beat names the narration line it sits on.
- `src/main.js` (engine): one paused GSAP timeline at absolute times from the voice timing + `frame(t)` for procedural
  parts. It validates story.js against the timing and shows every problem on the stage (and throws) naming what exists.
- `src/style.css`: layout of every layer; colours come from `story.theme`. Fonts: Inter + Plus Jakarta Sans via
  fontsource (swap the imports at the top of main.js for a brand font).
- `window.__MOTION__ = { duration, width, height, ready, cues, seek(t) }` is the render contract.
Everything must be a pure function of t: no CSS transitions/animations or timers (renders are frame-identical).

## Story fields and card kinds
Beat order is fixed: hook (`hook.line`) → tunnel → prompt (`prompt.line`) → reply (`reply.line`) → focus list
(`list.line`) → recap (after the list line) → app window (before the first card) → one card per `cards[].line` →
montage + burst → finale (`finale.line`) → end card (`end.line`). Write the script to match: about 11 lines.
**Voice timing the starter engine needs** (timeline `pauseBefore` on each line, seconds; see "No dead air" above):
| Line | pauseBefore | Why |
|---|---|---|
| prompt (2nd line) | 1.5-1.8 | headline rush + tunnel fly-through (speed them up to fit) |
| reply | 0.6 | the prompt finishes typing and is sent |
| list | 0.6 | chat clears |
| first card | 1.3-1.5 | recap card + app window rise |
| other cards | 1.0-1.2 | the previous card's animation overlaps the start of the next line |
| finale (payoff) | 1.5-1.8 | zoom out + burst (shorten the move) |
| end (CTA) | 0.8-1.0 | finale headline holds |
Plus `"outro": 1.5-2.0` so the end card holds. Line count = 6 + number of cards. Length ≈ speech + pauses + outro.
`--estimate` prints the pause share: up to ~25% feels tight (the accepted Idea Council v3 is 19%).
**Format:** the starter engine is square only; vertical and Flow clips need a custom scene page with `flow-layer.js`.
**Captions:** with `captions: true` the page draws the spoken line (one text layer); vo_mix then uses `"captions": "none"`.
**End-card line:** invented brand, people, figures or features → "Concept demo"; a real third-party product shown with
made-up UI → "not affiliated · UI shown is illustrative". Both when both apply.

- `helpers`: 3-6, each `{ id, name, short, ds, color, item }`; items: check, lens, clock, book, star, bolt, chat, chart.
- `hook.headline`: `/` new line, `*word` accent colour, `@` logo slot (the hero flies into it; without `@` it pops away).
- `{n}` in reply, recap and app texts becomes the number of helpers.
- Card kinds (`cards[].kind`), each `{ helper, line, say, kind, ... }`:
  | kind | fields | moves |
  |---|---|---|
  | `plan` | `title, badge, rows: [[label, text, status]], progress` (0-1) | rows tick in, progress bar fills; status "Done" is green |
  | `stack` | `pages: [[colourA, colourB, title]], chips: [html]` | pages fan out in 3D, chips rise |
  | `toggles` | `title, badge, rows: [[when, what]], toast: { from, text }` | toggles switch on with pops, notification drops in |
  | `chips` | `chips: [html]` | chips pop one by one |
  | `code` | `code: [html lines], counter: { from, to, label: "Used {n}×" }` | card rises, counter steps up |
- `pill`: persistent CTA (`""` hides it). `captions: true` draws the spoken line in-page; then use vo_mix
  `"captions": "none"` (one text layer only).
- New card kind or beat: add it to `CARD` in main.js with `build` + `animate` (+ `cue(...)` calls); keep the contract.

## Render, cues, mix
From `<project>/motion` (S = `$HOME/.claude/skills/explainer-video/scripts`):
```bash
node $S/with_dev_server.mjs --dev "npx vite --port {port} --strictPort" --timeout 300 -- node $S/motion_render.mjs --url {url} --stills 0.3,2.5,5,8,12,15,18.5,22,28,34,40,46,50,54 --out out/stills --cues ../timeline.json
node $S/with_dev_server.mjs --dev "npx vite --port {port} --strictPort" --timeout 1800 -- node $S/motion_render.mjs --url {url} --out out/film.mp4
```
- `--stills` writes PNGs + `stills-sheet.png`: read it (QA loop). Pick times inside each beat from `timing.json`.
- `--cues ../timeline.json` writes the page's sound cues into the timeline's `sfx` list, pointing at the skill's
  `assets/sfx/` pack (pop, whoosh, typing, chime, burst, swoosh; ElevenLabs free tier, see below). `--sfx-dir` for others.
- Full render: about 4 min per 60 s at 1080×1080/30 fps. Then timeline `"video": "motion/out/film.mp4"`,
  `"captions": "none"`, and `vo_mix.mjs timeline.json` (mixes effects under the voice before the loudness pass).
- Effect volumes that worked: pops 0.25-0.55, whooshes 0.45-0.7, typing 0.35, chime 0.35-0.45, burst 0.8.
- **Never run `vo_mix.mjs` (or anything that writes `voiceover/timing.json` or `words.json`) while a render is running:**
  Vite watches those files through the `@timing`/`@words` aliases and reloads the page, and the render dies with
  "Execution context was destroyed" (2026-10-19). Render square, then vertical, then mix, one after another.
- **Music that follows the voice timing** (a pad that drops out on one line, a bed that resolves on the last): the
  timeline's `music.file` must exist before `vo_mix` will write `timing.json`, so build the timing from a copy of the
  timeline without `music`, generate the bed from that timing, then mix the real timeline (2026-10-19).
  A beatless pad (one chord family, 2 s crossfades, no drums) sits better under a film cut to words than a BPM bed;
  measure it (`ffmpeg -af ebur128`) and set `music.volume` so it lands about 10-12 dB under the voice.
- **Sound licence:** the bundled effects were made on an ElevenLabs free plan (non-commercial). For a commercial post,
  regenerate them on a paid plan (`creative_generate_in_flow`, `node_type: "sfx"`, `model_id:
  "eleven_text_to_sound_v2"`, `generations_count: 1`, ~50 credits each; measure the real durations) or use licensed ones.

## Looping GIFs (LinkedIn image posts)
A small-creator study (your research notes) found animated GIF image
posts far ahead per follower (small n). Same page contract, no voice: the whole diagram is on screen in every frame and
motion only shows which step runs (a token on the wires, the running step tinted, a stamp swapping). Example:
`animation videos/ai-usecase-series/gifs/01-review-loop/` (index.html, caption.txt).
- `seek` must return nothing (`(s) => { tl.seek(s, false); }`): a GSAP timeline is a thenable that never settles while
  paused, and returning it hung the renderer (motion_render now ignores non-Promise returns too).
- Seamless loop: set the frame-0 state with `gsap.set` before the timeline (a `tl.set` at 0 is undone when seeking back
  to 0), end the return-to-start fade a frame or two before `duration`, and give flowing dashes a whole number of dash
  periods per loop. Check: SSIM of the GIF's first vs last frame ≥ 0.99.
- Render at 12 fps, then `ffmpeg -i loop.mp4 -vf "split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]
  paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" -loop 0 out.gif`. Keep it under 5 MB and ~250 frames
  (third-party guides, UNCONFIRMED by LinkedIn) and upload through the photo button, not the video button.
- score_post's video rules (first move, stills, % changing) are calibrated on videos; a diagram GIF scores low on them
  by design. Judge the motion by eye at phone size instead.
- **GIFs from Google Flow footage** (2026-10: the art and motion come from Flow, the page only adds exact text;
  example `ai-usecase-series/gifs/02-council-review/`, its `tools/build_base.py` and `index.html`): cut the clips into one
  picture track with exact-length segments and plain cuts (crossfades between clips ghosted props; xfade chains also
  died early on rounding), fade only the loop seam and hold the first frame after it; `hqdn3d=1:1:10:10` on the picture
  track, never on the final GIF (Flow's grain made 1080 px GIFs 6-12 MB; on the final it smeared the badge pop). The page
  swaps 10 fps JPEG frames in `seek()` and resolves on load and on error (a missing frame hung the renderer). Measured:
  a 13 s loop, 1080×1350, 8 fps, 96 colours, no dither = 4.85 MB; 17 s did not fit under 5 MB at any width ≥ 720.

## Techniques (for new moves)
- **Word blur-in:** `gsap.set(words,{autoAlpha:0,y:30,filter:"blur(14px)"})` → `to(...,{autoAlpha:1,y:0,filter:"blur(0px)",stagger:.07})`.
- **Hero into logo:** tween x/y/scale with function values reading the target slot's bounding box.
- **Camera rush:** scale the layer to ~3 with blur 20 and fade, `power3.in`, 0.5 s.
- **Tunnel:** `perspective:700px`; a `preserve-3d` world with four walls and ~30 items at z −300…−4200; tween a camera
  z; per frame set each item's blur from its distance (near = motion blur, far = haze); hide it once past the camera.
- **Typing:** tween a counter and write `text.slice(0, n)` in onUpdate; caret opacity from `floor(t*2.2)%2`.
- **Focus list:** fixed slot y per index; each beat tweens every card to `y = slot(i-k)`, active sharp, others .9/.4/blur 3 px.
- **Window rise + push-in:** from `y:700, rotateX:18, blur:10` to rest; then scale ~1.6 toward the chat column.
- **Card hand-off:** new card from `y:120, autoAlpha:0`; old card to `y:-160, blur:6, autoAlpha:0` at the same moment.
- **Montage + spiral:** shrink the window into the centre of a 5×5 grid, scale the grid down; ~150 particles with
  angle = arm·36° + ring·9° + p·70°, radius = (60 + ring·52)·p.
- **Mascots:** SVG blob + glossy radial highlight + two white oval eyes + one prop; the brand's own, drawn in code.
- **Seeded randomness only** (the engine's `rnd()`), never `Math.random()`: every render must be identical.
- **Icons and diagrams (an early ask: "there is no icons … i want diagrams"):** a product film reads as
  text-only without them. Use the brand's own icon set if it has one (check the site's HTML: a site may use Lucide, so
  `npm i lucide-static` and `` `<i class="ic">${LU.Search}</i>` `` with CSS `stroke-width:2`). Diagram = one SVG wire
  layer + absolutely placed HTML nodes, both in sheet coordinates set per format in JS (no DOM measuring). Wires draw
  with `strokeDashoffset` len→0; a dot travels along them via `getPointAtLength` in `frame(t)`. **Hide an undrawn wire
  (`autoAlpha:0`, `tl.set` visible at its draw time):** with round line caps, a dashed-off wire still shows a dot at its
  start. Logos of real products: only the files the client's own site shows, with the user's OK, and two products
  sharing one mark (Codex/ChatGPT) get one tile, not two identical ones. Worked example: `<project>/motion/src/film.js`.
- **Say what you show, show what you say (caught in review):** three job cards on screen while the voice
  named two left the third unexplained; earlier reviewers missed it. Before rendering, list per scene every card,
  label, number and logo, and give each a spoken word or cut it; a product film must also say what the product reaches
  (an example: a "find / read" beat naming the data sources, each pill lighting on its word). A dedicated say-vs-show
  reviewer (narration timing + words.json + the page source + frames) finds these; a craft or engagement reviewer does not.
- **Patching page code from a script:** never `String.replace(a, b)` with code in `b`: `$$` in the replacement
  collapses to `$` (`$$(".x")` became `$(".x")`, "src1 is not iterable"). Use `s.split(a).join(b)` or slice/concat.
- **Vertical fill:** square plays a clip, then its diagram; vertical keeps the clip on top (y 200-685) and builds the
  diagram underneath. This fixed the half-empty vertical frames. Captions: `text-wrap:balance` stops one-word second lines.

## QA loop
1. Stills sheet at every beat → fix story/layout/timing → repeat until text is readable, nothing overlaps the pill or
   captions, and every beat lands on its line.
2. Full render → `vo_mix` with every check PASS → contact sheet of the final (`fps=1/3`, tile 5x2) → read it.
3. If a beat feels late or early, change the line's pause in the timeline, rebuild the voice timing, re-render.
