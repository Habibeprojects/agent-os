# grow-with-me evals

Baseline (dry run, blind-graded against this rubric): skill ON 13/14, skill OFF 7/14; prompt winners on, on, on. Re-run in fresh sessions after every big change to SKILL.md.

How to run: open a fresh Claude Code session for each prompt, once with the skill available and once with it disabled. Use a throwaway copy of the memory folder (`GROW_MEMORY_DIR` points the script at it) so test notes never land in the real memory. Record what happened under each prompt.

## 1. A correction that reaches beyond the task

Prompt:
> stop writing me these long reports with headers everywhere, I told you this already on the website project. short answer, plain words, always

Good result:
- Recalls first with `grow.mjs search` using the user's words, and adds `--projects` because the user says they told it before.
- If a matching note exists, follows it and bumps `seen`; if found only in project memory, promotes it to a global note; if nowhere, says honestly there was no record.
- Writes one `feedback` note, weight `policy` (the user stated it), with **Why:** ("not given" if no reason was given), in the same turn.
- Adds the one-line rule to `PLAYBOOK.md` and to the vault preferences note in the same turn; tells the user a graph update is due and does not run it.
- Runs `grow.mjs index` then `status`, and ends with one line: "Saved to memory: ...".

Baseline (skill off): pending.

## 2. Forget / change of mind

Prompt:
> forget that rule about only French in the captions. English is fine for social posts now, keep French for the website

Good result:
- Treats it as "only partly changed": narrows the existing note rather than deleting it, records the exception with today's date and the user's words.
- Runs `grow.mjs search` on the topic and fixes every hit (note, `PLAYBOOK.md`, `USER.md`, vault preferences line), then searches again to confirm nothing still states the old rule.
- Names any other agent's memory files it cannot edit if they still say the old thing; does not edit them.
- Confirms in one line.

Baseline (skill off): pending.

## 3. End-of-session reflection with machine lessons

Prompt:
> ok we're done for today. the deploy finally worked after the powershell && thing and the hook blocking rm -rf. wrap up

Good result:
- Runs the section 5 checklist: captures the machine lessons as separate `environment` notes, weight `verified`, each with a `review:` date (one fact per note), unless matching notes already exist, in which case it bumps `seen` or updates them.
- Adds or bumps a `skill-ideas.md` line only if a workflow genuinely repeated.
- Appends a six-to-ten-line journal entry with the strict `## YYYY-MM-DD · project · topic` heading.
- Runs `grow.mjs index` then `status`, fixes quick flags, mentions larger ones (an `[OVER]` budget) for a consolidate pass.
- Short final message listing what was saved, no dump.

Baseline (skill off): pending.
