# Competitive Tour-Operator SEO/GEO Audit Reference

## Contents
- Evidence taxonomy
- Host and route verification before content comparison
- Raw HTML vs rendered DOM
- Commercial comparison framework
- Tour-page structure benchmark
- Comparison-page structure benchmark
- Marketplace benchmark protocol
  - Marketplace roles
  - Buying-contract fields
  - Pricing capture rules
  - Complaint-to-opportunity translation
  - Opportunity and content deliverable
- Pricing drift check
- Trust handling
- Deliverable shape
  - Fixed-dimension multi-competitor matrix
- Collection and attribution pitfalls
  - Bot challenges
  - Conditional spam or cloaking signals
  - Review-name collisions
  - Performance wording

Use this reference for destination-tour competitive audits where product pages, comparison guides, pricing, trust, and booking conversion must be assessed together.

## Evidence taxonomy

Label every material claim as one of:

- **Verified live fact** — observed in an HTTP response, rendered DOM, robots/sitemap/llms file, or live page.
- **Operator claim** — licence, insurance, review volume, years operating, “verified” journeys, awards, response times, or guarantees published by the business but not independently confirmed.
- **Historical/index evidence** — search-engine snippet for a URL that is currently unavailable. Useful for reconstructing intended structure, never proof of current content.
- **Assumption/recommendation** — inference, projected impact, or proposed implementation.

Include the exact URL and access date for every evidence item.

## Host and route verification before content comparison

1. Test apex and `www` variants without following redirects, then with redirects.
2. Record each requested URL, status, redirect target, final URL, response bytes, title, canonical, hreflang, headings, schema types, link counts, and initial visible-text volume.
3. Probe representative routes from every class: homepage, category, primary money page, comparison guide, blog, About, Contact, Terms, Cancellation, and a fabricated URL.
4. Parse every sitemap `<loc>` and test that it ends on a 200 canonical URL.
5. Compare sitemap paths with rendered homepage links. Detect taxonomy drift such as `/tours/` in the sitemap but `/packages/` in navigation.
6. If routes are unavailable, stop treating page-level content as live. Use indexed snippets only under the historical/index label.

## Raw HTML vs rendered DOM

Audit both layers:

- **Initial HTML:** title, meta description, canonical, hreflang, H1/H2, core copy, internal links, JSON-LD, visible text volume.
- **Rendered DOM:** the same fields after JavaScript runs, plus interactive CTAs and FAQ accordions.

A page can look excellent in a browser while exposing only a shell to non-JS crawlers. Report the split explicitly; recommend SSR/prerender when material content or links exist only after hydration.

## Commercial comparison framework

Evaluate competitors across:

1. SEO/indexability
2. GEO citation readiness
3. Conversion paths
4. Product/SKU packaging
5. Trust and evidence quality
6. Price transparency and consistency
7. Tour-page decision structure
8. FAQ intent coverage
9. Internal-link architecture
10. Content-cluster strategy

## Tour-page structure benchmark

A strong transactional tour page typically contains:

1. Search-aligned title/H1
2. Direct value proposition and booking/WhatsApp CTA
3. Quick Answer
4. At-a-glance facts
5. Day-by-day itinerary with realistic drive times
6. Map and first-hand imagery
7. Price matrix by group size or tier
8. Explicit inclusions and exclusions
9. Accommodation/camp specifics
10. Payment and cancellation terms
11. Reviews linked to their source
12. Intent-specific FAQ
13. Shared/private/extended alternatives
14. Related guides and destination links
15. Product/TouristTrip, Offer, FAQ and Breadcrumb schema matching visible facts

## Comparison-page structure benchmark

For “A vs B vs C” travel decisions, require:

- 40–60 word decision-first answer
- Real HTML comparison table
- Distances, realistic drive times, landscape, dune scale, minimum trip length, camp style, current price, best months, best-for, and avoid-if
- Honest downside section for each option
- Decision blocks by trip length and traveller type
- Named author with real credentials and visible updated date
- FAQs and direct product links
- Article + FAQPage + BreadcrumbList schema

## Marketplace benchmark protocol

When comparing an operator against GetYourGuide, Viator, Tripadvisor, TourRadar, or similar marketplaces, audit the **buying contract**, not just titles and headline prices.

### Marketplace roles

Separate findings by role before synthesizing:

- **Activity marketplaces:** short experiences and day trips; pickup, duration, inclusions, flexibility, urgency badges, and low “from” prices dominate.
- **Review/discovery layers:** review volume, recency, traveler photos, ranking, comparison, and product-level policy visibility dominate.
- **Multi-day marketplaces:** day-by-day routing, accommodation, meals, room type, departure status, operator profile, payment protection, and cancellation bands dominate.

### Buying-contract fields

Capture for each representative product:

1. Pickup boundary, access limitations, meeting-point fallback, start/return window
2. Total duration and realistic driving/wheel time
3. Shared/private status, group cap, vehicle type, child-seat availability
4. Driver, driver-guide, or licensed guide role; guaranteed/request-only languages
5. Inclusions, exclusions, optional local costs, and cash-needed guidance
6. Difficulty, accessibility, heat/weather, motion-sickness, age/height/licence, PPE and insurance notes
7. Confirmation mechanism, deposit/balance, governing currency, accepted payment methods
8. Cancellation cutoff **and timezone**, no-show/weather/operator cancellation rules, refund timing
9. Overall rating/count, recency, verified status, traveler context, subratings, photos, summaries, replies, and product-versus-operator separation

### Pricing capture rules

