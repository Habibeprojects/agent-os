---
name: grill-me
description: Interviews the owner one question at a time to fill gaps in his OS context (people, projects, tools, rules he may forget) and saves confirmed answers to the right file. Use when he says "grill me", "ask me questions", "I may forget something", "fill the gaps", or when a context file has gaps that block good work. For interviewing before a build, use align.
---
# grill-me
**Facts only from his answers.** Never store secrets, income figures or patient data. Mark guesses as ideas.

1. Pick the gap: run `python scripts/os.py index --gaps` (lists `TODO`/`?` lines in context, areas and registries) or take the topic he names. Say it in one line.
2. Ask **one** question. Prefer multiple choice (2–4 options + "other"). Max 10 per session; stop when he says stop or seems busy.
3. After each answer, write the raw Q/A to `brainstorms/YYYY-MM-DD-<topic>.md`.
4. At the end move confirmed facts into the canonical file (`context/*`, `areas/*`, `projects/PROJECTS.md`, `registry/*`) and update `memory/INDEX.md`.
5. Reply ≤ 5 lines: what changed, what is still unknown.
