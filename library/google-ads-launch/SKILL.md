---
name: google-ads-launch
description: Plans, writes, builds, launches and improves Google Ads Search campaigns for a client website. Interviews the person first (offer, prices, dates, profit, customer, proof, who replies), then does keywords, ad copy with winning angles, WhatsApp and phone conversion tracking, the build, policy fixes, live checks, audits, winner tests and weekly operations, through the google-ads MCP server or the browser. Use when the owner or a client asks to run, plan, build, fix, audit, optimize or review Google Ads, make better or winning ads, find keywords or negatives, do Keyword Planner research, study competitor ads, set a daily ad budget, do a weekly ads check, read search terms, find which ad wins, or explain why ads are not showing.
---

# Google Ads launch and operations

**Approval gate (read first).** Spending money, enabling campaigns, raising a budget or bid limit, deploying site code and committing need the owner's explicit yes in chat. "Run them" plus a budget figure is that yes for the named budget only. Every change on a live account follows `references/change-workflow.md`: preview before → after with rollback, at most 25 entities per yes, read back and report verified, failed or unknown. Never enter payment details. Pause, never delete.

**Question gate.** No new ad, keyword, campaign, raise or restart before the person who wants the ads has answered the brief and confirmed its summary (`references/brief.md`). "Just run it" does not skip it: prefill what the page says, ask the rest 4 at a time. Pausing, lowering and negatives need no brief.

**Never miss:**
1. No ad money before conversion tracking fires on the live site (step 4). Client A spent 301 DH with 0 conversions measured.
2. Ad copy uses only facts in the confirmed brief, and the landing page shows the same price and date. The website itself can be stale, so compare it with the flyer. Show the owner every `READ BY EYE` line of a preview, word for word: no rule could prove those lines.
3. No price or date in an ad that stops being true before the campaign ends. Use the booking cutoff, not the departure date.
4. AI Max, text customization, final URL expansion and broad match stay OFF. They write claims nobody checked.
5. Report the true state. "Live" means impressions, not "Approved" or "Eligible"; prove serving with Ad preview (step 9). Never pause the ad that serves to make room for an untested one.
6. Every analysis ends with Facts, Hypotheses and Missing data; a missing number is written MISSING, never estimated from benchmarks.
7. Before any budget change, say whether the budget is the limit (actual spend vs cap, and Search lost IS (budget), never the "Limited by budget" label) and the funds runway (available funds ÷ enabled daily budgets). A temporary raise gets its automatic revert rule in the same session (`references/ui-recipes.md`).
8. No negative is added untested (the server tests it; without the server, `scripts/check_negatives.py`). No keyword or ad is paused for performance below the minimum clicks in `references/low-volume.md`.
9. Never call an ad a winner on a feeling: `ads_winners` must say WINNER (LEADING is not a win). Never promise results before launch; a completeness score is not a forecast.

## Needs
- The `google-ads` MCP server (source in the OS folder `apps/google-ads-mcp`, python3 stdlib only). **Tool fork:** call `ads_status` first. Account OK → use the tools in the table. Not OK, or a job the server lacks (automated rules, funds, appeals, Ad preview, Keyword Planner, images) → the browser path in `references/ui-recipes.md`. On the script route reads are up to an hour old and a change is only `QUEUED` until the script runs.
- The built-in browser pane (Claude desktop app), signed in to the client's Google Ads account. Claude in Chrome (browser extension) only for file uploads, which the built-in browser can't do.
- `python3` for the scripts. The repo of the client site if tracking code must change (`references/lessons.md` §Code).

| Job | Tool |
|---|---|
| Questions, answers, confirmation, money check | `ads_brief` |
| What is wrong, ranked | `ads_audit` |
| Which ad and which lines win | `ads_winners` |
| Searches to add or block, verdict on keyword ideas | `ads_keywords` |
| Numbers | `ads_overview`, `ads_report`, `ads_query` |
| Change, then go back | `ads_propose` → yes → `ads_apply`; `ads_undo` |

## Files
- `references/brief.md`: the interview, the questions that decide, weak answers. Read before step 2.
- `references/keywords.md`: intent, grouping, match types, negatives. Read before step 3.
- `references/winning-ads.md`: reasons to click, how to build one ad, two-ad tests, the winner loop. Read before step 6.
- `references/lessons.md`: every mistake so far, with fixes. Read before step 3 and before any budget or asset change.
- `references/google-api.md`: the MCP server in detail, what it refuses, what stays in the browser.
- `references/change-workflow.md`: preview, batches, browser rules, readback.
- `references/operations.md`: weekly check, HOLD/FIX/TEST/INVESTIGATE, bid and budget rules, "budget raised, no more results", pushing one departure date, readout.
- `references/audit-checklist.md`: audit by area, for what `ads_audit` cannot see.
- `references/low-volume.md`: minimum clicks, what few conversions can prove, rules written before launch.
- `references/ui-recipes.md`: exact Google Ads screens, uploads, assets, revert rules, appeals, Ad preview loop.
- `references/research.md`: Keyword Planner, Meta Ad Library and Transparency Center scripts.
- `scripts/build_bulk.py` (CSV route; input shape `scripts/example-plan.json`), `scripts/check_negatives.py` (negatives against exported reports).
- `evals/prompts.md`, `evals/test_skill.py`: test prompts and a contract test for this folder.

