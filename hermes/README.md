# Hermes ↔ Agent OS
Hermes bots (a chief-of-staff bot plus helpers such as Scout, Repurposer, Community) should use the same rules and skills as every other agent.

## 1. Share the OS skills with every Hermes profile
In `~/.hermes/config.yaml` (Mac) or `%LOCALAPPDATA%\hermes\config.yaml` (Windows), add:
```yaml
skills:
  external_dirs:
    - "<path to this repo>/skills"     # e.g. ~/Desktop/my new claude/skills  (canonical; `os.py install` prints the exact line)
```
(No copies — one folder, all profiles.)

## 2. Give each bot the OS rules
Paste into each profile's system prompt / persona (keep it short):
```
You work for the owner. Follow <path>/AGENTS.md (approval gates, no invented facts, no patient data, drafts only).
Read context only when needed: <path>/context/, <path>/projects/PROJECTS.md.
Watch-type jobs: reply [SILENT] when nothing changed. Telegram messages: max 5 lines.
Log what you produced with the proof-log skill.
```

## 2b. Patterns worth copying (same ideas for any bot team)
- **Chief of staff** bot: one message each afternoon listing what waits on the owner (`routines/morning-loops.md`).
- **Shared brain**: every bot reads this OS, none keeps its own copy of the rules.
- **Bot-to-bot hand-offs**: Scout finds → Repurposer drafts → the owner approves → Community posts.
- **Routine scout** on Fridays (`routines/friday-scout.md`) and a weekly **bot report card** (what each bot produced, what the owner used).

## 3. Routines
Every cron job gets: runner, schedule (hours you are at your computer, unless it runs on a VPS), `[SILENT]` rule, cap (runs/week, model). Register it in `registry/routines.md`.

## 4. Safety
One Telegram token per gateway · `TELEGRAM_ALLOWED_USERS` = the owner's ID only · profile exports strip keys (re-add by hand) · no paid tool without asking the owner (and the client for a client's bots).
