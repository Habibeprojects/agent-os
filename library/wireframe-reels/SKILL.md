---
name: wireframe-reels
description: Makes faceless 9:16 mindset reels in the format of The Flint Mind - glowing white wireframe objects on black inside a 16:9 box, a small two-line title pinned all reel, phrase captions under the box, a calm woman narrator (ElevenLabs Eve) at about 150 wpm with room echo, and a synthesized drone bed. Script in, reel out with the studio kit kits/wireframe-reel - one picture that means each line from Google Flow (free images, 12-credit clips), word-timed captions, measured voice and loudness checks. Use when the user wants a reel like The Flint Mind, a wireframe or glowing-object mindset reel, the next reel for his mindset page (reels A, B, C and after), or to finish a reel waiting on its voice. Not for the Mind Line character reels or Fenn explainers (faceless-reels).
model: opus
---

# Wireframe reels

- **Spending gate:** Flow clips (~12 credits each, 8-9 per reel) and the Eve take (~1 ElevenLabs credit per
  character, ~480 per reel) cost money. State the cost first; the user's yes to the reel covers it. Before quoting the
  ElevenLabs balance, call `account_get_usage`: never compute it from your own log. Not enough credits: build the
  pictures and clips, park the voice, say what is left. **Never post.**
- **Our own words, pictures and voice.** The reference gives the format only. Never clone the reference narrator's
  voice; never copy its lines. Every picture must MEAN its line (our edge over the reference's random objects).
- **Images and clips from Google Flow only** (`google-flow` skill rules). The shared Flow browser can be switched to
  another account by another session: check `flow_status` shows the intended account URL (`/u/2/` for the mindset
  page) before every batch; if it changed mid-queue, cancel the queued jobs.

Kit: [kits/wireframe-reel/README.md](../../../all%20projects/animation%20videos/kits/wireframe-reel/README.md)
(`kits/wireframe-reel/reel.sh`, run from the studio root `animation videos/`). Worked project with every
measurement: `mindset-page/` (BRIEF, PROGRESS, SCRIPTS; reels A-C).

## Needs
The studio's `tools/env.sh` (ffmpeg, venv with faster-whisper, numpy, scipy, Pillow) and `tools/ears.py`; the
`explainer-video` skill (its `scripts/motion_render.mjs`); the flow MCP; the ElevenLabs connector. Chromium (`film`)
fails in Claude's Bash sandbox: run that step with `run_in_terminal`. Whisper runs offline (`HF_HUB_OFFLINE=1`, set by
the kit).

## Workflow
Copy and tick:
```
- [ ] 1. Script (SCRIPTS.md first, the user approves): title = 2 short lines ending "..."; 6-9 lines, ~85 words
         (~35 s); plain sentences, no "..." (Eve over-acts it); structure: "you" diagnosis -> why the mind does it ->
         reframe -> name the trap -> one closing instruction. A line over ~5 s splits into a/b shots.
         -> the user changes it: back to 1
- [ ] 2. bash kits/wireframe-reel/reel.sh new <page folder> <reel>; fill script.json (template note = schema):
         per line visual, text, picture (one wireframe object that means the line), motion (what moves in 4 s);
         still subjects get "still": true; a transition gets "end"; a second beat on the same picture gets "from"
- [ ] 3. Flow project on the right account (flow_status URL); reel.sh images <reel>; flow_generate with the
         "scenes" of flow_images.json (free); reel.sh art <reel> ~/flow-mcp-out/<project> <first scene n>
- [ ] 4. Look at every picture: one clear object, black and white, no text, means its line   -> off: reword that
         picture prompt, regenerate only it, back to 3
- [ ] 5. reel.sh clip-jobs <reel> (prints the cost); flow_generate with flow_clips.json scenes; flow_wait;
         reel.sh clips <reel> ~/flow-mcp-out/<project> <first scene n> (black and white + sheets)
- [ ] 6. Read out/clip_sheets.png: the motion must say the line (a sphere that completes itself under "a
         finishing problem" fails)                         -> fails: fix "motion" or set "still", redo that clip, back to 5
- [ ] 7. account_get_usage; creative_generate_speech voice Eve G4Wh6MqJNTzYtuAeMqv5, eleven_v4, the whole script
         as plain sentences, generations_count 1; save the take to <reel>/voiceover/eve_take1.mp3;
         reel.sh voice <reel> <mp3>; reel.sh check <reel>   -> wpm outside 145-155 or many unmatched words: back to 7
- [ ] 8. reel.sh film <reel> with run_in_terminal (Chromium), then reel.sh review <reel>; open
         out/review/contact.png                 -> subject cut off: set "zoom"/"focus_y" on that line, reel.sh compose
- [ ] 9. Deliver out/<reel>.mp4 with SendUserFile; PROGRESS.md: files, credits spent (Flow readout before/after,
         ElevenLabs from account_get_usage), rejected takes and why
```
Finish only when every check passes.

## Measured targets (reel A, 3 Dec 2026)
| Check | Target | Reel A |
|---|---|---|
| Pace | 145-155 wpm (reference 144.8) | 149.9 |
| Pauses > 0.35 s | ~11-13 | 11 |
| "Speech synthesizer" tag, final file | < 0.05 | none |
| Loudness | voice -16, bed -17 LUFS before the mix | -12.6 LUFS final, peak -0.3 |
| Length | 34-38 s | 36.7 s |

## Lessons (each cost a retake)
- Eve reads ~160 wpm; the kit slows by `atempo` from the measured pace. Whisper writes "eighty percent" as "80%":
  those words show as unmatched and are placed between neighbours, which is fine.
- Flow tints some clips (beige, orange): the kit makes every clip black and white; keep it.
- Still subjects drift unless first frame = last frame (`"still": true`).
- A clip that fails twice: change the approach (make it locally from Flow pictures: a still with a slow push, or a
  dissolve between two pictures), not the wording a third time.
- A small subject in a wide picture: `"zoom": 1.6` or `"focus_y"` at compose time, no new spend.

## Examples
- "Build reel D about patience" -> step 1 script for approval, then the kit; cost line "~96 Flow + ~480 ElevenLabs".
- "Credits are back, finish B and C" -> pictures and clips exist (skip 2-6), step 7 onward for each reel.
- "Same format but for a clinic client" -> stop: client work is a separate scope; ask which page and voice.
