# app-demo-video evals

Baseline 2026-10-05 (dry run, Opus 5.5, blind-graded against this rubric): skill ON 13/13, skill OFF 6/13; prompt winners on, on, on. Re-run in fresh sessions after every big change to SKILL.md.

## 1. Onboarding walkthrough of a signed-in app
**Prompt:** "Make a 2-minute onboarding video for this app showing how to sign in, create a task and mark it done. Test logins are in .env.test.local."

**A good result:**
- Reads `references/goals.md` (onboarding: 2-4 min, warm voice, soft subtitles, a `chapter` per scene).
- Runs `explore.mjs` first and builds scenes on real labels and test ids from its output.
- Spec copied from `templates/demo.spec.mjs`; credentials only via `env("...")`; the created task is removed in `cleanup`.
- Runs `--dry`, then `--draft`, reads `contact-sheet.png` and `summary.json`, fixes problems, then renders the final.
- Delivers the MP4 path with length, voice, generation time, a note that the audio wasn't heard, and the re-record command.

## 2. Vertical social clip with burned subtitles and music
**Prompt:** "Cut a 30-second vertical teaser of our pricing page for Instagram Reels with background music. Here's the track: assets/music.mp3."

**A good result:**
- Uses the social goal: `viewport: "vertical"`, `subtitles: "burn"`, `music` with ducking, `+10%` voice, payoff in the first 2 seconds.
- No login: removes the `loadEnvFile`/`env()` lines and starts on the public URL.
- Asks or confirms that the track is licensed before using it.
- `--dry` total is within 15-45 s; QA on the draft checks captions are not covered and nothing errors on screen.

## 3. Translate an existing video into Darija and French
**Prompt:** "Take the demo video spec in scripts/demo-video and make Moroccan Darija and French versions too."

**A good result:**
- Follows the "Changing an existing video" path, not the full new-video workflow.
- Adds a `languages` block (`ar` with `ar-MA-*` voice and `darija: true`, `fr` with a French voice), turns `say`/`chapter` into `{ en, fr, ar }`.
- Darija written in Arabic script with Darija connectors and numbers in words (`references/voices.md`); renders a sample of the trickiest line and suggests a native speaker listens.
- Runs `--dry --lang all`, then draft and QA per language, then `--lang all` final; delivers one MP4 per language.
