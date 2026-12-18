# 08. Decision rules: keep, kill, scale

Implemented in `scripts/decision_engine.py` and `scripts/daily_brief.py`. The scripts propose; the owner approves (Gate 6); the Launcher executes through the change workflow in `13_live_account_care.md`.

## Why the judging spend is 3x, not 1x

A common habit is to kill any ad that spent 1x the target cost with no result, raise budgets by 20% every 48 hours, and move winners into a scaling campaign. The course this skill follows says the opposite: give an ad set enough spend to be judged (its rule of thumb is three to five times the target cost per result), do not judge in the first hours or usually the first day or two, and expect late-attributed results. Killing at 1x discards real winners and makes every test look like a failure. The same lesson warns against the other error too: an ad far from target that keeps running on hope.

## The daily read

Verdicts come from the **judging window** (since launch, or the last 3-7 days), never from today's partial numbers. Yesterday alone is context.

```
python3 scripts/daily_brief.py --file export.csv --target-cpr <T> \
    [--yesterday yesterday.csv] [--orders orders.csv --breakeven-delivered <B>] \
    --account "<brand>" --out runs/<run>/08_daily/<date>.md
```

Export from Ads Manager at ad level (and ad-set level for budgets) with: name, amount spent, results, impressions, link clicks, link CTR, frequency, 3-second plays, ThruPlays. Optional extra columns you add yourself: `days_running`, `phase` (test/scale), `hours_since_edit`, `lifetime_results`, `prior_ctr_link`. With the Meta Ads connector, pull the same fields and save them as CSV or JSON.

`orders.csv` (from the store, sheet or carrier, **by ad name**): `name,leads,confirmed,shipped,delivered`. It contains counts only, no customer data.

## Rules

`T` = target cost per result from `unit_economics.py`. `J` = judging spend = 3 x T (raise to 4-5 for expensive results or noisy accounts).

| Situation | Verdict | Proposal |
|---|---|---|
| Whole account: clicks but zero results | HOLD_CHECK_TRACKING | Fix tracking first. No kills |
| Spend under J and under 2 full days | HOLD | Nothing. Too early |
| 0 results, spend >= J, 2+ days | KILL | Pause |
| 0 results, spend >= 1.5 x T, **and** link CTR under floor or hook rate under floor | KILL_EARLY (medium confidence) | Pause; note late results may still appear |
| Results >= 5 and cost <= T | WINNER | Leave it running where it is. After 5-7 good days: one budget step up (default +50%), then no changes for 3-5 days. Never move or duplicate it |
| Results under 5, cost <= T | HOLD + PROMISING | Nothing yet. A 2-result "winner" is noise |
| Cost between T and 1.5 x T | HOLD + WATCH | Re-check in 2 days |
| Cost over 1.5 x T after J, new ad | KILL | Pause |
| Cost over 1.5 x T, established (30+ days or 50+ lifetime results) | UNDERPERFORMING_ESTABLISHED | Cut budget by half in one move, watch 3-5 days; long-running sets often return to average |
| Cheap results but cost per delivered order above break-even (10+ shipped) | FALSE_WINNER | Pause |
| Expensive results but cost per delivered order under break-even | KEEP_PROFITABLE_ON_DELIVERED | Keep |
| Winner whose confirmation rate is far under the account's | WINNER_UNVERIFIED | Do not scale until delivered numbers arrive |

Every row with results also shows a **plausible range** for the cost per result. With 7 results, a measured 21 MAD could plausibly be anything from about 12 to over 80. Scale on tight ranges, not on lucky points.

## Flags and what they send back to the creative loop

| Flag | Meaning | Next creative action |
|---|---|---|
| WEAK_HOOK | Few viewers pass 3 seconds | New first scene and first line; keep the body |
| WEAK_BODY | Good opening, people leave before the offer | Shorten; bring proof and price earlier |
| FATIGUE | Frequency above about 2.5 with falling link CTR | New hooks on the winning body, then a new angle |
| LOW_QUALITY_LEADS | Orders confirmed far less than average | Look at what the ad promises: too-good offer, unclear price, wrong audience. Put price and pay-on-delivery terms in the first seconds |
| UNPROFITABLE_ON_DELIVERED | Results arrive, money does not | Check delivery zones and product-matches-ad before blaming the creative |

