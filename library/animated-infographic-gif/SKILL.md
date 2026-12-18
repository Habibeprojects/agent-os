---
name: animated-infographic-gif
description: Makes looping animated infographic GIFs for LinkedIn and X, such as an "X vs Y" comparison where two characters act out the difference, comparison rows build up and a sourced footer closes it. Characters come from Google Flow, all text and motion from an HTML page with a seek(t) contract, rendered frame by frame with Playwright and encoded with an ffmpeg palette (1080x1350, 12 fps). Use when the user wants an animated GIF, an infographic that moves, a "vs" or comparison GIF, a GIF like a creator's post, or a looping visual for a social post.
hooks:
  PreToolUse:
    - matcher: "Bash|PowerShell|Write|Edit"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/google-flow/scripts/guard_policy.mjs\""
---

# Animated infographic GIF

- **Never post.** Publishing goes through the `linkedin-publish` skill and needs the user's yes in chat.
- **One sourced claim, quoted word for word** (document, section, date in the footer); example amounts are labelled
  "illustration". No invented numbers.
- **Our own design.** A creator's GIF is a format reference: never copy its cast, palette, layout or words.
- **Images from Google Flow only** (`google-flow` skill; the Gemini API is for voice). Text is drawn by the page.
- **Never overwrite a delivered GIF**: move it to `archive/` with a version name first.

## Needs
- In your video studio (`animation videos/`): `source tools/env.sh` sets everything below. Elsewhere:
- Node.js 18+ and Playwright (`npm i -D playwright && npx playwright install chromium-headless-shell`), or an
  existing install via `PLAYWRIGHT_MODULE`; `CHROME_PATH` to pick the browser.
- ffmpeg (`brew install ffmpeg`, `winget install Gyan.FFmpeg`) or `FFMPEG=/path/to/ffmpeg`.
- python3 (stdlib only) for the preview.
- Smoke test (no browser, no network): `node <skill>/evals/test_scripts.mjs`.

## Files
- [templates/page.html](templates/page.html): the page (**default template**: restyle freely; keep `window.__D`,
  `window.seek(t)`, `?render`, and `render(t)` as a pure function of t).
- [scripts/render_frames.mjs](scripts/render_frames.mjs): `stills <t1,t2>` or `frames <fps>` from the page.
- [scripts/make_gif.sh](scripts/make_gif.sh): frames, palette GIF, cover.png, then the checks on the encoded GIF.
- [scripts/inline_images.py](scripts/inline_images.py): `out/preview.html` with images inlined (browser-pane preview).
- [references/design.md](references/design.md): story beats, text sizes, facts, Flow pose sheet, encoding, machine notes.
- Project notes: copy the 4 files from the `explainer-video` kit, `templates/project/` (BRIEF, TREATMENT, TIMELINE, PROGRESS).
- Worked example: `animation videos/who-pays-gif/` (posted 19 Nov 2026).

## Workflow
Copy and tick:
```
- [ ] 1. Topic + source: 2-3 options, each with a primary source; user picks     -> no source: drop the topic
- [ ] 2. BRIEF.md (goal, claim, quote, platform, credits) + TREATMENT.md beats  (references/design.md)
- [ ] 3. Page from templates/page.html with placeholder art; stills at each beat  -> text wraps or overlaps: back to 3
- [ ] 4. Flow pose sheet (google-flow skill), cut to 4 poses, placed               -> off-model or clipped: back to 4
- [ ] 5. bash make_gif.sh in the user's terminal                                    -> page error or no frames: back to 3
- [ ] 6. Read out/gif_first.png and out/gif_sheet.png: thumbnail full, every beat
         readable, loop end matches frame 0, under 9 MB                             -> any miss: back to 3 or 5
- [ ] 7. Caption (LinkedIn + X) with the source for the first comment; PROGRESS.md updated
- [ ] 8. Deliver: GIF + cover sent, what was checked, nothing posted
```

### Steps in detail
1. **Topic.** Trending topics are found with the `agent-reach` or `viral-patterns` skills. A topic without a primary
   source the GIF can quote is dropped, however good it sounds.
3. **Page.** Copy `templates/page.html` to `<project>/index.html`. Keep one meaning per move. Stills:
   `node <skill>/scripts/render_frames.mjs index.html stills 0,2.4,4.7,7,9.6,12.2`, or preview in the browser
   pane with `python3 <skill>/scripts/inline_images.py index.html` and `seek(t)` in the console.
4. **Characters.** Pose sheet on the page background colour, then crops (details in references/design.md).
5. **Render.** `bash <skill>/scripts/make_gif.sh index.html "<Name> - 4x5.gif" 12`. On the Mac the sandbox cannot
   start Chromium: run it with `run_in_terminal` from the project folder and wait for its "GIF:" line.
6. **Watch the GIF file, not the page.** The page can be right while the encoding is wrong (palette banding, a
   blank first frame, a jump at the loop).
8. **Deliver.** Send the GIF and cover.png. Say: the one claim and its source, which numbers are illustrations,
   size and frame count, Flow credits spent (0 for Nano Banana images), and that posting waits for the user.
