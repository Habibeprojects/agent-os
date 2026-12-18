---
name: connect-app
description: Connects an outside app or service to the owner's agents the lightest way that works — maker's own tool or connector first, then a CLI, then the API with a small script, then an MCP server last — keeping the always-loaded MCP count low and keys out of the repo. Use when the owner says "connect X", "can Claude reach X", "add an MCP", "integrate", or a task needs data from an app no agent can reach yet.
---
# connect-app
**Ask before creating accounts, keys, OAuth grants or anything paid.** Keys go in the OS's user env or the app's `.env` — never in this repo or a chat log.

1. Name the job, not the app: what must the agent read or do, how often?
2. Check what already exists: `registry/connections.md`, `claude mcp list`, Claude app connectors, `~/.codex/config.toml`.
3. Pick the lightest way (stop at the first that works):
   1. Maker's own tool or official connector (Claude app connectors, Google Workspace, Notion…)
   2. Community or official **CLI** (`gh`, `vercel`, `supabase`, `stripe`, `gws`…) — costs nothing until used
   3. **API** + a 30-line script in the project's `scripts/` (fetch → JSON)
   4. **MCP server** last — every MCP adds tokens to every chat. Prefer project-scoped (`.mcp.json`) over global.
4. Set it up, then test one real read (and one write only if he OK'd writes).
5. Register: one row in `registry/connections.md` (what · how · scope · where the key lives · owner). Over 3 global MCPs → suggest which to make project-only.
