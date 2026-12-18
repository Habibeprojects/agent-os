# Shared steps: brief, script, voice, check, build, deliver

Used by `video-voiceover`, `motion-film`, `product-film-flute` and `long-lesson-video`. Scripts are in this kit:
`$HOME/.claude/skills/explainer-video/scripts/`. A project keeps only its job files.

## Contents
- 1. Brief
- 2. Script
- 3. Voice
- 4. Check and fix
- 5. Build and verify
- 6. Deliver

## 1. Brief
Settle from the request; ask only what changes the video, in one message. Write it into the project notes
(`templates/project/BRIEF.md`). Defaults: LinkedIn/Instagram 1080x1080 (or 1080x1920 vertical; 4:5 1080x1350 for
animated feed films), YouTube 1920x1080; 30 fps; calm premium narrator. Captions: a voiced existing video keeps the
picture, so soft track + .srt (burning them in changes the picture: offer it); Flute films and long lessons on social:
burned; motion films: the page draws them (`"captions": "none"`).
Reference video given? Read it with [reference-reading.md](reference-reading.md) and list what to keep: hook, beat
length, CTA, format; never its brand, mascots or wording. A "comment X to get the guide" CTA: ask whether the guide
exists and how it gets sent.
A film for a LinkedIn post: settle the substance before any picture. Whose win is it, which of our own numbers prove
it, what does the viewer keep? (viral-patterns `references/linkedin-video-checklist.md` A1-A5.) In 88 real posts these
decided far more than editing pace: a polished film about someone else's product with none of our numbers (a third-party product,
212 impressions) lost to a plainer film of our own result (Idea Council, 27,172).
Record the money agreement in BRIEF.md: which accounts (voice, Flow), what they cover, the accepted estimate.
Spending beyond it needs a new yes.

## 2. Script
Lines go into `timeline.json` (copy `templates/timeline.example.json`). One idea per line, 4-14 words, the hook in
line 1, words the listener can picture. Run the `no-ai-slop` skill on the narration when it reads generic.
Retelling someone else's case study: claim causes no more strongly than the source does (2026-10-22: a reviewer caught
an overclaim; the film was reworded and re-voiced).
```bash
node $HOME/.claude/skills/explainer-video/scripts/vo_mix.mjs timeline.json --estimate
```
Fit mode prints room per line; flow mode prints the total. A line flagged OVER: shorten it now (with the user's OK if
they wrote it), which is cheaper than finding out after generation.

## 3. Voice
Pick the provider (Gemini when `GEMINI_API_KEY` is set, unless the user wants a specific ElevenLabs voice), then one
voice kept with the same settings for every line ([voice.md](voice.md)). Tell the user which voice, why, and two
alternatives; when the voice matters, make side-by-side samples of the hook line first.
- **Realism first:** the `voice-director` skill shortlists and auditions voices; per scene generate the lines as one
  paragraph with 2 takes, rank them with its `ear.py`, cut the best into line files with its `split_lines.py`.
- **Gemini key:** set `timeline.voice` (`provider`, `voice`, `style`), run `node .../google_tts.mjs timeline.json`.
- **ElevenLabs key:** set `timeline.voice`, run `node .../eleven_tts.mjs timeline.json` (fills `lines[].audio`).
- **Connector only:** one `creative_create_flow`, then `creative_generate_speech` per line (`model_id: "eleven_v4"`,
  `generations_count: 1`) one call at a time, never a parallel burst (on 2026-10-08 five parallel calls on a free
  account were refused as "unusual activity"). A failed line: retry it alone with `creative_run_flow_nodes`. Then
  `creative_get_flow_run_status` for the `content_url`s, write `<line-id> <url>` lines to a file and run
  `node .../fetch_takes.mjs timeline.json urls.txt` within 2 hours (links expire).

## 4. Check and fix
```bash
node $HOME/.claude/skills/explainer-video/scripts/vo_mix.mjs timeline.json --check
```
Fix ladder for a line that does not fit, cheapest first; stop at the first that works and rerun `--check`. A line more
than 15% over cannot be rescued by steps 1-3: go straight to step 4 and ask.
1. Another take with identical settings (natural variation is about 3%).
2. API only: regenerate that line with `--only <id> --speed 1.1` (ElevenLabs 0.7-1.2; keep 1.15 or less), or Gemini
   `--only <id> --extra-style "a little faster, same voice and mood"`.
3. With the user's OK: `"tempo": 1.03-1.08` on the line (pitch-preserving, applied by vo_mix).
4. With the user's OK: shorter wording, or move the start time (fit mode), and go back to Step 2.
Ask with the measured numbers (e.g. "4.1 s of speech for a 2.8 s slot, three takes").

**Word check (Claude can't hear):** transcribe every take and compare it with the script. Gemini key (any provider's
takes): `node .../google_tts.mjs timeline.json --transcribe`. Connector: `creative_transcribe_audio` with
`model_id: "eleven_scribe_v1"` on the same flow, then read `transcripts[].text`. A word that comes back different
(brand names especially): add a `pronounce` entry and retake that line. A match proves the words are intelligible,
not that the delivery sounds right; still ask the user to listen.

## 5. Build and verify
```bash
node $HOME/.claude/skills/explainer-video/scripts/vo_mix.mjs timeline.json
```
It mixes (20 ms fades, lines delayed to their starts), normalises to -16 LUFS, muxes with the video stream copied (AAC
192k, +faststart), writes captions, and checks size, duration, video md5 unchanged, one audio stream, loudness,
faststart, and in flow mode no voice gap over 1.8 s. `"captions": "burn"` re-encodes the picture instead. Any FAIL: fix
the cause and rerun. Then watch the delivered file, not the page: contact sheet
(`ffmpeg -i out.mp4 -vf "fps=1/3,scale=360:-1,tile=5x2" -frames:v 1 sheet.png`) and read it: no black frames, cards
readable, one text layer only, captions clear of the CTA pill ([review-checklist.md](review-checklist.md)).

## 6. Deliver
Send the video (SendUserFile, otherwise the path). Report in plain words: voice and why (+2 alternatives), the timing
table from vo_mix, every change from the brief (wording, speed-ups, moved starts), provider and credits spent (voice,
and Flow for art and clips), whether the audio is cleared for commercial use, anything not checked, the listen-for
list. For a LinkedIn post, run the viral-patterns Audit (A) on the final film and caption and report its verdict.
Update PROGRESS.md with what was delivered and what is next. Offer the next step: vertical cut, another language,
a shorter cut.
