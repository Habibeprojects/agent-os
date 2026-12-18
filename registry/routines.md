# Routines — what runs on a schedule
_Example registry: replace the rows with your own. Rule: routines are **passive** by default (reply `[SILENT]` unless something changed or needs the owner's decision) and **capped** (max runs/cost per week written inside the prompt). Drafts only — nothing sends or publishes autonomously._

## Hermes cron jobs (`~/.hermes/cron/jobs.json`)
Set a shared routine API pool cap (for example **$4/week total**, `<=$0.50/week` per job).

| Name | Cron (local time) | Model | Mode | Cap |
|---|---|---|---|---|
| `Daily money and skills review` | `5 16 * * *` (daily 16:05) | a cheap model | active | ≤7 runs/wk, ≤$0.50/wk |
| `Product data monitor` | `10 16 * * *` (daily 16:10) | default | **passive** (`[SILENT]`) | ≤7 runs/wk, ≤$0.50/wk |
| `SEO and GEO site monitor` | `15 16 * * *` (daily 16:15) | default | **passive** (`[SILENT]`) | ≤7 runs/wk, ≤$0.50/wk |
| `Reply triage bot` | `20 16 * * *` (daily 16:20) | default | **passive** (`[SILENT]`) | ≤7 runs/wk, ≤$0.50/wk |
| `Public job research bot` | `30 16 * * 1-5` (Mon–Fri 16:30) | default | **passive** (`[SILENT]`) | ≤5 runs/wk, ≤$0.50/wk |
| `Social content intelligence` | `40 16 * * *` (daily 16:40) | default | active | ≤7 runs/wk, ≤$0.50/wk |
| `Operations agent` | `0 18 * * *` (daily 18:00) | a cheap model | **passive** (`[SILENT]`) | ≤7 runs/wk, ≤$0.50/wk |
| `Weekly routine scout + report card` | `0 19 * * 5` (Fri 19:00) | a cheap model | active (weekly) | 1 run/wk, ≤$0.50/wk |

## Claude scheduled tasks & other runners
| Name | Runner | When | Mode | Cap |
|---|---|---|---|---|
| `leads-check` | `~/.claude/scheduled-tasks/` | on-demand / daily | active (read-only) | 7 runs/wk |
| `weekly-measurement` | `~/.claude/scheduled-tasks/` | weekly | active (writes CSV/md) | 1 run/wk |
| Friday open-loops list | Claude cloud task | Fri afternoon | active | 1 run/wk |
| Weekday outreach pack | Claude cloud task | Mon–Fri | active (drafts) | 5 runs/wk |
| Weekly backup check | Claude cloud task | Thu | **passive** | 1 run/wk |

## Check the real state
- Hermes: `hermes gateway status` (is the scheduler up?) · `hermes cron list` · jobs file `~/.hermes/cron/jobs.json` (a schedule, not proof of runs) · per-run output `~/.hermes/cron/output/<id>/` · scheduler heartbeat `~/.hermes/cron/ticker_heartbeat` (checked by `os.py doctor` and `brief`).
- Claude local scheduled tasks: `~/.claude/scheduled-tasks/`.
- Command Centre (`bash scripts/cc.sh`) shows live Hermes routines, schedules, and passive/active badges.

## Routine prompts kept in this repo
| File | What | Runner (suggested) | Mode | Cap |
|---|---|---|---|---|
| `routines/friday-scout.md` | Routine that suggests routines (jobs done 3+ times → cards in `routines/recos.json`) | Hermes or Claude scheduled task, Fri 19:00 | active weekly | 1 run/week, Sonnet |
| `routines/weekly-audit.md` | `os-audit` + `routine-audit` light | Claude scheduled task, Fri 20:00 | active weekly | 1 run/week |
| `routines/monthly-cleanup.md` | Day before usage resets: apply notes, archive unused skills list, MCP/plugin check | Claude scheduled task, monthly | active | 1 run/month |
| `routines/morning-loops.md` | Daily "what waits on me" from `os.py brief` + shared task tracker | Hermes → Telegram | passive (only owner-owned loops changed) | 7 runs/week, Haiku |

## Design rules
1. Passive by default; reply `[SILENT]` when nothing changed.
2. Capped: write `Cap: <=N runs/week, <=$X/week` inside the routine's prompt.
3. Runs when the machine is on (hours you are usually at your computer) or on your own VPS.
4. One weekly routine suggests routines (`Weekly routine scout + report card` / `friday-scout.md`); the owner approves before anything new runs.
5. Every routine has an owner row in this file.
