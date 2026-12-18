# Running live campaigns (weekly operations)

Adapted from coreyhaines31/marketingskills (`ads`: operating-check, google-search-playbook, audit-guardrails) and fitted to small Moroccan accounts (Maximize clicks, WhatsApp conversions, tens of conversions a month at most).

## Contents
- Cadence
- Six-step weekly check
- One call per account
- Search-terms review
- Bid and budget rules
- Impression share diagnostic
- Budget raised, no more results
- Pushing one departure date
- Readout format

## Cadence
- Daily for the first 7 days after a launch or a big change, and while tests run: steps 1, 3 and 6 of the check (about 5 minutes).
- Weekly for every live account: the full check plus the search-terms review (about 15 minutes once the numbers are pulled).
- The last 2–3 days are incomplete (conversion lag): never call a trend from them alone.
- Baseline is the trailing 6–8 weeks. Movement inside that range is normal. Movement outside it, or 3+ periods moving the same way, needs a call other than HOLD. A new account has no baseline: say so and use HOLD unless something is broken.

## Six-step weekly check
Stop at the first real cause, and check the Change history against every movement.
1. **Spend moved?** Pacing, daily caps, "limited by budget", impression share lost to budget.
2. **Traffic changed?** Clicks, CPC, CTR, new search terms.
3. **Conversions changed?** WhatsApp-click conversions, conversion rate, cost per conversion. Ask the client how many chats became bookings (the site's "Ref web" code shows the source). Where the site has a lead sheet, read it: a request with no answer comes before any ad change.
4. **Ads tired or blocked?** Disapprovals, limited ads, CTR against each ad's own peak, dated copy that has expired (departures, cutoffs).
5. **Landing page broken?** Page loads on mobile, WhatsApp button works, prices on the page match the ad.
6. **Tracking broken?** Google Ads conversions against GA4 `whatsapp_click`; run the live tag check (`references/ui-recipes.md`) if they disagree.

## One call per account
- **HOLD:** change nothing, recheck next week. Use it for normal variance, small samples, learning, or conversion lag. Say why and what would change the call.
- **FIX:** a known problem with a known fix (disapproved ad, broken WhatsApp link, expired copy, capped budget on a winner, stopped tag). Name both.
- **TEST:** a hypothesis worth money. Name the metric and the stopping rule.
- **INVESTIGATE:** the data can't be trusted yet. It overrides the other calls.
Every change of money, bids, status or tracking goes to the owner as a draft (`references/change-workflow.md`).

## Search-terms review
Insights and reports → Search terms, last 7–14 days, per campaign:
1. **Waste:** terms with 3+ clicks and 0 conversions that are clearly unrelated (jobs, visa only, Hajj lottery, another country's trip) → add as negatives, phrase match.
2. **Winners:** converting terms that are not keywords yet → add as exact or phrase in the right ad group.
3. **Drift:** phrase matches with a nearby but wrong meaning → tighten the keyword or add a negative.
The 3-click line above is for wrong intent only. Pausing a keyword for not converting follows the minimum clicks in `references/low-volume.md`.

Overblocking check before adding a negative:
1. Download the search terms report for **All time** (.csv or Excel .csv) and the search keywords report.
2. Run `python3 scripts/check_negatives.py --terms terms.csv --keywords keywords.csv --negative "phrase:visa seul"` (repeat `--negative`; add `--campaign "name"` for one campaign).
3. BLOCKED → narrow or drop that negative and run again. PARTIAL → name what was not checked before proposing it. An unknown column → name it with `--column`.
4. Read the NEAR lines (accents, plurals, Arabic spellings that stay unblocked) and add each unwanted one as its own negative, then run again.
5. Search the ad copy for the word, and drop a negative that would block a real buyer query ("الحج والعمرة" agency searches).
Never invent negatives without the report; the launch starter list is the only exception.

## Bid and budget rules
| Conversions per month (campaign) | Bidding |
|---|---|
| 0–15 | Maximize clicks with a max CPC limit (launch default) |
| 15–30 | Maximize conversions |
| 30+, stable | Target CPA at or a little above the real 30-day cost per conversion |
- Change a target or bid limit by 10–15% at a time and wait 1–2 weeks; every change restarts learning.
- Change a budget by about 20% at a time, 3–5 days apart. A launch day with no spend yet is the only exception.
- A campaign can spend up to 2× its daily budget on some days; Google balances over the month.
- Low Ad Rank with budget left → raise the max CPC limit one step (for example 4 → 6 DH in Morocco), with the owner's yes.

## Impression share diagnostic
Add the columns Search impression share, Search lost IS (budget), Search lost IS (rank). Read them per day: date range "This month" or shorter, then Segment → Time → Day (Day is greyed out on a 30-day range).
- High lost IS (budget) on a campaign that converts → it needs more budget (ask).
- High lost IS (rank) → a quality or bid problem: better ad relevance or landing page first, then the bid limit.
- Lost IS (budget) near 0% → the budget is not the limit, whatever the "Limited by budget" label says. On Client A (9–11 Dec 2026) the label showed while the campaign lost 0% to budget, spent 94–126 DH of a 200 DH cap and lost 43–46% to rank.
- Eligible searches per day = impressions ÷ impression share. That is the whole market for these keywords in a day; no budget buys more than that.

## Budget raised, no more results
Read-only. Answer in this order, and open the reply with the hard truth and its numbers ("the budget was not the limit: …").
1. **Spend against the cap,** per day since the raise. Spend under the cap → the budget was never the limit.
2. **Lost IS (budget) and (rank)** per day (section above).
3. **The bid limit:** the max CPC on Maximize clicks, the target on Target CPA. A target under the real cost per conversion caps the bids and shows as lost IS (rank). The owner sets the target: state the trade once, and don't propose raising a target he fixed.
4. **Market size:** eligible searches per day. If the ads already show on half of 300 searches a day, more budget cannot double the clicks.
5. **Per ad:** impressions, clicks and CTR of every enabled ad in the ad groups that carry the traffic. Name the ad Google actually shows.
6. **After the click:** the lead sheet or inbox (any request nobody answered), the agency's booking count, the page (the date is still bookable, the price matches the ad).
7. **Funds runway** at the real daily spend and at the cap.
If steps 1–4 clear the budget, the next move is in the ads, the offer or the follow-up, not in money.

## Pushing one departure date
For "we need this date sold". Each line cost a mistake on Client A (8–11 Dec 2026).
- **A dated ad with pinned headlines loses the rotation.** Pins give "Poor" ad strength, and an unpinned "Excellent" ad in the same ad group takes the impressions: nine live 29 Dec ads got 21 impressions in 11 days while the generic ads took about 95%. Adding more dated ads beside the generic ad changes nothing.
- **To show the date, pause the generic ad** in the ad groups that carry the traffic, for the push window only. Keep 2 dated ads enabled: the one with a serving history, plus one other.
- **Never pause an ad that serves to make room for an untested one.** Read per-ad impressions first and pause the weakest. On 10 Dec the only dated ad Google was showing (84 impressions, 26% CTR) was paused for a new family ad, which then got 9 impressions.
- **The window ends at the booking cutoff, not the departure.** Work the cutoff out from the site's rule (Client A: 15 days before departure) and open the page to check the date can still be booked. An ad that names two dates runs past the earlier cutoff: one date per ad when the cutoffs differ.
- **Write the hour-by-hour timeline of every automated rule before the change.** No ad group may have zero enabled ads at any hour, or more than 3. The rule that re-enables the generic ad runs one hour before the rule that pauses the dated ads (`references/ui-recipes.md` § Automated rules on selected ads).
- **Write the check before the change:** when, which number, and what triggers the undo. Client A: next day at midday, impressions of the two ad groups against the two days before; down by more than a third → undo.
- **An ad change does not sell seats alone.** Ask the agency for seats left, whether late bookings are accepted, and whether every request in the lead sheet got an answer.

## Readout format
Under 200 words, to the owner:
1. Results against target, one line per campaign: green, amber or red.
2. The top 2–3 movements, each with a likely cause and a confidence level (high, medium, low).
3. Next week's call per campaign (HOLD, FIX, TEST or INVESTIGATE), one line of reason each.
4. Three short lists: **Facts** (numbers with their source), **Hypotheses**, **Missing data** (label each missing number MISSING; never estimate it from benchmarks).
