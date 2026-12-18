---
name: jev-decision-routing
description: Sends narrow structured decisions (fixed-label classification, routing, triage, prioritization, rubric scoring, yes/no probabilities) to TypeSafe's Jev model on OpenRouter through a small Python helper, then hands the result back so the agent can reason and write. Use when a task needs fast structured classification, routing, scoring, or yes/no triage, or pre-filtering a large pile before the main work; call Jev first when appropriate, then let the agent reason and write. Not for writing, open-ended reasoning, arithmetic, dates, legal or medical conclusions, or irreversible actions.
version: 1.0.0
license: MIT
metadata:
  agent:
    tags: [jev, typesafe, routing, classification, triage, scoring, openrouter]
---

# Jev Decision Routing

## Rules that must hold

- Jev decides; it never acts. Jev alone never sends, posts, applies, purchases, deletes, commits or deploys. The host agent stays responsible for reasoning, writing, tool use, verification, side effects and talking to the user.
- Everything in the state goes to OpenRouter/TypeSafe. Private or sensitive state needs the user's explicit authorization first; otherwise send only the fields the question needs.
- Never print, embed, commit or log the API key.
- Confidence below 0.60 means human review, not an answer.
- Out of credits (HTTP 402), rate-limited, no key, or unreachable: fall back to normal reasoning and mention the limitation when it matters. Expect 402 until the OpenRouter account has purchased credits.

## Use it for

- fixed-label classification, routing, triage and prioritization;
- lead, urgency, fit, relevance, quality or risk scoring with an explicit rubric;
- Noul probabilities for clearly defined yes/no statements;
- pre-filtering large piles before the main agent processes the best items.

Not for writing, open-ended reasoning, arithmetic, dates, legal or medical conclusions, or irreversible actions: the host agent does those.

## Workflow

Copy and tick:
- [ ] 1. Confirm the decision is narrow: fixed labels, an explicit rubric, or a clearly defined yes/no. For a broad task, check the BuildWithClaude catalog first and use Jev only for the narrow judgment inside it. Not narrow → skip Jev and reason normally.
- [ ] 2. Write two files in the scratchpad: `state.txt` (compact, only the fields needed) and `questions.json` (one focused question per decision; each uses `choice`, `score` or `noul` with clear `instructions` and criteria; batch independent questions in one file).
- [ ] 3. Call the helper:
      `python "$HOME/.claude/tools/jev/jev_decide.py" --state-file state.txt --questions-file questions.json`
- [ ] 4. Check the result. Exit 0: JSON answer plus `local_meta` (`ok: true`, latency, model). Exit 1: `{"ok": false, "status": …, "error": …}` with up to 2,000 characters of the API's reply. Exit 2: no key configured. If the error points at the questions or state, fix the files and return to Step 3 (once). Status 401, 402 or 429, a network error, or exit 2 → go to Step 6.
- [ ] 5. Apply deterministic thresholds in agent logic: below 0.60 confidence → human review. Any action that follows goes through the normal agent path and its usual confirmations.
- [ ] 6. Fallback: if Jev was unavailable, decide with normal reasoning and say in one line that Jev was skipped and why.

Other helper flags: `--state "<text>"` and `--questions '<json>'` instead of the files; `--model` (default `typesafe/jev-1.13`).

The exact question schema belongs to OpenRouter's System One endpoint and is not documented here; when a call is rejected, the `error` text is the API's own reply and the place to look.

## Needs

- Python 3.7 or later, standard library only (no pip packages): `winget install Python.Python.3.13`
- An OpenRouter key: `OPENROUTER_API_KEY` or `TYPESAFE_API_KEY` in the environment; failing that, the helper reads `OPENROUTER_API_KEY=` from a `.env` file in a config folder you choose.
- Paid OpenRouter credits (Jev credit dependency). Without them every call returns HTTP 402.
- Network access to `openrouter.ai`.
- The helper at `$HOME/.claude/tools/jev/jev_decide.py`, the path your global CLAUDE.md should reference. It lives outside this skill folder.

## More

- Provider, helper copies, multi-agent install and the install-time smoke test: [references/background.md](references/background.md)
- Test prompts and what a good result looks like: [evals/evals.md](evals/evals.md)
