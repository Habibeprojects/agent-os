# 13. Caring for a live account

Everything that touches ads already running: changes, rejections, comments, and the weekly report to the client. Reading and audits do not need this file.

## Contents
- Text check before a boost or a publish
- Boost or poster pack: the short run (Checklist D)
- Change workflow
- Rejected ads and appeals
- Comments under the ads
- Weekly client report

## Text check before a boost or a publish

On a real account, most of the boosted texts checked had a costly mistake: a phone number written twice, a leftover assistant line, "this summer" in November, a caption that was only phone numbers. So every text is checked before money goes behind it, including a post the client wrote and only wants boosted.

1. `python3 scripts/boost_text_check.py --file caption.txt --phones <the business's real numbers>`
2. Any FAIL: fix the text and run it again. Each WARN: read it and decide; say which ones were left and why.
3. By hand, against the current offer: price, dates and inclusions are today's; "seats left" only if confirmed today; one offer per ad; the departure city and the price are in the first two lines.
4. A fact that cannot be confirmed is asked for. The ad waits.
5. Dates on the ad itself: an offer with a fixed date gets an end date, the day before departure or the last booking day, never an open-ended run. Before starting, look at what is already running: two boosts of the same offer at the same time compete with each other and are not allowed. It happens: one offer boosted three times at once, and ads still running days after the departure.
6. Write the boost down before it starts (offer, start, end, departure, budget, who pays from which account), so every paid ad can be found later.

Boosting is spending: it needs the owner's yes for that post and that budget, like any publish (Gate 5).

## Boost or poster pack: the short run (Checklist D)

One offer, one post, a fixed budget and an end date. It is not a test: nothing is compared, so there is no research, strategy or scoring. Two or more ideas to compare, or a budget that runs on: that is Checklist B.

The run folder is `runs/<date>_<offer>/` with only what this job needs: `caption.txt` (or `03_copy.json`), `04_creatives/`, `06_preflight.md`, `07_launch_log.md`.

- **D1. Who and what.** Ask who runs and pays for the ads and from which login; write findings as "for the login used" (`11_account_audit.md`, field notes). Read the ad list for boosts of this offer that are still running. One is running: stop; the owner ends it or waits for its end date.
- **D2. Facts.** Price, dates, inclusions, departure city and seats, confirmed by the owner today. A website or an old post is a lead, not a confirmation.
- **D3. Posters.** Real photos of the client's own trip or product, text drawn by `scripts/text_overlay.py` (4:5 for the feed; 1:1 for a carousel), then `scripts/creative_qa.py`. Apply the hard fails in `06_critic_scorecard.md` (H1 to H11); no scores. A poster made outside this skill (the client's designer, another tool) is supplied material: a native reader reads every word letter by letter, and one wrong letter means the text is redrawn by code over the text-free picture. A generated picture of the place is H11: tell the owner before money goes behind it; the owner decides, and the launch log names the risk.
- **D4. Caption.** The text check above, then `python3 scripts/policy_scan.py --file caption.txt`.
- **D5. Count it.** One short code per ad (`tracking/ad_codes.csv`), at the end of the pre-filled WhatsApp message. `python3 scripts/booking_log.py template --out tracking/booking_log.csv` gives the sheet the client's team fills. Write the boost in the register before it starts (`tracking/boosts.csv`, or the tab of the owner's sheet): offer, start, end, departure, budget, who pays from which account, text check done.
- **D6. Boost sheet.** `06_preflight.md`, short form: the post, the text as checked, audience (places, ages), placements, destination and number, daily budget, days, VAT, total, end date, who pays, account name and last 4 digits. End with one question: "Boost this post at X a day until <date>, total Y with VAT?" No end date, or no yes: nothing is boosted.
- **D7. Boost.** Log the yes (`workspace.py approve --gate G5`). On the Boost screen change the defaults listed in `07_browser_launch.md` (field notes), read every value back, the budget twice, then publish. `07_launch_log.md`: status, what was published, what differs from the sheet, any draft left behind.
- **D8. Close.** After the end date: results from the ad's own panel, then `python3 scripts/booking_log.py summarise --log tracking/booking_log.csv --by code`. Write the ledger line (`scripts/ledger.py add`). Without a target cost the verdict is `inconclusive`, with the cost per chat and the bookings in the note.

## Change workflow