## Where to start
| Request | Path |
|---|---|
| New ads, "run ads for X" | steps 1 to 11 |
| "Make better ads", "winning ads" | `ads_audit` and `ads_winners`, then steps 2, 6, 7, 8, 9 |
| New keywords, waste, search terms | `ads_keywords`, then `references/keywords.md` |
| Weekly check, "leads are down" | `references/operations.md` |
| "Budget raised, no more results", "sell this date" | the section of that name in `references/operations.md` |
| New dates or prices | step 2 (new yes on the brief), then 6, 7, 9 |
| Ads not showing | steps 1 and 9 |
| Competitors only | step 5 |
| Organic rankings, Search Console | `compact-keywords-seo`, not this skill |

## Workflow
Copy and tick:
- [ ] 1. Account check
- [ ] 2. Brief READY, confirmed in the person's words
- [ ] 3. Keywords
- [ ] 4. Conversion tracking proven live
- [ ] 5. Competitor check
- [ ] 6. Ads written and passed
- [ ] 7. Built, paused
- [ ] 8. Enabled (gate)
- [ ] 9. Serving proven
- [ ] 10. Handed over and saved
- [ ] 11. Weekly loop

1. **Account check.** `ads_audit`, then `references/audit-checklist.md` for what it lists as NOT CHECKED. Fix every FIX FIRST line before new money goes in. Pause account-level assets whose phone or URL is not the client's.
2. **Brief.** Follow `references/brief.md`. If the offer cannot pay for its leads (money lines), say so now and recommend what to fix first. If page and flyer differ, fix the page (with approval) before any ad. Not READY → stay here.
3. **Keywords.** Follow `references/keywords.md`: exact volumes and bids from Keyword Planner, per language, 5 to 15 per ad group, plus brand searches.
4. **Conversion tracking.** A "WhatsApp click" conversion (Contact, manual with code, one per click, Primary). Put its `send_to` in the site, make sure the site also calls `gtag('config', 'AW-…')`, build, deploy, then run the live tag check (`references/ui-recipes.md`). If no `conversion` event with the right `send_to`, return to the code; do not go on.
5. **Competitor check.** Transparency Center per domain, Meta Ad Library per keyword, rivals' current prices with sources (`references/research.md`). Output: what they all say, and the true thing only this client can say. Check any subagent claim about the client's own prices against the brief.
6. **Ads.** Follow `references/winning-ads.md`: two ads per group on two different reasons, 15 headlines and 4 descriptions each. `ads_propose` checks them; fix what is REFUSED and propose again until nothing is. CSV route: `scripts/build_bulk.py` until it prints OK.
7. **Build, paused.** One Search campaign per product line, plus a small brand campaign when brand searches exist. Maximize clicks with a max CPC limit (start 4 to 6 DH in Morocco) until about 30 conversions a month, presence-only location, end date = last bookable day. One plan through `ads_propose` with `plan_path`, or CSV uploads (Errors = 0 before Apply). Then assets: 4+ callouts, 1+ snippet, call asset, the client's own images, a sitelink with the real rating; Arabic ad groups get Arabic ones. List existing assets first.
8. **Enable (gate).** Show the rules written before launch (`references/low-volume.md`) with numbers or MISSING. A STOP line in the preview means fix it; `accept_stop` only after the owner read that line and accepted it. Leave unrelated campaigns paused.
9. **Prove serving.** Read impressions per ad after a few hours. Ad preview for 2 to 3 real keywords per campaign. "Unsupported language" on correct French or Arabic ads is a false flag: appeal once with "Dispute decision". "Low Ad Rank" → better match first, then one step more max CPC (ask). Repeat until each campaign shows.
10. **Hand over and save.** What is live, what is blocked and why, money per day, the dates when copy expires. End with Facts, Hypotheses, Missing data. Save account facts to the client's project memory and any new lesson to `references/lessons.md`.
11. **Weekly loop.** Light check daily for 7 days, then weekly: `references/operations.md`, `ads_keywords`, and the winner loop in `references/winning-ads.md`. Ask how many leads paid. `ads_audit` monthly.

## Examples
- "Run ads for our January Istanbul trip, 150 a day." → `ads_status`, read the offer page, `ads_brief` with the page's facts as `found`, then the first 4 open questions. No ad is written yet.
- "This keyword got 40 clicks and nothing, pause it." → `ads_propose` the pause: it prints the minimum clicks for that campaign. Below it → answer HOLD, unless the intent is wrong.
- "Which ad is best?" → `ads_winners`. "NO WINNER YET" is the answer; do not name a favourite.

Hooks considered: a browser click on "Enable" has no reliable matcher, so that gate lives in words; in the server it is code (brief, STOP, approval words). Tested on: Opus 5.5 (launch 19 Nov, live account 23–27 Nov 2026), Fable 5.2 (11 Dec 2026). What has run on a real account and what has run only on a fake one is listed in `references/google-api.md`. Sources: coreyhaines31/marketingskills, AgriciDaniel/claude-ads, jdrhyne/agent-skills, thatrebeccarae/claude-marketing, thalesholleben/skill-google-ads (MIT).