Diagnosis order when performance drops: tracking and site first, then auction cost (CPM across the account vs this ad), then hook and click signals, then on-site conversion, then confirmation and delivery. Only after that, the kill rules.

## Scaling

The course is explicit on three points that most tutorials get the other way round (lessons I4.12, B9.9, I4.8):

- **A winner stays where it is.** No "graduating" into a scaling campaign: that switches off what works and starts a new, random optimisation. Never pause something profitable.
- **Few, larger budget steps.** Scale only after 5-7 or more days of good averages at ad set, campaign and account level. Then one step of 25-100% (default +50%), sized to buy real extra results per day, and no changes for 3-5 days. Small daily +20% nudges disturb delivery more than one larger move. No tripling overnight.
- **Grow the account by adding tests.** A new ad set (ad-set budgets) or a new campaign (campaign budget) with new, clearly different creatives. Never add ads into a live ad set or ad sets into a live campaign-budget campaign.

Also:
- Scale what has a tight plausible range and verified delivered-order economics.
- A proven ad can be reused by post ID in a separate campaign with different bidding (for example the bid-cap past-winners campaign) while the original keeps running.
- Test when things are going well; hold when they are not.
- If cost stays above T for 3-5 days after a step, cut back in one move (by half) instead of waiting. A step is not reversed after a few hours.
- Expect the cost per result to rise as spend grows; watch it against break-even, not against last week.
- Raise the starting budget of new tests step by step as confidence grows.
- Every change, in either direction, goes through Gate 6.

## Budget tiers (from `test_plan.py`)

| Tier | Daily budget | Structure |
|---|---|---|
| S | under 100 MAD | One campaign, one ad set, 2 ads: the control and the strongest idea; a third only when the plan says 3. One language. No parallel tests. Change one thing at a time |
| A | 100-300 MAD | One test campaign, 1-2 ad sets; with a winner, half the budget moves to it |
| B | 300-1000 MAD | Test campaign (ad-set budgets) + scaling campaign once a winner exists |
| C | over 1000 MAD | Same, plus a small bid-cap or retargeting share once winners exist |

In tier S delivery splits the money, not us: an ad that never reached its judging spend has no verdict, and "the idea beat the control" is a hint to repeat, not a result.

**Provisional target.** When `unit_economics.py` has no rates to work with, take the median cost per result of the account's own past ads for the same kind of offer and result, call it `provisional` everywhere it appears, and ask the owner for the missing rates. It may decide which ad to pause. It may not decide a budget raise: that waits for 10 real orders or bookings. No history either: test on a fixed sum the owner accepts losing, with no target.

The plan deliberately **does not spend the whole budget during a test**. A test cell gets only what it needs to reach a verdict in about two days; the rest waits for a winner. Spending 1,500 MAD a day to learn what 300 would teach is the commonest form of waste.

With a working campaign and a small budget, the course's advice applies: if the average result is acceptable, do not break it to test. Add the new test beside it, or replace the weakest ad, one change at a time.

## What needs the owner, always

Pausing, un-pausing, any budget change, publishing, duplicating into a new campaign, changing audiences or bids. The brief ends with a numbered approval list; only approved numbers are executed, each through a change preview, and the Launcher reports back before and after values as verified, failed or unknown (`13_live_account_care.md`). If a read-back fails, stop and go back to the preview.

## After each verdict

Write the ledger line (`scripts/ledger.py add ...`): brand, industry, angle, framework, format, language, hook, destination, spend, results, cost, confirmation and delivery rates if known, verdict, one-line note. Winners and losers both. The next run's Researcher and Strategist read it first.
