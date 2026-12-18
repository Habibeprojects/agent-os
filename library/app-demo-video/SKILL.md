---
name: app-demo-video
description: Records narrated walkthrough videos of any web app. Drives the app in a real browser like a user, with a visible cursor, adds an AI or human voice-over with subtitles and chapters, and outputs a finished MP4 with a thumbnail and optional GIF, in one or several languages (including Moroccan Darija, French and English) from a single script. Use when the user wants a demo video, product walkthrough, tutorial, onboarding video, screencast, explainer, a video with voice-over, "record the app" or "show how to use it", a sales or investor demo, a release or what's-new video, a social clip, a support how-to or a bug-reproduction recording, in this project or any other. Also use when the user wants to re-record an existing demo video, change its voice, language, length or goal, translate it, or make a shorter cut.
---

# App demo video

Turns a web app into a narrated walkthrough MP4. The engine lives in this skill; each project only
keeps a small **demo spec** (the story: scenes, narration, actions, voice, format).

## Rules that always hold
- **Test accounts only.** Read credentials from the project's env file with `env("NAME")`; never write them into the
  spec, never read them aloud, never record a real user's account. The video gets shared, so anything on screen is public.
- **Nothing irreversible or outward-facing on camera:** no real payments, emails, invitations to real people,
  approving or rejecting real requests, or deleting data the spec didn't create. Point at those controls with
  `d.highlight` or `d.callout` instead. A recording run cannot be undone.
- **Leave the app's data as you found it.** Seed off camera in `setup`; remove seeded items *and* items the scenes
  create in `cleanup` (it runs even if a scene fails). If the log shows `CLEANUP FAILED`, remove the leftovers by hand.
- **Never deliver without QA** (Step 7): read the contact sheet and `summary.json` first. Claude can't hear the
  audio, so say so on delivery and offer a voice sample when the voice matters.
- **Licensed music only**, and clone a voice (`voices.mjs --gemini-clone`) only with the speaker's explicit consent.
- **Files are the memory.** Next to the spec keep BRIEF.md (goal, audience, paid voices accepted) and PROGRESS.md
  (what was recorded, what failed, the next step) from the explainer-video kit's `templates/project/`, so another chat
  can re-record or translate without asking again.
- **Keep the machine idle while recording.** A busy CPU drops frames and the picture drifts ahead of the voice; the
  engine prints `RECORDING FAILED: … frames were dropped` when that happens. Record again; never encode during a take.

## Needs
Check once per machine or project; the scripts print the install line when something is missing.
- **Node.js 18+** (the scripts use top-level `await` and `fetch`).
- **ffmpeg and ffprobe** on PATH: `winget install Gyan.FFmpeg` or `choco install ffmpeg` (Windows), `brew install ffmpeg` (macOS). Check with `ffmpeg -version`.
- **Playwright with Chromium, in the project:** `npm i -D playwright && npx playwright install chromium`.
  Always run the scripts **from the project root** so Playwright resolves from its `node_modules`.
- **Python 3 with edge-tts** for the default natural voices: `python -m pip install edge-tts` (needs internet).
- Optional: `pip install faster-whisper` for `align_captions.py` (timed captions for pre-made voice files).
- Optional: `GEMINI_API_KEY` (Google AI Studio, paid per use) for `voice.engine: "gemini"`; Windows PowerShell for the
  offline `sapi` voices; on a Mac set `encoder: "videotoolbox"` for much faster encoding.

## Files
Paths below are relative to this skill folder (`$HOME/.claude/skills/app-demo-video/`).
- [scripts/run.mjs](scripts/run.mjs): the CLI. `node run.mjs <spec> [--dry] [--draft] [--lang code|all] [--only a,b] [--no-cache] [--headed]`
- [scripts/engine.mjs](scripts/engine.mjs): recording engine (voice, cursor, effects, record, mix, extras, QA files).
- [scripts/tts_batch.py](scripts/tts_batch.py): generates all voice clips in one Python process (called by the engine).
- [scripts/explore.mjs](scripts/explore.mjs): maps an app's pages, controls and test ids before scenes are written.
- [scripts/voices.mjs](scripts/voices.mjs): lists voices, renders voice samples, makes Gemini custom voices.
- [templates/demo.spec.mjs](templates/demo.spec.mjs): starter spec with every option commented. **Default:** copy it and
  change anything; only the shape is fixed (a default export with `baseUrl` and a non-empty `scenes` array, each scene with a unique `id`).
- [templates/example-app.spec.mjs](templates/example-app.spec.mjs): full worked example (two accounts, seeded
  data, cleanup, chapters). **Reference only:** borrow patterns, don't copy its story or data.
