---
name: skill-audit
description: Audits Claude/Codex skills against the owner's 13 skill rules (progressive disclosure, third-person what+when descriptions, checklists, feedback loops, shareability, hooks, test prompts, top-first, no reasoning echo) plus usage, and proposes fixes, merges and archives. Use when the owner says "audit my skills", "check this skill", "clean up skills", "which skills are unused", or after installing or writing a skill.
---
# skill-audit
**Report first, change nothing until the owner approves numbers.** Archive, never delete (move to `~/.agents/skills/_archive/`).

1. Pick scope: one skill folder, `skills/` (OS), or a library (`~/.agents/skills`, `~/.claude/skills`, `~/.codex/skills`).
2. Run the checker: `python scripts/os.py validate <dir> --json > audits/skills-YYYY-MM-DD.json`. It covers the machine-checkable rules (1, 2, 5-format, 9, 11, 12-approval line, 13).
3. Judge the rest by reading SKILL.md (rules in `references/skill-rules.md`): 3 degrees of freedom · 4 model fit · 5 only-what-Claude-can't-know · 6 go-back lines · 7 feedback loops · 8 templates/examples/forks · 10 hook candidates.
4. Usage: Claude Code `/skill-doctor` (token cost vs use) if available; else last-modified/last-used dates and `registry/skills.md` notes. Flag unused 45+ days.
5. Overlaps: group skills doing the same job (see `registry/skills.md` overlap list). Propose one keeper per group.
6. Write `audits/skills-YYYY-MM-DD.md` in the format at the end of `references/skill-rules.md` (table → per-skill → numbered fix list, biggest impact first).
7. After approval: apply, then re-run step 2 on changed skills. Any FAIL left → fix and re-run.
