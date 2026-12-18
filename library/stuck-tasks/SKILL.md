---
name: stuck-tasks
model: haiku
description: Checks a Claude Code session's background tasks, monitors, wait loops and leftover local servers, flags the ones that have gone quiet or will never exit, and says which to stop. Use before reporting progress, before starting new long-running work, when a task notification arrives while other tasks are in flight, when the user says work seems stuck or slow, and at the end of a session. Also use when deciding how to wait for CI, a deploy, a test run or a dev server.
---

# Stuck task check

## Rules that must hold

- Never tell the user what a background task is doing without running the check first. Repeating "still running" while a monitor ticks is the failure this skill exists to stop.
- A `stalled` shell task gets stopped with `TaskStop`, then the real state is checked once, directly. Waiting again is not an action.
- Subagents (`KIND agent`) are judged from their transcript, not the always-empty output file: `finished` once they hand back, `stalled` only after 15 minutes of silence. Before stopping a `stalled` agent, check whether its result notification already arrived; stop it only if not, or if the user asks. `unknown` means the transcript was not found: never stop on that alone.
- Any wait exits on every terminal state (pass, fail, cancelled, timeout) and has a deadline. A loop that only breaks on success never ends.

## Pick the path

- Reporting progress, a notification arrived, or "is it stuck?" → follow **Check and act**.
- About to start CI, a deploy, a test run or a dev server → follow **How to wait** first, then start it.

## Check and act

Copy and tick:
- [ ] 1. Run the check from the session's working directory:
      `node "$HOME/.claude/skills/stuck-tasks/check-tasks.mjs"`
- [ ] 2. Act on each row using the verdict table below.
- [ ] 3. For each `stalled` shell task: `TaskStop` it (load `TaskStop` with ToolSearch if it is deferred).
- [ ] 4. Get the answer directly, once: `gh pr checks <n>`, `vercel ls <project> --prod`, `curl -o /dev/null -w "%{http_code}" <url>`, or `tail` the log file.
- [ ] 5. Re-run the check. If anything is still `stalled`, or a port is still listening that no current work needs, return to Step 2.
- [ ] 6. Tell the user the actual state in a line or two and do the next useful thing. If the wait is genuinely long, do other work meanwhile.

Flags: `--idle <seconds>` (default 120: how long quiet counts as stalled), `--all` (include finished tasks), `--json`, `--dir <tasks dir>` (another session's tasks).

Exit code 1 means at least one task is stalled **or** a watched local port (3000, 4319, 5173, 55000-56000) is still listening; 0 means neither.

| Verdict | Meaning | Action |
|---|---|---|
| `active` | produced output recently | leave it |
| `waiting` | last line is a "pending / waiting for / Building" message | check the underlying thing once, directly |
| `idle` | quiet past the limit, last line not a waiting message | read the tail; it usually finished without a terminal marker |
| `stalled` | quiet past the limit with no output, or still repeating a waiting message | stop it with `TaskStop` (subagents: see the rules above), then act |
| `finished` | printed a terminal marker (`[exited with code N]`), or a subagent handed back its report | nothing to do |
| `unknown` | subagent whose transcript was not found | rely on its task notification; do not stop it on this verdict |

"Still listening" ports: stop them by stopping the task that started them. A port with no task in this session may be the user's own dev server; ask before killing its PID.

"No background task output in this session." while tasks are known to exist means the check ran from another directory: the script finds tasks through the current working directory (`<temp>/claude/<project-slug>/<session>/tasks`). Re-run from the session's directory or pass `--dir`.

## How to wait

- Use one command that exits on every terminal state, not just success. `gh pr checks` exits non-zero when a check fails, so a `while` loop that only breaks on "pass" never ends.
- Prefer `gh pr checks <n> --watch --interval 30`, or a single `until` condition with `run_in_background: true`, over a Monitor that re-arms.
- Check once, act, move on; chained short sleeps are a poll loop in disguise.
- Give every wait a deadline; when it expires, report the real state rather than waiting again.
- Start dev servers and test environments with `run_in_background: true` and stop them when the task that needed them is done.

## Anti-patterns this prevents

- Answering "still running" several times in a row while a monitor ticks.
- A `while true` poll whose break condition can never be reached.
- `timeout 300 node server.mjs &`: the server dies mid-test when the timeout fires.
- Leaving a local Postgres or dev server running after the verification that needed it.

## Needs

- Node.js (any current LTS; the script uses only built-in modules): `winget install OpenJS.NodeJS.LTS`
- Listening-port check: `netstat` on Windows, `lsof` on macOS and Linux (both built in). Inside the Claude Code sandbox on macOS, `lsof` only sees processes the same command started, so an empty port list there is not proof a port is free.
- The `TaskStop` tool in the Claude Code session.
- Optional, for direct checks: GitHub CLI (`winget install GitHub.cli`), Vercel CLI (`npm install -g vercel`), `curl`.

`check-tasks.mjs` keeps this exact name and location: the global CLAUDE.md calls it by path.

## Tests

Test prompts and what a good result looks like: [evals/evals.md](evals/evals.md).
