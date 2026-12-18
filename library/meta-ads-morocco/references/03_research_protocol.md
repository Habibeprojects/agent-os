# 03. Research protocol

Goal: find out what is already working for this kind of offer in Morocco, what buyers object to, and what moment of the year it is. Output is `01_research.md`. Research is free; do it before any paid step.

## Sources, in order of value

1. **The brand's own history.** The workspace ledger, the latest account audit (`11_account_audit.md`; if the account has history and no audit exists, propose one first), past winners in the ad account, the orders sheet (which ads produced delivered orders), real customer messages and reviews. This beats any competitor data.
2. **Meta Ad Library, country Morocco.** What competitors are running now.
3. **Competitor landing pages and stores.** Offer, price, guarantees, form length, delivery promise.
4. **Buyer language.** Comments under competitor ads and posts, reviews on marketplaces and Google Maps, Facebook groups, WhatsApp questions the brand already receives.
5. **Season and news.** `references/season_calendar.json` plus a web search for anything current that touches the category (price changes, shortages, a trend, a holiday date).

## Ad Library procedure (browser)

Open: `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=MA&media_type=all&q=<keyword>&search_type=keyword_unordered`

- Search 3-6 keywords per offer, in Arabic, French and Latin-letter Darija (people advertise in all three). Also search known competitor page names.
- For each relevant advertiser, open the page's ads and record up to 5 ads, preferring:
  - **Longest running** (start date oldest and still active). A long run is a hint the ad pays for itself. It is not proof: some advertisers leave losers on.
  - **Many variants of one concept** (the library shows "N ads use this creative and text"). Advertisers multiply what works.
  - Ads restarted every season.
- Ignore ads under about a week old unless there are many variants.
- No login is needed. If a consent or login wall appears, stop and tell the Conductor; do not try to get around it.
- Move at human speed. No bulk scraping, no downloading competitors' media files. Take notes and, when useful, a screenshot for the Critic's reference.

## Field notes from the first live run (21 Nov 2026)

- The library opened and returned results in the built-in browser with no login.
- `search_type=keyword_unordered` is noisy (it matched a cheese shop for "création site web"). Use `search_type=keyword_exact_phrase` with the phrase in quotes for the main searches, and unordered only for two-word combinations such as `"site web" riad`.
- Results arrive sorted by total impressions, highest first.
- Brand-new ads show "Total active time N hrs" next to the start date.
- Reading is faster and lighter as text than as screenshots. After the page loads, this extracts one compact record per ad:
  ```js
  const t=document.body.innerText;
  const ads=t.split('Library ID: ').slice(1).map(p=>{
    const L=p.split('\n').map(s=>s.trim()).filter(s=>s&&s!=='\u200b');
    const si=L.indexOf('Sponsored');
    return {start:(L.find(l=>l.startsWith('Started running'))||'').replace('Started running on ',''),
            adv:si>0?L[si-1]:'', multi:L.some(l=>/multiple versions|use this creative/.test(l)),
            hasVideo:L.some(l=>/^0:00/.test(l)), body:L.slice(si+1).join(' | ').slice(0,900)}});
  JSON.stringify({count:(t.match(/~?[\d,]+ results?/)||[''])[0], ads:ads.slice(0,25)})
  ```
  The page layout can change; if the record fields come back empty, fall back to reading the page text.
- Take one screenshot per search only when the creative format matters.
- Also search with `active_status=inactive` when time allows: stopped ads show what was tried and dropped.

## Swipe table (one row per ad)

| Field | What to write |
|---|---|
| Advertiser, link, start date, variants | Facts from the library |
| Format | Static / video / carousel, aspect, length |
| Language | Darija-AR / Darija-Latin / French / mix |
| First picture | What is in the first frame, in one plain sentence. At least 3 rivals: the frame test needs them (`15_idea_engine.md` section 7) |
| Hook (first line or first 3 seconds) | In your own short description, plus the opening words |
| Angle | The reason-to-buy it leads with (see 04 for names) |
| Offer | Price, bundle, gift, guarantee, delivery promise |
| Proof used | Review, demo, expert, numbers, none |
| Call to action and destination | Form, WhatsApp, lead form, site |
| Why it probably works | One sentence, labelled as inference |

Study the pattern, never the copy. The Copywriter must not reuse a competitor's sentences, images, music or brand elements. What transfers is structure: which angle, which proof, which offer shape, which language.

## Objection and desire mining

The Customer specialist goes deeper after this (`14_ideal_customer.md`); hand over every phrase you find. Collect real phrases (short, as written by buyers) and sort them:

- **Desires:** what they want to happen.
- **Fears and doubts:** "is it original?", "will it arrive?", "the last one I bought was fake".
- **Price reactions:** "غالي", "bch7al?", comparisons with a cheaper alternative.
- **Practical questions:** delivery time, cities, sizes, how to use.
- **Triggers:** the moment that made them look for it.

Each objection becomes either an ad angle, a line in the copy, or a fix on the landing page. Questions that appear again and again belong in the creative itself.

If the brand has past customers, propose the course's survey idea to the owner: a short thank-you message with a small reward asking what almost stopped them, what they tried before, and how they would describe the product to a friend. The answers are the best copy source there is. The owner sends it; agents do not message customers.

## Season check

Read `references/season_calendar.json` and confirm lunar dates by search. If today is past its `_valid_until`, the file is out of date: say so, and take the moments from the search alone. State in the research file:
- which moment is within the next 6 weeks,
- whether the offer has a natural tie to it (do not force one),
- when creatives must be live to catch it.

## Output: `01_research.md`

1. **Five-line summary:** what is working in this category in Morocco right now, with confidence level.
2. **Swipe table.**
3. **Patterns and clichés:** counts, not impressions. List the openings, pictures and lines that most of the swipe table uses: they become the list of what our ideas must not look like. "7 of 12 long-running ads lead with a demonstration" is useful; "demos are popular" is not.
4. **Gaps:** angles, formats or languages nobody is using that the brand could own.
5. **Objection list** with real phrases.
6. **Season notes.**
7. **Sources** (links) and **what could not be checked** (blocked pages, login walls, empty searches).

Label every inference as inference. If the library shows nothing for the category, say so; an empty category is information (either nobody advertises it, or the keywords were wrong: list the ones tried).
