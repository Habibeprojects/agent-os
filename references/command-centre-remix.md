# Command Centre v2 — RUBRIC + Herk + GitHub Remix
_Lives in `apps/command-centre/` (`server.py` + `index.html` + `apps/ui-kit.css`)._

## Contents
- Sources remixed (verified)
- What we took from each source
- Architecture and safety boundaries

## Sources remixed (verified)
1. **Ideas from a community course (own words):**
   - 0 npm dependencies, file-backed panels read by both the owner and every coding agent.
   - Multi-panel command scaffold: Overview, Projects, Features/Sprints, Open Loops, Agents & Runs, Tokens & Habits, Skills & Constellation, Crons & Scout, Docs/Recall & Bank.
   - A top strip showing prompt-cache warmth (`< 60 min` warm vs cold), parked skill notes, and Hermes scheduler health.
2. **Nate Herk — `nateherkai/AIS-OS` (1.9k★) + `nateherkai/token-dashboard` (782★) + `nateherkai/claude-code-mods`:**
   - **Goal Meter** (`claude-code-mods`): compares 7-day `clients + sales` time against `ops + tooling` time so revenue drift is immediately visible.
   - **Collision Guard** (`claude-code-mods`): flags uncommitted git changes and active worktrees per project before dispatching parallel agents.
   - **Token & Habits Analytics** (`token-dashboard`): local SQLite `ledger/ledger.db` breakdown of cache hit %, cold-cache tax turns, model mix, top projects/tools/skills, and rule-based coaching — zero prompt text stored.
   - **Interactive Brain Constellation** (`AIS-OS /3d-brain` + `RUBRIC Skill Trees`): HTML5 Canvas force-directed graph linking Areas ↔ Projects ↔ OS Skills ↔ Memory routers.
3. **Top Open-Source GitHub Agent Command Centers:**
   - **`BloopAI/vibe-kanban` (28.8k★) & `emanuele-em/kanzo` (1.3k★):** File-backed Feature Kanban (`projects/features.json`) across workspace (`Backlog → Scoped → In Progress → Review → Done`) with "Done when" pass/fail gates.
   - **`generalaction/emdash` (6.3k★) & `supabitapp/supacode` (2.4k★):** One-click isolated git worktree creation (`.worktrees/<slug>`) per project so agents build features without dirtying `main`.
   - **`builderz-labs/mission-control` (6.5k★) & `Ark0N/Codeman` (851★):** Multi-runtime fleet awareness (`claude`, `codex`, `gemini`, `agy`, `hermes`), headless task dispatch with model + effort controls, and persistent run log history (`apps/command-centre/runs/`).
   - **`agent37-platform/minions` (634★):** Human-in-the-loop review gate — completed agent runs move cards to **Review**, never **Done**, until the owner verifies the diff/outcome and signs off.

## Architecture and safety boundaries
- **Standard library only:** Python 3 `ThreadingHTTPServer` bound strictly to `127.0.0.1:8765` with `Host` validation and per-boot `X-Token` CSRF protection.
- **Plain-text source of truth:** UI edits update `memory/open-loops.md`, `context/priorities.md`, `memory/proof-log.md`, `skills/*/NOTES.md`, `skills/bank/db/*.md`, and `projects/features.json` directly (with automatic `.bak-YYYYMMDD` backups on markdown rewrites).
- **Hard guardrails enforced in code:**
  - Off-limits paths (folders listed as off-limits, credentials folders, `.env*`, `auth.json`, `cookies.json`, `oauth_creds.json`, private keys, CSV lead dumps) are blocked in both doc readers and project inspectors.
  - A shared parent git repo is protected: worktree creation refuses subfolders that resolve to the parent repo instead of their own.
  - Headless agent jobs never enable `git push`, `vercel --prod`, `rm -rf`, or outbound messaging; every commit, push, deploy, or send still requires the owner's explicit approval.

**Applied in:** `apps/command-centre/server.py`, `apps/command-centre/index.html`, `apps/ui-kit.css`, `projects/features.json`, `tests/test_os.py`.
