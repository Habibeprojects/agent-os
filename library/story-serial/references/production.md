# Production: from an approved script to the delivered film

Stage numbers are SKILL.md's. `K` is this skill's `scripts/` folder, `E` the project's `episode.json`. Run each
command on its own. Lengths, credits and timings: [tool-facts.md](tool-facts.md).

## Contents
- Setup and the money rules
- Stage 2: style storyboards and character sheets (free)
- Stage 6: prompts
- Stage 7: voices, places, keyframes and cover art (free)
- Stage 8: clips (money)
- Stage 9: covers, edit, review, deliver
- What an agent checked, and what a person must hear

## Setup and the money rules
One project folder per episode, holding `episode.json`; the series keeps one `series.json` (in episode 1's folder
or a series folder) and one Flow project, so the cast stays in its library. If the studio has a project script
(`tools/new_project.sh <name>`), use it, through bash.
- BRIEF.md: the goal, the source of any real fact, and the money agreement in the user's words (the limit,
  retakes included). The same number goes in `series.budget_credits`.
- `spend.json` is the ledger. `check_clip.py` adds a line for every new take; `python3 K/spend.py E add <credits>
  "<what>"` records anything else that was charged. Each line is copied into PROGRESS.md under "Spent".
- At 80% of the limit every script prints STOP and `guard_spend.mjs` blocks Flow's generate tool. Tell the user
  what is left to make and its cost. After their yes: `python3 K/spend.py E allow "<their words>"`.
- The hook also blocks a video scene with no `max_credits`, a call that would pass the limit, and an episode with
  no `series.budget_credits`. It is the net under the ask, not a replacement for it.
- Flow's quote before a clip is the truth. A failed or refused generation is not charged.
- Character sheets, places, keyframes, covers and Gemini TTS cost no Flow credits: spend the retries there.
- A paid third-party voice or music service is used only when the user names it and accepts its cost.

## Stage 2: style storyboards and character sheets (free)
Pictures can come from any image tool: Flow (Nano Banana), Antigravity's own image generation, or another. The
prompts are the same; what matters is that each picture is looked at before it is used.
1. Draw 3 to 5 storyboard pictures, each showing the whole cast together in one rendering style. The user picks.
2. In `video_mode: "reference"` (the default) draw a character sheet per character (16:9, white background: a face
   close-up plus the full body from the front, the side and the back), from `prompts/portraits.json` after Stage 6,
   or the same words by hand now. Save it as `cast/<id>.jpeg`. Draw the others with the first sheet as reference
   image so they share one rendering. In keyframe mode it is a 3:4 portrait instead.
3. Look at each: the same character in every view, on-model with the storyboard, no likeness to a known character
   or person, no text. Wrong: redraw, it is free.
4. Fix `video_id` (a short visible label, "the lemon bride") and, for the hero at least, a `signature`.

A cast of people: each portrait is drawn alone, with no reference, two variants; checks in
[human-cast.md](human-cast.md). `python3 K/compare_takes.py check/cast.jpg <picture> ...` puts variants side by side.
Flow's saved "Characters" were unreliable; portrait files passed as reference images work.

## Stage 6: prompts
`python3 K/make_prompts.py E` writes `prompts/PROMPTS.md` (to paste by hand) and `prompts/*.json` (one scene per
Flow tool call). It wires in the `cast/` sheets, `places/` pictures and `keys/` keyframes that exist, sets
`max_credits` on every scene (0 on pictures, the clip's cost plus 3 on clips) and prints the ledger. Run it again
after Stage 7 so the clips point at the drawn files. Send the scenes unchanged.

A clip prompt in reference mode: the characters' sheets and the place picture as reference images (3 at most: two
sheets and the place, or three sheets), the frozen intro line per character, the opening state (`still`), then the
cut table from `shots` ("Shot 2 (2-5 s), on Rosa: low-angle medium close-up, slow push-in ...") with the line
placed in the shot where it starts and each `sfx` as "Sound effect: ..., sharp, clear and loud, exactly on the
action". The last clip of an episode ends on "the final half second holds still. No calming, no wrap-up".

