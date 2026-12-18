# monthly-cleanup — the day before usage resets
cap: 1 run/month · model: haiku for listing, sonnet for diffs · mode: active · runner: Claude scheduled task
## Do
1. `python scripts/os.py notes` → if open notes exist, prepare `calibrate` apply-mode diffs (don't apply).
2. `python scripts/os.py validate ~/.agents/skills --json` → list skills unused 45+ days (last modified) as an archive proposal.
3. List enabled MCP servers and plugins (`claude mcp list`, `~/.codex/config.toml`) → flag any not used this month.
4. Codex: remind to `/compact` or clear long threads; check `~/.codex/AGENTS.md` stays under 32 KiB.
## Output
≤ 12 lines: notes to apply (count per skill) · archive proposal (count + top 10) · MCPs/plugins to switch off.
## Never
apply, archive or uninstall anything without the owner's numbers.
