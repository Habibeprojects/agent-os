# Long and tightly timed videos (3-6 min, pre-made voice)

Lessons from a long product tour (6 takes, 3 fresh-eye reviews). Each line is a mistake that cost a take.

## Contents
- Recording conditions
- Pre-made voice and captions
- Timing actions to words
- Demo data
- Compositing on top (mascot, cards)
- Review loop

## Recording conditions
- **Record against a production build** (`next build` + `next start`), not the dev server: dev compiled routes on first
  visit (10-30 s silences) and restarted on memory mid-take. Warm every route and panel once in `setup` anyway.
- **Keep the machine idle while recording.** A starved recorder drops frames without filling the time: the picture
  drifts ahead of the voice (take 5: 12 s by the end). Never encode, composite or transcribe during a take. The engine
  prints `RECORDING FAILED: … frames were dropped` when the video is shorter than its timeline: record again.
- **Flaky network to the backend:** wrap sign-ins in a retry, and wrap the whole run in a script that retries a failed
  take and re-runs `cleanup` if its own cleanup failed.
- **Dates and time zones:** the machine clock, the browser `timezoneId`, the workspace zone and the test user's own zone
  can disagree near midnight ("due today" shown as tomorrow, empty Today tiles). Check in `setup` that every zone the app
  uses gives the same date, and refuse to record otherwise.

## Pre-made voice and captions
- A voice file that starts with a silent lead-in (to let a page load) makes even-spread captions run early. Run
  [../scripts/align_captions.py](../scripts/align_captions.py) on the scenes' audio: it writes `<audio>.srt` beside each
  file, which the engine uses. Re-run it after any change to a voice file or its lead-in.
- Keep lead-ins short (~0.8 s; ~1.1 s for heavy pages). 1.3 s left 2-3 s of dead air at every section join.
- Phrases end at punctuation followed by a space: `example.com` stays whole. Burned captions are one solid box per line.

## Timing actions to words
- Use the aligner's `--words-dir` output to time actions to words: `at(line, "On Friday")` = seconds into the file;
  a clock started with the scene waits until then. Hand-tuned `pause()` chains drift whenever a load is slower.
- The engine's cursor glides and `navClick`/`goto` (they wait for network idle) cost 1-10 s. Where a beat must land on a
  word: plain Playwright `.click()` on the link, `page.goto(url, { waitUntil: "domcontentloaded" })` plus a wait for
  the element, `keyboard.press("Escape")`, and `cursorStep: 40`.
- Open slow panels behind something already on screen (an overlay, the previous page's end) so the next line starts on
  loaded content, not "Loading…".
- `highlight` and `callout` are fixed-position boxes that outlive what they point at: a highlight left when a dialog
  closes or the page scrolls shows as a stray box. Let it finish, or leave the page with a navigation.
- Never outline an element taller than the screen: only two stray lines show.

## Demo data
- Seed so every widget the narration names has content (all four "Today" tiles, a decision, an overdue task).
- Archiving in `cleanup` does not clear append-only history (activity logs, AI inbox, journey events): every run adds
  to it and repeats show up on camera ("55 actions on one task"). Check the pages that show history before the final;
  a fresh demo workspace or clearing that history needs the user's OK.
- Fixture data from other tests lives in the same accounts (workspace switchers, client lists): point at those controls,
  don't open them.
- A terminal or other mock shown over the app holds only real output (the real command, the tool's real response with
  ids and emails stripped, secrets masked); say in the narration only what the tool really returns.

## Compositing on top (mascot, cards)
- Transparent card panels need a solid layer under them, or the next page shows through while it loads.
- Time windows are half-open (`gte(t,a)*lt(t,b)`): `between()` includes both ends and two cards share a frame.
- Start a full-screen card ~0.2 s before its scene; the recorder's blank card shows a few frames early.

## Review loop
- A fresh agent reviews every candidate with the script, the scene timeline and the word timings; it checks caption
  sync per line, screen-vs-narration per scene, privacy, chapters (each at least 10 s, or YouTube drops the list),
  pauses and loudness. Fix, re-record, review again until SHIP.
