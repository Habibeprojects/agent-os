# 02. Morocco playbook

What changes when the buyer is in Morocco. Items marked **(hypothesis)** are common practice among Moroccan advertisers, not measured facts: test them in the account and let the ledger decide. Replace every placeholder number with the account's own data as soon as it exists.

## Contents
- 1. Four ways a Moroccan buyer converts
- 2. Language: test, do not assume
- 3. What builds trust in a Moroccan ad
- 4. Targeting and delivery zones
- 5. Timing (hypotheses to verify with the hour and day breakdown)
- 6. Budgets and currency
- 7. Rules and law (not legal advice)
- 8. Industry quick profiles

## 1. Four ways a Moroccan buyer converts

| Path | What the ad optimises for | What "a result" really is | True success metric |
|---|---|---|---|
| **COD order form** | Lead or Purchase event on form submit | A phone number and a city | Cost per **delivered** order |
| **WhatsApp** | Conversations started | A person who opened a chat | Cost per delivered order from chats |
| **Meta lead form** | Leads | Contact details, often half-intent | Cost per qualified lead, then per closed deal |
| **Online payment** | Purchase | Money already paid | ROAS / cost per purchase |

COD is the majority of Moroccan e-commerce orders (published estimates range from about half to nine in ten depending on source and year). In COD the ad platform sees a "purchase" that is only an intention. Between the form and the money:

```
order forms --(confirmation call)--> confirmed --(dispatch)--> shipped --(at the door)--> delivered + paid
                 loses 20-50%                                          loses 10-30%
```

Those loss ranges are planning placeholders; the brand's real rates go in the workspace `brand.json` and into `unit_economics.py`. Consequences for the whole skill:

- The target cost per result comes from `unit_economics.py cod`, never from a guess or a US benchmark.
- An ad with cheap forms and a low confirmation rate is a **false winner**. The Analyst checks confirmation and delivery by ad before proposing scale (`decision_engine.py --orders`).
- Creative honesty is a cost issue: a product that looks different at the door is refused, and a refusal costs the outbound delivery, the return, and the ad spend.
- Geography is a cost issue: every lead from a city the carrier serves badly is a paid lead that cannot become money.

## 2. Language: test, do not assume

| Variant | Typical use **(hypothesis)** | Notes |
|---|---|---|
| Darija, Arabic script | Mass-market products, broad audiences, most COD | Default first test. Reads as "one of us" |
| Darija, Latin letters (3arabizi: 3, 7, 9 for ع ح ق) | Younger urban audiences, casual tone, comments and WhatsApp | Good for hooks and captions; harder to read in long text |
| French | Premium products, B2B, services, big-city professional audiences | Often used for clinics, real estate, education, software |
| Standard Arabic (fus7a) | Formal institutions, legal, religious, pan-Arab brands | Sounds distant for everyday products |
| Mixed Darija + French words | How many people actually speak | Natural for tech, beauty, fashion vocabulary |
| Tamazight | Regional campaigns | Only with a native reviewer |

Rules:
- From 100 MAD a day up, a first test runs the same concept in two language variants (usually Darija-Arabic vs French, or Darija-Arabic vs Darija-Latin). Under that, the buyers' main language only: a second language would halve money that is already thin.
- Darija has no single spelling. Pick one spelling per brand and keep it in the brand file.
- The owner or another native speaker reads every Darija line aloud at Gate 4. Machine Darija that sounds Egyptian, Gulf or textbook is a trust killer.
- Voice-over: see `05_production_pipeline.md`. A real Moroccan voice beats a synthetic one when the synthetic one is off.

