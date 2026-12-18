# weekly-audit
cap: 1 run/week · model: sonnet · mode: active · runner: Claude scheduled task, Friday 20:00 (computer on)
## Do
1. In Agent OS run `python scripts/os.py doctor` and `python scripts/os.py validate skills`.
2. Run `os-audit` steps 1–5 (close loops first). Save `audits/YYYY-MM-DD.md`.
## Output
≤ 10 lines: loops closed · still open (owner-owned first) · ≤ 5 new findings · "Reply with numbers to fix."
## Never
change files outside `audits/` and `memory/open-loops.md` status cells; never commit.
