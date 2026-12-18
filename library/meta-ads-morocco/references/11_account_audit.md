# 11. Account audit: the old ads

Answers three questions from the account's own history: where did the money go, what worked, what mistakes keep repeating. It reads only. Nothing in the account changes during an audit; fixes are proposed by number and done later through `13_live_account_care.md`.

## Contents
- Rules
- Step 1. Scope
- Step 2. Pull the data
- Step 3. Run the numbers
- Step 4. Tag the top ads
- Step 5. On-screen checks
- Step 6. Write `audit.md`
- Step 7. Seed the ledger
- Step 8. From audit to action
- Field notes from a real audit

## Rules
- Read-only. No pause, no edit, no draft, no export without a yes for that file.
- Each check is PASS, WARN, FAIL, UNKNOWN or not applicable. UNKNOWN lowers coverage, never the score. A source that could not be read makes the audit "partial", said in the first line.
- A missing number is written MISSING. No outside benchmark fills it.
- Meta's "results" are not money. Without bookings, orders or closed deals per ad, every winner is "winner on Meta's count".
- Counts only. No customer names or phones leave the owner's systems.

## Step 1. Scope
Ask only what is missing from `brand.json`:
1. Which ad account (name and last 4 digits of the ID). Say the name back before reading.
2. What one result is for this business (WhatsApp conversation, lead, booking, order).
3. The target cost per result, or the inputs for `unit_economics.py`. Without it the audit still runs, compared with the account's own average, and says so.
4. Whether bookings or orders are recorded per ad anywhere (sheet, CRM, WhatsApp codes).

Make the folder `audits/<YYYY-MM-DD>/` in the client workspace.

## Step 2. Pull the data
In Ads Manager (`07_browser_launch.md`, stage 1: read-only tour), on the right account:
1. Date range: Maximum (all time). Tab: Ads. Include inactive and deleted rows if the filter hides them.
2. Columns: campaign name, ad set name, ad name, delivery, objective, result indicator, amount spent, results, cost per result, impressions, reach, frequency, link clicks, CTR (link), 3-second video plays, ThruPlays.
3. Get the rows out one of two ways: ask for a yes to the export download (name the file), or read the table from the page in chunks (the `browser-operator` signed-in route). Save as `ads_alltime.csv`.
4. Repeat with one breakdown at a time: placement, age, region or country, day. Save as `placement.csv` and so on.
5. Note the account currency and time zone.

If the table on screen and the file disagree on total spend, stop and find out why before analysing. Go back to 1.

## Step 3. Run the numbers
```
python3 scripts/account_audit.py --ads audits/<date>/ads_alltime.csv --target-cpr <T> --brand "<brand>" \
    --breakdown placement=audits/<date>/placement.csv --breakdown age=audits/<date>/age.csv \
    --out audits/<date>/audit_numbers.md
```
It prints checks A1 to A11, the top ads by spend, what worked, where money was lost, each breakdown, and a Missing data list. If it cannot find a column it names the columns it saw: fix the export or pass the header, then run it again.

Several result types in one account (messages, post engagement, link clicks) are normal in old accounts. The script judges only the business result and labels the rest "attention only". Check that it picked the right one; if not, pass `--primary-result`.

## Step 4. Tag the top ads
Old ads rarely follow a naming convention, so the numbers cannot say *why* something worked. For the top 15 ads by spend, plus every winner and loser the script listed:
1. Open the ad preview. Look at it.
2. Write one row in `audits/<date>/tags.csv`: `name,angle,language,format,hook`. Angle from the groups in `04_creative_playbook.md` section 3. Hook in your own few words.
3. Run step 3 again with `--tags audits/<date>/tags.csv --ledger-out audits/<date>/ledger_proposed.jsonl`.

Fewer than 3 ads in a group is an anecdote, not a pattern; the script marks it.

## Step 5. On-screen checks
What a file cannot show. Record each with what was seen and where.

| Area | Check | FAIL when |
|---|---|---|
| Tracking | The event for the destination arrived in Events Manager in the last 7 days | No event, or it fires on page load |
| Tracking | Ad sets optimise for that same event | They optimise for clicks, views or another event |
| Tracking | WhatsApp ads open the right number; lead forms reach a person | Wrong number, or leads sit unread |
| Structure | Objective fits the goal | Traffic, awareness or the Boost button used to get leads or sales |
| Structure | Each ad set's budget can buy 1 to 2 results a day at the target cost | Budget spread over many ad sets that can never be judged |
| Structure | One ad set teaches one thing; winners were left in place | Winners paused, duplicated or edited while working |
| Structure | Activity history shows few edits per ad set | Daily budget nudges, edits to running ads |
| Settings | Location, age and exclusions match who can buy | Country-wide for a local service; buyers not excluded |
| Settings | Automatic creative changes are off on tested ads | Text swapping, music, translations, image expansion left on |
| Creative | Formats, languages and angles vary | One format, one language, one idea reworded |
| Creative | Price and offer in the ad match the page today | Old price, expired date, dead link |
| Health | Account Quality shows no restriction; rejected ads have a known reason | Repeated rejections for the same wording |
| Health | No payment failure; an account spending limit is set | Either is missing (report; the owner fixes it) |
| Destination | `scripts/landing_audit.py` on the main page; WhatsApp reply time during ad hours | Page broken on phone; chats answered hours later |
| Money | Bookings or orders are counted per ad | Nobody knows which ad brought money |

