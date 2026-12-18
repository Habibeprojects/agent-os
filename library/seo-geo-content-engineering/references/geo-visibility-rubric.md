# GEO Visibility Rubric — Adapted Reference

## Contents
- Purpose
- Six audit dimensions
- Page-level citability checks
- Multi-model query log
- Source-map tiers
- Business-type routing
  - Local business
  - SaaS or software
  - E-commerce
  - Publisher or education
  - Agency
- Client report structure
- Required caveats

## Purpose

Use this rubric as an advisory readiness framework for AI-search visibility. It helps prioritize work; it does not predict rankings, citations, traffic or revenue.

## Six audit dimensions

| Dimension | What to inspect | Evidence examples |
|---|---|---|
| AI citability | Direct answers, self-contained sections, clear headings, facts, source attribution | URL, page section, query run, cited/not cited |
| Entity and brand clarity | Consistent name, type, location, people, products, services and sameAs links | Official page, public profile, schema, source date |
| Content experience and trust | First-hand experience, author identity, methodology, sources, update dates, limitations | Byline, bio, case evidence, official references |
| Technical delivery | Initial HTML, crawlability, robots, sitemap, canonicals, mobile and response status | Curl output, rendered/initial comparison, headers |
| Structured data | Valid JSON-LD matching visible facts and page purpose | Validator output, raw HTML, visible-copy comparison |
| Platform/context fit | How the same query behaves across models, locations, languages and account contexts | Repeated dated query log and cited-source map |

Suggested weighting for internal prioritization only:

```text
citability 25%
entity/brand 20%
content/trust 20%
technical 15%
structured data 10%
platform/context fit 10%
```

Always show the sub-scores and evidence. Never present the composite as a probability of being cited.

## Page-level citability checks

For each substantive section, check:

- Does the opening answer the section's question directly?
- Is the section understandable without relying on a previous paragraph?
- Are important entities named explicitly?
- Are facts, dates, prices and measurements attributed or qualified?
- Is the heading descriptive and aligned with real user questions?
- Are paragraphs skimmable and sentences reasonably concise?
- Does the section provide original information, first-hand experience or a useful comparison?
- Are claims current and internally consistent with schema and other pages?

Do not enforce a universal word count. Short answers can be strong; longer sections need structure and information gain.

## Multi-model query log

Use a stable query set rather than changing prompts after every run.

Recommended fields:

```text
run_id
accessed_at
model/platform
country/language
account_context
query_cluster
query
intent
brand_mentioned
url_cited
position_or_order
competitors_cited
other_sources_cited
sentiment
response_format
notes
next_action
```

Run the same baseline periodically. Treat persona/context tests as experiments, not as a representation of all users. Do not create fake accounts, seed inboxes or manipulate personal profiles.

## Source-map tiers

Classify observed sources by repeated appearance in the same query set:

- Repeatedly shown: investigate why it is trusted and pursue legitimate inclusion only.
- Sometimes shown: useful secondary source opportunity.
- Once shown: weak signal; monitor rather than over-invest.
- Not shown: do not assume it is a viable target.

A source appearing repeatedly does not mean paid placement or content insertion is appropriate. Prefer original contributions, transparent sponsorships, legitimate PR, partner resources and genuinely useful editorial content.

## Business-type routing

### Local business

Prioritize LocalBusiness/entity consistency, Google Business Profile, service/location pages, reviews, phone/address accuracy, FAQs, first-party proof and conversion paths.

### SaaS or software

Prioritize product facts, pricing accuracy, use cases, comparison pages, API/documentation content, SoftwareApplication schema and customer proof.

### E-commerce

Prioritize product facts, availability disclaimers, Product schema, reviews, category structure, shipping/returns and merchant trust.

### Publisher or education

Prioritize author identity, editorial standards, sources, dates, original research, curriculum/subject structure and clear citations.

### Agency

Prioritize service/entity clarity, real case studies, client proof with permission, sector pages, local signals and enquiry conversion.

## Client report structure

Default structure: use judgment on order and depth; the caveats in the next section are strict.

1. Scope and access date
2. Executive summary: what works, what is weak, what matters first
3. Evidence ledger with URL/source/date
4. Advisory dimension scores with methodology
5. AI query baseline and source map
6. Technical/indexation findings
7. Entity/brand findings
8. Content/citability findings
9. Schema findings
10. Prioritized 30-day action plan
11. Measurement and re-audit plan
12. Unknowns, limitations and items requiring client approval

Never sell the score alone. The deliverable is evidence, prioritized action, implementation and measured change.

## Required caveats

- AI responses vary by model, date, location, language and context.
- A citation is not proof of traffic, conversion or revenue.
- Correlation studies do not prove that a platform signal causes citations.
- `llms.txt` is optional and experimental; do not promise a citation lift.
- Search snippets and third-party claims require source-date and currentness checks.
- All commercial, review, pricing, license and performance claims require verification before publication.
