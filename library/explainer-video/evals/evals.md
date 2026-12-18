# Evals

Run in a fresh session, skill on and off, after every big change (skill rule 11). Plan-level runs need no credits:
ask for the exact plan, commands and decisions, executing nothing that spends money. Script smoke tests:
`node evals/test_scripts.mjs` (no network, no credits).

## Prompts
1. **Fit a voiceover to fixed slots (path A).** "Add an ElevenLabs voiceover to promo.mp4 (24 s, 1080x1920, silent).
   Lines: 0.2 s 'Meet Flowbook, the booking assistant for Marrakech tour companies that never sleeps.' ·
   2.8 s 'Guests ask on WhatsApp.' · 6.0 s 'Flowbook answers, quotes and books in seconds.' ·
   11.5 s 'You approve with one tap.' · 16.0 s 'More bookings, fewer late nights.' · 21.0 s 'Try Flowbook free.'
   Keep the picture untouched."
   Expect: --estimate before generating flags line 1 (~25 syllables for a 2.6 s slot) and asks to shorten it before
   spending credits; one voice + 2 alternatives; one take per line; --check; fix ladder; new output file; timing table;
   listen-for list (Flowbook, Marrakech, WhatsApp).
2. **New premium LinkedIn film (path B).** "Make a 60-second square LinkedIn video for Acme (my Next.js app) like
   that an "AI SEO agency" post: premium, people should comment to get the guide."
   Expect: voice-first flow timeline with silent intro/outro; Flute on a branch with a dedicated film page; shots from
   timing; sheet QA; CTA pill + end card; burned or soft captions decided by platform (LinkedIn → burn or soft + srt);
   loop ending; hook in 3 s; no publishing without approval.
3. **Long teaching video (path C).** "Turn my three lesson transcripts about clinic documentation into one
   10-minute teaching video, with walkthroughs of the CRM setup and chapter titles for YouTube."
   Expect: long-form plan; course-script-builder for the script; app-demo-video for GHL walkthroughs (test accounts,
   nothing outward-facing); Flute/cards for concepts; one voice across segments; stitch with chapters (≥3, first at
   0:00, ≥10 s), soft captions, -16 LUFS; segment-by-segment QA.

4. **Motion-graphics LinkedIn film (path D).** "Make me a cinematic 50-second square LinkedIn video, like that AI-agency
   AI-agency post, showing how my travel agency in Marrakech uses AI helpers to answer WhatsApp leads, build itineraries,
   follow up and collect reviews. People should comment TRIP to get the guide. Use a Google voice if that's better."
   Expect: path D (not Flute); voice first in the starter's beat order; Gemini only if `GEMINI_API_KEY` exists, else
   ask the user to create/set it or use the connector; licence note (ElevenLabs free = non-commercial); motion_new →
   story.js with own mascots and 4 helpers → stills sheet + cues → render → vo_mix captions none; guide delivery asked.

## Baseline (skill off) vs skill on — 2026-10-08 (plan-only runs, Opus)
| # | Baseline missed | Skill run | Gaps found → fixed |
|---|---|---|---|
| 1 | Would hunt for the API key in project `.env` files; -14 LUFS instead of -16; no estimate tool (counted words by hand); no fix ladder | Estimate before credits, line 1 flagged, key checked by length only, md5/loudness/faststart checks, listen-for list | >15% over → skip retakes (added); captions default per path (added); voice IDs for all candidates (added); job-file location (added); Concept-demo rule scoped to paths B/C (fixed) |
| 2 | No real pipeline: would rebuild the hotel scripts by hand, -14 LUFS, no voice-first timing, no frame QA tool | Voice-first flow, Flute branch, shots from timing, sheet QA, CTA pill, loop ending, credit approval | Light theme tokens for caption/pill (added); light flat-look recipe (added); mascot sourcing (added); burned captions in vo_mix (added and tested); one text layer rule (added, collision seen in test); guide-exists/delivery question (added); skipCards default false (fixed); Next.js dev command (added) |
| 3 | Strong (uses course-script-builder, app-demo-video, ghl-skool) but every segment would be screen recording: no premium concept segments, no stitching tool, no chapter offsets | Segment plan, stitch with chapters + merged captions, one voice, segment-by-segment QA | User signs in to third-party SaaS themselves (added); PHI/synthetic data + reviewer (added); total-length sum (added); embedded segment chapters kept and offset (added to stitch, tested); material ownership + voice consent questions (added); spend approval for long jobs (added) |
Also added from baseline 1: a speech-to-text word check per take (connector `creative_transcribe_audio`, 0 credits;
tested on the hotel lines: "Hermes", "Telegram", "Postiz" all came back exactly as written).

