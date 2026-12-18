---
name: align
description: Interviews the owner before a big or costly build until the goal, reader, constraints and "done" are clear, then writes a one-page spec to build from in a fresh session. Use before any task that will take more than ~30 minutes, touch a client, cost money, or when he says "align", "spec this", "plan this", "interview me first".
---
# align
**Ask before building.** Do not write code or files other than the spec during this skill.

1. Read the request and the related area router. Write down what you already know.
2. Ask the questions you can't answer from files — one message, ≤ 6 numbered questions, each with options. Cover: outcome (the business result, not the task), reader/user, must-use and must-avoid, budget/time, approval points, how we prove it works.
3. If an answer opens a new unknown, ask again (max 2 rounds). Then stop asking.
4. Write `specs/YYYY-MM-DD-<name>.md`:
   ```
   Goal (1 sentence, a result) · Reader/user · Done when (pass/fail checks) · Inputs and files · Constraints + banned patterns · Steps (≤ 7) · Approval points · Model + effort · Time budget
   ```
5. Ask: "Build now in a fresh session? (y/n)". Recommend `/clear` then "Build from specs/<file>".

Template is a strong default: keep every heading; fill "n/a" if it doesn't apply.
