# Agent OS

One folder that tells every AI coding agent (Claude Code, Codex, Gemini/Antigravity, Cursor, Windsurf, Kiro, Cline, Copilot, Hermes) who you are, what you build and how you want work done. It also holds a library of 50+ skills that you write once and link into every agent.

It started as one freelance developer's private operating system for client websites, ads, SEO, video and automation work. This public copy keeps the system and the skills. All personal and client data is removed: the `context/`, `memory/`, `areas/` and `projects/` files are blank templates for you to fill in.

## What is inside

| Folder | What it holds |
|---|---|
| `AGENTS.md` | The operating manual every agent reads first: rules, a map of the repo, how to talk to you, the session protocol |
| `CLAUDE.md`, `GEMINI.md`, `.cursor/`, `.windsurf/`, `.kiro/`, `.clinerules/`, `.github/` | One-line pointers so each tool loads `AGENTS.md` |
| `skills/` | 19 OS skills: `os-start`, `os-close`, `recall`, `calibrate`, `grill-me`, `align`, `skill-audit`, `routine-designer`, `bank`, `vet-install` and more |
| `library/` | The skill library: SEO, Google Ads, Meta ads, video and voice production, Google Flow, LinkedIn, course building, memory (`grow-with-me`), background-task checks and more. See `library/README.md` |
| `templates/claude-memory/` | Starter files for the `grow-with-me` global memory (`~/.claude/memory/`) |
| `context/`, `memory/`, `areas/`, `projects/` | Blank templates: who you are, clients, priorities, voice, lessons, decisions, open loops, project map |
| `registry/` | Which agent, connection, routine and skill to use for which job |
| `references/` | Skill-authoring rules, task-to-skill routing, agent playbook |
| `routines/` | Prompts a scheduler can run (morning brief, weekly audit, monthly cleanup) |
| `scripts/` | `os.py` (install, sync, recall, brief, doctor, test), `skills_library.py`, safety hooks |
| `apps/` | A local command-centre dashboard and a Google Ads MCP server |
| `THIRD_PARTY_SKILLS.md` | The other people's skills this setup uses, with sources and licences (not copied here) |

## Quick start

```bash
git clone https://github.com/<you>/agent-os.git ~/agent-os
```

```bash
cd ~/agent-os
```

```bash
python3 scripts/os.py install
```

```bash
python3 scripts/skills_library.py link --apply
```

Then:

1. Fill in `context/me.md`, `context/priorities.md` and `context/voice.md`. Agents read these before real work.
2. Copy `templates/claude-memory/` to `~/.claude/memory/` and add the lines from `CLAUDE.md.snippet` to `~/.claude/CLAUDE.md`. The `grow-with-me` skill keeps that memory up to date from then on.
3. Install the third-party skills you want from `THIRD_PARTY_SKILLS.md`.
4. Run `python3 scripts/os.py test` after you change the OS.

`scripts/skills_library.py` links each `library/<skill>` folder into `~/.claude/skills`, `~/.agents/skills` and `~/.codex/skills`, so there is one copy of each skill to edit. Run it with no arguments to see its commands.

## Rules the system enforces

- Ask before anything that leaves the machine or costs money: commit, push, deploy, send, post, buy.
- Never invent facts: no made-up prices, reviews, stats or results.
- Secrets never go in memory, notes, repositories or chat.
- Prove it works: tests and a real smoke test, not "it deployed".

## Notes

- Many skills target small businesses in Morocco (Darija, French and Arabic copy, prices in MAD, local ad markets). The workflows work in any market. Change the market notes to fit yours.
- Some skills drive a browser or paid tools (Google Flow, ElevenLabs, Google Ads). They spend credits only after you approve.

## Licence

MIT for the code and skills in this repository. See `LICENSE`. Third-party skills listed in `THIRD_PARTY_SKILLS.md` keep their own licences.
