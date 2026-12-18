<!-- split by agent-os os.py split-skill -->
_Part of the skill: paths here are relative to the skill folder (one level up)._

## Operating Principles

## Contents
- Sales fit over lead volume
- Phase 1 — Inspect the source
- Phase 2 — Define the niche
- Phase 3 — Clean and qualify
- Phase 4 — Group brand locations
- Phase 5 — Website and domain investigation
- Phase 6 — Owner and decision-maker research
- Phase 7 — Social and contact enrichment
- Phase 8 — Correct source data
- Phase 9 — Lead scoring
- Phase 10 — Match offer to problem
- Phase 11 — Pricing guidance
- Phase 12 — Sales scripts
- Phase 13 — Spreadsheet structure
- Phase 14 — Google Drive
- Phase 15 — No-website enrichment
- Phase 16 — Evidence honesty
- Phase 17 — Medical and regulated niches
- Phase 18 — Security findings
- Phase 19 — Final quality control


### Sales fit over lead volume

Prefer:

- independent/local businesses;
- reachable decision makers;
- strong review demand;
- visible revenue potential;
- clear digital gaps;
- direct phone/address/contact;
- recurring-revenue business models;
- businesses where improvements can be tied to bookings, sales, occupancy, appointments or leads.

Deprioritize:

- permanently closed businesses;
- exact duplicates;
- irrelevant categories;
- weak generic listings;
- records with no useful contact or business signal;
- large chains where local staff cannot control marketing;
- buildings or properties unless a real operating business is verified.

Never silently delete uncertain rows. Put them in `Removed / Low Priority` with a reason.

## End-to-End Workflow

### Phase 1 — Inspect the source

Read the entire CSV or spreadsheet. Identify available fields such as:

- title
- category
- rating
- review count
- phone
- address
- neighborhood
- Google Maps URL
- Maps rank
- website
- closed status
- place ID
- social links

Calculate:

- source rows;
- category distribution;
- website coverage;
- social-only coverage;
- review distribution;
- duplicates;
- closed records;
- niche contamination.

Do not assume the scrape keyword means every row is relevant.

### Phase 2 — Define the niche

Create niche-specific families and adapt scoring, offers, scripts and content to the niche.

Examples:

- Spa: hammam, massage/wellness, beauty/spa, medical aesthetics, hotel/riad spa
- Dentist: general practice, multi-service clinic, orthodontics, implants/prosthodontics, emergency, aesthetic dentistry
- Barber: local, premium, private/mobile, unisex hair/beauty, products/supply
- Coworking: flexible workspace, business center/domiciliation, business hub, hospitality/investment coworking
- Argan/artisan: natural cosmetics, manufacturer/wholesale/private label, artisan/souvenir/design, cooperative, herbalist/spices, perfume/scent

### Phase 3 — Clean and qualify

For each row:

1. detect closed businesses;
2. remove exact duplicate place IDs;
3. remove irrelevant categories;
4. detect obvious chains;
5. identify weak generic listings;
6. check direct contact availability;
7. classify business family;
8. classify website status;
9. assign Qualified or Removed / Low Priority.

Website classes:

- No owned website found
- Social profile only
- Third-party booking/directory only
- Hosted store/platform only
- Owned domain listed
- Owned domain discovered during research
- Wrong website / unrelated domain
- Expired / broken domain
- Search-indexed but direct check inconclusive

Important: a blank Maps website field does not prove there is no website. Use:

> No owned website found in the current dataset/research pass.

until verified.

### Phase 4 — Group brand locations

Do not build multiple demos for one company. Group likely duplicates by:

1. exact phone;
2. owned domain;
3. strong normalized brand-name match.

Choose one primary account. Move secondary locations into `Additional Locations / Brand Locations` and track whether a second visit is worthwhile. For multi-location brands, target the central decision maker.

### Phase 5 — Website and domain investigation

Prioritize deep checks for high-priority leads, suspicious domains, high-review businesses, broken/expired sites, no-site businesses with strong demand, contradictory domains and marketplace-only businesses.

Check technical/trust signals:

- DNS/SSL;
- canonical domain;
- duplicate domains;
- staging sites;
- wrong/expired domains;
- broken links;
- crawlability;
- bot protection;
- visible malware or spam;
- template leftovers;
- placeholders;
- wrong contact details.

Check conversion:

- CTA;
- WhatsApp;
- booking;
- phone;
- quote forms;
- pricing;
- service pages;
- location pages;
- trust proof;
- reviews;
- team/owner profiles;
- mobile UX;
- analytics.

