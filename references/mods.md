# Claude Code mods — what to install (vet first)
_Mods (Claude Code ≥ 2.1.287) run with your permissions. Run `vet-install <repo>` and `claude plugin validate ./mod` before installing. Ideas from community courses, in our own words._

| Mod | Why use it | Install (from its README) | Notes |
|---|---|---|---|
| **Cache Tax** | Stops one cold-cache resend; `/keepwarm 90m` before a break | `claude plugin marketplace add karanb192/claude-code-mods` then `claude plugin install cache-tax@claude-code-mods` | Keep-warm pings cost a little |
| **Blast Radius** | Shows exactly what a delete would remove | `git clone https://github.com/anthropics/claude-code-playground.git` then `claude --plugin-dir ./claude-code-playground/claude-code/mods/blast-radius` | On Windows, run Claude Code from Git Bash |
| **Replay Theater** | `/replay` every edit as diffs before you commit | same repo, `mods/replay-theater` | Only tracks Edit/Write tools |
| **Savvy Progress** | See subagents + estimated cost | `/plugin marketplace add johnnyvizz/claude-kit` then `/plugin install savvy-progress@claude-kit` | Estimates, not bills |
| **You Should Know** | Second agent flags risks you'd skim past | `/plugin enable cc-plugin-you-should-know@builtin` | Uses a bit more plan |
| Reflect | Saves corrections as rules | — | Overlaps the `calibrate` skill → skip |
| Terminal Browser | Browser in terminal | — | Mac/Linux only → optional |

Make your own mod: describe it to Claude, keep it small (no network, no extra file reads), load for one session, then install properly. Idea: an "artifacts bubble" mod that lists files made this session.

**Applied in:** `skills/vet-install/`.
