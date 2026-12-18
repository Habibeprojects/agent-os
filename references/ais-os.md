# Notes from AIS-OS (Nate Herk) — what we borrowed
Source: https://github.com/nateherkai/AIS-OS (MIT, © 2026 Nate Herk). "The Three Ms of AI" and "The Four Cs of an AI OS" are trademarks of Nate Herk. We borrowed structure ideas, not text.

- **Four Cs** build order: Context first → Connections + Capabilities in parallel → Cadence last. Our map: `context/` · `registry/connections.md` · `skills/` + `registry/skills.md` · `registry/routines.md`.
- **Three Ms**: Mindset (how to think), Method (find the constraint → eliminate/automate/delegate → map the process → pick autonomy level → tie to a KPI), Machine (small pieces, kill switch, workflows beat agents). Our `level-up` skill follows the Method.
- **One manual, mirrored**: CLAUDE.md and AGENTS.md share standing guidance. We go one step further: AGENTS.md is canonical, everything else imports it.
- **Skills**: onboard, audit, grill-me, link, level-up (+ 3d-brain). Ours: `os-start`, `os-close`, `os-audit`, `grill-me`, `os-link`, `level-up`.
- **Hygiene**: decisions log append-only; `archives/` instead of deleting; no `notes/`, `misc/`, `tmp/` graveyards; don't pre-create folders; "two yeses" test before adding a folder (conceptually new? touched 3+ times this month? a future skill would route there?).
- **Litmus test**: every feature should observe a real event and produce a faster, better output than the owner could alone.
- Optional later: their `/3d-brain` skill (Node 22+) can render the Obsidian vault + this repo as a 3D globe.

**Applied in:** `AGENTS.md`, `context/*`, `registry/*`, `skills/{os-start,os-close,os-audit,grill-me,os-link,level-up}`, `memory/decisions.md`, `archive/`.
