# Plan file template

Strict: keep these nine sections and their order. Agents are told to read sections 2 and 3 by number, so renumbering breaks every prompt. The wording inside each section is yours.

```markdown
# <Project>: <phase> build plan and agent prompts

Written <date> for <user>. Source: <path of the source document, with its version or date>.
No client or patient information in this file. All examples are fictional.

## 1. What this phase is
What gets built, as a numbered list. What does NOT get built in this phase. One line on why this order.

## 2. Shared rules for every agent
Numbered. Every agent prompt starts by reading this section.

## 3. Contracts (the shared shapes)
3.1 Ids and closed lists.  3.2 The record format, with one full example. A record is one unit the
    agents produce from the source (a rule, an entry, a page). The lead decides its fields here.
3.3 Closed lists of types, as a table. "A new type needs a change to this table first."
3.4 Code shapes (function names and signatures). At plan time these are planned shapes, and the
    heading says "Planned". After wave 0 replace them with a "Built in wave 0" list of what the code
    really does. After every later fix to shared code, add a dated list of what changed.
3.5 Folder layout and owners: one path, one owner.

## 4. Run order
| Wave | Agents | Runs | Needs |   One row per wave. Fill in "DONE <date>, <test line>" as waves finish.
Model choice per agent, in one sentence.

## 5. Time (estimates)
Agent time and the user's review time per wave. Say what sets the pace when it is not the agents.

## 6. Agent prompts
One fenced prompt per agent, complete with the files it points to.

## 7. Lead review checklist
The checks of the last wave, numbered. The last item is "Then ask for the commit".

## 8. What comes after this phase
A table: later phase, what it is, what blocks it.

## 9. What agents cannot do
Accounts, signatures, legal sign-off, real devices, approving the rules, judging domain correctness.
```

## Shared rules: the default set

Default: adapt the wording to the project, and drop a rule only when it cannot apply.

1. No client or patient data. Fictional data only.
2. Never invent a fixed text. Use it only when the source quotes it word for word. Otherwise write `MISSING_SOURCE(<short-id>)` and add a line to `docs/missing-sources.md`.
3. Never invent a rule or a value. Every record points to a place in the source. If the source is unclear, mark the record as needing a decision.
4. The client's own writing rules, when the source has them, also cover docs and code comments.
5. Stay in your files. Each agent owns the paths in its prompt. A change needed elsewhere goes in the final report.
6. Quirks of the folder (a name with a space, a required working directory).
7. Commands: one at a time, with a timeout. No commit, no push, no deploy, no new paid service.
8. Runtime: the pinned version and the exact test command that works in this shell (found in wave 0).
9. Prove it: work is done only when its tests pass and the summary line is pasted in the report.
10. Final report format: files created or changed, test result line, open questions, anything not done.

## Contract lines that paid for themselves

| Problem seen | Contract line that prevents it |
|---|---|
| Record data names parameters the checker does not accept | One agent publishes the parameter list early, the other is told to follow that file |
| Test files collide | "Test file names are unique across the tree. Prefix yours with your part's name." |
| An ignore pattern silently drops needed test data | Anchor data ignores to the root (`/data/`), and read the staged file list before the first commit |
