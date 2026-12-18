# 12. Tourism profile: excursions, riads, transfers, activities

For offers bought by visitors, not by residents. The rest of the skill assumes a Moroccan buyer who pays at the door; here the buyer is often abroad or on holiday, books ahead, and pays in person or by link. Everything marked **(hypothesis)** is to be tested in the account or confirmed from the client's own booking records, never stated to the client as fact.

## Contents
- 1. Who is the buyer
- 2. The brief: extra facts to get
- 3. Economics
- 4. Targeting
- 5. Language and copy
- 6. Creatives
- 7. Destination and tracking
- 8. Timing
- 9. What the ledger should learn

## 1. Who is the buyer

Split these; never mix them in one ad set:

| Segment | Where they are | What they need to see |
|---|---|---|
| Visitors already in the city | In Morocco now, short stay | Available today or tomorrow, pickup from their hotel, price per person, one tap to WhatsApp |
| Planners abroad | In their home country, weeks before the trip | What a day looks like, what is included, reviews, easy booking, free cancellation if it is real |
| Residents and Moroccans | Living here | Weekend and family framing, group prices, Darija or French |
| Moroccans abroad on holiday | Here in summer and holidays | Family and group framing; often French or Darija |

Ask the client which segment fills their bookings today. If nobody knows, that is the first thing the audit and the first test must find out.

## 2. The brief: extra facts to get

Add to `00_brief.json` (under `offer` and `constraints`), from the client, never guessed:
- Price per person and per group or vehicle; child price; private versus shared.
- What is included: pickup, guide and languages spoken, meals, tickets, equipment, insurance.
- Duration, departure times, meeting point, pickup zones.
- Capacity per day and the days it runs.
- How booking and payment work: deposit or not, cash on the day, payment link, cancellation terms.
- Licences and insurance the client really holds (proof items; safety claims need them).
- Real reviews with their source (the client's own Google, TripAdvisor or platform pages) and real photos and videos the client owns. Guests in footage have agreed to appear.
- Who answers WhatsApp, in which languages, during which hours.

## 3. Economics

A booking is several people. Use the lead-gen model with the booking as the deal:
```
python3 scripts/unit_economics.py leadgen --deal-value <average booking value, MAD> --margin <profit rate> \
    --qualify-rate <chats that are real requests / chats> --close-rate <bookings that showed up / real requests>
```
- `deal-value` = price per person x average group size, from the client's records.
- `close-rate` counts guests who **showed up and paid**, not chats that said yes. No-shows are this business's refused parcels.
- Prices shown to visitors in EUR or USD: do the economics in MAD at the day's rate and write the rate in `02_strategy.json`.
- Commission the client pays to platforms or hotels is not an ad cost, but it tells you what a direct booking is worth: ask for it.
- Rates the client cannot give are placeholders: say so, and show the sensitivity lines.

## 4. Targeting

- Meta's location options have changed over the years. Read what the ad set screen offers **now** and record the exact option chosen in the pre-flight. Do not assume a "people travelling in this location" choice exists.
- Visitors in the city: target the city and a radius around it; expect residents in the audience too. The creative and the language do the sorting: an English ad about hotel pickup filters out most residents.
- Planners abroad: target the source countries the client's guests really come from (from booking records). One ad set per country group and language, so cost per booking can be read per market.
- Language targeting narrows fast; start with the ad's language doing the work and add a language filter only if the breakdown shows waste.
- Exclude past guests only if the offer is one-time. For repeatable offers (transfers, restaurants) past guests are an audience.
- Targeting the EU or UK from an ad account: privacy and consent rules for tracking apply on the site. Flag it to the owner; it is theirs and their developer's to set up.

## 5. Language and copy

- One language per ad. English, French and Spanish are the usual first tests for visitors **(hypothesis)**; the client's guest list decides. Each language is its own variant in `03_copy.json` and its own row in the test.
- Write in the language itself, not a translation of the French. A native or fluent reader checks every language at Gate 4, the same rule as Darija.
- Say the price the way the buyer thinks: per person, with the currency they know if the client quotes it, and the same on the landing page or in the WhatsApp reply.
- Say what is included in the first lines: pickup, duration, group size.
- Trust lines that must be true: licensed guide, insured vehicles, free cancellation, pay on the day. Each needs a proof item.
- `scripts/policy_scan.py` covers Arabic, Darija, French and English wording. Spanish and other languages: the Critic reads them by hand and says the scan did not cover them.

## 6. Creatives

- **The place is the product, so it must be real.** Real footage and photos of this client's excursion, vehicles, riad, guides. A generated landscape or room is a promise the buyer will not receive: Critic hard fail H11. Flow is for supporting shots only (`05_production_pipeline.md` section 4).
- First tests **(hypothesis)**: a vertical phone video of the experience itself; a price-and-inclusions static; a real review over real footage.
- Give the client the shot list (`templates/shot_list.template.md`): the moment guests enjoy most, the vehicle or room, the guide greeting guests, the view, the pickup.
- Faces of guests need their agreement. Children: only with the parents' agreement, stated by the client.
- No wild animals handled for photos, no risky driving shown as fun, no claims about safety without the licence and insurance proof.

## 7. Destination and tracking

- WhatsApp is the usual path. Put a short code in the pre-filled message per ad ("Hi, quad sunset A1") so chats can be counted per ad (`09_tracking_and_measurement.md` section 4).
- Whoever answers logs (`scripts/booking_log.py template` gives the sheet): chats, real requests, bookings, showed up. That is this business's `orders.csv`: `name,leads,confirmed,shipped,delivered` = chats, real requests, bookings, showed up.
- Reply time decides the sale. Do not buy conversations in hours when nobody answers in that language.
- A booking page: `scripts/landing_audit.py`, and the price, inclusions and language must match the ad.
- Bookings through third-party platforms cannot be tied to an ad. Say so; do not pretend to measure them.

## 8. Timing

- Lead time differs by segment: visitors in the city book for today or tomorrow; planners book days or weeks ahead **(hypothesis)**. The client's booking records give the real gap; set the judging window with it, because a planner's booking can arrive after the ad set was judged.
- Seasons by source market (school holidays, long weekends) and local seasons (heat, Ramadan, festivals): ask the client which months fill and which are empty, confirm dates by search each run, and note them in the research file. `references/season_calendar.json` covers Moroccan moments only.
- Weather and closures change what can be sold today. An ad for an activity that is not running wastes money and trust: ask the client how they will tell you to pause.

## 9. What the ledger should learn

Add to each ledger line's note, so patterns appear after a few tests: segment (in-city, planner, resident), country group, language, whether the price was shown, and showed-up bookings when known.
