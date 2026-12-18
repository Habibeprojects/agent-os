---
name: note
description: Parks the user's feedback about a skill in that skill's own NOTES.md without breaking their flow, then folds all parked notes into the skill at once when they say apply. Use when the user types /note, says "note this for the X skill", "park this", "fix that skill later", or says "apply notes" / "/note apply X".
---

# /note: a fix backlog for skills

Must hold, every time:
- **Parking never edits SKILL.md.** It only appends to the skill's `NOTES.md`.
- **Applying changes nothing until the user approves the shown diff.** Back up first.
- Follow `~/.claude/standards/skill-rules.md` when applying (the 13 skill rules win over anything here).
- Feedback that reaches beyond one skill (a general preference or a lesson about the machine) belongs to the `grow-with-me` skill, not here: say so in one line and hand it over.

Which job? Parking a note: follow A. Applying notes: follow B.

## A. Park a note (fast: one line back to the user, then return to the work)

1. Find the skill: the name they gave, else the skill that produced the output they are reacting to. If it is still unclear, ask once with the 3 most likely names.
2. Append to `~/.claude/skills/<skill>/NOTES.md` (create it with a `# Notes` heading if missing). Default template, use judgment on wording:
   ```
   - YYYY-MM-DD | <their feedback, in their words> | about: <the output or step it refers to>
   ```
3. Reply in one line: `Parked for /<skill> (N notes waiting).` Then carry on with the task they were doing.

## B. Apply notes ("apply notes", "/note apply <skill>", or no skill named = every skill with open notes)

Copy and tick:
- [ ] 1. Read the skill's `SKILL.md` and its open notes in `NOTES.md`
- [ ] 2. For each note, find the principle behind it: why the output missed, not just what to patch
- [ ] 3. Draft the smallest change that encodes those principles. Prefer rewording or replacing a rule around its reason over adding a new rule. A good fix often makes the skill shorter
- [ ] 4. Check the draft against the 13 skill rules (especially: body under 500 lines, must-hold rules near the top, no reasoning echo). If anything fails, return to Step 3
- [ ] 5. Show the user the diff, plus one line per note saying how it is covered. Wait for their OK
- [ ] 6. On OK: copy the old `SKILL.md` to `~/.claude/backups/<date>-note-apply/<skill>.SKILL.md`, write the change, then move the applied notes under `## Applied <date>` in `NOTES.md` with a one-line "what changed"
- [ ] 7. Re-read the changed skill once. If a note is still not covered, return to Step 3

If they reject the diff, keep the notes open and ask what to change.

## Needs

Nothing to install. Works on any skill folder under `~/.claude/skills/`.