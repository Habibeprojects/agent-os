# Long teaching and explainer videos (3-30 min)

## Contents
- How a long video is built
- Which skill makes which segment
- Lesson structure
- Step by step
- Keeping quality across many segments

## How a long video is built
A long video is a sequence of short **segments**, each finished and voiced on its own, joined by `stitch.mjs` with
chapter cards between them. Segments fail and get fixed independently, voices stay consistent, and nothing needs one
giant render. Every segment uses the same voice, the same size and fps, and -16 LUFS.

## Which skill makes which segment
| Segment | Made by | Output to stitch |
|---|---|---|
| Cinematic product/concept shots, diagrams of a system, "how it works" | this skill, path B (Flute + flow voice) | `<name> - voiced.mp4` + `voiceover/captions.srt` |
| Narration over an existing clip, slides or screen capture | this skill, path A (fit voice) | same |
| Clicking through a real web app (setup, settings, workflow) | `app-demo-video` skill (records, narrates, captions) | its MP4 + .srt (use the same voice family) |
| Chapter titles, recaps, quotes, key numbers | `stitch.json` cards (`kind: chapter`, `slate`) | rendered by stitch |
| Lesson scripts from course material or transcripts | `course-script-builder` skill | lines for timeline.json |
| Tightening narration | `no-ai-slop` skill | edited lines |
| Visual references and brand tokens | `refero-design-inspiration`, `stitch-extract-design-md` | theme + film page styling |
| Publishing and scheduling | `postiz` skill, only after the user approves the post | — |

Voice consistency across skills: app-demo-video uses edge-tts or Gemini; this skill uses ElevenLabs. For one lesson,
pick one engine for all narrated segments (generate app-demo-video's narration with the ElevenLabs voice by supplying
per-scene `audio` files made with `eleven_tts.mjs`), or accept a deliberate second voice for walkthrough segments.

## Ask first (one message)
- **Whose material?** The user's own lessons (rewrite freely in their voice) or someone else's course
  (course-script-builder's originality and IP gates apply in full).
- **Whose voice?** A synthetic narrator, or the real teacher. Cloning a real person's voice needs their explicit consent.
- **Which accounts on screen?** Third-party SaaS (GoHighLevel, Skool...): a sandbox or test sub-account with seeded
  "TEST -" records. Claude never types the user's password on a live site: the user signs in themselves in the browser,
  then the recording continues in that session (app-demo-video / ghl-skool rules apply).
- **Sensitive data:** health, client or patient topics use synthetic, de-identified examples only; any real name,
  phone or record visible on screen gets covered with `d.highlight`-style overlays or a blur, or the shot is redone.
  Clinical content gets a named human reviewer before publishing.
- **Spend:** total narration characters ≈ ElevenLabs credits; a 10-minute lesson is ~9,000 characters. Ask before generating.

## Lesson structure
- **0:00-0:20 hook**: the outcome and why it matters, shown not told (one cinematic shot of the end result).
- **0:20-0:40 map**: chapter card list ("01 Setup · 02 Workflow · 03 Pitfalls · 04 Recap").
- **Chapters of 1-4 min**: concept (Flute or cards) → demonstration (app-demo-video) → one-line takeaway card.
- **Re-hook every chapter**: a question, a common mistake, or a number.
- **Recap card** before the end; **one CTA** (next lesson, download, comment keyword).
- YouTube chapters need the first at 0:00, at least 3, each ≥10 s: make the hook its own chapter ("Why this matters").

## Step by step
```
- [ ] 1. Outline: chapters, each with goal, segment type, target length; total within the brief
- [ ] 2. Script per segment (course-script-builder for course material); --estimate per timeline; total = sum of the
         estimates + card ms + walkthrough dry-run lengths (app-demo-video --dry); adjust until it fits the brief
- [ ] 3. Voice: one voice for every segment; sample the hook first if the user cares
- [ ] 4. Build each segment (path A, path B or app-demo-video) and QA it on its own   -> fix that segment only
- [ ] 5. stitch.json: segments in order, chapter cards between, chapter titles, captions mode, CTA
         (a segment's own embedded chapters, e.g. from app-demo-video, are kept and offset unless "keepChapters": false)
- [ ] 6. stitch.mjs --draft, read a contact sheet across the whole video              -> back to 4 or 5
- [ ] 7. stitch.mjs final; check chapters.txt, .srt, loudness line in the output
- [ ] 8. Deliver: video, .srt, chapters list, per-segment timing tables, listen-for words
```

## Keeping quality across many segments
- Same theme JSON for film.json and stitch.json; same `size` and `fps` everywhere (mixing formats letterboxes).
- Keep each Flute shot ≤15 s and each segment ≤3 min; rerender only what changed (`--only`, cached exports and takes).
- Build the draft of the whole lesson early (cards + rough segments) to judge pacing before polishing any one part.
- Long videos earn music only as a very quiet bed (volume 0.06-0.08) or none; never under dense teaching.
