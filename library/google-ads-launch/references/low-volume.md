# Low-volume decisions (cutting, pausing, judging)

Read before pausing anything for performance, judging a test, or enabling a big change on a campaign with fewer than 30 primary conversions in 30 days.

Adapted from thalesholleben/skill-google-ads, `references/08-low-volume.md` (MIT, Copyright (c) 2026 google-ads-manager contributors). The click table and intervals were recomputed on 30 Nov 2026.

## Two reasons to cut, never mixed

| Reason | Test | Allowed action |
|---|---|---|
| **Wrong intent** (any volume) | The search contradicts the offer: jobs, visa only, another country's trip, "free" for a paid trip. Judge whole words, never substrings. | Negative keyword, after `scripts/check_negatives.py` prints OK on an all-time search terms report |
| **Enough data** (performance) | Zero conversions **and** clicks at or above the minimum below, on complete days, checked over 90 days and all time | Pause (never remove), with the undo written down |

Anything else is HOLD. Spend alone, a short window, or "0 conversions" on a handful of clicks is not a reason.

## Minimum clicks before a zero means something

`p` = the chance one click converts, taken from the same campaign: `p = conversions ÷ (clicks × k)`, where `k` = the number of Primary conversion actions counted "One" (WhatsApp click alone: k = 1; WhatsApp and call: k = 2).

| p | 1% | 2% | 5% | 10% | 20% |
|---|---|---|---|---|---|
| Clicks with 0 conversions needed (under 5% chance of bad luck) | 299 | 149 | 59 | 29 | 14 |

Other values: `python3 -c "import math; p=0.03; print(math.ceil(math.log(0.05)/math.log(1-p)))"`

Between two columns, use the smaller p (more clicks). At p = 2%, a good keyword shows 0 conversions in 21 clicks 65% of the time, and in 100 clicks 13% of the time.

**NO BASE** (no performance cut; intent cuts still apply) when any of these holds. Say which one:
- the campaign has 0 conversions, so p is unknown. Check tracking first (`references/operations.md`, step 6);
- any Primary action counts "Every", or k is unknown;
- conversion tracking changed or broke inside the window.

A p taken from only a few conversions is rough, so treat the table as a floor.

## How little a few conversions say

| Conversions counted | 0 | 1 | 2 | 3 | 5 | 10 | 30 |
|---|---|---|---|---|---|---|---|
| Plausible true average, 95% | 0 to 3.7 | 0.03 to 5.6 | 0.2 to 7.2 | 0.6 to 8.8 | 1.6 to 11.7 | 4.8 to 18.4 | 20.2 to 42.8 |

Example: 5 conversions for 400 DH is 80 DH each on paper, and anywhere from about 34 to 247 DH in truth. One week like that decides nothing.

## Testing
- Two ads in one ad group are not an A/B test: read the result as a direction, never as proof.
- Test only big changes (offer, landing page, audience). Small wording tests will not finish at this volume.
- One lever per round: change bid or budget, not both.

## Rules written before launch
Write this before asking to enable a new campaign or a big change, and save it in the client's project memory. The owner fills or approves every number; an unfilled number stays MISSING. Copy the block and keep its lines (strict):

```markdown
Change: <what changes>   Launch date L: <YYYY-MM-DD>   Baseline: <window and numbers, or "new account">
Success measure: <conversion action>, target cost per conversion: <DH or MISSING>
- L+3:  no impressions on an ad group → Ad preview, then propose a bid-limit step. [proposal]
- L+7:  wrong-intent searches above <X>% of spend → negatives and tighter match types. [proposal]
- L+14: CTR under <Y>% with <N>+ impressions → write new text and propose it. [proposal]
- L+30: <N> clicks or more and 0 conversions → propose a page and offer review. [proposal]
Stop rule: total spend reaches <DH> with 0 conversions → pause is proposed the same day. [proposal]
Undo: <how to go back, from the saved settings>
```

For a campaign shorter than 30 days, move the milestones inside its end date. Ending a test by its written rule is carrying out the decision, so record it that way, not as "proven by performance". At each milestone, read the rule as written; changing it after seeing the numbers needs the owner's yes and a note of what changed.
