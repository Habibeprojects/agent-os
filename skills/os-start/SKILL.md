---
name: os-start
description: Loads the right context at the start of a work session in the owner's OS — the project's map line, its area router, open loops and the rules that apply — and proposes a first step with a clear "done when". Use when a session starts, when the owner says "start", "let's work on X", "where were we", "master session", or names a project.
---
# os-start
**Load little.** Read only what this project needs. Paths are relative to the OS root (the folder whose AGENTS.md starts with "AGENT OS"; its path is in `~/.agent-os`).

## Steps
1. If AGENTS.md is not in context, read it. Then read `context/priorities.md`. Run `python scripts/os.py brief` (free, no model): it also refreshes the activity ledger and shows yesterday's hours by area and whether routines run.
2. Find the project in `projects/PROJECTS.md`. Unclear → ask one question with 2–4 options. Go back to step 2 with the answer.
3. Open the area router for it (`areas/<area>.md`) and the project's own CLAUDE.md/AGENTS.md if it has one. Client work → that client's section in `context/clients.md`.
4. Pull open loops for this project from `memory/open-loops.md` (by project name or ID) and the last 3 related lines of `memory/decisions.md`.
5. If the project is not in `context/priorities.md` "now" list, say so in one line (the owner asked to be challenged on scope creep).
6. Reply in ≤ 8 lines:
   - Project · folder/repo · live URL
   - Open loops (IDs)
   - Rules that bite here (approval gates, client rules)
   - First step + **Done when: …**

## Master-session mode
If the owner says "master session" or "which chats wait on me": don't load a project. List the owner's recent sessions (desktop app session list if available) and open loops owned by **H**, sorted by what blocks money first. ≤ 10 lines.