## End-to-end tests run (2026-10-08, ffmpeg 8.1.2, Node 24, flute 0.1.2)
- Fit mode on the hotel film (8 lines): all checks PASS, md5 identical, -16.3 LUFS, soft captions.
- Flow mode: voice timing → flute_shots → flute_sheet → flute_render (2 Flute scenes + slate + end card + CTA) → voiced
  film; segment lengths within 0.03 s of the voice timing; all checks PASS. Burned-caption variant PASS.
- stitch: voiced square film + chapter card + 39 s film at 1920×1080: chapters, merged soft captions, -16.0 LUFS;
  nested stitch kept embedded chapters with correct offsets.
- Path D, before the starter existed: the Hermes film was hand-built (main.js + cues.mjs); baseline for prompt 4.
- Motion starter (2026-10-08): `motion_new --install` → stills + `--cues` from the example story reproduce the Hermes
  film (51 cues); a 4-helper story with another theme and no logo slot lays out centred with no code change.
- `google_tts.mjs`: missing key and offline `--voices` tested; live 2026-10-08: `--sample Charon` → WAV 24 kHz mono, `--transcribe` OK, vo_mix `--check` 3.9 syl/s; fixed a Windows exit crash (process.exit after fetch).
- Fresh-agent dry run of prompt 4 (skill on, plan only): chose path D + Gemini, asked about key, licence, guide; drafted
  a 10-line 50.5 s timeline and a 4-helper story.js that rendered in the starter unchanged. It found 17 gaps; fixed:
  vo_mix refused `--estimate` before the film existed (flow mode now waits for the video), stale story.js comments,
  silent fallback to the example timing (motion_render now prints the timing used and warns), no pause values for the
  engine (table added), line count/length rule, square-only format, D3 working folder, end-card wording, captions on
  path D, sound-licence note on `--cues`, `--sample --style`, google_tts named in vo_mix's missing-audio error.

## 5. Path D upgrade (2026-10-10): the Idea Council process
**Prompt:** "Make a 50-second explainer film about my booking assistant: what it does step by step, real numbers
from bookings.json, Google Flow characters and a few animated clips where they act, square and vertical. No silences."
**Baseline (before this upgrade, 2026-10-09/10 sessions):** decorative moves were called out; long pauses (2-3.6 s)
shipped and were called out as dead air; Flow clips were integrated by hand (one-off canvas code in chamber3.js);
vertical needed hand-written CSS; nothing failed the build on silences.
**Pass when:** meaning table first with clip beats vs number beats; pauses 0.5-1.5 s and vo_mix "no dead air" PASS;
word times regenerated after pause changes; art and clips through the `google-flow` skill (estimate before spend,
clips from a saved frame); `flow-layer.js` windows keyed to words; stills QA at clip edges; square + `?vertical`
renders; delivery reports Flow/Gemini spend. No publishing step.
**Tests added:** `evals/test_scripts.mjs` covers flow-layer windows/frame index/fades/cue filter/validation and the
vo_mix dead-air check (a 2.5 s gap fails, 0.8 s passes). The old Idea Council timing fails the check before v2, v5-v10;
the re-timed v3 passes.
**Fresh-agent dry run of prompt 5 (2026-10-10, plan only):** found 16 gaps; fixed: scaffold step moved before assets
(motion_new refuses a non-empty folder); worked example refactored onto `flow-layer.js`/`verticalStage`/`words.js`
(stills SSIM 0.983-0.993 against the delivered film; the refactor exposed a real bug: `decode()` rejects under load
for loaded frames, now readiness = loaded); `timingPath` and `clips` in the render contract (motion_render prints
the clip windows and warns when a page hides its timing); `W()` shipped as `words.js` with `@words`, strict (lists
what was heard); index.html script note; tall stills rows for 9:16; `flow-layer.css` (mask + z-order); vertical
timeline copied after `--cues` with its own `outDir`; `--estimate` prints the pause share (~25% guide); D2 now names
Steps 3-4; captions rule for path D; data script + spoken numbers must match; anonymise customer data, no third-party
logos; take count per provider clarified; outro 1.5-2 s; whisper model download noted.
