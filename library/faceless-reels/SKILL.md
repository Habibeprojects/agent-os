---
name: faceless-reels
description: Makes faceless vertical reels from two proven kits in the user's video studio - a black-and-white mindset reel (glowing line-art character, very deep narrator, 2-3 word captions with one red word, in the style of The Mind Line) and a Fenn explainer (pinned title, one animated data card per line, word captions, Fenn the fox talking as the user, in the style of Andi Xiong's agent reels). Script in, video out, with ElevenLabs voices (designed "the user Mindset Narrator", library "Jake") or free Kokoro, Google Flow clips and code-drawn cards. Use when the user wants a reel "like The Mind Line", "like Andi", a mindset or motivational reel, a Fenn explainer of real work or numbers, or the next reel in either series. Routes wireframe-object reels like The Flint Mind to wireframe-reels.
model: opus
---

# Faceless reels

- **Spending gate:** ElevenLabs (~350 credits per 60 words per take) and Flow video clips (~3 credits per second)
  cost money. Say the expected cost before generating; the user's yes to the reel covers that cost. **Never post**:
  posting is the user's, through `linkedin-publish` or by hand.
- **Real data only** on Fenn cards: every number from a file named in BRIEF.md. Client names stay out.
- **Pattern, never content:** run the originality check against the reference transcript before voicing.

Kits live in the video studio (`animation videos/`): [mindset reel](../../../all%20projects/animation%20videos/kits/mindset-reel/README.md)
(`kits/mindset-reel/reel.sh`) and [Fenn explainer](../../../all%20projects/animation%20videos/kits/fenn-explainer/README.md)
(`kits/fenn-explainer/explainer.sh`). Both READMEs hold the full command table and the card schema.
Needs: the studio's `tools/env.sh` (ffmpeg, Python venv with faster-whisper, Kokoro, Playwright), the flow MCP,
the ElevenLabs connector, and for Fenn the Rhubarb macOS build in `tools/rhubarb-mac/`. Chromium steps
(`stills`, `page`) run in the terminal panel, not in Claude's sandbox.

## Pick the kit
- Motivation, mindset, discipline, life lessons, "deep voice", "like The Mind Line" -> **mindset reel**.
- Explaining real work, a system, numbers, a case study, "Fenn explains", "like Andi" -> **Fenn explainer**.
- Glowing wireframe objects in a box, small title, calm woman narrator, "like The Flint Mind", your mindset page
  reels (A, B, C...) -> skill **`wireframe-reels`** (kit `kits/wireframe-reel/reel.sh`).
- Neither (a GIF, a long film, a product tour) -> `video-director`.

## Mindset reel
```
- [ ] 1. bash kits/mindset-reel/reel.sh new <name>; write script.json: 6-9 lines, each id, text, red (one word of
         the text, UPPERCASE), shot (one clear action, no text in the picture)
- [ ] 2. reel.sh check <reel> <reference transcript> -> originality PASS            -> FAIL: rewrite the lines, back to 1
- [ ] 3. Voice: creative_generate_speech, voice "Mindset Narrator" <your-voice-id>, eleven_v4,
         2 takes; creative_get_generations; curl the take to voiceover/eleven/take.mp3; reel.sh voice-file <reel> <mp3>
         (no budget: reel.sh voice-free)
- [ ] 4. reel.sh check <reel> -> ~160-175 wpm overall, 75-90 Hz                      -> off: try the other take, back to 3
- [ ] 5. Character exists in the open Flow project (flow_character, glowing white line art on black, our own design);
         reel.sh jobs <reel>; flow_generate with flow_jobs.json as scenes; flow_wait until done
- [ ] 6. Contact-sheet every clip (ffmpeg fps=1.5 tile) -> off-model or refused: resend that one scene reworded, back to 5
- [ ] 7. reel.sh clips <reel> ~/flow-mcp-out/<project>; reel.sh compose <reel>; look at 6 frames -> fix, back to 7
```
Lesson: trimming the narrator's pauses made it rushed (190+ wpm); keep the natural take.

## Fenn explainer
```
- [ ] 1. bash kits/fenn-explainer/explainer.sh new <name>; BRIEF.md with the data table; script.json: title (2 lines),
         lines with text + card (types in the kit README); 4 images in film/img/ for a strip card
- [ ] 2. The user approves the script and the numbers                                   -> changes: back to 1
- [ ] 3. Voice: creative_generate_speech, voice "Jake" CDdUdrzh7qrDE2xpRZyQ, eleven_v4, whole script, 2 takes;
         curl the take; explainer.sh voice-file <name> <mp3> -> "trigger words not found: 0"  -> misses: fix card words, rerun
- [ ] 4. explainer.sh lipsync <name>; explainer.sh stills <name> (terminal panel) -> text floor passes and every card
         fits the panel in the sheet                                                   -> overflow: shorten text, back to 3b
- [ ] 5. explainer.sh page <name> (terminal panel); explainer.sh compose <name>; check 4 frames and loudness ~-16 LUFS
```
Finish only when every check passes; then send the file with SendUserFile and note the project in its PROGRESS.md.

## Examples
- "Make a Mind Line style reel about patience" -> mindset kit, new script, narrator voice, ~100 Flow credits.
- "Fenn should explain how the SEO system found 14 citations" -> Fenn kit; numbers from that project's report
  only; client unnamed ("a clinic client").
- "Same reel but free voice" -> `voice-free` in either kit; say the voice sounds more synthetic (measured).
