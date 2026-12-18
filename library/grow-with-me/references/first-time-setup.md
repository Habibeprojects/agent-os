# First-time setup

Only needed when `$HOME/.claude/memory/` does not exist, or `grow.mjs status` prints `Wiring in ~/.claude/CLAUDE.md: MISSING`. Copy and tick:

- [ ] 1. Create `$HOME/.claude/memory/` with `USER.md`, `PLAYBOOK.md`, `notes/`, `journal/`, `skill-ideas.md` and a short `README.md`. Shapes and size caps are in [note-format.md](note-format.md) under "The other files".
- [ ] 2. Seed it: run `grow.mjs harvest`, read the project memories, read other agents' user files if they exist (for example Hermes memory and profile files; read only), and read the vault's preferences note (path in a reference note you create about your shared vault (for example `shared-brain-obsidian-graphify`)). Label everything imported with its source; anything the user never confirmed to any agent is `evidence`.
- [ ] 3. Only with the user's agreement: back up `$HOME/.claude/CLAUDE.md` first, then add a short block, between `<!-- growth-memory:start -->` and `<!-- growth-memory:end -->` markers (the script looks for `growth-memory:start`), that imports the three always-loaded files with `@` paths and says when to use this skill.

  ```bash
  cp "$HOME/.claude/CLAUDE.md" "$HOME/.claude/backups/CLAUDE.md.$(date +%Y%m%d-%H%M%S).bak"
  ```
- [ ] 4. Run `grow.mjs index`, then `grow.mjs status`. If the wiring still reads MISSING or a file is `[OVER]`, return to Step 3 (wiring) or tighten the file (budget).
- [ ] 5. Show the user what was seeded and ask them to correct it. Apply corrections with the "forget / change" checklist in SKILL.md.
