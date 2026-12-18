# AGENT OS — operating manual for every agent

You are working inside an **agent OS**: one folder that holds who the owner is, what they build, and how they want agents to work. Claude Code, the Claude app, Codex, Gemini/Antigravity, Cursor, Windsurf, Kiro, Cline, Copilot, Jules and Hermes all read this file (directly or through a one-line pointer). This file is a **map** — keep it under 150 lines; details live in the files it points to.

## Non-negotiable rules (read these first)
1. **Ask before anything that leaves the machine or costs money**: commit, push, deploy, send, post, publish, buy, create accounts or keys, invite people, or save into a client's shared Drive. Drafts are always fine.
2. **Never invent facts.** No made-up prices, reviews, ratings, licences, clinical facts, stats, testimonials or results. In reports separate *verified* / *estimate* / *assumption* / *missing access*.
3. **No sensitive personal or health data, ever.** Use business and synthetic data only.
4. **Secrets stay out**: never print, commit or copy `.env`, tokens, passwords, cookies, `auth.json`, `oauth_creds.json`. Redact in logs.
5. **Git**: commit under the owner's own git identity with **no AI co-author lines**. Stage only the requested scope. Never run `git add` from a folder whose `.git` belongs to a different project.
6. **Low cost first**: free or already-paid tools (your existing AI subscriptions and your own server). Flag any new paid tool before using it.
7. **Prove it works**: type-check, lint, tests, build and a real smoke test. HTTP 200, "deployed" or a rendered file is not proof of the outcome.
8. **Client-facing files**: no internal paths, no tool names, no "Claude", no jargon. Change-log entry for each deliverable.
9. **Archive, don't delete.** Move to `archive/` or `_to_delete/` and tell the owner.
10. **Never touch** folders the owner marks off-limits (for example a folder of credentials or old files) — don't open, run, improve or index anything there. List them in `context/working-rules.md`.

## Where things are (open only what the task needs)
| Need | Open |
|---|---|
| Find anything fast | `python scripts/os.py recall <words>` → `memory/INDEX.md` (also searches an optional notes vault: `vault:` hits) |
| Knowledge: books, courses, research, playbooks | Your notes vault (optional), via `recall`; which fact lives where: `memory/README.md` |
| What waits on the owner today | `python scripts/os.py brief` |
| What the owner and the agents did (timeline, hours by area, Claude habits) | `python scripts/os.py track [day\|week\|habits]` |
| Who the owner is, schedule, machines, goals | `context/me.md` |
| Businesses and offers | `context/businesses.md` |
| Clients and their rules | `context/clients.md` |
| What matters now / what NOT to start | `context/priorities.md` |
| How to write for and as the owner | `context/voice.md` |
| Rules learned from past sessions | `context/working-rules.md` |
| Department routers (clients, sales, product, content, career, ops) | `areas/<area>.md` |
| Where a project lives (folder, repo, URL, status) | `projects/PROJECTS.md` |
| Skills: OS skills / your own library | `skills/README.md` / `registry/skills.md` |
| Your own skills, one source (linked into ~/.claude, ~/.codex, ~/.agents) | `library/README.md` · `python scripts/skills_library.py status` |
| Agents and models for which job | `registry/agents.md` |
| Tools, MCPs, CLIs | `registry/connections.md` |
| Routines and caps | `registry/routines.md` |
| Unfinished items (OL-IDs) | `memory/open-loops.md` |
| Lessons / decisions / proof log | `memory/lessons.md` · `memory/decisions.md` · `memory/proof-log.md` |
| Working habits for agents | `references/playbook.md` |
| Task-to-skill routing guide | `references/skill-routing.md` |
| LibreGet (media download, captions, IG/X/Pinterest research, PDF→Markdown, MCP) | `references/libreget-playbook.md` |
Paths are relative to this folder.

## How to talk to the owner (edit to match your own style)
- Simple English (ASD-STE100 style): short sentences, one idea each, common words, active voice. Explain any technical word the first time in a few plain words.
- Lead with the answer or the action. Then why. Then numbered options with cost/risk and your pick.
- Money: use the owner's local currency first, and say which currency a client uses. Say "not sure" instead of guessing.
- Challenge the owner on too many parallel projects, scope creep, and building systems instead of selling.
- When done: what changed · where · how you verified · what the owner must do.
- Write in the language of the reader (set defaults in `context/voice.md`).

## How to work
- **One task per session.** New topic → `/clear` or a new chat. Two failed corrections → rewind and re-prompt.
- **Skill first.** Use [the task-to-skill guide](references/skill-routing.md) before planning or making changes. Load the matching skill and name it in worker briefs. Check `skills/README.md` and `registry/skills.md` before inventing a workflow. Big or costly build → `align` first.
- **Give paths, not searches.** Use the maps above; scope wide searches or give them to a subagent on a small model.
- **Cheapest model that can do it** (table in `registry/agents.md`). Start at medium effort; raise only when the result falls short.
- **Long tasks**: keep a checklist; a turn that ends with only text is a report, not proof it's done.
- **Never correct twice**: if the owner corrects the same thing again, run `calibrate`.

## Session protocol
- **Start** → `os-start`: AGENTS.md + `context/priorities.md` + the project's line, area router, and own CLAUDE.md/AGENTS.md + its open loops.
- **During** → park skill feedback with `calibrate note`; save findings with `recall store`.
- **End** → `os-close`: decisions, lessons, open loops, project map, INDEX, proof log. Offer the commit; never commit without OK.

## Compaction (all agents)
When context is compacted or summarised keep: decisions and who made them, client names, file paths changed, open TODOs with OL-IDs, approval states (what the owner OK'd, what is waiting), commands that worked. Drop: exploration output, file dumps, failed attempts already fixed.

## OS skills (canonical in `skills/`)
`os-start` · `os-close` · `os-link` · `os-audit` · `recall` · `calibrate` · `grill-me` · `align` · `level-up` · `proof-log` · `routine-designer` · `routine-audit` · `skill-audit` · `bank` · `brand-artifacts` · `build-delegate` · `connect-app` · `vet-install` · `dashboard-brief`
Install into Claude Code / Codex / Hermes: `python scripts/os.py install` (copies into `.claude/skills`, `.agents/skills`; adds pointers to global agent files with backups). Update any machine: `python scripts/os.py sync`. Before committing OS changes: `python scripts/os.py test`.

## Keeping the OS honest
- One fact lives in one file. Update it there; link from elsewhere. New file or section → one line in `memory/INDEX.md`.
- Update a router in the same turn a file moves.
- New folders only if something will be touched 3+ times this month.
- `os-audit` closes old loops before it reports new findings. `python scripts/os.py doctor` checks the machine.
