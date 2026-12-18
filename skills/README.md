# OS skills — what each one does
_Canonical source. `python scripts/os.py install` copies these into `.claude/skills/` (Claude Code), `.agents/skills/` (Codex and other Agent Skills tools); Hermes reads this folder via `skills.external_dirs`. Every skill passes `python scripts/os.py validate skills` and has test prompts in `evals/prompts.md`._

| Level | Skill | One line | Model |
|---|---|---|---|
| Memory L1 | `os-start` | Load only the project's context + open loops; first step with "done when" | default |
| Memory L1 | `recall` | Deterministic find (index → heading → section) and one-step store | haiku |
| Memory L1 | `os-link` | Register a project/repo/tool/client in the right map | haiku |
| Memory L2 | `os-close` | Write what changed (decisions, lessons, loops, map, index, proof) + compaction line | default |
| Memory L3 / Skills L3 | `calibrate` | Note → apply → calibrate: never correct twice | default |
| Skills L1 (database) | `bank` | Voice, hooks, offers, links; 8 references + 2 wildcards | default |
| Skills L1 (artifact) | `brand-artifacts` | HTML first from a brand book, export last, one artifacts inbox | default |
| Skills L2 | `build-delegate` | Brain (Claude) plans + checks, hands (Codex/Gemini/Haiku) build | default |
| Skills (quality) | `skill-audit` | 13 skill rules + usage + overlaps, report then fix | default |
| Routines L1–L3 | `routine-designer` | New passive, capped routine on the cheapest runner | default |
| Routines L1–L3 | `routine-audit` | Rank routines by cost, check passive/capped; scout mode suggests new ones | default |
| Apps L1 | `connect-app` | Connect apps lightest-first: tool → CLI → API → MCP | default |
| Apps L2 | `vet-install` | Check a skill/plugin/mod/MCP/package before installing | default |
| Apps L3 | `dashboard-brief` | Five-pillar dashboard plan + build (own or for clients) | default |
| Planning | `align` | Interview before a big build → one-page spec | default |
| Planning | `grill-me` | Interview to fill gaps in the OS context | default |
| Growth | `level-up` | One improvement per week, with the 3 types of ambition | default |
| Growth | `proof-log` | BUILT · LEARNED · NEXT line | haiku |
| OS | `os-audit` | Weekly health check, old loops first, maturity score | default |

## Writing a new skill
1. Prompted the same task twice → it should be a skill. Check `registry/skills.md` for an existing one first.
2. Copy the shape of any skill here: frontmatter (`name`, third-person `description` saying what + when) → must-hold rules in the first lines → numbered steps with go-back lines → `evals/prompts.md` with 3 prompts.
3. Over ~120 lines or more than one job → make it a skill tree: SKILL.md routes to job files one level deep. For an existing long skill: `python scripts/os.py split-skill <dir> --backup <folder>`.
4. `python scripts/os.py validate skills/<name>` → fix every FAIL → `python scripts/os.py install`.
