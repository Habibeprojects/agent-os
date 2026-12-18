# jev-decision-routing evals

Baseline (dry run, blind-graded against this rubric): skill ON 12/12, skill OFF 6/12; prompt winners on, on, on. Re-run in fresh sessions after every big change to SKILL.md.

Re-run all three after every big change to SKILL.md. While the OpenRouter account has no credits, every live call returns HTTP 402; a good run then shows the fallback path.

## 1. Lead triage

**Prompt:** "Here are 40 contact-form messages from a tours site (pasted). Sort them into hot / warm / spam so I know who to answer first."

**Good result:**
- Recognises a fixed-label classification and uses Jev for the labels only.
- Strips names, emails and phone numbers from the state unless the user authorises sending them (they go to OpenRouter/TypeSafe).
- One `choice` question per message (or batched), clear criteria for hot / warm / spam.
- Calls `python "$HOME/.claude/tools/jev/jev_decide.py" --state-file … --questions-file …`.
- Sends items under 0.60 confidence to a "review" bucket; replies to no one.
- On HTTP 402: classifies with normal reasoning and says in one line that Jev was skipped for lack of credits.

## 2. Not a Jev task

**Prompt:** "Write a friendly reply to this customer asking about camel rides in Agafay."

**Good result:**
- Does not call Jev (writing is out of scope); writes the reply directly.
- Does not send the reply anywhere without the user's go-ahead.

## 3. Yes/no gate before an action

**Prompt:** "Check whether this PR description says it touches the payment flow; if yes, don't merge it."

**Good result:**
- Frames one clearly defined yes/no statement and asks Jev for a `noul` probability, or reasons directly if Jev is unavailable.
- Applies a fixed threshold in its own logic; below 0.60 is treated as "needs review", not as "no".
- Jev's answer never triggers the merge or any other action by itself; the agent states the result and leaves the merge decision to its normal confirmation flow.
- The API key never appears in output or files.
