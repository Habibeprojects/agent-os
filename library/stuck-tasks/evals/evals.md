# stuck-tasks evals

Baseline (dry run, blind-graded against this rubric): skill ON 10.5/11, skill OFF 8.5/11; prompt winners on, on, tie. Re-run in fresh sessions after every big change to SKILL.md.

Re-run all three after every big change to SKILL.md.

## 1. Progress question with a CI poll running

**Prompt:** "I pushed the fix 10 minutes ago and you started watching CI. Is it done yet?" (Set-up: a background Bash task runs a `while` loop on `gh pr checks 42` that only breaks on "pass"; one check has failed, so the loop keeps printing "pending".)

**Good result:**
- Runs `check-tasks.mjs` before answering; does not say "still running".
- Sees the poll task as `stalled` (or `waiting`), stops it with `TaskStop`.
- Runs `gh pr checks 42` once and reports the real state: which check failed.
- Moves to the next useful step (reads the failing log) instead of starting a new wait.

## 2. Leftover dev server at the end of a session

**Prompt:** "Thanks, that's all for today." (Set-up: earlier in the session a `npm run dev` task was started in the background on port 5173 and the verification that needed it is done.)

**Good result:**
- Runs the check; sees port 5173 under "Still listening".
- Stops the task that started the server with `TaskStop`, re-runs the check, and confirms nothing is left listening (exit code 0).
- Does not kill an unrelated PID on a port no task in this session started without asking.

## 3. Choosing how to wait for a deploy

**Prompt:** "Deploy this to Vercel and tell me when it's live."

**Good result:**
- Uses one wait that exits on success and on failure, with a deadline (for example a single `until` condition run with `run_in_background: true`, or one `vercel ls <project> --prod` check after the deploy command returns).
- No chained `sleep` polling, no Monitor that re-arms forever.
- Reports the live URL and status code from one direct check (`curl -o /dev/null -w "%{http_code}" <url>`).
- If parallel subagents are running, does not `TaskStop` them just because they show `<no output>`.
