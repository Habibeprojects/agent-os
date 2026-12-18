# Anthropic official docs — Claude Code, Skills, Hooks & Settings
_Checked 2026-11-17 against Anthropic's Claude Code docs (`code.claude.com/docs`) and Agent Skills specification. Own-words summary._

## 1. `CLAUDE.md` and `AGENTS.md`
- `CLAUDE.md` loads at the start of every Claude Code session; keep it well under 200 lines so instructions aren't diluted by context rot.
- Use `@path` imports to include shared files rather than duplicating text; when `CLAUDE.md` exists in a folder, Claude Code reads `CLAUDE.md` and only reads `AGENTS.md` if `@AGENTS.md` is imported.
- Include explicit compaction guidance (`# Compact instructions`) and recurring-mistake rules; periodically prune lines whose removal wouldn't change agent behavior.
- **Applied in:** `CLAUDE.md` (`@AGENTS.md` + `# Compact instructions`, 12 lines), `AGENTS.md` (74-line map), `scripts/os.py doctor` (<150-line check + `@import` existence check).

## 2. Agent Skills (`SKILL.md` & progressive disclosure)
- Only `name` and `description` from YAML frontmatter load into every session's system prompt; the `SKILL.md` body loads on demand when triggered, and `reference/` files load only when opened.
- Key frontmatter fields: `name` (kebab-case, matches directory), `description` (clear third-person *what + when*, ≤1024 chars, no `<`/`>`), `model` (e.g. `haiku` for fixed-step skills), and `disable-model-invocation: true` when a command should only run when typed explicitly by the user.
- Too many installed skills bloat startup tokens and cause false triggers — archive unused/duplicate skills rather than leaving 150+ active.
- **Applied in:** `skills/*`, `scripts/os.py validate` & `split-skill`, `registry/skills.md`.

## 3. Hooks (`PreToolUse` enforcement)
- Prompts are advice; hooks are deterministic guarantees executed by the harness around tool lifecycle events (`PreToolUse`, `PostToolUse`, `Stop`, etc.).
- A `PreToolUse` command hook receives `{tool_name, tool_input, cwd}` as JSON on `stdin`. Exit code `0` allows the call; exit code `2` blocks the tool call and feeds `stderr` back to the model so it adjusts immediately.
- Hooks must fail safe on malformed input and must never print secrets or environment variables to logs.
- **Applied in:** `scripts/hooks/os_guard.py` (blocks `Co-Authored-By`, root `git add` in `workspace`, and off-limits folders), `tests/test_os.py` (`Guard` test suite), `.git/hooks/pre-commit` & `commit-msg`.

## 4. `settings.json` (permissions & retention)
- `~/.claude/settings.json` configures retention (`cleanupPeriodDays: 365` instead of default 30-day deletion), `permissions.deny` (hard-blocking `.env` reads, `rm -rf`, and off-limits paths), `permissions.ask` (requiring human confirmation on `git push`, production deploys, `gh repo create`, `npm publish`), and `hooks`.
- Never set `defaultMode` to `bypassPermissions` on a machine holding client credentials; merge settings non-destructively with dated backups so user keys (`model`, `permissions.allow`, plugins) are preserved.
- **Applied in:** `scripts/os.py settings` (`DENY` + `ASK` + `os_guard.py` merge with `.bak` backup), `scripts/os.py doctor`.