For every pause, un-pause, budget move, audience or bid change. Never widen a change beyond what was approved.

**Stop if any of these is missing:** the account (name and last 4 digits of the ID); the exact ad sets or ads; the current values, read just now; the new values, from the approved brief line; the owner's yes to this exact preview; a way to read the value back.

1. **Preview.** One table, shown before asking:

   | Entity | Field | Before → after | Takes effect | Rollback |
   |---|---|---|---|---|

   Under it: the money effect per day ("total 150 → 225 MAD/day") and any side effect (restarts learning, shares budget with other ad sets).
2. **Ask** for a yes to that table. At most 10 entities per yes; split bigger jobs. Log it: `python3 scripts/workspace.py approve --gate G6 --what "..." --words "..."`.
3. **Do it** in the browser, one entity at a time, finding each control by its visible name. Re-read the panel title and the selected rows before each save. An unexpected dialog, an extra selected row or another account: stop.
4. **Read back.** Reopen or refresh and read each changed value. Budgets twice.
5. **Report** one row per entity: before → after · `verified`, `failed` or `unknown`. A saved form is not `verified`. On `failed` or `unknown`: stop the remaining changes and give the rollback.

Prefer the smallest reversible move: pause, never delete. Budget steps as `08_decision_rules.md` says: one step, then hands off 3-5 days.

## Rejected ads and appeals

1. Read Account Quality (read only). Copy Meta's stated reason word for word, per ad.
2. The Critic reads the ad against that reason and against `scripts/policy_scan.py`. Two outcomes:
   - **The ad breaks the rule** (personal-attribute wording, a health or income promise, before/after, a restricted category). Do not appeal. The Copywriter writes a new version; it goes through the Critic and Gate 4 again and is published as a **new ad**. Never edit and resubmit the rejected one in a loop.
   - **The ad looks compliant** (an automated false flag). Propose one review request to the owner, with the reason in one sentence. Only on a yes, request the review once. No second request for the same ad.
3. Record the rejection, the reason and the outcome in `07_launch_log.md` and add the wording that triggered it to `banned_claims` in `brand.json`.
4. Two or more rejections for the same reason, or any account-level warning: stop launching and tell the owner at once. Repeated rejections put the account at risk; the owner decides what happens next.

Identity checks, business verification and account restrictions are the owner's to resolve. Report the exact on-screen message; offer no workaround.

## Comments under the ads

Comments are part of the ad: buyers read them before they click. The agent reads and proposes; the owner or their team replies.

1. Open each running ad's post with comments (from the ad's preview menu). Read at human pace; collect the text only, no names or profiles.
2. Sort every comment:

   | Kind | What happens |
   |---|---|
   | Question (price, pickup, dates, how to book) | Draft a reply from the brief's facts only. A question asked three times belongs in the ad itself: send it to the Copywriter |
   | Objection or doubt | Draft an honest reply; add the phrase to the objection list in the research file |
   | Praise from a real customer | Suggest a thank-you; ask the owner whether it can become a proof item |
   | Spam, insults, competitor links | Propose hiding it |
3. Give the owner one numbered list: the comment, the proposed reply or action. **Nothing is posted, hidden or deleted without a yes for that numbered line**: a reply is a public message in the brand's name.
4. A fact missing from the brief is asked, never invented. Health, legal or price questions outside the brief go to the owner unanswered.

When replies need to happen faster than this loop, say so: the answer is a person on the client's side with the Page inbox, not the agent posting alone.

## Weekly client report

For the client, not for the media buyer: plain words, four numbers, what changed, what is next.

1. Export this week and the week before at ad level.
2. The Analyst writes `notes.md` with two headings: `## Changed` (what was paused, launched or learned, in the client's language, no codes) and `## Next` (what will be tested and what is needed from the client).
3. Run:
   ```
   python3 scripts/weekly_report.py --this week.csv --last last_week.csv --client "<client>" \
       --result-word "<what one result is, in their words>" --lang fr --notes notes.md \
       --out runs/<run>/08_daily/weekly_<date>.md
   ```
   Without `--notes` the file is marked DRAFT. A DRAFT is never sent.
4. Before it leaves: replace ad codes with plain descriptions ("the sunset video"), check each number against Ads Manager, and remove any internal path or tool name. If bookings or orders per ad are known, add one line with them; they matter more than Meta's count.
5. Sending it is the owner's step, or needs the owner's yes.
