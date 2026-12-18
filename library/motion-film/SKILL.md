---
name: motion-film
description: Makes short narrated motion-graphics films for LinkedIn, Instagram and Reels where every move shows a real step, number or decision - mascots, data scenes, counters, typing prompts, a comment-to-get pill - with Google Flow art and animated clips, a Gemini or ElevenLabs voice, graphics bound to spoken words, square, 4:5 and vertical 9:16, no dead air, and a fresh-eye review before delivery. Use when the user wants a cinematic or animated promo film, an explainer with mascots, a "video like this post", an animated data story, or a vertical cut of one of these films.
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

# Motion film

- **Ask before spending** voice credits or Flow video credits: give the plan and its cost first, keep it in BRIEF.md.
  Never publish; posting goes through `linkedin-publish` with the user's yes.
- **Every move means something** (the user's rule): a meaning table (line, what moves, what it means) is approved
  before the page is built. No decorative motion.
- **Real data only.** Every number spoken or shown equals the user's data file; customer names anonymised; third-party
  brands as generic icons. Invented brands or features get a "Concept demo" line on the end card.
- **Phone rules (2026-10-17 audit):** payoff or a finished composition in the first 1.5 s; the film's world stays on
  screen; nothing meant to be read under 34 px at 1080 wide (44+ for the key line); vertical is its own layout, never
  the square letterboxed; no clip reused from another film unless declared; pauses 0.5-1.5 s, no voice gap over 1.8 s.
- **Images and clips from Google Flow only** (`google-flow` skill); text is drawn by the page, never in generated art.

## Needs
- In your video studio (`animation videos/`): `source tools/env.sh` gives ffmpeg, ffprobe, faster-whisper and
  Playwright; `bash tools/new_project.sh <name>` makes the project with its notes. Elsewhere:
- ffmpeg + ffprobe; Node.js 18+ and npm; `pip install faster-whisper` (word times; first run downloads ~460 MB).
- A voice provider (see `video-voiceover`); the `google-flow` skill for art and clips.
- Kit: the `explainer-video` skill folder (`motion_new.mjs --install` sets up Vite, GSAP, fonts, Playwright, Chromium).

## Files
- [references/steps.md](references/steps.md): D1-D8 in full (the commands and checks behind the checklist below).

In the explainer-video kit:
- [motion-graphics.md](../explainer-video/references/motion-graphics.md): build each move, flow-layer clips, vertical, render, cues.
- [animated-formats.md](../explainer-video/references/animated-formats.md): the 8 animated formats that won on LinkedIn; pick one first.
- [retention-and-premium.md](../explainer-video/references/retention-and-premium.md): hook, pacing, CTA, premium look.
- [reference-reading.md](../explainer-video/references/reference-reading.md): reading a "like this one" reference.
- [formats/](../explainer-video/references/formats/README.md): our own format pages (mascot explainer, trend remake, ...).
- [voice-steps.md](../explainer-video/references/voice-steps.md): Steps 1-6 (brief, script, voice, check, build, deliver).
- [review-checklist.md](../explainer-video/references/review-checklist.md): the D8 fresh-eye review.
- Worked example: `animation videos/idea-council-film/` (`motion/src/chamber3.js`).

## Workflow
Copy and tick:
```
- [ ] 1. Brief + format (animated-formats.md) + project notes (BRIEF, TREATMENT)       (voice-steps.md 1)
- [ ] 2. Script; --estimate: pause share about 25% or less                            -> over: back to 2
- [ ] D1. Meaning table approved; data file made; acting beats vs exact-number beats   -> not approved: back to D1
- [ ] D2. Voice (steps 3-4), flow mode; vo_mix writes timing.json; word_times.py writes words.json
- [ ] D3. Scaffold: motion_new.mjs <project>/motion --install
- [ ] D4. Flow art and clips (google-flow): sheet first, clips only for acting beats   -> off-model: redo that clip
- [ ] D5. Page: story.js (starter) or film.js; every reveal bound to a word with W(line, word)
- [ ] D6. Stills at every beat and inside each clip window                            -> wrong: back to D5 (D2, D4)
- [ ] D7. Render square/4:5 (+ ?vertical); vo_mix build with captions none            -> FAIL: fix, rerun
- [ ] D8. Fresh-eye review of the rendered file (review-checklist.md)                 -> a high finding: back to D5
- [ ] 6. Deliver (voice-steps.md 6); PROGRESS.md updated
```
Commands for D3-D7 are in motion-graphics.md ("Render, cues, mix"). Bind graphics to words, not seconds: a re-voiced
line then moves its graphics with it. Re-run vo_mix and word_times.py after any pause change.
A one-loop GIF with no voice is the `animated-infographic-gif` skill; a camera-over-UI film is `product-film-flute`.
