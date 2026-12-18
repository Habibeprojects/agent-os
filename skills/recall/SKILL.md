---
name: recall
model: haiku
description: Finds anything in the owner's OS fast with deterministic search first — the one-line memory index, then headings, then one section — before any model reasoning, and saves new memories with an index line in the same step. Use when the owner or an agent asks "where is…", "what did we decide about…", "do we have…", "remember this", or before re-researching something that may already be written down.
---
# recall
**Code before the model.** Search with the script first; open at most 2 files; read only the matching section.

## Find
1. `python scripts/os.py recall <keywords>` → top matches as `file:line  text` (scores the index, headings and file names; no model calls). Lines that start with `vault:` are notes in the Obsidian vault (path in `areas/ops.md`); `--vault` searches only the vault, `--no-vault` only the OS.
2. Open the top hit at that line and read that section only. Follow at most one pointer (`see …`). OS hits answer rules and current state; `vault:` hits answer knowledge (books, courses, research, playbooks).
3. Nothing found → say "not in the OS or the vault" and where you'd look next (project repo, past chats, Codex memories — see `memory/README.md`). Don't guess. To actually search past chats across Claude Code, Codex and Hermes, use the `chat-history-mining` skill.

## Store
1. Pick the file by kind (decision → `memory/decisions.md`, lesson → `memory/lessons.md`, fact about a client → `context/clients.md`, etc.).
2. `python scripts/os.py store "<one-line memory>" --file <path> [--section "<heading>"]` → appends the line and adds `memory/INDEX.md` entry in one step.

## Prove it (once a month)
Ask 3 real questions in a fresh session two ways: with recall vs. a plain search. Compare `/context` tokens and time; note the result in `memory/proof-log.md`.