Anything that could not be opened is UNKNOWN with the reason (login wall, no access, screen unlike the description).

## Step 6. Write `audit.md`
In `audits/<date>/audit.md`, in this order. This shape is strict:
1. **One paragraph:** the verdict in plain words, and whether the audit is full or partial.
2. **Scorecard:** counts of PASS, WARN, FAIL, UNKNOWN.
3. **The three worst problems:** each with the evidence rows, the money it cost (from the file, not estimated), and the mistake behind it.
4. **What worked and must be kept:** ads, angles, languages, placements, with result counts and plausible ranges.
5. **Numbered fix list, biggest money first.** Each line: the fix, what it needs from the owner, and whether it changes the live account.
6. **Facts / Hypotheses / Missing data.**

Then check it against `audit_numbers.md`: every figure in the report must be found there or in a named screen. If one is not, go back to step 3 or 5 and correct the report.

## Step 7. Seed the ledger
Show the owner the lines in `ledger_proposed.jsonl` (they are hindsight verdicts on Meta's count). For the lines the owner approves:
```
python3 scripts/ledger.py import --file audits/<date>/ledger_proposed.jsonl
```
Remove unapproved lines from the file first. From now on the Researcher and Strategist start from this history.

## Step 8. From audit to action
The owner approves fixes by number. Route each one:
- Tracking fault: `09_tracking_and_measurement.md`, before any other fix.
- Pausing waste, budget moves: `13_live_account_care.md` change workflow (Gate 6).
- New structure or new creatives: a normal run from Gate 1, starting from the ledger.
- Billing, limits, permissions: the owner does these.

## Field notes from a real audit

22 Nov 2026, a Page that only used the Boost button.
- **Boosts live in Business Suite, not only in Ads Manager.** `business.facebook.com/latest/ad_center/all_ads?asset_id=<page id>` lists every boost with views, viewers, results and amount spent. Scroll to the end: rows load as you go. The date filter defaults to the last year.
- **Ads Manager can sit behind a two-factor screen** when the default ad account belongs to another Business Manager. Stop there, tell the owner, and continue in Business Suite.
- **"View results" on a row** opens lifetime results, cost per result, link clicks, and viewers by placement and by region. Wait for it to load before reading; a tip pop-up may cover it. "Boost again" sits beside it: never click it.
- **Audience settings are shown only to the person who created the boost.** Mark them UNKNOWN.
- A rejected boost shows Meta's reason at the top of its "View details" panel. Copy it word for word.
- Reading the page: ask for rows in small chunks (about ten per call). A full-page text read returns every caption in full and floods the context.
- Without a target cost the script calls nothing a winner and writes no ledger lines. That is correct: get the economics first.
- Group the ads by product (trip, item) by hand as well as by angle. Prices can differ by fifty times or more between products while the cost per chat differs by a few times: one target cost for all of them is wrong, and the per-ad table alone does not show it.
- **Check the content table against the ad list.** Business Suite > Content shows "N from ads" under a post's views. A post with paid views and no ad in the ad center means ads are being paid from another account or another person: say so, and do not present the ad center's total as the full spend.
- One call per ad can open its panel, read results, placements, regions and dates, and close it. End dates and "Continuous" runs sit side by side in one account: read the dates on every ad, not on a sample.
- **The ad list opens on "Last year". That is not the history.** It can hide most of the ads ever run. Open the date picker, choose Custom, and go back until a range returns no ads. A custom range longer than a year is accepted. Move the calendar with its "Previous month" and "Next month" buttons and pick days by their labels ("Monday, 1 November 2021"), never by repeated clicks on a screen position: when the picker closes, those clicks land on whatever is underneath.
- Meta shows $0 spent on ads older than about three years. Count them, and say their spend is no longer available.
- Read rows out in pages of about 14, with the text checks run inside the page so that only short flags come back, not captions.
- **Ask who runs and pays for the ads before reading anything into the account on screen.** The Boost screen and Account Quality show the ad account, card, restrictions and pixels of whoever is signed in. That can be the freelancer and not the client, whose staff boost from their own logins: findings about "the account" are then wrong. Write account-health findings as "for the login used", and name the client's own accounts as not seen.
