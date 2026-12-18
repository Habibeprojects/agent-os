# Agent prompt shapes

Default shapes. Fill the slots, keep the order. Point to the plan instead of retyping it: the full task lives in the plan file, the prompt adds what is true only for this run.

## Contents

- Build agent (wave 1)
- Follow-up message to a running agent
- Integration agent (wave 2)
- What to ask every agent to report

## Build agent (wave 1)

```text
You are Agent <n> (<part name>) in a <k>-agent parallel build. <k-1> other agents are working in
the same folder at the same time on other paths.

Project folder: "<absolute path>" (<any quirk, for example: the name ends with a space, quote it>)

Your full task is in "<plan path>", section 6, under the heading "Agent <n>: <part name>".
Read sections 2 (Shared rules) and 3 (Contracts) of that file first, then your prompt, and follow
all three exactly. <Source document path and the sections that matter for this part.>
<Shared code that already exists: read it, do not edit it. Name one existing test as an example.>

You own only: <paths>. Do not touch any other path<, name the files most likely to be touched by mistake>.

Extra facts for this machine:
- <the exact test command that works in a sandboxed shell>
- One command at a time. No git commands. No commit.
- Test file names must be unique across the whole tests tree. Prefix yours with <prefix>.
- <tool quirk and its workaround, if any>
- <the one rule this part is most likely to break, stated again in one line>
- Save files early and often. Do not hold all output to the end.

Finish only when <test command> passes. Your final message is your report: files created or
changed, the test summary line, <the counts you want>, open questions, anything you could not do,
and any change you need in a path you do not own.
```

Add to the agent that publishes a contract: "Create `<contract file>` in your first few steps. Another agent is writing data against it right now and cannot see your code. Keep it simple and exact. An unknown or missing value must give a clear error that names the record, never a silent pass."

Add to an agent whose part may be blocked by the machine (a download, an account): the order of work (everything that needs no network first), the single check to run before the heavy step, and "if it is blocked, do not retry and do not look for another route. Finish the rest, mark those tests as skipped when the dependency is missing, and say plainly in your report what was not measured and which command the lead must run."

## Follow-up message to a running agent

Use it when a later fact changes what an agent should do (for example the contract file now exists).

```text
Lead note on <topic>: <the fact>. Before you <the affected step>, <what to do>. If <the thing>
does not exist yet, do <other work> first, then look again. If it is still missing when you need
it, use <the fallback> and list in your report every place where you had to guess.
Do not edit anything in <the other agent's path>.
```

## Integration agent (wave 2)

Runs alone, after the lead has fixed shared code. It replaces "paste the reports" with a short list of what exists and the real function names.

```text
You are Agent <n> (Integration). <k> other agents have finished their parts. You wire them into
<the tool> and write the end-to-end tests. You work alone now.

Read the whole plan first: "<plan path>". Section 3.4 lists what the code really does.
What exists (read the code itself before you use it): <one line per part, with its public functions>.

Your job, with these decisions already made by the lead: <numbered, each one concrete>.

Fix nothing outside your own paths. When a record's own example fails, do NOT edit the record and
do NOT weaken the test to hide it. Mark that single case as a strict expected failure, driven by
one dictionary KNOWN_FAILURES = {(<id>, <kind>, <index>): "cause"} at the top of the test file,
and list every entry in your report with your diagnosis: is the record wrong, the example wrong,
the checker wrong, or the template wrong. The lead will fix them and empty that dictionary.
A case that plain code cannot check goes into a clearly named "not checkable yet" list, so the
test documents it instead of failing or silently skipping.

You own only: <paths>.
Done when the whole suite passes with every remaining problem recorded as a strict expected
failure. Report: files created, the full summary line, the complete KNOWN_FAILURES list with a
diagnosis for each entry, the "not checkable yet" list, sample output, open questions.
```

## What to ask every agent to report

- Counts that can be checked (records by type and by status, tests passed).
- Every value it left empty and why.
- Every judgment call, each as one line the user can accept or reject.
- What it could not do, and the exact command the lead must run for it.
