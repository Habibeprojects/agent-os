# Full-build SEO/GEO integrity audit

## Contents
- 1. Audit generated artifacts, not only source
- 2. Test language substance, not hreflang mechanics
- 3. Scope citation detection to article content
- 4. Detect author/date markup without brittle text-node matching
- 5. Audit entity consistency after JSON syntax passes
- 6. Reconcile commercial facts across surfaces
- 7. Treat reviews and E-E-A-T claims as evidence work
- 8. Report without false precision

Use this reference after a prerendered or SSR site passes basic route, canonical, hreflang and JSON-LD syntax checks. It catches semantic failures that green technical tests miss.

## 1. Audit generated artifacts, not only source

Parse every sitemap URL from the final build directory and resolve it to the static file the production host will serve. For each artifact collect:

- title, description and H1
- canonical and all hreflang values
- `<html lang>`
- server-visible main/body word count
- JSON-LD parse errors and schema types
- image alt coverage
- internal links and whether they resolve to a sitemap route
- answer boxes, FAQ, tables, author and dates

Keep live status checks separate from local artifact readiness. A strong local build is not proof that the deployment is live.

## 2. Test language substance, not hreflang mechanics

A page can have correct `/fr/` or `/es/` URLs, `lang`, canonical and reciprocal hreflang while still serving English content.

For each base route family:

1. Extract text from `<main>` (fall back to `<body>`).
2. Remove scripts, styles, SVG and repeated whitespace.
3. Compare EN↔FR and EN↔ES using exact hashes and a similarity metric such as `difflib.SequenceMatcher`.
4. Flag near-identical localized content, then manually inspect representative pages.
5. Compare localized title, description, H1, FAQ, itinerary, policy and schema text—not only navigation labels.

If a translation is not ready, recommend either completing it or temporarily removing that locale URL from sitemap/hreflang and applying noindex. Do not advertise language parity that does not exist.

## 3. Scope citation detection to article content

Do not count links from headers, footers, social icons, maps, WhatsApp or inherited site chrome as article sources.

- Search inside `<article>` or the content section that renders the post body.
- Exclude the site's own domain, social networks, maps, booking/contact links and navigation.
- Require the source link to support a nearby factual claim or appear in a visible Sources section.
- Manually inspect examples before reporting a site-wide citation percentage.

A repeated Google Maps footer link is not an article-specific citation.

## 4. Detect author/date markup without brittle text-node matching

Visible bylines often split `By` and the author name across nested elements. `BeautifulSoup.find(string=regex)` can undercount them.

- Search normalized visible text from the article/header container.
- Independently require Person schema with a name.
- Check visible publication/update dates and schema `datePublished`/`dateModified` separately.
- Manually inspect outliers, especially standalone pages that bypass the shared article renderer.

## 5. Audit entity consistency after JSON syntax passes

Valid JSON-LD can still publish contradictory facts. Flatten every JSON-LD graph and collect distinct values for:

- business `name` and `@id`
- telephone and email
- address fields
- latitude/longitude
- opening hours
- founding date
- aggregate rating/review count
- accepted payments/currencies

Compare these with visible Contact/About/Footer copy, Google Business Profile facts, `llms.txt`, robots/sitemap host and legal pages. Report each distinct variant; do not guess which one is authoritative.

## 6. Reconcile commercial facts across surfaces

Create a fact matrix for prices, deposit, cancellation, rating, reviews, duration, inclusions and operating claims. Search:

- canonical product data
- article/comparison content
- FAQ answers
- legal terms and cancellation pages
- JSON-LD Offer/AggregateRating nodes
- `llms.txt`
- localized files
- visible homepage cards

Contradictions are both conversion and GEO failures because search/AI systems can quote different answers from the same domain. Recommend one shared facts source where practical.

## 7. Treat reviews and E-E-A-T claims as evidence work

Named testimonials, licences, insurance, owned fleet, years of experience and response-time promises are site claims until independently verified.

- Require stable source URLs or documentary evidence.
- Preserve exact review wording and access date.
- Remove or qualify unsupported claims rather than polishing them.
- Check chronology mathematically: a founding year and “over N years” claim must agree or clearly distinguish earlier personal experience from company age.

## 8. Report without false precision

Prefer a readiness matrix and severity-ranked evidence over an arbitrary overall score. Separate:

1. verified local artifact state
2. verified live production state
3. site claims
4. unverified facts

Include raw audit data as a support artifact when possible, but manually validate detector assumptions before publishing counts.