## Stage 7: voices, keyframes and cover art (free)
Voices, `voice_mode: "external"`: give every speaker a distinct `tts_voice`
([voices-and-dialect.md](voices-and-dialect.md)), run `python3 K/make_voices.py E`, and send the user the
`voices/vNN.wav` of clip 1 and of each character's first line. A misread word: spell it as spoken in `E` and
regenerate that clip (`--clips N`). `voice_mode: "flow"` has nothing to audition here: clip 1 is the audition
(Stage 8).

Places (reference mode): draw `prompts/places.json`, one empty picture per place, nobody in it, 9:16. Save as
`places/<id>.jpeg`. Look: the room matches `look`, no people, no letters.

Keyframes (keyframe mode, or a clip with `"keyframe": true`): the clip's first frame, so cast, place, angle and
props are fixed before a credit is spent.
1. Draw `prompts/keyframes.json` in order, image 9:16, with the listed reference images. Save as `keys/kNN.jpeg`.
2. Look at each one: only the listed characters, right clothes and relative heights; the prop once, where `still`
   says; mouths closed; a different angle from the last clip in that place; no letters, clocks or signs.
   Wrong: edit `still` or `framing` in `E`, Stage 6 again, redraw that keyframe only.
3. Draw `prompts/covers.json` now as well (two variants each), saved as `covers/start.jpeg` and `covers/end.jpeg`,
   so the daily picture limit does not block the covers at the end.
4. Picture limit reached on one image model: set `series.image_model` to another (`Nano Banana 2.1` has its own
   quota). All capped: wait, or for the end cover take a frame of the last clip
   (`ffmpeg -ss <t> -i clips/cNN_a.mp4 -frames:v 1 covers/end.jpeg`).

## Stage 8: clips (money)
Before the first clip: the user's yes to the script and the limit is in BRIEF.md, `series.budget_credits` is set,
and Flow's quote for one clip matches tool-facts.md. A different quote: stop and tell the user.

