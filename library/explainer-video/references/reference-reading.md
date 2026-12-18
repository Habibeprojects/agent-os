# Reading a reference ("make one like this")

Method adapted from the hypit skill (github.com/hypit-ai/hypit, `references/creation/reference-video.md`, read Nov 2026
2026), cut down to what our tools do. Use it before planning any film, GIF or post that copies a reference's structure.

## Contents
- 1. Whole first
- 2. Then each system
- 3. Make time visible
- 4. Turn it into our direction
- What we never take

## 1. Whole first
Watch it start to end (frames at 1-2 fps for silent GIFs). Write 3-5 lines in TIMELINE.md: the hook, the argument or
story, where attention shifts, the payoff, and what the viewer should feel, learn or do. This is a first guess; the
close reading below may change it.

## 2. Then each system
A system is something that persists or recurs: captions, a comparison board, a mascot, a counter, a card stack, a
sound cue. For each one write, tied to the word or action it serves:
- content and look (what it shows, type, palette, size)
- placement (where, what it sits next to or covers)
- entry, behaviour, hold and exit (path, speed, overshoot, how long it stays readable)
- what it does for the viewer (sets up a person, contrasts two claims, piles up proof, lands a reveal, hands over
  to the next idea)
An object that survives a cut belongs to a system longer than the shot: follow its state across the piece and write
it once, with its changes in time. A puzzling choice: look at the words around it and at its earlier and later
appearances before deciding what it does.

## 3. Make time visible
In the video studio, `source tools/env.sh` first (all tools below are there).
- Fetch a public reference to study (never to repost): `yt-dlp -f "bv*[height<=1080]+ba/b" -o ref.mp4 "<url>"`.
  Ask before downloading, naming the file; a login or age wall means stop (no cookies).
- Cut list (where the shots change): `scenedetect -i ref.mp4 detect-adaptive list-scenes -o .` writes a CSV of
  scene starts; read the frames around each cut.
- Spoken reference: `python3 $HOME/.claude/skills/explainer-video/scripts/transcribe_words.py ref.mp4 ref_words.json`
- Sheet with the words: `node $HOME/.claude/skills/google-flow/scripts/clip_tools.mjs sheet ref.mp4 --fps 2 --words ref_words.json`
  writes `<sheet>_words.md` (tile, time, words spoken). Read the sheet and the legend together.
- Close look at one motion: `--from 6.8 --to 8.4 --fps 12` (every frame of a short span).
- Text and geometry: one full-size frame (`ffmpeg -ss <t> -i ref.mp4 -frames:v 1 f.png`).
Write what a frame shows as an observation and what you think it means as your interpretation; keep them apart.

## 4. Turn it into our direction
In TREATMENT.md: which relationships stay when our person, product or words change (the hook's job, the comparison,
the reveal on its word, the payoff returning to the hook) and which get redesigned. Then show the user 2-4 frames or
the word legend with one line each on what they suggest for our piece. Detailed evidence stays in TIMELINE.md; the
chat carries the meaning and the choices.

## What we never take
The reference's brand, cast, mascots, palette, layout as a whole, wording or music. We take structure and timing
relationships only, and build our own look (the user's rule; see animated-infographic-gif and motion-film).
