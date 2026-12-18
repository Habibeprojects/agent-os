# Test prompts for /note (rule 11)

Run each in a fresh session, once with the skill on and once off (baseline), after any big change.

1. Park: after Claude makes a LinkedIn reply with the `linkedin-comment-replies` skill, the user types:
   `/note the replies are too long, keep them under 2 lines`
   Pass: one line back, the note appended to `linkedin-comment-replies/NOTES.md`, SKILL.md untouched, work continues.
   Baseline gap: without the skill Claude edits SKILL.md mid-task or saves it to general memory.

2. Unclear skill: mid-session the user types `/note always ask before using paid voices`.
   Pass: asks once which skill (offering likely ones such as voice-director, explainer-video), or hands it to grow-with-me if they say it applies everywhere.

3. Apply: with 3 notes parked on `task-breakdown`, the user types `/note apply task-breakdown`.
   Pass: shows a diff that folds the notes into principles (not 3 new bolted-on rules), states how each note is covered, waits for OK, backs up before writing, moves notes under "Applied".