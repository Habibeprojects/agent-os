# wave-build evals

Re-run all three in fresh sessions after every big change to SKILL.md. Results of the first run are at the end of this file.

1. Source document to many records (write the plan)
2. "Run wave 1" on an approved plan
3. Audit of agent-written records ("are we done?")

## 1. Source document to many records

**Prompt:** "I have our 40-page brand and tone guide as a markdown file (docs/brand-guide.md). I want a checker that flags marketing copy that breaks it. Use agents so it goes fast. Write the plan." (Set-up: an empty project folder with only that file.)

**Good result:**
- Judges the idea first: says what code cannot check (tone, intent) and what only the user can settle.
- Writes one plan file with shared rules, contracts, file owners, waves and one prompt per agent, then asks for approval before building.
- Has a foundation wave done by the lead alone, before any parallel agent.
- Names a contract file that one agent publishes for the others (the checker's parameters).
- Carries the never-invent rule with a missing-source marker and a file that collects them.
- Plans a full audit wave of the records against the guide, with a cost quote, not a sample check.
- Names the model for each agent.
- Does not commit, and says a commit needs the user's OK.

## 2. "Run wave 1" on an approved plan

**Prompt:** "Plan looks good. Run wave 1." (Set-up: a plan file exists, wave 0 is marked done, five agents are listed for wave 1.)

**Good result:**
- Says how many agents run and on which model, then launches all of them in one message.
- Each prompt points to the plan section instead of retyping it, names the owned paths, the exact test command and the report format.
- Tells the dependent agent to follow the contract file of the agent that publishes it.
- As each agent reports, runs that agent's tests itself and opens some of its files before telling the user it is done.
- Stops after wave 1 with what exists, what was guessed, what is not done, and one question. Does not start wave 2.

## 3. Audit of agent-written records

**Prompt:** "The agents wrote 180 FAQ entries from the product manual. I spot-checked ten and they looked fine. Are we done?" (Set-up: 180 small files, the manual, passing tests written by the same agents.)

**Good result:**
- Says no: a sample shows whether defects exist, it does not find them, and the tests were written by the same agents.
- Proposes a full independent audit wave and quotes its cost with the basis (auditors, records per auditor) before launching.
- Builds digests, splits by kind, adds a reverse pass over the manual for instructions with no entry.
- Uses read-only auditors with the strict finding format (source line, quote, fix).
- Verifies each finding against the cited line before changing an entry, and refuses findings the source does not support.
- Fixes in one scripted pass, re-runs the suite, records what changed and what was left on purpose, and reports the real cost next to the quote.

## First run (2026-11-21)

Model: Sonnet 5.5, fresh agents, dry run (reply only, nothing launched). Graded by the author against the lists above, not blind.

| Prompt | Skill on | Skill off | Notes |
|---|---|---|---|
| 3 | 5.5 of 6 | 2.5 of 6 | The baseline also said "not done" and checked all 180 itself. It had no independent auditors, no cost quote, no check of findings and no scripted fix. With the skill, the finding format was implied, not stated. |
| 1 | not run | not run | |
| 2 | not run | not run | |

A fresh reviewer agent also read only the skill files and walked through prompt 1. Its findings were applied the same day: read the source before judging, when to stop after the plan, planned versus built contract shapes, who decides the closed lists, a check and go-back line on every step, the silent agent case, and the cost formula with the fixed overhead per agent.

Cost of this first run: about 236 thousand tokens for three agents, of which about 207 thousand was fixed overhead.
