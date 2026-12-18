---
name: antigravity-delegate
description: Hand well-scoped coding tasks to the Antigravity CLI (agy, Gemini on the user's Google account) so work runs in parallel and costs less, while Claude stays the lead who writes the briefs, reviews every diff, runs the tests and merges. Use when the user says "use Antigravity", "use agy", "give it to Gemini", "delegate", "work faster", "split this up", or when a job breaks into independent, clearly specified pieces (tests for a module, a component, a doc page, a mechanical refactor, a translation, boilerplate). Not for deploys, database changes, secrets or anything needing judgment about his business.
---

# Delegate to Antigravity (agy)

Claude is the lead engineer; agy is a fast junior working in a sandboxed copy. agy edits files only.
Claude writes the brief, reviews the diff, runs tests and merges. Nothing agy produces reaches
`main`, production or the database without Claude checking it.

## Setup facts
- `agy` 1.2.x at wherever the CLI installs on your OS, signed in to the user's Google account.
- Headless mode (`-p`) soft-denies every terminal command unless `~/.gemini/antigravity-cli/settings.json`
  has allow rules. **There is deliberately no such file**: auto-approving another agent's commands
  is the user's decision, not Claude's. So agy edits only; Claude runs every command.
- Models (`agy models`): `gemini-3.8-flash-high` (default, fast), `gemini-3.1-pro-high` (harder
  reasoning), also `claude-opus-4-6-thinking`, `claude-sonnet-4-6`, `gpt-oss-120b-medium`.
- Code sent to agy goes to Google. Never paste secrets, client data or patient data into a brief.
  Untracked files such as `.env.local` are not in the worktree, so agy cannot read them.

## Codex as the second helper
The official Codex plugin is installed (`/codex:review`, `/codex:adversarial-review`,
`/codex:rescue <task>`, `/codex:status`, `/codex:result`). It runs on the user's ChatGPT plan.
Typical split: Claude plans and verifies; agy (this skill) does bulk edits on Gemini; Codex gives an
independent review of the diff before merge, or takes over a bug Claude is stuck on.

## When to delegate
Good: independent pieces with a clear "done", such as unit tests for a module, a UI component from
a spec, docs, a mechanical rename across files, translations, fixtures, a small isolated bug fix.
Keep: architecture decisions, anything touching auth, RLS, payments or secrets, migrations, deploys,
work needing the live app or browser, and anything faster to do than to describe.

## Workflow
1. **Split** the job into tasks that touch different files (parallel tasks must not overlap).
2. **Write a brief** per task to the scratchpad (`<scratchpad>/agy/<slug>.md`) with the template below.
3. **Run** each one in the background (one Bash call each, `run_in_background: true`):
   `bash ~/.claude/skills/antigravity-delegate/delegate.sh run "<repo>" <slug> "<brief>" [model]`
   Set `AGY_BASE=origin/main` (or a branch) when the work must start from that ref. Up to 3 at once.
4. **Review** when each finishes: read the printed summary, then `git -C <worktree> diff`. Reject
   or fix anything off-brief, over-engineered or stylistically foreign. Never apply blindly.
5. **Apply** the patch where `node_modules` exists (the session's working branch or worktree):
   `git apply --3way <root>/<slug>.patch`, then run typecheck, lint and the relevant tests.
   On failure, either fix it yourself or send a follow-up brief (new slug) quoting the error.
6. **Clean up**: `delegate.sh clean "<repo>" <slug>`. Commit, push or deploy only as the user asked.
7. Tell the user in plain words what agy did, what Claude changed after review, and the test results.

## Brief template
```
Goal: <one sentence, the outcome>
Context: <what this code is for; the key files to read first, with paths>
Do:
- <concrete change 1, with file paths>
- <concrete change 2>
Don't: <files or areas to leave alone; behaviours that must not change>
Style: follow <an existing file to imitate>
Done when: <checkable criteria, e.g. "new tests in lib/x.test.ts cover A, B and C">
```
Point to files rather than pasting them; the script refuses prompts over ~24k characters.

## Troubleshooting
- `denied: [{"action":"command"...}]` in the output: agy tried to run a command and was refused.
  Expected; it still edits files. If it made no edits, tighten the brief ("edit files only").
- Empty patch: agy misunderstood or refused. Read its summary, sharpen the brief, rerun with a new slug.
- `worktree exists`: run `clean` for that slug first.
- If the user later wants agy to run tests itself, they can add allow rules (`command(npx vitest)` etc.)
  under `permissions.allow` in `~/.gemini/antigravity-cli/settings.json`
  (docs: https://antigravity.google/docs/permissions?tab=cli). Do not write that file for them.