Check SEO/GEO:

- crawlable money pages;
- local intent;
- multilingual pages;
- schema;
- entity consistency;
- Google Business connection;
- FAQs;
- internal links;
- freshness;
- structured service facts;
- AI-search readability.

High-value findings may include placeholder text, default content, stock testimonials, wrong currencies, old dates, duplicate contact details, unrelated pages, spam injections, wrong Maps domains, development labels and domain/email mismatches.

Never perform penetration testing. Inspect only publicly accessible content unless explicit authorization exists.

### Phase 6 — Owner and decision-maker research

Use only public business/professional sources:

- official website;
- About/legal pages;
- public company records;
- reputable business directories;
- LinkedIn;
- Instagram;
- Facebook;
- press interviews;
- public announcements;
- event listings;
- professional directories;
- Google search;
- exact phone/address/domain searches.

Search French, English and Arabic variants when useful:

- `[business] owner`
- `[business] founder`
- `[business] directeur`
- `[business] gérant`
- `[business] dirigeant`
- `[business] LinkedIn`
- `[business] Instagram`
- `[business] Marrakech`
- phone number
- exact address
- domain
- legal company name

Never call someone the owner without evidence.

Confidence levels:

- **High:** a source says founder, owner, proprietor, gérant, CEO, director or legal representative.
- **Medium:** strong operational evidence or repeated reliable signals, but legal ownership is not confirmed.
- **Low:** employee, historical employee, web administrator, salesperson or brand-associated person without ownership proof.
- **Business verified:** company verified but no free public person name found.
- **Not found:** no reliable person found.

Never invent a surname or convert an employee, tenant, practitioner, receptionist or reviewer into an owner.

### Phase 7 — Social and contact enrichment

For priority leads, track separately:

- Owner / Decision Maker
- Role
- Confidence
- LinkedIn
- Instagram
- Facebook
- Email
- Phone
- Website
- Public Source
- Useful Public Information
- Recommended Route Action

Use only public business/professional information. Do not store sensitive personal information, private-account data, personal addresses, family details, passwords or credentials.

### Phase 8 — Correct source data

Research often disproves a Maps export. Update website class, discovered site, domain status, owner/manager, score and classification when evidence changes. Distinguish buildings from operating businesses and flag stale phone numbers.

The CRM should become more accurate than the source CSV.

### Phase 9 — Lead scoring

Score directionally using:

- niche fit;
- website gap;
- reviews;
- rating;
- Maps visibility;
- direct contact;
- recurring revenue potential;
- booking/lead-generation opportunity;
- content opportunity;
- multi-location potential;
- B2B potential;
- decision-maker accessibility.

Priorities:

- A+ — strongest sales opportunity
- A — high priority
- B — visit after A
- C — weak/opportunistic

A score ranks sales fit. It does not predict willingness to buy.

### Phase 10 — Match offer to problem

No website:

- website;
- booking/lead funnel;
- Google Business;
- SEO/GEO;
- analytics;
- content/SMM.

Good website:

- CRO;
- SEO/GEO;
- Google Business;
- reputation;
- content;
- conversion tracking;
- automation.

Broken or hacked-looking site:

- authorization first;
- evidence capture;
- backup;
- incident audit;
- cleanup;
- Search Console recovery;
- hardening;
- monitoring.

Marketplace-only:

- owned website;
- direct booking/ordering;
- first-party customer capture;
- marketplace-to-direct strategy.

Multi-location:

- location pages;
- Google Business structure;
- centralized analytics;
- brand/entity SEO;
- multi-location content.

B2B/wholesale:

- quote funnels;
- buyer landing pages;
- CRM;
- export SEO;
- case studies;
- certification library;
- outreach assets.

Recurring-service businesses:

- memberships;
- review workflows;
- reminders;
- loyalty;
- lead CRM;
- conversion reporting.

Do not pitch a website by default. Sell the business outcome and the smallest useful scope.

### Phase 11 — Pricing guidance

Use editable guidance, never guarantees. Verify current market conditions and scope before quoting.

Example Marrakech ranges:

- Website/rebuild: 7,000–18,000 MAD
- Emergency recovery: 8,000–22,000 MAD
- Paid audit/sprint: 1,000–3,500 MAD
- Starter monthly: 2,000–3,500 MAD/month
- Growth retainer: 3,500–6,000 MAD/month
- Premium/full growth: 6,000–10,000+ MAD/month

B2B, export and complex clinics may justify higher pricing. When price is challenged, reduce scope before discounting.

### Phase 12 — Sales scripts