- [references/goals.md](references/goals.md): story structure, length, tone, format and extras per goal; narration examples.
- [references/voices.md](references/voices.md): engines, tuning, voices per language, Moroccan Darija, pronunciation, several languages, cache.
- [references/spec-api.md](references/spec-api.md): every spec field, CLI flag, `d` helper and output file; run times; troubleshooting.
- [references/long-tours.md](references/long-tours.md): 3-6 minute tours with a pre-made voice: production build, idle
  machine, word-timed captions and actions, demo data that piles up across runs, compositing a mascot on top. **Read it
  before writing any spec longer than ~2 minutes or with `audio:` files.**
- [scripts/align_captions.py](scripts/align_captions.py): writes `<audio>.srt` (and word timings) for scenes with `audio:` files.

## What it can do (so it can be offered)
- **Voice:** 400+ natural edge-tts voices in 100+ languages, including Moroccan Arabic, French and English; Gemini
  directable voices; Windows offline voices; a human recording per scene; per-scene speakers; speed and pitch; a
  pronunciation dictionary that fixes the spoken form without touching the subtitles.
- **Languages:** one spec produces a video per language (`--lang all`), each with its own voice, subtitles and chapters.
- **On screen:** visible cursor and click ripples, visible typing, `highlight`, `callout` bubbles, Screen-Studio-style
  `zoom`, `press` with keyboard-shortcut keycaps, title cards with a logo.
- **Output:** MP4 (H.264/AAC, loudness levelled to -16 LUFS), soft or burned subtitles plus an .srt, embedded chapters
  and a YouTube chapter list, a thumbnail, a GIF preview, ducked background music with fades.
- **Formats:** desktop 16:9, HD, laptop, mobile, vertical 9:16, square, or a custom size.
- **Speed:** voice clips generated in parallel (about 7 s for 10 clips) and cached (about 2 s on reruns), `--draft`
  encoding (2.7x faster), hardware encoders, `--only` to fix single scenes.

## Pick the path
- **New video?** Follow the workflow below from Step 1.
- **Changing an existing video?** Open its spec, make the change from "Changing an existing video" at the end, then
  continue from Step 5 (dry run) and complete Steps 6-8.

## Workflow

Copy and tick:
```
- [ ] 1. Brief settled: goal, URL, test account, voice, languages, format
- [ ] 2. Needs checked (ffmpeg, Playwright, edge-tts)
- [ ] 3. App explored and screenshots read
- [ ] 4. Spec written (env() credentials, nothing outward-facing, setup + cleanup)
- [ ] 5. --dry passes: lengths fit the goal          -> if not, back to Step 4
- [ ] 6. --draft renders with no failed scene         -> if a scene fails, fix it (Step 4) and re-run it with --only
- [ ] 7. QA passes on the draft, then on the final    -> if not, back to Step 4 (story, actions) or Step 3 (selectors)
- [ ] 8. Delivered with summary
```

### 1. Brief
Settle these from the request or use the defaults; only ask about what really changes the video.
- **Goal and audience:** read [references/goals.md](references/goals.md). It sets length, story order, tone, format and extras.
- **URL:** prefer the deployed app when it exists; otherwise a local dev server.
- **Accounts:** a test account whose credentials are in the project's env file (see the rules at the top).
- **Voice and languages:** default `en-US-AndrewMultilingualNeural` at `+4%`; others in [references/voices.md](references/voices.md).
  If the user cares about the voice, render 2-3 samples with `voices.mjs --sample` and let them choose.
  Several audiences: a `languages` block, one video each.
- **Format:** desktop 16:9 by default; vertical for social media; mobile when the product is used on phones.

### 2. Needs
Run the checks in "Needs" above once per machine or project.

### 3. Explore the app
```bash
node $HOME/.claude/skills/app-demo-video/scripts/explore.mjs --url <URL> --env-file .env.test.local --email-env TEST_USER_EMAIL --password-env TEST_USER_PASSWORD
```
Public pages only (no login): `explore.mjs --url <URL> --paths /,/pricing,/login`. Output goes to
`scripts/demo-video/out/explore` (`--out` to change it); keep that folder in `.gitignore`.
**Windows:** run these commands from PowerShell. Git Bash rewrites arguments that start with `/` into Windows paths
(`--paths /login` became `C:/Program Files/Git/login`); in Git Bash, prefix the command with `MSYS_NO_PATHCONV=1`.

