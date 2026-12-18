---
name: level-up
description: Runs the owner's weekly improvement ritual — finds the ONE manual task that slowed money or delivery most this week, removes, automates or delegates it with a clear done, and ships it. Use on Fridays or weekends, or when the owner says "level up", "what should I automate", "improve my system", "be more ambitious". Never more than one change per week.
---
# level-up
**One change per week.** If last week's level-up is not finished, finish that first.

1. **Find the constraint.** Run `python scripts/os.py track week --write` (free, no model): it shows where the week's agent hours went by area and project, and how Claude was used (cold cache, long sessions, model mix). Read it with this week's `memory/proof-log.md`, owner-owned open loops and the scoreboard in `context/priorities.md`. Name the step that cost the most hours or blocked money.
2. **Eliminate → Automate → Delegate.** Remove the step? If not, a skill / routine / script? If not, delegate (Codex, Antigravity, a Hermes bot, a teammate's agent)?
3. **Aim higher (3 types of ambition).** Before scoping, ask once:
   - Altitude: what outcome would make this step unnecessary?
   - Depth: how would the top expert do it — their tools, raw data, an outside judge?
   - Range: which other field solves this well? Use its method, not role-play.
4. **Map it** in ≤ 7 steps; mark steps that need judgement.
5. **Autonomy level:** draft-only (default) → act with approval → act alone (only reversible, internal, cheap).
6. **Tie it to a number** (hours/week, leads/week, reply time).
7. Propose in ≤ 10 lines with cost. Yes → build, test, `os-link` it, log the decision. No → log why in `memory/decisions.md`.
