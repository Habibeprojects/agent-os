# morning-loops — what waits on the owner
cap: 7 runs/week · model: haiku · mode: passive · runner: Hermes → Telegram, daily
## Do
1. Run `python scripts/os.py brief` (no model needed — the brief is built by code). Compare with yesterday's copy in `routines/.state/brief-yesterday.txt` (create on first run), then save today's copy there.
2. If a shared task tracker MCP works, read today's tasks for the owner.
3. Cheapest runner: a plain scheduled script that sends the brief to Telegram costs nothing; only use a model when tracker tasks need summarising.
## Output
- Nothing changed and nothing due today → [SILENT]
- Else ≤ 6 short lines for a phone: new/changed loops, today's tracker tasks, one suggested first action.
## Never
send anything except this message to the owner's own Telegram; no sensitive or client-private details.