It prints each page's headings, actions, fields and `data-testid`s and saves screenshots. Look at the screenshots and
base scenes on real labels and test ids. Empty or ugly test data means realistic data should be seeded in `setup`.

### 4. Write the spec
Copy [templates/demo.spec.mjs](templates/demo.spec.mjs) to `scripts/demo-video/demo.spec.mjs` in the project and add the
output folder to `.gitignore`. Write the story in the goal's structure; field and helper details are in
[references/spec-api.md](references/spec-api.md).
- One scene = one idea = 1-3 spoken sentences, with the actions that happen *while* it is spoken. Give each scene a `chapter`.
- Narrate the *why*, use the exact UI labels, say numbers and URLs in words (examples in [references/goals.md](references/goals.md)).
  Add a `pronounce` entry for any brand word the voice misreads.
- `d.fill` for passwords and long text; `d.type` where watching the typing helps.
- No login in the video (public pages, a teaser)? Delete the template's `loadEnvFile`/`env()` lines and start on the public URL.
- Title cards: make `d.titleCard` the *first* action of its scene (otherwise that scene's subtitle shows over the previous
  page for a moment). Its `ms` is only an extra hold, because the scene already waits for its narration.
- Callouts: `position: "above"` when the bubble would cover the next field being typed into.
- Seed in `setup`, clean up in `cleanup`, and keep outward-facing controls to `highlight`/`callout` (rules at the top).
- Handle data-dependent UI with `if (await d.exists(...))`; live data changes between runs.

### 5. Dry run
```bash
node $HOME/.claude/skills/app-demo-video/scripts/run.mjs scripts/demo-video/demo.spec.mjs --dry
```
Seconds, cached: prints each scene's voice length, the chapters and the minimum video length. Compare the total with the
goal's length in [references/goals.md](references/goals.md). Too long, too short or a misread word: return to Step 4 and
repeat (only changed lines regenerate).

### 6. Draft render
```bash
node $HOME/.claude/skills/app-demo-video/scripts/run.mjs scripts/demo-video/demo.spec.mjs --draft
```
If a scene fails, read `FAILED-<scene>.png`, fix the spec (Step 4), and re-test just that scene with
`--only <scene> --draft` until it passes; then render the full draft again.

### 7. QA (draft first, then the final)
Check the draft; fix and re-render until it passes; then render the final and check it once more.
1. **Read `contact-sheet.png`** (24 frames). Look for error pages, "Application error", empty states, a missing cursor,
   wrong accounts, and overlays covering content. For key moments extract a frame:
   `ffmpeg -ss <sec> -i video.mp4 -frames:v 1 f.png`.
2. **Read `summary.json`:** `audio.meanDb` should be about -20 to -28 dB, and no scene should print `← long silence`
   (fix with longer narration or shorter actions). `generation` shows where the time went.
3. **Confirm cleanup ran:** `cleanup (off camera)…` with no `CLEANUP FAILED`.
4. **No dropped frames, captions on the voice:** no `RECORDING FAILED` line; for 3+ scenes compare a frame just before
   and just after a line's first word: the caption appears with the word, and what the line names is on screen.
5. **History pages:** inbox, activity and timeline pages show only this run's actions, not every earlier take's.

Any check fails: return to Step 4 (story, actions, timing) or Step 3 (wrong selectors), re-render with `--draft`, and check
again. When the draft passes, render the final (drop `--draft`; add `--lang all` for every language) and repeat checks 1-3:
```bash
node $HOME/.claude/skills/app-demo-video/scripts/run.mjs scripts/demo-video/demo.spec.mjs
```
Add a `demo:video` npm script to the project if the user will re-record it.

### 8. Deliver
Copy the MP4 (plus the thumbnail, GIF and chapter list if made) somewhere easy to find: the Desktop, or wherever the
user asked. Send it (SendUserFile when the session has it, otherwise give the path) and summarize: length, voice,
languages, format, what it covers, anything left out on purpose, the real generation time (from `summary.json`), that
the audio wasn't heard by Claude, and how to re-record it (the npm script or command, and where to change voice and wording).

## Changing an existing video
Then continue from Step 5.
- **Voice or speed:** change `voice.name` or `voice.rate` (per scene also possible).
- **Language:** add a `languages` block, turn `say` and `chapter` into `{ en, fr, … }`, then run with `--lang all`.
- **Goal or length:** restructure the scenes using [references/goals.md](references/goals.md). For a shorter cut, keep the
  key scenes and switch to a vertical `viewport`.
- **Music:** `music: { file, volume: 0.12 }`, licensed tracks only.
- **Human voice:** record one clip per scene and set `audio: "path.mp3"` on each scene.
