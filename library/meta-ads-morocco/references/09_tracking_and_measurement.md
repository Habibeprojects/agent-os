# 09. Tracking and measurement

Bad tracking makes every later decision wrong, so it is checked before any launch and before any kill wave.

## 1. What to verify per destination

| Destination | Must be true before launch | How to check |
|---|---|---|
| **COD order form** | The form's thank-you step fires one conversion event (Lead or Purchase) once per order, with a value, and the ad set optimises for that same event | Events Manager > the dataset > Test Events: submit one test order on a phone, see the event arrive once |
| **Online payment** | Purchase fires once with value and currency after payment | Same, with a real or sandbox payment by the owner |
| **WhatsApp** | The ad opens the right WhatsApp number; the business can answer during ad hours; a pre-filled first message identifies the ad | Click the ad preview on a phone |
| **Meta lead form** | Form saved and published with the right questions; leads reach the person who calls them within minutes | Submit a test lead via Meta's lead ads testing tool; confirm it arrived |

If a check in this table fails, the launch stops: report the fault, the owner or their developer fixes it, then run the check again from the top of the table.

`scripts/landing_audit.py` checks the page from outside (snippet present, form, phone field, price, pay-on-delivery line, message match). It cannot see events firing. The browser check in Events Manager is the proof.

Common faults: event fires on page load instead of on submit; fires twice (browser and server without a shared event ID); fires on the form page but the ad set optimises for a different event; pixel on the wrong dataset; thank-you page reachable without ordering.

## 2. Browser + server events

Browser-only tracking loses events (blockers, in-app browsers, weak connections). If the store platform offers the Conversions API, turn it on, and make sure browser and server events share an event ID so they are counted once. In COD the strongest matching signal is the **phone number** the buyer typed (hashed by the platform before sending); email is usually absent. A middling match-quality score with phone present is normal for Morocco; do not block launches on reaching a top score.

This is set up by the owner or their developer in the store platform. Agents verify and report; they do not change dataset settings.

## 3. The COD truth layer

Meta sees forms. The business lives on delivered orders. Three levels, in order of effort:

**Level 1, from day one: the orders file.** Each order row carries the ad name (from `utm_content`). Once a day, count per ad: forms, confirmed, shipped, delivered. Save as `orders.csv` and give it to `daily_brief.py`. This alone catches false winners.

**Level 2: quality signals into decisions.** Confirmation rate and delivery rate by ad, by city and by hour go into the workspace `brand.json` and back into `unit_economics.py`, so the target cost per result follows reality.

**Level 3, when volume allows: tell Meta which orders were real.** Send a server event when an order is **confirmed** (or delivered), tied to the original click, and optimise ad sets for that event. Meta then looks for people who confirm, not people who fill forms. Conditions: it needs a developer or a platform feature; and an ad set needs enough of the deeper event to learn (Meta's guidance is about 50 optimisation events per ad set per week). Below that volume, keep optimising for the form event and use Level 1 for decisions.

## 4. WhatsApp attribution

Meta reports conversations started, not sales. To connect chats to ads:
- Give each ad a short code in the pre-filled message ("Bonjour, code A1"), and have whoever answers log the code with the order.
- Count per ad: conversations, orders, delivered. That is the WhatsApp `orders.csv`. `scripts/booking_log.py template` writes the sheet the team fills (one row per chat, no names or numbers) and `summarise` turns it into `orders.csv` and the chat-to-booking share per ad or per trip.
- Reply time is part of the funnel: a chat answered after an hour is mostly lost. If nobody can answer at night, do not buy night-time conversations.

## 5. Lead forms

- Fewer fields give more leads and lower quality; a "higher intent" form with a review step and one qualifying question gives fewer, better ones. Test both, judged on cost per **qualified** lead.
- Phone numbers pre-filled from profiles can be old. Ask the lead to confirm or type the number.
- Speed to call decides the close rate. Leads must reach the caller immediately (CRM, sheet, or notification), and the first call should happen within minutes.
- Feed back per ad: leads, reached, qualified, closed. Same file shape as `orders.csv` (`leads, confirmed = qualified, shipped = meetings/quotes, delivered = closed`).

## 6. Reading Meta's numbers

- **Attribution window:** note the ad set's setting. View-through credit inflates results for brands with many organic buyers; compare click-only numbers when something looks too good.
- **Results arrive late.** Yesterday's numbers grow for a few days. Do not judge a day until it is at least a day old.
- **Platform results vs orders sheet** will never match exactly. A stable gap is fine; a growing gap means tracking broke.
- **Benchmarks are the account's own.** After the first week record the account's typical CPM, link CTR, hook rate (3-second plays / impressions), hold rate (ThruPlays / 3-second plays), cost per result, confirmation and delivery rates in the brand file. `decision_engine.py` floors (`--ctr-floor`, `--hook-floor`) should then be set from them: a sensible floor is about 60% of the account's median.

## 7. Privacy

Orders and leads contain names, phones and addresses. They stay in the owner's store, sheet or CRM. Files handed to agents and scripts carry counts per ad, not people. Nothing personal goes into prompts for image, video or voice services, into the ledger, or into chat summaries.
