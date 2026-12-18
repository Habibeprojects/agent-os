# Assistant briefing stack (daily briefing · wrap-up · weekly review)

Use when the owner asks for a personal/ops assistant with fixed-time briefings over clients, leads, life reminders or learning.

## Data layout (global, never inside a project folder)
`~/.hermes/ops-assistant/`
- `README.md` — persona, duties, rules, rhythm (the jobs read this first)
- `clients/<name>.md` + `clients/_template.md` — one file per client: business, what the owner delivers, draft language, channel, goals, last contact from the owner, next action, open tasks with due dates, promises, deadlines. Never mix clients.
- `leads.md` (table with status column), `life.md` (bills, appointments, shopping, family dates, "remember this" log), `ielts.md` or other learning log, `log.md` (done/moved, newest first — feeds the wrap-up)

Seed client files only from Agent OS `context/clients.md` / `projects/PROJECTS.md`; mark everything else `[UNKNOWN]` / `[NOT SET]`. Add one pointer line to Agent OS `memory/INDEX.md`.

## Persona
Append a short role section to `~/.hermes/SOUL.md` (back it up first as `SOUL.md.bak-<date>`) pointing at the README; keep the full brief in the README, not SOUL.

## Prompt shapes
- **Daily briefing (after shift):** top 3 tasks · deadlines in ≤2 days (client deadlines flagged 2 days ahead) · waiting replies both ways · clients with no update 7+ days or unknown · life items today/tomorrow · 3 `new` leads with DRAFT first messages (Darija in Arabic script/French for Moroccan, English for foreign; say how many are missing, never invent leads) · one learning question.
- **Wrap-up:** done today from `log.md` · what moved · due tomorrow · first thing tomorrow. Empty log → "nothing logged today" + one-line ask.
- **Weekly review:** one line per client · key client's moves/promises/14-day deadlines · lead counts by status · money owed only as recorded ("no amounts recorded" otherwise) · next-week top 3 · tasks repeated 3+ times → skill candidates.

## Before finishing setup
Ask the gaps in ONE clarify form (client details, update day, delivery channel, names/"we", extra life items). Skipped answers stay as placeholders; end the reply with the single most important open question.
