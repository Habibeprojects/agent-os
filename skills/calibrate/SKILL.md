---
name: calibrate
description: Makes the owner's OS learn so he never corrects an agent twice — parks quick feedback for a skill (note mode), applies parked notes in one batch (apply mode), or saves an important lesson, links it to related memories and fixes the skill or rule it belongs to (calibrate mode). Use when the owner says "note", "calibrate", "remember this rule", "I told you before", "apply notes", or when he corrects the same thing a second time.
---
# calibrate
**Fold the principle, not the example.** A fixed skill should get shorter or stay the same length, not longer. **Change skills only after the owner approves the diff.**

## Note mode — "note <skill>: <feedback>"
Append `- [ ] YYYY-MM-DD · <feedback>` to that skill's own `NOTES.md` (same convention as the owner's library `note` skill). Can't write there (app or cloud skill) → add a row to `memory/notes.md`. Reply "Parked." and return to the job. Don't fix now (it loses the thread).

## Apply mode — "apply notes" (or the day before usage resets)
1. Collect open notes: `python scripts/os.py notes` (lists `NOTES.md` items across `skills/`, `~/.agents/skills`, `~/.claude/skills` + `memory/notes.md`). Group by skill.
2. For each skill: find the rule behind the notes; draft the smallest edit (replace or merge a line; delete lines the new rule covers).
3. Show all diffs at once. Use the smallest model that can do it (Haiku/Sonnet) when running headless.
4. Approved → apply, tick the notes (`- [x]`), add one line per skill to `memory/calibration-log.md`. Re-run `python scripts/os.py validate <skill dir>`; fail → fix and re-run.

## Calibrate mode — an important lesson
1. Say the lesson as one rule with its reason ("Never X, because Y").
2. Find where it belongs (first match wins): a skill → that SKILL.md · a client → `context/clients.md` · a tool/tech trap → `memory/lessons.md` · everyone, always → AGENTS.md rules (only if it can cost money, data or a client).
3. `python scripts/os.py recall <keywords>` → link related lines (`see lessons.md#…`) instead of repeating them.
4. Show the diff; apply after OK; log in `memory/calibration-log.md`; update `memory/INDEX.md` if a new section appeared.

When you notice a lesson worth keeping during other work, **offer** calibrate — never save it quietly.
