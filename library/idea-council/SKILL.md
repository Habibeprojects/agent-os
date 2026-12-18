---
name: idea-council
description: Runs an Idea Council, a multi-agent team that finds and validates a SaaS idea from real public evidence. Scouts collect 1,000+ posts, reviews and requests from free sources (Hacker News, App Store reviews, Stack Exchange, GitHub issues, Reddit and web search, public pages), miners tag every item, an analyst ranks pains by spend and workarounds, ideators propose ideas, and six council roles (skeptic, competitor analyst, market sizer, builder, distribution, customer voice) debate in rounds while the chair cuts ideas and sends scouts for missing evidence, ending in one recommended idea with quotes, competitors, a 7-day validation test and an MVP brief. Use when the user wants a SaaS or startup idea, asks what to build next, wants ideas validated against real demand, or wants agents that research, debate and plan a product.
---

# Idea Council

A Chair (this session) runs a fixed team through a workflow: Scout → Mine → Ideas → Council rounds → Decide. The
agents "talk" through a shared board: each round every role reads the others' posts and the chair's summary.
Evidence lives in files; every claim in the debate cites an evidence id (`E-<writer>-<n>`) or a URL.

## Rules that always hold
- **Evidence or nothing.** Every pain, quote, price and competitor traces to a saved item or a page actually read;
  anything else is labelled INFERRED. Simulated personas are never evidence. The report says the result is demand
  evidence, not proof: the 7-day test decides.
- **Public data only.** No logins to other people's accounts, no bypassing blocks or CAPTCHAs (Reddit blocks direct
  reading: use search snippets, or the user's own Reddit API via `reddit-idea-validator`).
- **A run is large: confirm before starting.** About 40-55 agents (6 scouts, ~10 miners, analyst, 3 ideators, 6
  roles + chair per round, up to 3 evidence scouts per round, memo); expect a long run (30-90 min) and a big share
  of the usage limit. Tell the user and wait for a yes. Data sources are free.
- **Keys stay in the environment**; `gh` uses its own login. Never print tokens.

## Needs
- Node 18+ (scripts use only built-in modules). Internet access.
- Optional: `gh` CLI logged in (GitHub issues source; `gh auth status`).
- The Workflow tool (this session runs the council as a workflow).
- Smoke test (no network): `node $HOME/.claude/skills/idea-council/evals/test_scripts.mjs`

## Files
`S` = `$HOME/.claude/skills/idea-council/scripts`.
- [workflows/council.js](workflows/council.js): the council workflow (roles, prompts, schemas, stop rules).
- [scripts/collect.mjs](scripts/collect.mjs): free collectors `hn`, `appstore`, `se`, `gh`, `web` → evidence store.
- [scripts/evidence.mjs](scripts/evidence.mjs): evidence store `add`, `stats`, `search`, `get`, `chunks`, `dump`, `tag`, `pains`.
- [scripts/report.mjs](scripts/report.mjs): `council.json` → `report.html` with linked quotes.
- [references/roles.md](references/roles.md): who does what, the scoring rubric, stop rules, how to tune a run.

## Workflow
Copy and tick:
```
- [ ] 1. Brief: founder fit, market (open or chosen), what "good" means      -> written to <runDir>/brief.md
- [ ] 2. Estimate shown to the user, yes received
- [ ] 3. Workflow run (scriptPath = workflows/council.js, args)               -> failed agents? resume, see roles.md
- [ ] 4. Save the result as <runDir>/council.json, render the report
- [ ] 5. Check: quotes resolve to stored items, stop reason stated         -> broken ids? fix memo from the store
- [ ] 6. Deliver: recommended idea, runners-up, report link, validation test; offer build handoff
```

### 1. Brief
Run folder: `<project>/idea-council/runs/<YYYY-MM-DD>-<slug>/`. Write `brief.md`: who the founder is (skills, stack,
location, budget, solo or team), market (open search or a named one), deal-breakers, target (price range, B2B/B2C,
monthly revenue goal). Memory and USER.md usually answer most of it; ask only what's missing.

### 3. Run
The Workflow tool only runs scripts inside the session's folders: copy `workflows/council.js` into the session's
working folder first, then pass that copy.
```
Workflow({ scriptPath: "<session folder>/council.js",
           args: { runDir: "<absolute runDir>", skillDir: "<HOME>/.claude/skills/idea-council",
                   brief: "<brief.md text>", maxRounds: 3, scoutTarget: 200 } })
```
Use absolute paths with forward slashes. `scoutTarget` 200 × 6 scouts ≈ 1,000-1,400 items; `maxRounds` 2-4.
It runs in the background: work on something else and wait for the completion notice; don't poll.

### 4-5. Save and check
The workflow returns `{stop_reason, scouts, pains, ideas_initial, board, final_ideas, memo}`: Write it to
`<runDir>/council.json`, then `node $S/report.mjs <runDir>`. Spot-check five quote ids with
`node $S/evidence.mjs get <runDir> <ids>`; a quote that doesn't match its item gets fixed or dropped before delivery.

### 6. Deliver and hand off
Send the report (Artifact or file) and say in plain words: the idea, why it won, the strongest counter-argument,
what the 7-day test is, and what was not covered (sources blocked, quota hit). Next steps on request: deeper Reddit
validation of the top idea with `reddit-idea-validator`; a PRD and build plan from the MVP brief; a launch video with
`explainer-video`.
