# Memory map — where every agent's memory lives

This repo is the shared, portable memory. Each tool also keeps its own; link to it, don't copy it.

| Layer | Where | Use for |
|---|---|---|
| This repo | `context/`, `areas/`, `projects/`, `memory/`, `registry/` (index: `memory/INDEX.md`) | Facts every agent needs |
| Claude Code global | `~/.claude/CLAUDE.md` + `~/.claude/memory/` (grow-with-me) | Who you are and how you work, in every session |
| Codex global | `~/.codex/AGENTS.md` | Should point here |
| Gemini / Antigravity | `~/.gemini/GEMINI.md` | Should point here |

## Rules
- One fact lives in one file. Update it there; link from elsewhere.
- Never store secrets, tokens or other people's personal data.
