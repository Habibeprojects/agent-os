---
name: build-delegate
description: Splits a build into "brain and hands" — the main Claude session plans, writes one self-contained spec per task and verifies, while cheaper workers on the owner's other subscriptions (Codex CLI, Antigravity/Gemini, a Haiku subagent) do the typing — to save Claude usage on large builds. Use when the owner says "delegate", "use Codex for this", "save my Claude usage", "brain and hands", or for builds with many independent files.
---
# build-delegate
**The main session keeps planning and checking.** Never route a Claude subscription login through a third-party proxy (Anthropic terms). Workers get no secrets, no client private data, and no push/deploy rights.

1. Split the job into tasks that can be checked alone (one file or module each). Fewer than 3 tasks → don't delegate; just build.
2. For each task write `specs/tasks/<n>-<slug>.md`: goal · files to create/edit (exact paths) · interfaces · must-not-touch · skills to load first (names and readable paths from `references/skill-routing.md` in Agent OS) · test command · done-when. Ask the worker to name the skill it applied in its handoff.
3. Pick the worker (cheapest that can do it):
   | Worker | Command | Good for |
   |---|---|---|
   | Codex CLI (ChatGPT plan) | `codex exec --full-auto "Read specs/tasks/<n>.md and do it"` | code, tests, refactors |
   | Gemini / Antigravity | `gemini -p "…"` or an `agy` agent | UI, docs, long files |
   | Haiku subagent (Claude) | Task tool / helper agent pinned to haiku | lookups, renames, formatting |
   Check each provider's terms before using any local proxy (see `registry/agents.md` › Model routing).
4. Run workers in a git branch or a copy, never on `main` of a client repo.
5. **Verify every task** in the main session: read the diff, run the test command, run the app. Fail → write what's wrong into the spec, send it back (max 2 times), else do it yourself.
6. Log: worker, task, pass/fail, rough time in `memory/proof-log.md` so we learn which worker to trust for what.