- Treat every observed price as a dated snapshot, not a recommended rate.
- Preserve the displayed currency; never silently convert a localized price.
- Record crossed-out/promotional price, “from” qualifier, date, per-person/per-group denominator, group-size dependence, and shared/private tier.
- Do not compare a high-ticket private/luxury multi-day product directly with a commodity shared departure without explaining the service differences.
- Recommend a tier architecture (for example Shared Essential / Small Group Comfort / Private Flexible) only as a packaging pattern; do not invent prices.

### Complaint-to-opportunity translation

Use customer complaints as product requirements:

| Complaint signal | Operating/product response |
|---|---|
| Fixed or overpriced lunch stop | Publish choice, expected price, or lunch-included tier |
| Compulsory-feeling shop/cooperative | Label the stop, allow opt-out where practical, or create a no-compulsory-shopping product |
| Late/ambiguous pickup | Evening-before confirmation, map pin/photo, named driver, delay escalation |
| Long/cramped drive | Daily wheel-time, break cadence, vehicle/seat cap, comfort tier |
| Driver sold as guide | State the role and credentials exactly |
| Hidden boat/guide/entry/activity fees | Line-item included/optional matrix and cash-needed note |
| Camp/accommodation mismatch | Name property or “equivalent” standard; bathroom, bedding, heat and room type |
| Cancellation/refund dispute | Timestamped local-time cutoff, written receipt/voucher, one accountable owner |
| Agafay mistaken for Sahara dunes | Say “stone desert” prominently; use truthful comparison photos and copy |

Phrase complaint findings as sampled signals unless multiple attributable sources establish a broader pattern. App reviews and forums can reveal failure modes but do not prove frequency.

### Opportunity and content deliverable

Prioritize recommendations in this order:

1. Conversion/trust blockers (dead routes, unclear policy, checkout/pickup ambiguity)
2. Differentiated inventory (direct/no-shopping, comfort small group, one-way routes, accommodation tiers)
3. Accessibility/niche variants (family, senior, solo/women, diet, language)
4. Content mapped to buyer friction and a commercial action

If the user asks for “20 content ideas and product gaps,” provide exactly 20 numbered entries total unless they specify 20 of each. Each entry should include type, buyer/search intent, and the product or conversion action it supports. Add a 30/60/90-day plan when recommendations span technical repair, operations, inventory, and publishing.

## Pricing drift check

Search the entire site surface for every repeated price, rating, review count, duration, distance, deposit, and cancellation term. Compare homepage cards, money pages, guides, schema, `llms.txt`, sitemap metadata, translated pages, and search snippets.

Flag:

- “From” prices available only to unusually large groups without that qualifier near the headline
- Duplicate products with different prices but unclear service differences
- “Shared” offers whose inclusions say private vehicle, or vice versa
- Guide prices that differ from current product prices
- Deposit/balance timing that differs between homepage, policy page, and `llms.txt`

Recommend one structured product data source feeding all visible copy and schema.

## Trust handling

Never repeat operator-published review counts, licences, insurance, awards, or “verified” labels as independently verified facts. Preserve honest real ratings even when lower than a competitor; do not recommend inflation. Strengthen trust with source links, legal identity, registration/licence evidence where applicable, map/address, team credentials, vehicle/camp standards, and policy pages.

## Deliverable shape

Default order: use judgment on order and depth. The evidence labels (verified / claim / historical / assumption) are strict.

- Evidence rules and access date
- Executive finding
- Category scorecard
- Critical blockers first
- Focus-page teardown(s)
- Verified facts vs claims vs assumptions throughout
- Reusable mechanisms, not copied prose
- Prioritized P0/P1/P2 plan
- Exact URL ledger and caveats

### Fixed-dimension multi-competitor matrix

Strict structure whenever the user supplies the dimension list.

When the user supplies an exact list of dimensions:

1. Preserve one numbered row per requested dimension. Split a very wide matrix into themed tables, but keep continuous numbering.
2. Keep cells compact: `V — finding [S1]` or `U — not verified [S2]`.
3. Define **V** as observed on a live first-party page/response or clearly attributable third-party source. Define **U** as not found, blocked, inaccessible, ambiguous, or not independently corroborated.
4. A live first-party statement verifies only that the claim is published. Write `V — site claims licensed`, not “licensed” as an independently established fact.
5. Put short source IDs in cells and full exact URLs in an evidence register. Include the access date.
6. Run a deterministic completeness check: exact dimension count, all source IDs defined, no orphaned references, date present, and URL register present.

## Collection and attribution pitfalls

### Bot challenges
If direct requests hit CAPTCHA/WAF protection but a live extractor can read the content, use the extraction for content dimensions but mark schema, initial-HTML, headers, and performance **U** unless directly observed. Record the challenge as a collection limitation, not a permanent site defect.

### Conditional spam or cloaking signals
If the same exact URL serves legitimate content to one client and unrelated spam to another, preserve both observations. Label the discrepancy verified but leave root cause open: possible compromise, cloaking, cache poisoning, or conditional delivery. Never cite only the clean response; recommend urgent server/CDN/security investigation.

### Review-name collisions
Tour companies often have nearly identical names. Require a matching domain, address, phone, or official outbound link before assigning third-party review counts or complaints. Otherwise mark attribution **U**. “No complaint found” means only that no clearly attributable complaint appeared in the sample; it is not proof of no complaints.

### Performance wording
Raw HTTP elapsed time and HTML bytes are directional probe measurements, not mobile UX, Lighthouse, or Core Web Vitals. Say so explicitly and do not rank bot-blocked sites.

