---
name: product-film-flute
description: Makes short cinematic product films with a camera moving over live React UI (depth of field, focus pulls, premium page look) using Flute, timed to a narrated voiceover so each shot lasts exactly as long as its line, with frame QA sheets, title and end cards and -16 LUFS sound. Use when the user wants a premium product film, launch video or camera-over-the-app film of a React or Next.js app, or asks for a Flute film.
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/explainer-video/scripts/guard_overwrite.mjs\""
    - matcher: "Bash|PowerShell|Write|Edit"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/google-flow/scripts/guard_policy.mjs\""
---

# Product film (Flute)

- **Ask before spending** voice credits; never publish (posting is `linkedin-publish`, with the user's yes).
- **Flute work happens on its own git branch** and films a dedicated film page or component; never restyle the
  user's app to suit a shot. No commit or push without the user's OK.
- **Real product only**: invented features or numbers get a "Concept demo" line on the end card.
- **Voice first**: the voice timing sets every shot length; speech is never cut.
- Users calling a camera-over-page film "not cinematic" usually mean a motion film: when unsure, show one still of
  each style and ask (`motion-film` is the other path).

## Needs
- Node.js 22.12+, ffmpeg + ffprobe, a voice provider (see `video-voiceover`).
- In the React app: `npm install @webprodigies/flute && npx flute init`, then Playwright pinned to Flute's own version:
  `npm i -D playwright@$(node -p "JSON.parse(require('fs').readFileSync('node_modules/@webprodigies/flute/package.json')).optionalDependencies.playwright") && npx playwright install chromium`
  (Flute 0.1.2 declares Playwright 1.58.2; its `exports` block `require` of its internals.)
- Kit: the `explainer-video` skill folder.

## Files (in the explainer-video kit)
- [flute.md](../explainer-video/references/flute.md): setup gotchas, shot language, camera aims, frame QA, export.
- [voice-steps.md](../explainer-video/references/voice-steps.md): Steps 1-6.
- [assembly.md](../explainer-video/references/assembly.md): `film.json`, flow mode, captions, music, loudness.
- [retention-and-premium.md](../explainer-video/references/retention-and-premium.md) and
  [review-checklist.md](../explainer-video/references/review-checklist.md).
- Scripts: `flute_shots.mjs`, `flute_sheet.mjs`, `flute_render.mjs`, `with_dev_server.mjs`, `cards.mjs`, `vo_mix.mjs`.

## Workflow
Job files live in the app's `film/` folder; `"mode": "flow"`. Copy and tick:
```
- [ ] 1-4. Brief (BRIEF.md), script, voice, --check (voice-steps.md); silent placeholders for title cards
- [ ] B1. vo_mix.mjs timeline.json writes voiceover/timing.json ("scene" on each line)
- [ ] B2. Film page on a branch; shots.json; flute_shots.mjs shots.json (shot = line length)
- [ ] B3. Frame QA: flute_sheet.mjs <scene> 0%,50%,100% per scene; text readable, subject sharp,
          something blurred behind, nothing cropped                                    -> wrong: back to B2
- [ ] B4. flute_render.mjs film.json --draft; read its contact sheet; then without --draft
- [ ] 5. vo_mix build with captions burned for social; contact sheet of the output   -> FAIL: fix, rerun 5
- [ ] 6. Deliver (voice-steps.md 6); PROGRESS.md updated
```
Commands: `node .../with_dev_server.mjs -- node .../flute_sheet.mjs <scene> 0%,50%,100% --url {url}` and
`node .../with_dev_server.mjs --timeout 1800 -- node .../flute_render.mjs film.json --url {url} --draft`
(about 12 s of export per second of footage at 1080x1080/30 fps; scene exports are reused). No React app? Make a small
Vite + React one just for the film (the hotel film did).
