---
name: routine-designer
description: Turns a repeating task into a passive, capped scheduled routine on the cheapest runner that works (Hermes, Claude scheduled task, n8n on the VPS, or the OS scheduler) and registers it. Use when the owner says "make this run every day/week", "routine", "cron", "schedule this", or when level-up or routine-audit picks a new automation.
---
# routine-designer
**Drafts only.** Routines never send, post, spend, or write to a client's Drive without the owner's approval. **Test by hand once and get the owner's OK before scheduling.**
**When the owner hands over a big system spec ("focus on the goal, build something that solves all of it"): stop asking, build it end to end** — skill + data files + schedule + one real test run — and fill gaps with sensible defaults (e.g. the after-shift slot). Ask only about what he alone can do (an account action) or an irreversible choice.
An external tool-specific blueprint (ChatGPT agent, Gmail, Drive) gets translated to the owner's stack: for example Hermes cron + a Telegram bot + a notes archive, not rebuilt literally.

0. **Audit what already runs** before adding anything (Hermes: `cronjob_manage action=list`). Look for: jobs that overlap the new one, jobs that break the owner's quiet hours (shift 07:00–15:00 → one summary after 15:00), and jobs whose `last_status`/`last_delivery_error` show they are failing. Report these with the new routine and propose merge/pause — never add a fifth afternoon ping silently, and never pause/merge without the owner's OK.
1. Define: trigger (time/event) · input · output · who reads it · what counts as "nothing new". Put state the routine reads in plain data files (one file per client/area) and point the prompt at them — cron runs start with no chat context, so the prompt must be self-contained and must say "if a file is empty, say 'nothing recorded'; never invent numbers, dates or client details".
2. Pick the runner (cheapest that works):
   - Needs the owner's computer or browser → Hermes or a Claude scheduled task, at hours the owner is free.
   - Must run while the computer sleeps → n8n or Hermes on your own server (server for always-on watches, laptop for browser and file jobs).
   - Pure script → Windows Task Scheduler (`conhost.exe --headless`) / launchd on the Mac.
3. **Passive** by default for watches/monitors: reply `[SILENT]` / send nothing when nothing changed; message only on change, error or a decision needed. Exception: briefings the owner asked for at a fixed time (daily briefing, wrap-up, weekly review) always deliver — an empty section is skipped, not the whole message.
   - Hermes settings for briefings: `timezone: <your-timezone>` set on the job (host clock may differ — verify the UTC conversion), `wrap_response: off`, `attach_to_session: true` (so he can reply), `continuity: true` (no repeated questions/leads), narrowest `enabled_toolsets` (file-only for file-reading briefings).
   - **Check the delivery target is live** before relying on it: if other jobs show `platform '<x>' not configured/enabled`, that channel is down — deliver `origin,<platform>` so it still lands somewhere, and tell the owner the fix (home channel / platform config) in the same reply.
   - **Telegram = the bot the owner already uses.** Never propose creating a new bot first. Find which profile owns a token (`grep '^TELEGRAM_BOT_TOKEN=' ~/.hermes/profiles/*/.env | cut -d: -f1-2` shows bot ids only) and its `TELEGRAM_ALLOWED_USERS` (the owner's chat id). Create the job **in that profile** with an explicit target: `hermes -p <profile> cron create "<cron>" "<prompt>" --deliver telegram:<chat_id> --skill <s> --timezone <your-timezone> --no-wrap-response` — a job in a profile without its own bot fails with "telegram not configured" even though the gateway is up, because `origin`/bare `telegram` resolve per profile.
   - Make the routine's skill visible to that profile: `ln -sfn ~/.hermes/skills/<cat>/<skill> ~/.hermes/profiles/<profile>/skills/<cat>/<skill>` (one source, no copy drift), and add a short routing note to that profile's `SOUL.md` so his Telegram replies trigger the skill — scoped so it never mixes with the profile's client work.
   - **Check the runner profile's model has credit** (`hermes -p <profile> auth list` shows `exhausted (402)`) before the test run; jobs follow the profile's main model.
   - Test with `hermes -p <profile> cron run <id>` in the background (it blocks the CLI for minutes), then confirm with `hermes -p <profile> cron list` (`Last run … ok`) and the files the routine wrote.
4. **Capped**: put `cap: N runs/week · ~$X/month · model: <cheapest>` in the prompt or config. Simple checks → Haiku/Flash/Jev.
5. Write the routine prompt to `routines/<name>.md` (template in `routines/README.md`).
6. Run it once by hand. Show the owner the output. Output wrong → fix the prompt, go back to step 6.
Depth: personal/ops assistant briefings (data layout, prompt shapes) → `references/assistant-briefing-stack.md`.

7. After the owner's OK: schedule it and add a row to `registry/routines.md` (name, runner, schedule, mode, cap, owner file).
   - If the owner explicitly dictated times and asked for the routines in the same request, scheduling straight away is fine — but still do steps 5 and 7 (prompt file + registry row) and say plainly that nothing has run yet; offer a manual `run` as the test.
