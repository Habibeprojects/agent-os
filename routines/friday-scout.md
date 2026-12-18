# friday-scout — a routine that suggests routines
cap: 1 run/week · model: sonnet · mode: active (weekly) · runner: Claude scheduled task or Hermes, Friday 19:00
## Do
1. Open Agent OS (path in `~/.agent-os`). Run the `routine-audit` skill in **scout** mode for the last 7 days.
2. Also check: which skills were used 3+ times by hand with the same inputs (could become a button in the Command Centre).
3. Write the cards to `routines/recos.json` (list of {id, name, trigger, runner, passive, cap, hours_saved, why}) so the Command Centre shows them as a cart.
## Output
- No job repeated 3+ times → [SILENT]
- Else ≤ 5 numbered cards + "Reply with numbers to build."
## Never
schedule anything, send, post, spend, or touch client folders.
