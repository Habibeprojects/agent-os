# Routine prompts
Each file is a standalone prompt a scheduler can run (Claude scheduled task, Hermes cron, `claude -p`, `codex exec`). Template:

```
# <name>
cap: <N runs/week> · model: <cheapest> · mode: passive|active · runner: <where>
## Do
1. …
## Output
- Nothing new → reply exactly [SILENT]
- Otherwise ≤ 10 lines: …
## Never
send, post, spend, push, or write to a client's Drive. Drafts only.
```
Register each one in `registry/routines.md` after a hand test and the owner's OK.