Create:

- opener;
- no-website pitch;
- working-website pitch;
- trust/security pitch;
- owner request;
- monthly retainer pitch;
- price objection response;
- follow-up message;
- niche-specific second offer.

Default Marrakech field language can be Moroccan Darija with useful French/English business terms. Sell bookings, direct sales, appointments, memberships, repeat clients, quotes and occupancy. Do not guarantee rankings or revenue.

### Phase 13 — Spreadsheet structure

Minimum sheets:

1. Dashboard
2. Priority Sales Leads
3. All Qualified
4. Additional / Brand Locations
5. Website Audit
6. Owner Manager Research
7. Removed Low Priority
8. Offers Pricing
9. Niche Content / SMM System
10. SEO GEO AI Checklist
11. Sales Scripts
12. 90 Day Delivery
13. Research Method

Recommended Priority Sales Leads columns:

- Rank
- Business
- Family
- Category
- Priority
- Lead Score
- Rating
- Reviews
- Maps Rank
- Locations
- Website Class
- Domain Status
- Audit Coverage
- Small Website Audit
- Best Offer
- Setup Range
- Monthly Range
- Content Pillars
- Owner / Decision Maker
- Role
- Confidence
- Useful Public Info
- Phone
- Address
- Google Maps
- Website
- Research Sources
- Visit Status
- Deal Stage
- Next Follow-up
- Proposed Setup MAD
- Proposed Monthly MAD
- Notes

Suggested Visit Status:

- Not contacted
- Called
- Visited
- Owner met
- Manager met
- Follow-up booked
- Proposal sent
- Won
- Lost

Suggested Deal Stage:

- Prospect
- Qualified
- Discovery
- Paid audit
- Demo
- Proposal
- Negotiation
- Won
- Lost

### Phase 14 — Google Drive

When requested:

1. create the local spreadsheet;
2. verify formulas and visual quality;
3. import as a native Google Sheet;
4. use Africa/Casablanca timezone when relevant;
5. move into a dedicated niche folder;
6. preserve the original CSV;
7. optionally upload a dashboard preview;
8. verify every expected tab after conversion;
9. verify the file in the target folder.

Never claim upload success until verified.

### Phase 15 — No-website enrichment

For every `No owned website found` priority account, research:

- owner/founder/director;
- LinkedIn;
- Instagram;
- Facebook;
- email;
- legal entity;
- missed domain;
- company status;
- operating-business status;
- stale-phone risk;
- building-versus-operator distinction.

Create a `No-Site Deep Research` sheet with:

- Rank
- Business
- Original Status
- Research Outcome
- Discovered Website
- Website Verification
- Owner / Decision Maker
- Role
- Confidence
- LinkedIn
- Instagram
- Facebook
- Email
- Phone
- Useful Public Information
- Recommended Sales / Route Action
- Public Research Sources
- Verification Date

Report exact counts: targets, high-confidence decision makers, named contacts, social profiles, emails, discovered websites, dissolved/misclassified/stale leads and real no-site leads remaining.

### Phase 16 — Evidence honesty

Use these labels:

- **Verified fact:** supported by a current public source.
- **Strong inference:** likely based on several consistent signals.
- **Weak clue:** useful for internal sales research but unsafe to present as fact.
- **Marketing claim:** published by the business but not independently proven.
- **Not verified:** unknown; do not fill the gap with assumptions.

### Phase 17 — Medical and regulated niches

For dentists, clinics and healthcare:

- do not diagnose;
- do not promise treatment results;
- do not fabricate reviews;
- do not expose patient information;
- do not put health details in ordinary marketing spreadsheets;
- flag risky medical claims;
- require clinician review for medical content;
- verify Moroccan privacy/CNDP obligations before health-data automation.

Sell trust, appointments, accessibility, education, reputation and discoverability—not medical outcomes.

### Phase 18 — Security findings

For gambling/pharma/software-crack spam, injected pages, expired domains, wrong domains or copied content:

- do not alter anything;
- record public evidence;
- obtain authorization;
- recommend backup and incident audit;
- offer cleanup, hardening, Search Console recovery and monitoring only within authorized scope.

### Phase 19 — Final quality control

Verify:

- source count;
- qualified count;
- removed count;
- A+/A count;
- no-site count;
- owner-research count;
- deep-audit count;
- duplicate groups;
- formulas;
- dropdowns;
- formatting;
- charts;
- Drive import;
- target folder;
- native Sheet conversion;
- final links.

Check for spreadsheet errors such as `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?` and `#N/A`.
