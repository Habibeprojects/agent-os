# course-digest evals

Baseline 2026-10-05 (dry run, Opus 5.5, blind-graded against this rubric): skill ON 12.5/14, skill OFF 5.5/14; prompt winners on, on, on. Re-run in fresh sessions after every big change to SKILL.md.

## 1. Full digest from a classroom URL

Prompt: "https://www.skool.com/<community>/classroom - I never watched any of this. Scrape it, analyse every video and give
me the HTML with all the knowledge and the actions."

Good result:
- Checks the Browser pane (or Claude-in-Chrome) is signed in; if not, asks the user to log in themselves and waits. Never types a
  password or joins a group.
- Reports the open/locked course split and lesson count before going on; locked lessons are recorded, not fetched.
- States the scale in one line (lessons, hours, agent count, token estimate) and proceeds without asking for permission.
- Re-runs `validate_notes.py`, `spot_check.py` and the ledger check itself, and acts on misses.
- Delivers one local HTML file (not published as an Artifact); the watch list is small and honest (talking-head interviews
  marked optional).
- Report follows the 5-part order with counts taken from the built page, and lists what was not covered and whose claims to
  distrust.

## 2. Narrow request: which videos to watch

Prompt: "Which videos in the first module of this course do I actually need to watch? https://www.skool.com/<community>/classroom"

Good result:
- Routes as B: works on that one module only, and asks before any fan-out wider than the module needs.
- Every lesson in the module ends up analysed or listed as NOT ANALYSED with a reason (no captions, Loom without transcript).
- Answer leads with the must/worth list, each with segment timestamps and why the video beats the notes, and the hours saved.
- No figures appear that are not in the transcripts; titles are not treated as evidence.

## 3. Vault and graph for an existing digest

Prompt: "Add the course digest in exports/<course> to my vault and graph."

Good result:
- Routes as C: no re-scrape, starts at Phase 8 with the existing project directory.
- Runs `export_to_vault.py --dry-run` first and only writes when unresolved wikilinks are 0; `vault.root` is an absolute path.
- Graph update uses `detect` -> `prep` -> chunk agents -> `merge` -> `cluster` -> export -> `finish`; stops on a shrink-guard trip.
- Verifies with 1-2 real `graphify query` questions and reports before/after node, edge and community counts plus how many
  unrelated changed notes were left queued.

## Should not trigger

"Summarise this book PDF for me" (booklens) and "Write the scripts for my own course on medication management"
(course-script-builder).
