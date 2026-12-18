# Roles, scoring and stop rules

## Contents
- The team
- How the agents talk
- Scoring
- Stop rules
- Free sources and their limits
- Tuning and recovering a run

## The team
| Phase | Agent | Job | Output |
|---|---|---|---|
| Scout | 6 scouts: hn, appstore, softwarerecs, github, reddit, money | fill the evidence store from one source family each, ~`scoutTarget` items | items + notable pains |
| Mine | clerk | splits untagged items into chunks of 120 | chunk id lists |
| Mine | miners (one per chunk) | tag every item: pain label, signals, buyer, intensity | `tags/minerN.jsonl` + clusters |
| Mine | analyst | merges clusters into the top 15 pains, scored | P1..P15 |
| Ideas | 3 ideators: pain-first, money-first, founder-fit/AI-leverage | 6 ideas each with evidence ids | 10-18 candidates |
| Council | skeptic, competitors, market, builder, distribution, customer voice | score every idea 0-10 on their own dimension, argue, request evidence | posts |
| Council | chair | summarise, total, cut (keep 8 → 4 → 3), ask ≤3 evidence questions, decide stop | ranking + requests |
| Council | evidence scouts (≤3 per round) | answer one question each with new evidence | findings on the board |
| Decide | chair | decision memo, validation test, MVP brief | memo |

## How the agents talk
Subagents can't message each other directly, so the conversation is a **board**: every round, each role gets the
ideas, the pains, and the full history (chair summaries, rankings, new evidence) and is told to answer the other
roles' open points. The chair reads all six posts and writes the round summary that everyone reads next round.
Evidence requests turn disagreements into searches, so arguments are settled by data, not by the loudest role.

## Scoring
- **Pains (analyst, 0-100):** spend and workaround signals weigh most, then switching, independent sources (one
  thread counts once; ≥3 needed for the top 10), intensity, identifiable buyer, then frequency. Popularity and viral
  threads count little.
- **Ideas (council):** each role 0-10 on its dimension (kill risk, competition gap, market size, feasibility,
  distribution, buyer evidence); the chair sums them and lowers totals with unanswered kill arguments, explaining why.

## Stop rules
The council stops when (a) the top idea got no new kill argument in a round and leads clearly, (b) `maxRounds` is
reached, or (c) the chair fails. The memo states which. No open-ended "talk until done".

## Free sources and their limits (checked 2026-10-09)
| Source | Via | Limit |
|---|---|---|
| Hacker News | Algolia API, exact phrases, last 2 years | generous |
| App Store reviews | iTunes search + reviews RSS (50/page, 10 pages per app) | US store default; `--country` |
| Stack Exchange | API, no key | 300 calls/day shared by all scouts |
| GitHub issues | `gh api search/issues` | 30 searches/min |
| Reddit | WebSearch snippets only | direct JSON and old.reddit are blocked; PullPush refuses agents |
| Other pages | Jina reader (`r.jina.ai`) | blocked pages are skipped, never bypassed |
Paid options (ask first): Apify review scrapers, GoLogin (the saas-idea-finder project).

## Tuning and recovering a run
- Narrow market: put it in the brief; scouts follow the brief's market.
- Faster, cheaper run: `scoutTarget: 120`, `maxRounds: 2`.
- A run stopped or an agent failed: re-invoke Workflow with the same `scriptPath` and `resumeFromRunId`; finished
  agents return cached results. The evidence store on disk is kept either way.
- Chair names that don't match idea names: the workflow keeps all ideas and logs it.
