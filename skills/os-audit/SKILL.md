---
name: os-audit
description: Runs the weekly health check of the owner's agent OS — closes or re-confirms old open loops first, then checks freshness, routing, cross-agent setup and the machine (via os.py doctor), scores a simple maturity scorecard and saves a dated report with at most five new findings. Use on Fridays, when the owner says "audit", "check my setup", "what's broken", or before proposing any new system.
---
# os-audit
**Rule zero: old loops before new findings.** Past audits repeat when findings stay open. **Change nothing without approval** — the audit only reports.

## Checklist
```
- [ ] 1 close loops  - [ ] 2 doctor  - [ ] 3 freshness  - [ ] 4 routing  - [ ] 5 scorecard  - [ ] 6 report
```
1. **Close loops.** For every `open` row in `memory/open-loops.md` check the real state (file there? key set? routine ran? site live?). Mark `done YYYY-MM-DD` or keep it open with a one-line reason. If ≥ 5 owner-owned loops are open, the report leads with them and proposes at most **2** new items.
2. **Doctor.** Run `python scripts/os.py doctor` and `python scripts/os.py validate skills`. Copy every FAIL line into the report.
3. **Freshness.** `context/priorities.md` older than 14 days → ask the owner to refresh. Project statuses in `projects/PROJECTS.md` vs real last-change dates for active projects. Paths in AGENTS.md that no longer exist.
4. **Routing.** Ask "where is X?" for 3 random things (a client rule, a live URL, a routine). Each should take 2–3 file opens. More → the map is broken; name the missing router line.
5. **Scorecard.** Score each OS layer (memory, skills, routines, apps) as Missing / Partly / Strong with one piece of evidence each.
6. **Report.** Save `audits/YYYY-MM-DD.md`: loops closed · still open · ≤ 5 new findings (fix, effort, owner) · scorecard table. Ask the owner which numbers to do.

If a step cannot run (tool missing, PC off), write "not checked — why" instead of guessing.
