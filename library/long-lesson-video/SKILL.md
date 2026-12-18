---
name: long-lesson-video
description: Makes long teaching and explainer videos (3-30 minutes) by splitting a lesson into segments - voiced concept films, app walkthroughs, voiced existing clips - made by the right video skill each, then stitching them with chapter cards, one voice throughout, YouTube chapters, soft captions, music ducking and -16 LUFS. Use when the user wants a course lesson, tutorial, training video, YouTube explainer or a teaching video built from transcripts, scripts or several clips.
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

# Long lesson video

- **Ask before spending:** a long video multiplies voice credits; give the total estimate across all segments first
  and record the accepted budget in BRIEF.md. Never publish or upload without the user's yes.
- **Medical, legal or money facts** come from the user's source material only; a clinical lesson gets the user's
  review before voicing. No patient data, ever.
- **Walkthroughs use test accounts**, never real client data or outward-facing actions.
- **One voice across all segments**, same settings, so the lesson sounds like one person.

## Needs
- ffmpeg + ffprobe, Node.js 18+, a voice provider (see `video-voiceover`).
- The skills that make segments: `course-script-builder` (script from transcripts), `app-demo-video` (walkthroughs),
  `motion-film` or `product-film-flute` (concept scenes), `video-voiceover` (voicing existing clips).
- Kit: the `explainer-video` skill folder (`stitch.mjs`, `cards.mjs`, `templates/stitch.example.json`).

## Files (in the explainer-video kit)
- [long-form.md](../explainer-video/references/long-form.md): lesson structure, which skill makes which segment,
  questions to ask first, step by step, keeping quality across segments.
- [voice-steps.md](../explainer-video/references/voice-steps.md) (Steps 1-6) and
  [assembly.md](../explainer-video/references/assembly.md) (`stitch.json`, chapters, captions, music, loudness).
- [review-checklist.md](../explainer-video/references/review-checklist.md).

## Workflow
Copy and tick:
```
- [ ] 1. Ask first (long-form.md, one message); BRIEF.md with budget; TREATMENT.md = segment plan
- [ ] 2. Script per segment (course-script-builder when from transcripts); total --estimate approved
- [ ] 3. Segments made by their skills, same voice; each one checked on its own         -> a FAIL: redo that segment
- [ ] 4. stitch.json: segments + chapter cards; chapters (3 or more, first at 0:00, each 10 s or longer)
- [ ] 5. stitch.mjs build: loudness, captions, chapters; contact sheet of the whole file -> FAIL: fix, rerun 5
- [ ] 6. Deliver (voice-steps.md 6) with the chapter list for YouTube; PROGRESS.md updated
```
Command: `node $HOME/.claude/skills/explainer-video/scripts/stitch.mjs stitch.json`. Keep PROGRESS.md current after
every segment: a long lesson spans several sessions.
