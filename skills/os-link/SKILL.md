---
name: os-link
model: haiku
description: Registers a new or forgotten project, repo, client, tool, routine, skill or source in the owner's OS with the smallest useful entry, updating the existing line instead of duplicating it. Use when the owner says "add this to the OS", "link", "remember this project", shares a new repo, folder or URL, or when an agent finds something missing from the maps.
---
# os-link
**Read-only on the source.** Never copy `.env`, keys, lead lists or client private data into this repo.

1. Classify: project · repo · client · tool/connection · routine · skill · reference.
2. Search before writing: `projects/PROJECTS.md`, `registry/*`, `context/clients.md`, `memory/INDEX.md` (`python scripts/os.py recall <name>`). Found → update that line; go to step 5.
3. Gather the minimum: what it is (1 line), where it lives (path / repo / URL), status (active / recent / idle, from the last change date), owner or client, rules or risks. For repos read only README, package.json/pyproject, CLAUDE.md/AGENTS.md.
4. Write one line in the right place:
   | Kind | File |
   |---|---|
   | project / repo | `projects/PROJECTS.md` (right section) + its `areas/<area>.md` |
   | tool / MCP / CLI | `registry/connections.md` |
   | routine | `registry/routines.md` |
   | skill | `registry/skills.md` |
   | client | `context/clients.md` + `areas/clients.md` |
   | long research | `references/<name>.md` |
5. Add or update its line in `memory/INDEX.md`.
6. No CLAUDE.md in the project → offer a 15-line one: commands, structure, rules, "Read Agent OS AGENTS.md first".
