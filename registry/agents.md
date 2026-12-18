# Agents — who does what (and on which plan)
_Example registry: edit the plans to match what you pay for. Low cost first: use what is already paid or free._

| Agent | Plan / cost | Best at | Use it for | Don't use it for |
|---|---|---|---|---|
| **Claude Code** (Opus/Sonnet/Haiku) | Claude subscription | Deep reasoning, multi-file builds, reviews, skills, hooks | Architecture, client sites, risky changes, final review/integration | Bulk boilerplate when Codex/agy can do it |
| **Claude app / Cowork** | Claude subscription | Docs, decks, research, connectors (Drive, Gmail, Notion) | Client deliverables, research, Drive work, scheduled tasks | Long coding sessions |
| **Codex** (CLI + desktop) | ChatGPT plan | Parallel coding in worktrees, long autonomous runs | Isolated tasks with clear "done", test writing, refactors | Client comms, Drive |
| **Antigravity `agy` / Gemini CLI** | Google AI plan | Cheap parallel coding, browser, big context | Well-scoped tasks via `antigravity-delegate`, UI builds | Anything with secrets or client data via third-party routers |
| **Jules** | Google AI plan | Async GitHub PR work | Small repo chores while away | Live-site deploys |
| **Hermes Agent** | Free (own keys) | Always-on bots + cron + Telegram | Scout / repurposer bots, morning brief, watches, proof log | Anything that publishes without OK |
| **A small router model** (via OpenRouter) | Pay-per-use, tiny | Fast classification / routing / yes-no | Triage before big reasoning | Writing, deciding money/clients |
| **n8n / Postiz on your own VPS** | Already paid VPS | Deterministic automations, social scheduling | Routines that must run when your computer sleeps | Judgement calls |

## Model routing
| Job | Model | Effort |
|---|---|---|
| Grammar, formatting, renaming, simple lookups, cache cleaning, yes/no triage | Haiku / Gemini Flash / a small router model | low |
| Normal builds, client copy, research | Sonnet / Codex default | medium |
| Architecture, legal-sensitive work, final review, strategy | Opus | high → extra high |
| Rare top-stakes builds | The most capable model available (costs more per token) | high, not max |
- Start at **medium** effort; raise only when the result falls short (run an effort sweep on one real task to learn where quality stops improving).
- Don't switch models mid-chat (each model rebuilds its cache). Changing effort mid-chat is fine on recent models.
- Pin `model: haiku` in skill frontmatter for fixed-step skills. Test once.
- Codex: cheap named helpers in `codex/agents/*.toml` (installed to `~/.codex/agents/` by `os.py install`): `summariser`, `finder`, `checker`. Call them by name: "Use the summariser on this file."
- Router-model rule: the router decides (choice/score/yes-no), Claude writes. Below 60% confidence → Claude or the owner decides.

## Parallel work pattern
1. Claude Code writes the plan + splits into independent tasks with a clear "done" each.
2. Each task → its own git worktree; hand to Codex / `agy` / Claude subagent.
3. Claude Code reviews every diff, runs tests, integrates. Nothing merges unreviewed.