Flow settings: reference mode: the listed sheets and place picture as reference images (Flow's ingredients), no
first frame. Keyframe clips: the keyframe as first frame (as a reference image it redraws the set). One variant,
`retries: 1`. Reference mode on Veo 3.1 - Lite was not tried before 18 Dec 2026: make clip 1 both ways once (about
10 credits, with the user's yes) and keep the mode that holds the look.
With a Flow MCP server, wait in short calls (`timeout_seconds: 15`) and retry a dropped wait, never the generate
call; a clip that times out on Flow's side is skipped, the wave finished, then that clip retried.

1. Clip 1 alone. `python3 K/check_clip.py E 1 <file> --cost <credits Flow charged>`. Look at
   `check/c01_a_strip.jpg`. Send the user the clip: they judge the dialect and the voice. No: change the voice
   words or switch `voice_mode` to `external`, and go back to Stage 7.
2. Wave 1 (about half the clips; risky clips first with a people cast), then `check_clip.py` on every take
   (`--take b`, `c` for retakes) before wave 2. The check copies the take to `clips/`, scores the words, measures
   the pitch, writes the strip and the ledger line.
3. Look at every strip, and at full frames where it is unclear: the cuts happen near the planned seconds; the
   right mouth moves and the listener's stays shut; one prop, in the same hand; the character matches its sheet;
   no letters. A word score of 0.99 sees none of these.
   A fault: `python3 K/check_clip.py E <n> --reject --take <t>`, tighten `setup` or `still`, one retake.
4. `check_clip.py` FAIL on words: check the pace, put the line in one row, retake once or split the line.
   FAIL on the voice band: retake, or correct `pitch_band` if the character's voice was never that band, or keep
   the take with `--keep-voice "<reason>"`; it then goes on the HEAR list.
5. A refusal is free: reword ([troubleshooting.md](troubleshooting.md)), never send the same words twice.
6. External voices: after all clips are kept, `python3 K/sync_voices.py E` fits each `voices/vNN.wav` to the
   clip's mouth movement and writes `voices/vNN_sync.wav`.

## Stage 9: covers, edit, review, deliver
1. `python3 K/make_cover.py E` (a normal terminal: it starts Chromium) writes `covers/start_final.png`,
   `covers/end_final.png` and small grid previews. Look at all four: every word spelled right, no letter on a face.
2. `python3 K/build_edit.py E out/ep1_v1.mp4` writes `edit.json`. In `5x93s` it reaches 93.00 s with the covers
   by trimming silent tails only. A custom SFX bed: `"music": {"file": "out/bed_v1.wav", "db": -1.5, "raw": true}`.
3. `python3 K/assemble.py edit.json` builds the film. A delivered file is never overwritten: `v2`, `v3`.
   External voices: each clip's own sound (hits, steps, doors, room) stays under the voice at `fx_db` (-4 dB) and
   dips while the voice speaks, so Veo's own murmur does not double the dub; `sfx_files` add real effect files.
   Without it (before 18 Dec 2026) the dub threw away every sound effect Veo made.
4. `python3 K/review_film.py E out/ep1_v1.mp4`:

   | Check | Pass | A FAIL goes back to |
   |---|---|---|
   | Format | h264 1080x1920 30 fps with audio | step 3 here |
   | Loudness | about -14 LUFS, true peak -0.5 dBFS or lower | `music.db` in `edit.json`, then step 3 |
   | Script in the mix | each line 70% or more, in order | the trim in `edit.json`, or Stage 8 for that clip |
   | Thumbnail | frame 0 matches `covers/start_final.png` at 0.90 | steps 1 to 3 here |
   | The three pictures it writes | story order, no black frames, covers spelled right | the stage that made the fault |

5. `python3 K/voice_check.py E [--lock ../voices.lock.json]`: every voice inside its pitch band, the hero 3 or more
   semitones from everyone, the same voices as the lock. FAIL goes back to Stage 7 (another `tts_voice`). Episode
   1, after the user heard and approved the voices: `--write-lock` once.
6. `python3 K/finish_film.py E out/ep1_v1.mp4` writes `out/ep1_v1_final.mp4`. It cuts silent tails (keeping moving
   ones up to 1.6 s), drops the end card, speeds up to `finish.speed`, burns in captions from the script, draws
   `hook_text` in the first 3 s and `card.question` in the last 1.5 s. `--dry` prints the cuts first.
7. `python3 K/retention_check.py E out/ep1_v1_final.mp4`:

   | Check | Pass | A FAIL goes back to |
   |---|---|---|
   | First word | within 1.0 s | Stage 5: the first line is the premise |
   | Hook text, captions | present | step 6 |
   | Dead air | no 1.5 s silence over a still picture, none of 2.5 s | the trim, or a retake with an action there |
   | Speech share | 85 % or less (75 % warns) | Stage 5: cut lines, add reactions |
   | Ending | the last 1.5 s moves | step 6 (no card), or the last clip |
   | Voices | `voice_check.py` PASS | Stage 7 |

   Then LOOK at `check/<film>_open.jpg` and `_end.jpg` as a stranger with the sound off.
8. Blind review: a fresh agent (a subagent or another tool that saw nothing of the work) gets the files
   `retention_check.py` wrote (`_sheet.jpg`, `_open.jpg`, `_end.jpg`, `_transcript.txt`, `_numbers.txt`) and the
   prompt in [review-rubric.md](review-rubric.md). Every score 8.5 or more, or fix its three lowest items and make a
   new version. Once per version, never a loop.
9. `python3 K/make_preview.py out/ep1_v1_final.mp4` writes the 720p copy.
10. Deliver: the `_final` film, the preview, both covers, the ledger total against the limit, unused takes, the next
   episode's opening in one line, and the two lists below. Posting is the user's; remind them of the AI label.

A clip is blocked (refused twice, or waiting for a yes): `build_edit.py E out/ep1_cut11_v1.mp4 --without 5`,
assemble, `review_film.py ... --without 5`, and deliver it named as a partial cut with the missing beat spelled out.

## What an agent checked, and what a person must hear
Every delivery states both, in these words or close to them.
- Checked by measurement: length, format, loudness, word scores, the pitch of each take, frame 0 against the cover.
- Checked by eye: the strip of every kept take, the film's contact sheet, both covers.
- Not checked, for a person: whether the dialect is right, whether each voice fits and stays the same character,
  the lip-sync feel, the music, whether the first three seconds stop a stranger. `review_film.py` prints these as
  HEAR lines: clip 1, every take whose pitch is outside its band, and the whole film once.

An agent that reads frames and numbers has not watched or listened. It writes "measured" and "looked at".
