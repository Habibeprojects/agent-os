---
name: vet-install
description: Checks a skill, plugin, mod, MCP server, npm/pip package or GitHub tool before the owner installs it — what it runs, what it can reach, who made it, cost, and overlap with what he already has — and gives a go / try in a copy / no verdict. Use when the owner shares a repo or tool to install, says "should I install X", "is this safe", "vet this", or before any install a guide recommends.
---
# vet-install
**Read, don't run.** Nothing is installed during the check. Mods and plugins are not sandboxed — they run with the owner's permissions.

1. Get the source (repo URL / package name). Read README, the manifest (`plugin.json`, `package.json`, `SKILL.md`, `pyproject`), install scripts, hooks and any `postinstall`.
2. Fill the card:
   ```
   What it does (1 line) · Maker + stars + last commit · Runs on: session start / every tool call / on demand
   Reaches: network? which hosts · files outside the project? · secrets/env? · shell commands?
   Cost: free / paid / uses API credits · Platforms: Windows / Mac
   Overlap: which installed skill/tool does the same (registry/skills.md, registry/connections.md)
   ```
3. Red flags (any → verdict "no" or "copy only"): obfuscated code · downloads and runs remote scripts · reads `~/.ssh`, browser data, `.env` it doesn't need · sends data to unknown hosts · asks to disable permissions.
4. For plugins/mods: `claude plugin validate <path>`. For skills: `python scripts/os.py validate <skill dir>`.
5. Verdict: **go** · **try in a copy** (temp project / `--plugin-dir` for one session) · **no** — with one-line reason. The owner decides; then `os-link` the tool if installed.
