# Skill rules — the checklist every skill must pass
_Source: Anthropic's skill-authoring best practices + Claude Code skills docs, as summarised in a community course. Used by `skills/skill-audit` and `python scripts/os.py validate`._

| # | Rule | Check | Fix |
|---|---|---|---|
| 1 | Progressive disclosure | SKILL.md body < 500 lines (aim < 120); every reference file linked **directly** from SKILL.md (one level deep) | Move job-specific detail to its own file; link it from SKILL.md |
| 2 | Contents list | Any reference file > 100 lines starts with `## Contents` | Add a contents list in section order |
| 3 | Degrees of freedom | Costly/fragile steps are exact (script/command); open steps are a goal | Lock invoices, deploys, deletes, sends; loosen brainstorming |
| 4 | Test on the models you use | Note the model (`model:`); Haiku needs enough guidance, Opus/Fable no over-explaining | Test with old prescriptive lines removed; keep cuts that don't hurt |
| 5 | Only what Claude can't know | No paragraphs of general knowledge; description in **third person**, says *what* + *when* | Keep the owner's facts, prices, rules; "Creates X. Use when Y." |
| 6 | Workflows + checklists | Multi-step jobs have numbered steps, a copyable checklist, and a **go-back line** after each check | "If the check fails, go back to step N." |
| 7 | Feedback loops | Quality work runs check → fix → repeat; scripts print specific errors | "Finish only when every check passes." |
| 8 | Common patterns | Templates say strict or default; style work has input/output examples; branches are written as forks | Add the strict/default line, 2–3 examples, an "if … then" fork |
| 9 | Shareability | Every tool/package named with its install line; no personal absolute paths; forward slashes | "Needs: python3 (stdlib only)" ; paths relative to the skill or the OS root |
| 10 | Hooks for must-hold rules | Every never/always/must that would cost money, data or a client is considered for a hook | Propose a `hooks:` frontmatter entry (PreToolUse on Bash, etc.) |
| 11 | Test first | ≥ 3 test prompts in `evals/prompts.md` + a baseline run without the skill | Write prompts from real the owner tasks |
| 12 | Top first | The rules that must never be missed are in the first lines of the body | Move background and examples down |
| 13 | No reasoning echo | No "write out your reasoning / think step by step in your reply" | Ask for the answer + a short explanation |

## Extra house rules (Agent OS)
- Name is kebab-case and matches the folder. Description ≤ 1024 chars, no angle brackets.
- Every skill that can send, publish, deploy, spend or touch a client folder states the approval gate in its first 5 lines.
- Prefer one skill that routes to files over several overlapping skills.
- Simple fixed-step skills set `model: haiku` (Claude Code) — test once.

## Audit report format
1. One table: skill · fails · worst problem.
2. Per skill: rule by rule pass/fail/n.a. with file:line evidence and the exact fix.
3. One numbered fix list, biggest impact first. Change nothing until the owner approves numbers. Re-check changed skills after applying.

**Applied in:** `scripts/os.py` (`validate`, `split-skill`), `skills/skill-audit/`, all 20 OS skills in `skills/`, `audits/skills-2026-11-17.md`.
