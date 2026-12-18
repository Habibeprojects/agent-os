# Motion film steps D1-D8 in full

Moved word for word from the old explainer-video SKILL.md (path D) on 20 Nov 2026. Details, code and commands:
the explainer-video kit's `references/motion-graphics.md`. Worked example: the Idea Council film
(`animation videos/idea-council-film/`, `motion/src/chamber3.js`).

**Before D1 (Brief):** an animated film with no one on camera: pick its format first (kit
`references/animated-formats.md`). In 42 animated posts the picture had to be the payload: a spectacle, a proof, a gift
or a sourced data story. Polished SaaS UI-motion explainers sat at the bottom (about 0.5x the rest). Default 4:5
(1080x1350) for feed films.

D1. **Meaning first.** Write the meaning table (line, what moves, what it means) and get it approved: no decorative
    motion (the user's rule). Mark the beats where characters act (Flow clips) and the beats that show exact numbers,
    names or quotes (drawn by the page, also on top of clips). Real data: a small script turns the user's file into
    `motion/src/film-data.json` (the example's `make_data.mjs`); every number spoken in the script must equal it.
    Customer messages or names: anonymise them; third-party brands as generic icons, never their logos.
D2. **Voice** (shared Steps 3-4 apply: generate, `--check`, word check), flow mode: `pauseBefore` 0.5-1.5 s (1.8 s
    max), outro 1.5-2 s; `--estimate` prints the pause share (aim about 25% or less) and vo_mix fails any voice gap over
    1.8 s (the user calls longer gaps dead air). `vo_mix.mjs timeline.json` writes `voiceover/timing.json`; then
    `word_times.py` writes `voiceover/words.json` (first run downloads a ~460 MB whisper model). Re-run both after any
    pause change.
D3. **Scaffold** before any asset lands: `node .../motion_new.mjs <project>/motion --install` (it refuses a non-empty folder).
D4. **Art and clips** with the `google-flow` skill: character sheet first, icon/prop sheets in the same style, parts
    cut into `motion/public/art/`; clips only for D1's acting beats, shortest length each needs, later clips from a
    saved frame; frames into `motion/public/flow/<id>/` (frame count `n` from its `manifest.json`) and each clip's
    action times.
D5. **Page.** Starter beats fit the story: fill `src/story.js`. Otherwise a custom scene page (motion-graphics.md:
    "Two ways to build the page"): `src/film.js` (point `index.html`'s script at it), `words.js` for word times,
    `flow-layer.js` + `flow-layer.css` for clips and vertical. End-card line as the reference says ("Concept demo"
    and/or "not affiliated"); credit "art made with Google Flow" in the fine print.
D6. **Stills QA + cues.** From `<project>/motion`, run the stills command in motion-graphics.md ("Render, cues, mix")
    at every beat and just inside each clip window (it prints the windows and which timing it used; a WARNING means
    the example timing or a page without `timingPath`: back to D2/D5). Read the sheet: readable, nothing over the pill
    or captions, numbers on top of clips, each beat on its word. Wrong: back to D5 (D2 for timing, D4 for a clip).
D7. **Render** `--out out/film.mp4` (about 3-5 min per minute of film). Vertical: after `--cues` wrote the square
    timeline's `sfx`, copy it to `timeline_vertical.json` with its own `video`, `output` and `outDir`, and render
    `--url "{url}/?vertical" --out out/film_vertical.mp4`. `"captions": "none"` in both; shared Step 5 for each.
D8. **Fresh-eye review** (kit `references/review-checklist.md`): a fresh agent per film reads 2 fps contact sheets of
    the rendered file against the checklist and the reference film; fix every high finding in the file that owns it,
    re-render, review again. Only a clean review is delivered (say its verdict on delivery). The stills command
    already lists text under 34 px (`--min-text` to change the floor) and `clip_tools.mjs frames` refuses a clip
    reused from another film.
