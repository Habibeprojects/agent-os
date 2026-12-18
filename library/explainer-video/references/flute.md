# Flute: cinematic 3D shots from live React UI

## Contents
- What it is and is not
- Setup and gotchas (verified 2026-10-08, flute 0.1.2)
- The film page
- Shot language
- shots.json and camera aims
- Frame QA and export

## What it is and is not
`@webprodigies/flute` (MIT, by Web Prodigies) films real React components as CSS-3D surfaces with a moving camera and
depth of field, and exports MP4 through Playwright + FFmpeg. No AI generation, **no audio**, desktop React only
(Vite, Next.js, or `npx flute init --adapter react`). Each clip is at most 120 s; the creator keeps shots ≤15 s and
builds longer films from short shots. The stage backdrop is black (`#000000`).
Its own agent guide is the authority on the API: `npx flute guide --json` (concepts, workflow, capabilities) and
`npx flute validate` / `reviewAuthoring` for advisory checks. Read the guide once per project before designing shots.

## Setup and gotchas (verified 2026-10-08, flute 0.1.2)
```bash
git switch -c flute-scenes
npm install @webprodigies/flute
npx flute init
npm i -D playwright@$(node -p "JSON.parse(require('fs').readFileSync('node_modules/@webprodigies/flute/package.json')).optionalDependencies.playwright")
npx playwright install chromium
```
- **Playwright version:** Flute bundles its own Playwright. If the project's version differs, `flute export` fails with
  `missing-chromium` even though Chromium is installed. Pinning the project to Flute's version dedupes it.
- **Output paths** must be project-relative without `..` (`invalid-export` otherwise); flute_render handles this.
- **Export never overwrites**; flute_render deletes its own previous scene export first.
- **Duration = `durationMs / speed`**, and the default speed is 0.5 (twice as slow). flute_shots writes `speed: 1` and
  scales keyframes, so a shot's real length equals its voice timing.
- Easings: `linear`, `easeInOut`, `cinematic` (smootherstep, zero velocity at both ends: the default).
- Next.js (App or Pages Router) and Vite are detected by `npx flute init`; for Next.js pass the dev command to
  with_dev_server: `--dev "npx next dev -H 127.0.0.1 -p {port}"`. No React app at all: create a small Vite React app
  (`npm create vite@latest film -- --template react-ts`) just for the film.
- Windows: start the dev server through `with_dev_server.mjs` (free port, always stopped); background servers
  started by hand survive `pkill` and hold ports.

## The film page
Film a dedicated page or component, not the live app screen: fixed size (e.g. 1400×1520 for a square film), every
section its own `Surface` with an id so shots can lift, settle or fade it. Two styles:
- **Real components** (the product itself): wrap existing components; seed realistic, flattering data.
- **Recreated UI** (concepts, pitches, the LinkedIn reference style): clean cards built from the brand's tokens
  (use `stitch-extract-design-md` or `refero-design-inspiration` for references). Keep text large enough to read at the
  shot's zoom: body ≥14 px at zoom 1.5-1.9.
`FilmPage` pattern (from the hotel film): a `Surface id="page"` containing one `Surface` per section, absolutely
positioned from a `BOX` map shared by the normal route and the filmed scenes.

## Shot language
Four families (Flute guide):
1. **Surface travel**: close, angled camera gliding along a tilted page in one direction. The workhorse.
2. **Plating**: sections converge from depth into their slots (staggered z/opacity, ~180 ms stagger, ~1.8 s entrance).
3. **Micro-zoom**: one control fills the frame (a button, a number, a message).
4. **Floating foreground**: one panel lifted (z 100-200) over the blurred page: the "this is the point" shot.
Craft rules (creator, 2026-09): move the camera, not the objects ("otherwise it looks like a cartoon"); one motion per
shot; always keep something blurred behind the subject so parallax reads; no spins over 90°; smootherstep, never
bouncy; let the last 15-20% of a shot be nearly still so captions can be read. Vary the angle between consecutive
shots (alternate rotateY sign) so cuts feel intentional. End on a pull-back reveal of the whole page.

**Flat, light motion-graphics look** (the LinkedIn reference style) with Flute: make the film page the frame's size
and colour (light background inside the page), aim the camera straight on (`angle` [0,0,0], zoom 1, `fStop` 16 so
nothing blurs), and let the motion come from surfaces: plating entrances, opacity cascades one card at a time, a lifted
active card. The black stage only shows if the page stops covering the frame. Mascots or avatars are images or SVG
inside surfaces. A "typing" chat prompt needs time-driven content: check `npx flute guide --json` (capabilities.api)
for how components read scene time before promising it; otherwise reveal the message word-group by word-group as
separate surfaces with an opacity cascade.

## shots.json and camera aims
Template: `templates/shots.example.json`. Keys: `page` {w,h}, `frame` {w,h}, `perspective` (1400), `component`
(import path from the scenes folder), `surfaces` (child Surface ids), `timing` (voice timing.json), `speed` (1),
`ease`, and `shots[]`:
- `id`, `title`, `angle` [rotateX, rotateY, rotateZ] (e.g. [20,-30,5]); `angleTo` to rotate during the move.
- `from`, `to`: aims `[pageX, pageY, zoom, liftZ?]`: the page point placed at frame centre, apparent zoom (1 = natural,
  1.5-1.9 close, 0.6 wide reveal), and the z of a lifted surface you are looking at. Focus distance follows the aim.
- `move` [startFraction, endFraction] (default [0,1]); `ms` when there is no timing entry.
- `fStop` (4.5; 2.4 for a shallow "floating" look), `fStopTo` (pull focus open on a reveal), `maxBlur`, `focalLength`.
- `nodes` {surfaceId: {z, x, y, opacity...}} static offsets; `animate` {surfaceId: {prop: [[t, v], ...]}} where t is a
  fraction 0-1 of the shot (or ms if any t > 1); props: x, y, z, rotateX/Y/Z, scale, opacity.
Typical values from the hotel film: travel shots `angle` ±(14-30)° Y, 5-20° X, zoom 1.6-1.9, 5 s; lift 150 with
fStop 2.4; reveal from zoom 1.8 to 0.62 with fStop 4.5→16 over the shot.

## Frame QA and export
`flute_sheet.mjs <scene> 0%,50%,100%` → read the PNG: text readable, subject sharp, background blurred, no empty black
corners, nothing important cropped. Then `flute_render.mjs film.json --draft` and read a 10-frame contact sheet of the
result before the final render. `npx flute snapshot --scene <id> --url <url> --time <ms>` stores a still in the
scene file (useful to show the user one frame for approval before rendering motion).
