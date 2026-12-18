---
name: routine-audit
description: Audits the owner's scheduled routines — ranks them by cost, checks each is passive and capped, flags failures — and, in scout mode, finds jobs he did 3+ times that could become routines and shows them as cards to pick from. Use when he says "audit my routines", "what's eating my usage", "routine scout", "suggest routines", or on the Friday scout run.
---
# routine-audit
**Report and suggest only.** Nothing new runs and nothing is switched off until the owner picks it.

## Mode A — audit (ARMS Routines L1–L2)
1. List every routine: `registry/routines.md`, `hermes cron list`, OS scheduler (`Get-ScheduledTask | ? TaskPath -notlike '\Microsoft\*'` on Windows, `launchctl list | grep -v com.apple` on Mac), Claude scheduled tasks.
2. For each: last run, last error, runs/week, model, est. tokens or cost/week (from run logs; else "unknown").
3. Rank by cost. Flag: active-but-could-be-passive · no cap · failed last run · runs during the 07:00–15:00 shift · overlaps another routine.
4. Total vs the weekly cap in `registry/routines.md` (default **$4/week** for paid API routines).

## Mode B — scout (ARMS Routines L3)
1. Read the last 7 days: `memory/proof-log.md`, session names/recaps, Hermes outputs.
2. Find jobs done 3+ times by hand. For each write a card: name · trigger · runner · passive? · cap · hours saved/week.
3. Show ≤ 5 cards as a numbered "cart". The owner picks numbers → hand each to `routine-designer`.

Save to `audits/routines-YYYY-MM-DD.md`.
