@AGENTS.md

## Claude Code specifics
- OS skills: canonical in `skills/`, installed into `.claude/skills/` by `python scripts/os.py install` (don't edit the copies). the owner's library (160+) lives in `~/.claude/skills` and `~/.agents/skills` — see `registry/skills.md` first.
- Wide searches → a subagent on a smaller model. Simple fixed-step skills are pinned to Haiku (`model: haiku`).
- Plan mode for anything touching client sites, money, or more than ~5 files.
- Keep hooks on (`destructive-command-guard`, `git-guardrails`, `scripts/hooks/os_guard.py`); never bypass them or use `--dangerously-skip-permissions`.
- Side questions → `/btw`. Check `/usage` and `/context` when a session feels heavy. `/skill-doctor` for skill cost.
- Before a break: `/compact` with the line below, or `/clear` if the task is done.

# Compact instructions
Keep: decisions and who made them · client names · file paths changed · open TODOs with OL-IDs · approval states (OK'd / waiting) · commands that worked · the current step of any checklist. Drop: exploration output, file listings, long tool results, fixed errors.
