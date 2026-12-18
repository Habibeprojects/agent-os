---
name: explainer-video
description: Holds the shared video kit every video skill uses - voice and mixing scripts, word timing, the motion-film starter, Flute and stitch scripts, job-file and project-note templates, the review checklist, the reference-reading method and format pages. Use when a video skill points to a kit script, template or reference, or when the user asks for an explainer video (then start with video-director, which picks the type, emotion and skill).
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

# Explainer video (router + shared kit)

- **Ask before spending** voice or Flow credits, and never publish: posting is `linkedin-publish`, with the user's yes.
- **Never overwrite a source video** (a hook blocks ffmpeg writing over its input). Gemini API = voice only; images
  and clips come from Google Flow (a hook blocks the rest).

## Pick the skill
The full entry point is `video-director` (audit, type, emotion, hand-off, review). Quick table:
| The user wants | Use |
|---|---|
| A voice on a video that already exists (picture fixed) | `video-voiceover` |
| A short animated film: mascots, data, Flow art, "cinematic like this post" | `motion-film` |
| A camera-over-the-app film of a React app (depth of field) | `product-film-flute` |
| A 3-30 minute lesson or tutorial from several segments | `long-lesson-video` |
| A silent looping GIF (X vs Y, comparison, infographic) | `animated-infographic-gif` |
| A screen walkthrough of a web app | `app-demo-video` |
| Only a voice, audition or standalone voiceover | `voice-director` |
Unsure between a motion film and a Flute film: show one still of each style and ask.

## The shared kit (paths relative to this folder)
Scripts (`node $HOME/.claude/skills/explainer-video/scripts/<name>`): `vo_mix.mjs` (estimate, check, mix, -16 LUFS,
captions, verify) · `google_tts.mjs` · `eleven_tts.mjs` · `fetch_takes.mjs` · `motion_new.mjs` + `motion_render.mjs` ·
`word_times.py` · `transcribe_words.py` (word times of a reference) · `flute_shots.mjs`, `flute_sheet.mjs`,
`flute_render.mjs`, `with_dev_server.mjs` · `stitch.mjs` · `cards.mjs` + `templates/cards.html` (**default template**;
keep `window.CARD` and `body[data-ready]`) · `guard_overwrite.mjs` (the hook).
Smoke test (no network, no credits): `node $HOME/.claude/skills/explainer-video/evals/test_scripts.mjs`

References:
- [references/voice-steps.md](references/voice-steps.md): Steps 1-6 shared by the video skills.
- [references/voice.md](references/voice.md) · [references/assembly.md](references/assembly.md) (job files, captions, loudness).
- [references/motion-graphics.md](references/motion-graphics.md) · [references/animated-formats.md](references/animated-formats.md).
- [references/motion-libraries.md](references/motion-libraries.md): which engine for which shot (anime.js, Motion, three.js, Lottie, Konva, two.js, Proton, gifenc, Manim), tested seek(t) adapters.
- [references/flute.md](references/flute.md) · [references/long-form.md](references/long-form.md).
- [references/retention-and-premium.md](references/retention-and-premium.md) · [references/review-checklist.md](references/review-checklist.md).
- [references/reference-reading.md](references/reference-reading.md): reading a "make one like this" reference.
- Formats: [references/formats/README.md](references/formats/README.md) with
  [x-vs-y-infographic.md](references/formats/x-vs-y-infographic.md), [mascot-explainer.md](references/formats/mascot-explainer.md),
  [trend-remake.md](references/formats/trend-remake.md), [product-tour.md](references/formats/product-tour.md),
  [illustrated-true-story.md](references/formats/illustrated-true-story.md) (template: `templates/illustrated-true-story/`,
  prompts: [templates/illustrated-true-story/flow-prompts.md](templates/illustrated-true-story/flow-prompts.md)).

Templates:
- Job files (**strict shape**, your values): `templates/timeline.example.json`, `shots.example.json`,
  `film.example.json`, `stitch.example.json`; motion starter in `templates/motion-starter/` (edit `src/story.js`).
- Project notes, copied into every video project: [BRIEF.md](templates/project/BRIEF.md) (goal, facts, money
  agreement), [TREATMENT.md](templates/project/TREATMENT.md) (our creative answer), [TIMELINE.md](templates/project/TIMELINE.md)
  (timed details), [PROGRESS.md](templates/project/PROGRESS.md) (next action, spend, rejected takes).
- Sound effects: [assets/sfx/README.md](assets/sfx/README.md) (ElevenLabs free plan: non-commercial).

The kit keeps the `explainer-video` name because about 10 film projects call its scripts by this path.
