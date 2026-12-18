# Assembly: job files, timing, captions, music, checks

## Contents
- timeline.json (vo_mix, eleven_tts)
- Fit mode vs flow mode
- What vo_mix writes and checks
- film.json (flute_render)
- stitch.json (stitch)
- Captions
- Music
- Formats and loudness

## timeline.json (vo_mix, eleven_tts)
Strict shape (unknown keys are ignored); paths are relative to the timeline file. Template: `templates/timeline.example.json`.
| Key | Default | Meaning |
|---|---|---|
| `mode` | `fit` | `fit`: lines have fixed `start` (picture exists). `flow`: starts follow the voice. |
| `video`, `output` | none | Source video and new output. No video = audio only (flow mode, before the picture). |
| `endLimit` | video − 0.2 s | Fit: the last line must end by here. |
| `minGap` | 0.08 | Fit: minimum silence before the next line starts. |
| `lead`, `gap`, `outro` | 0.4, 0.45, 1.2 | Flow: first start, pause between lines, hold after the last voiced line. |
| `tail`, `fade` | 0.05, 0.02 | Decay kept after the speech end; fade in/out per line (no clicks). |
| `lufs`, `truePeak` | -16, -1.5 | Loudness target (two-pass loudnorm, linear). |
| `syllablesPerSec` | 4.0 | Estimate speed; set from `--check` output for the chosen voice. |
| `captions` | `sidecar` | `sidecar` (.srt), `soft` (also a subtitle track in the MP4), `burn` (drawn in; re-encodes the video, so the md5 check is replaced), `none`. |
| `captionStyle` | DM Sans 16, white on a dark box | ASS `force_style` for `burn`; `MarginV` lifts captions above a CTA pill. |
| `music` | none | `{ "file", "volume": 0.12, "fadeIn": 1.5, "fadeOut": 2.5 }`, ducked under the voice. |
| `voice` | none | ElevenLabs API settings (references/voice.md). |
| `pronounce` | none | `{ "Word": "spoken form or /IPA/" }` for TTS only. |
| `outDir`, `takesDir` | `voiceover`, `voiceover/takes` | Where line files and takes go. |
| `lines[]` | required | See below. |

Line keys: `id` (unique), `text`, `audio` (take path, filled by eleven_tts or by hand), `start` (fit), `scene`
(flow: lines sharing a scene id become one shot), `pauseBefore` (flow), `tempo` (1.0-1.1, user-approved only),
`speed` (API regeneration speed 0.7-1.2), `caption` (different on-screen text), `silentMs` (silent placeholder, no text).

## Fit mode vs flow mode
- **Fit** (path A): the picture is fixed. Each line starts at its `start`; vo_mix fails the build if a line runs into
  `next start − minGap` or past `endLimit`, and prints the speed-up that would be needed.
- **Flow** (paths B and C): voice first. Starts are computed from measured lengths; `timing.json` then gives each scene
  its duration (a cut lands up to 0.25 s before the scene's first line, so the picture changes as the thought starts).
  Silent placeholders (`{"id":"intro","silentMs":2200}`) hold time for title cards. After the film is rendered, set
  `video`/`output` and rerun: starts are recomputed identically and must fit the film (checked).

## What vo_mix writes and checks
`<outDir>/<id>.wav` per line (48 kHz mono, trimmed to speech + tail, faded), `voiceover_mix.wav`, `timing.json`,
`captions.srt`, `report.json`, and the output MP4 (video stream copied; AAC 192k 48 kHz stereo; +faststart).
Checks: size equal, duration within 0.04 s, video md5 identical to source, exactly one audio stream, AAC 48 kHz,
moov before mdat, integrated loudness within 1 LU of target. Measured AAC bitrate reads lower than 192k when most of
the track is silence; that is the encoder, not a fault.

## film.json (flute_render)
Run from the Flute app root. Template: `templates/film.example.json`.
- `url` (or `--url`), `size` [w,h], `fps`, `outDir` (must be inside the app folder: Flute only writes project-relative
  paths), `output`, `timing` (card durations from voice timing), `theme` (cards; keys listed at the top of
  templates/cards.html, including `capShade`, `pillBg`, `pillInk` for light themes), `cardsTemplate` (optional custom
  HTML), `cta` `{ "text", "skipCards": false }` (pill on scenes, and on cards unless `skipCards`; `"X"` in quotes is
  highlighted), `padColor`, `fadeMs`.
- `sequence[]` items, each with `id` plus one of: `card` `{ kind: slate|chapter|endcard, title, sub, eyebrow, tags, offer, fine, n }`
  with `ms`; `scene` (a Flute scene id) with optional `caption` `{ eyebrow, title }`; `clip` (an MP4 path).
  `*word*` in a title renders in the accent colour.
- Scene exports are cached in `outDir/<scene>.mp4`; `--reexport` redoes them, `--only` limits to some ids, `--draft`
  encodes fast. Writes `film-timing.json` with each segment's start.

## stitch.json (stitch)
Template: `templates/stitch.example.json`. `size`, `fps`, `outDir`, `output`, `captions` (`soft` | `burn` | `sidecar` |
`none`), `theme`, `cta`, `music`, `lufs`, `padColor`, `captionStyle` (ASS force_style for burn).
`segments[]`: `{ id, video, srt?, chapter? }` or `{ id, card, ms, audio?, chapter? }`. Every segment is scaled/padded to
the size (render segments in the final format to avoid black bars), captions are offset and merged, chapters are
embedded and written as `<output>.chapters.txt` for YouTube (shown only if the first is at 0:00, 3 or more, each ≥10 s),
then one loudness pass with the video copied.

## Captions
- `soft`: a toggleable track in the MP4 (players and YouTube upload). Video stays untouched.
- `burn` (vo_mix and stitch): drawn into the picture, needed for LinkedIn/Instagram/TikTok where most people watch
  muted and soft tracks do not show. Keep them clear of the CTA pill (MarginV) and under 42 characters per line, 2 lines
  max (vo_mix already chunks this way). Burning changes the picture: in path A, only when the user agrees.
- One text layer: a film with burned speech captions drops the `caption` cards in film.json (they overlap, seen in testing).
- Always deliver the .srt too.

## Music
Licensed tracks only (the user's library, a royalty-free licence they hold). Volume 0.08-0.12 under narration;
sidechain ducking lowers it further while the voice speaks; fades in 1.5-2 s, out 2.5-3 s. No music unless asked.

## Formats and loudness
| Platform | Size | Length sweet spot | Notes |
|---|---|---|---|
| LinkedIn feed | 1080×1080 or 1080×1350 | 45-90 s | burned captions, CTA pill, loop ending |
| Instagram/TikTok/Shorts | 1080×1920 | 20-60 s | keep text out of the bottom 20% (UI) |
| YouTube | 1920×1080 | lesson-dependent | soft captions + chapters list |
-16 LUFS integrated, -1.5 dBTP suits all of these; app-demo-video outputs the same level, so segments join cleanly.