Useful stock phrases (keep the brand's own spelling):

| Meaning | Darija (Arabic) | Darija (Latin) | French |
|---|---|---|---|
| Pay on delivery | الدفع عند الاستلام | Khlass 3nd tawsil | Paiement à la livraison |
| Delivery to all cities | التوصيل لجميع المدن | Tawsil l ga3 lmodon | Livraison partout au Maroc |
| Free delivery | التوصيل فابور | Tawsil fabor | Livraison gratuite |
| Order now | اطلب دابا | Tlab daba | Commandez maintenant |
| Price | الثمن | Taman | Prix |
| Limited quantity | الكمية محدودة | Lkmiya m7doda | Quantité limitée |

Use scarcity and deadline lines only when true (see the Critic's hard fails).

## 3. What builds trust in a Moroccan ad

- "Pay on delivery" said early, in the creative and on the page.
- Price in dirhams, visible, the same in the ad and on the page.
- Delivery promise that the carrier can keep: which cities, how many days, the fee.
- A real phone or WhatsApp number. People want to know a human exists.
- Real people, real homes, real streets. Stock-looking or obviously foreign scenes read as a scam or as dropshipping.
- Real reviews with real names or screenshots the brand owns. Never invented.
- "Open and check before paying" only if the carrier really allows it.

## 4. Targeting and delivery zones

- Start broad on age and interests inside Morocco; let the creative do the targeting. Narrow only for a reason (women's product, legal age limit, service area).
- Location for resident buyers: the option for people who live in the area, when the screen offers it. Meta has changed these options over time: read what the ad set offers now. Visitors as buyers: `12_tourism_profile.md`.
- Service businesses: target the service radius, not the country.
- COD: target the cities the carrier delivers to reliably, and exclude the ones with poor delivery history once the orders file shows them. Main corridors: Casablanca-Rabat-Kénitra, Marrakech, Tangier-Tétouan, Fès-Meknès, Agadir. Verify coverage with the brand's own carrier.
- Moroccans abroad (MRE) are a separate audience with different prices, payment and delivery. Never mix them into a Morocco COD ad set.
- Exclude existing buyers and recent leads from prospecting ad sets.

## 5. Timing (hypotheses to verify with the hour and day breakdown)

- Month-end and the days after salaries land tend to convert better for non-essentials.
- Ramadan shifts usage to the evening after ftour and late night; daytime attention drops.
- Confirmation calls work best the same day, within working hours. A lead called 24 hours late confirms much less. If the team cannot call on Sunday, weigh Saturday-night spend accordingly.
- Launch and budget changes at the start of a day, not mid-day, so each day's data is comparable.

`references/season_calendar.json` lists the commercial moments (Ramadan, the two Aids, summer return of Moroccans abroad, back to school, Black Friday, year end). Lunar dates in it are approximate: the Researcher confirms the exact dates by web search each run. Plan creatives 2-3 weeks ahead of a moment; auction costs rise during them.

## 6. Budgets and currency

- Do all economics in MAD. If the ad account bills in another currency, convert at the day's rate and write the rate in `02_strategy.json`.
- Tiers used by `test_plan.py`: S under 100 MAD/day, A 100-300, B 300-1000, C over 1000. The tier comes from the brief's daily budget.
- Published CPM and CPC figures for Morocco come mostly from vendor blogs. Treat any outside figure as a placeholder for the first week only; after that the account's own CPM, link CTR and cost per result are the benchmark (`08_decision_rules.md`).
- Billing readiness (card limits for foreign-currency payments, spending limit on the ad account) is the owner's job. The Launcher only checks that the account shows no payment error and reminds the owner to set an account spending limit.

## 7. Rules and law (not legal advice)

- Meta's advertising standards apply fully. The frequent Moroccan rejections are personal-attribute wording ("واش كتعاني من..."), health and weight claims, before/after images, income promises, and unauthorised finance or supplement offers. `policy_scan.py` catches the obvious wording in Arabic, Darija, French and English; the Critic reads the rest.
- Moroccan consumer law covers distance selling and withdrawal rights (Law 31-08), and collecting names and phone numbers is covered by the personal data law (Law 09-08, overseen by the CNDP). For regulated products (health, cosmetics with medical claims, finance, food supplements) the owner should confirm requirements with a professional before the first campaign.
- Lead data (names, phones, addresses) stays in the owner's systems. Agents do not paste it into third-party tools, prompts for outside services, or the ledger.

## 8. Industry quick profiles

| Industry | Usual path | First creatives to test | Watch for |
|---|---|---|---|
| COD physical products | Order form or WhatsApp | Demonstration, before/after of the *situation* (not the body), price-anchored static, real review | Delivery rate by city, product-matches-ad |
| Fashion / clothing | WhatsApp or order form | Try-on video, size guide static, outfit carousel | Size returns; show real fabric |
| Beauty / cosmetics | Order form | Texture demo, routine video, real review | Health claims, before/after policy |
| Restaurants / food | WhatsApp, calls, directions | Dish close-ups, offer static, location | Radius targeting, opening hours |
| Clinics / dental / aesthetic | Lead form or WhatsApp | Doctor explains, clinic tour, FAQ | Personal attributes, medical claims, French often stronger |
| Real estate / rentals | Lead form, WhatsApp | Walk-through video, price and location static | Lead qualification questions, MRE audience separately |
| Education / training | Lead form | Trainer talking, student outcome with proof | Income promises |
| Tourism / riads / activities | WhatsApp, booking site | Experience video, price per person | Its own file: `12_tourism_profile.md` (visitors, source countries, languages, bookings that showed up) |
| B2B / software / agencies | Lead form, site | Problem demo, case with numbers the client allows | Small audiences, long sales cycle, cost per qualified lead |
