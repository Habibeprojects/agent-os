---
name: os-close
description: Wraps up a work session in the owner's OS by writing only what changed — decisions, lessons, open loops, project status, the memory index and a proof-log line — so the next agent starts informed. Use when a task or session ends, when the owner says "done", "wrap up", "save this", "close", or before compaction or a break.
---
# os-close
**Never commit, push or write to a client's Drive here.** Offer "Commit OS updates? (y/n)" at the end. One fact lives in one file. No secrets, income figures or patient data.

## Checklist (copy and tick)
```
- [ ] 1 decisions   - [ ] 2 lessons   - [ ] 3 open loops   - [ ] 4 project map
- [ ] 5 context     - [ ] 6 memory index   - [ ] 7 proof log   - [ ] 8 team tracker
```
1. **Decisions** — every choice the owner made → prepend `YYYY-MM-DD — decision — why — who` to `memory/decisions.md`.
2. **Lessons** — anything that took > 15 min, or a correction he gave twice → `memory/lessons.md` (right section, `[source]`). A correction given twice also triggers `calibrate`.
3. **Open loops** — unfinished → new row in `memory/open-loops.md` (next OL-ID, owner H/A). Finished → `done YYYY-MM-DD`.
4. **Project map** — status, repo, branch or live URL changed → update the line in `projects/PROJECTS.md`.
5. **Context** — durable fact about the owner, a client or a business → the right `context/*.md` or `areas/*.md`.
6. **Memory index** — every new file or new section you created gets one line in `memory/INDEX.md` (`python scripts/os.py index --check` lists missing ones).
7. **Proof log** — run `python scripts/os.py track` first (free, no model: it reads today's agent sessions and commits into the activity ledger and prints the day's timeline), then run `proof-log` (one line: BUILT · LEARNED · NEXT) using that timeline as the evidence.
8. **Shared tracker** → if you share work with a partner, log to the shared task tracker if its MCP/key works; otherwise list the items to log.
9. Check: `python scripts/os.py secrets` passes. If it fails, remove the secret and go back to the step that wrote it.
10. Reply with a ≤ 5-line summary of what you wrote, then offer the commit.

## Before a break (compaction)
Tell the owner: "Run `/compact keep decisions, client names, changed paths, open TODOs, approval states`" — or `/clear` if the task is done. The cache goes cold after about an hour.
