---
name: video-director
description: Directs any video, GIF or animation request from start to delivery - audits the goal, the audience and any reference video, picks the video type and the emotion (trust, hype, funny, urgent, inspiring, warm, curious, proof), writes the brief and treatment, then hands each part to the right production skill (motion-film, animated-infographic-gif, google-flow, long-to-shorts, app-demo-video, video-voiceover, product-film-flute, long-lesson-video, voice-director, story-serial) and reviews the result against the brief. Use when the user asks for a video, reel, GIF, animation or "a video like this", wants a certain mood or emotion in a video, or is unsure which video skill fits.
---

# Video director

- **Ask before spending** (Flow video credits, paid voices, any API) and never publish: posting is `linkedin-publish`
  with the user's yes. Record the accepted budget in BRIEF.md.
- **Real data only.** Every number, quote and claim has a source in BRIEF.md; illustrations are labelled.
- **Our own look.** A reference gives structure and timing, never its brand, cast, wording or music.
- **People's likeness:** only the user's own face and voice or our own characters, with consent and an AI label where the
  platform asks; never a real person, celebrity or client without written consent; no deceptive or indecent content.
- Work in the video studio (`animation videos/`): `source tools/env.sh`, `bash tools/new_project.sh <name>`.

## Files
- [references/video-types.md](references/video-types.md): which skill makes which type, by request and by reference.
- [references/emotions.md](references/emotions.md): eight emotion profiles turned into hook, pace, voice, music,
  motion, colour, captions and Flow prompt words; evidence from our studies.
- Kit (explainer-video): `references/reference-reading.md`, `references/formats/`, `references/review-checklist.md`,
  `templates/project/` (BRIEF, TREATMENT, TIMELINE, PROGRESS).

## Workflow
Copy and tick:
```
- [ ] 1. Audit the request: goal, audience, platform, length, CTA, deadline, budget, what the user owns (footage,
         characters, data). Ask only what changes the video, in one message.
- [ ] 2. Reference given? Read it (reference-reading.md): whole first, then each system tied to its words;
         note its type, emotion, pacing and the role of each layer                        -> unclear: ask for the goal
- [ ] 3. Choose: one type (video-types.md), one primary emotion (emotions.md), format (kit formats/).
         Social post? Check the substance first: our own win, our numbers, what the viewer keeps (viral-patterns A1-A5)
- [ ] 4. Project: new_project.sh; BRIEF.md (facts, sources, money) + TREATMENT.md (idea, type, emotion, which
         skill owns the structure, beats with meaning)                                    -> user changes it: back to 3
- [ ] 5. Hand off: open the owning skill and follow it; other skills supply parts (video-types.md "Combining")
- [ ] 6. Review the delivered file, not the page: review-checklist.md + the emotion check below -> a finding: fix in
         the file that owns it (checklist table), rerun the owning skill's build
- [ ] 7. Deliver: file(s), the choices (type, emotion, why), credits spent, what was not checked; PROGRESS.md
```

## Emotion check (step 6)
Watch the first 3 seconds with the sound plan in mind and name the feeling it gives. If it is not the chosen emotion,
find the layer that disagrees (voice style, music tempo, easing, colour, caption style) and change that layer.
Every layer must agree; a calm voice over hype motion reads as a mistake.
