---
name: wave-build
description: Runs a build as waves of parallel agents with one lead. Writes a plan file with shared rules, contracts and file ownership, launches the agents, checks every report itself, joins the outputs, then runs an independent audit wave before calling the work done. Use when the user wants a multi-part build done by several agents ("write the plan", "run wave 1", "use agents for this", "split this into agents"), when a source document must become many records (rules, fixtures, pages, content), or when agent-written output needs a full audit instead of a sample.
---

# Wave build

## Must hold

- **Approval gates.** Never commit, push or deploy without the user's OK for that step. Before launching any wave, say how many agents will run, on which model, and the cost (formula in [references/audit-wave.md](references/audit-wave.md)).
- **Never invent.** A fact, a fixed text or a value the source does not give stays empty with a marker, `MISSING_SOURCE(<id>)`, and gets one row in `docs/missing-sources.md` (`id | what is missing | where the source mentions it`). Agents get this rule in every prompt.
- **No client or patient data** in plans, prompts, fixtures or tests. If the source itself holds such data, stop and ask the user before quoting any of it.
- **An agent's report is a claim.** Run its tests yourself and open its files before you tell the user it is done.
- **A sample is not an audit.** Agent-written records get a full independent audit wave (step 7) before the work is called finished.

## When not to use it

- The parts cannot run at the same time, or there are fewer than three: do it yourself.
- Two parts must edit the same files: they are one part, not two.

## Workflow

Copy this list into the task list and tick as you go. Paths in this skill are relative to the skill's folder. Project files go in the project the user is working in. If there is no project folder, ask where.

1. **Read the source, then judge the idea.** Read the whole source document (or delegate a read that returns a section index with line numbers). Then say, before any planning: what plain code cannot check, what only the user or the client can do (accounts, legal, signatures, missing files), and which unknown is riskiest and should be measured first.
   - Check: the user has your judgment. If a blocker makes the build pointless, stop here.
2. **Write the plan file** `docs/<phase>-plan.md` from [references/plan-template.md](references/plan-template.md). Split the work into parts by what they produce and which paths they own: records from the source, the code that checks them, settings, test cases, and the riskiest unknown as its own measured spike. You decide the closed lists (ids, record types, check types) in the plan. Agents may not add to them.
   - Check: the user approved the plan. If they asked only for the plan, stop here. If they want changes, redo this step.
3. **Wave 0, alone.** Build the foundation yourself: project setup, the shared models, and tests for them. Then replace the planned shapes in the plan's contract section with what the code really does, and write the exact test command that works in this shell into the plan's shared rules.
   - Check: the foundation tests pass. If not, fix before any agent starts.
4. **Wave 1, in parallel.** Launch one agent per part in a single message, each with the prompt shape in [references/agent-prompts.md](references/agent-prompts.md). Two things make the outputs fit together:
   - one agent publishes a small **contract file** early (for example the exact parameters its code accepts), and you message the agents that depend on it to follow that file
   - each agent owns named paths and reports any change it needs elsewhere instead of making it
   - Check: every agent was launched with its own paths and no path has two owners. If two overlap, go back to step 2.
5. **Check each report as it arrives.** Run that agent's tests, open two or three of its files, compare any quoted fixed text with the source, and tell the user what the agent guessed. An agent that ends with no report or no files: look at what is on disk, then message it once or redo the part yourself.
   - Check: all parts pass their own tests. If one fails, fix it or send that agent a follow-up, then repeat this step.
6. **Join the outputs.** First measure the mismatch with a short script (what one part names and another lacks). Fix shared code yourself and record the change in the plan's contract section. Then run the integration agent, which records each failure as a strict expected failure with its diagnosis instead of editing other parts or weakening a test.
   - Check: the whole suite passes and the list of known failures is empty, or each entry is marked "waits on the user" with its question. If not, fix the entry and repeat this step.
7. **Audit wave.** Follow [references/audit-wave.md](references/audit-wave.md): independent read-only agents compare every record with the source, you verify each finding against the cited line, then you fix in one scripted pass.
   - Check: the suite passes after the fixes, including each record's own good and bad examples. If a fix fails its example, the fix is wrong: go back to that finding.
8. **Close.** Write the open questions for the client in one plain file (`docs/questions-for-<client>.md`): files needed, decisions, missing fixed texts. Record the result in the plan's wave table. Ask for the commit.
   - Check: every `MISSING_SOURCE` id and every "needs a decision" record appears in that file. If one is missing, add it.

The two scripts in steps 6 and 7 are open on purpose: their shape depends on the record format. Each must print what it changed, and the test suite is the check.

## Forks

- **No source document** (a greenfield build): skip `MISSING_SOURCE` and the source comparison of step 7. Still run one independent review agent over the joined result.
- **The user says "run wave N"**: do only that wave and its checks, then stop and ask before the next one.
- **A part depends on a download, an account or a device the sandbox cannot reach**: the agent finishes the rest, says plainly what was not measured, and gives the one command the user must run. Never report that part as done.

## Model choice (default, the user may change it)

- Bulk and data work (records from a source, test cases, settings files, wiring): the cheapest model in the session that follows a long prompt well.
- Edge-case code, the riskiest unknown, and every audit: the strongest model in the session.
- Write each agent's model by name in the plan, so the cost is visible before the wave starts.

## Reporting to the user

After each wave: what exists (with paths), the test line you ran yourself, the decisions an agent made that the user should know, what is not done, the real cost next to the quote, and one question.

## Needs

- An agent tool that can run several agents in one message, and a way to message a running agent.
- `python3` (standard library only) for [scripts/batch_files.py](scripts/batch_files.py), which builds the digest files for the audit wave. From this skill's folder: `python3 scripts/batch_files.py --help`.
- Hooks were considered for the approval gates. None is added, because the gates depend on the user's answer in chat, which a hook cannot read.

Tested on Sonnet 5.5 (test prompts and results: [evals/prompts.md](evals/prompts.md)).
