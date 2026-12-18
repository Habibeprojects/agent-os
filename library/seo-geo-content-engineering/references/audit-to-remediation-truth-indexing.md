# Audit-to-Remediation: Truth, Localization, and Static Route Integrity

## Contents
- 1. Work in vertical, verifiable repair slices
- 2. Centralize facts, but only facts that are safe to publish
  - Reviews
- 3. Separate products before normalizing prices
- 4. Reconcile booking policies as a written contract
- 5. Preserve localized UX without making false indexation claims
  - Why the separate manifest matters
- 6. Upgrade shared renderers, not dozens of pages
- 7. Generated-site acceptance checks
  - 7a. Post-fix verification recipe: re-grep `dist/` for every audit item
  - 7b. Three places entity claims hide — search all of them
  - 7c. i18n double-namespace collision (`footer.eyebrow` in two bundles)

Use this reference when converting a large SEO/GEO audit into code changes for a data-driven SPA or static-prerendered site.

## 1. Work in vertical, verifiable repair slices

Do not write every regression test, patch every subsystem, and postpone compilation until the end. Large audit remediations can leave a broad unverified working tree and consume the session/tool budget before GREEN.

Use this sequence for each repair class:

1. Add one focused failing contract.
2. Run it and confirm the expected failure.
3. Implement the smallest shared-source fix.
4. Run the focused test.
5. Run TypeScript or the narrow parser/build check affected by that slice.
6. Check repository status/diff before moving on.

Recommended slices:

1. entity/NAP/schema truth;
2. product and policy consistency;
3. localization/indexation policy;
4. shared tour/article GEO templates;
5. internal-link integrity;
6. performance/code splitting;
7. full generated-site verification.

This is TDD as vertical tracer bullets, not a horizontal pile of tests followed by a horizontal pile of edits.

## 2. Centralize facts, but only facts that are safe to publish

Create one business-facts module for stable values such as canonical name, site URL, public phone, email, canonical address, and official profile URL. Reuse it in visible contact UI, organization schema, booking links, and policy pages.

For facts that are not confirmed by a primary source or owner evidence:

- do not choose between conflicting coordinates, hours, founding dates, rating totals, licences, insurance, fleet ownership, or response-time claims;
- omit the structured-data property;
- remove guaranteed wording from visible content;
- replace it with an explicit verification step such as “confirm provider and coverage details in writing before booking.”

Never convert “unknown” into a softer-sounding invented claim.

### Reviews

Do not emit `Review` or `AggregateRating` schema from curated fallback testimonials, copied snippets, or stale hardcoded totals. If a live primary-source feed is available, render its current data and link to the source. If it fails, show a neutral “read current reviews” link rather than fabricated fallback cards.

## 3. Separate products before normalizing prices

When several routes describe what appears to be the same product at conflicting prices, first determine whether the routes are actually separate offers.

A safe product contract records:

- shared versus private;
- per-person versus per-group price basis;
- room/tent/camp tier;
- minimum group size;
- inclusions and exclusions;
- optional route supplements;
- payment/deposit basis.

Example resolution:

- budget shared product: explicit per-person tiers such as Normal/Standard/Luxury;
- private product: a written group quote based on dates, group size, vehicle, rooms, and camp tier.

For quote-only products, omit numeric `Offer.price` schema. Do not publish `0`, an empty `PriceSpecification`, or a guessed “from” price.

Update every dependent surface: product data, FAQs, comparison tables, home summaries, `llms.txt`, schema, and translated locale JSON.

## 4. Reconcile booking policies as a written contract

A site must not simultaneously promise “no deposit,” “30% deposit,” and “small deposit.” If operations vary by booking type, encode that conditional truth:

- standard tours are paid on the tour day when no advance supplier commitment is needed;
- a deposit may be required for accommodation or another advance supplier cost;
- amount, refund terms, payment method, and balance timing are confirmed in writing before payment;
- cancellation windows and exceptions must match Terms, FAQ, booking UI, and `llms.txt`.

Avoid unsupported universal guarantees such as “free cancellation” unless the policy really covers every displayed product.

## 5. Preserve localized UX without making false indexation claims

Hreflang means the routes are genuine equivalents. If FR/ES pages still contain substantial English copy, do not expose them as indexable equivalents merely because the route exists.

A safe staged migration:

1. Keep localized routes available and prerendered for visitors.
2. Mark incomplete localized routes `noindex,follow` with self-canonical URLs.
3. Remove them from the indexable XML sitemap.
4. Do not emit hreflang alternates to them.
5. Keep all visitor routes in a separate prerender-route manifest.
6. Re-enable indexation and reciprocal hreflang only after body copy, navigation, metadata, legal text, author/source labels, and structured-data language are genuinely localized and reviewed.

### Why the separate manifest matters

If prerendering derives routes only from `sitemap.xml`, removing noindex locales from the sitemap can accidentally stop generating their static artifacts. Use two contracts:

- `sitemap.xml`: indexable canonical routes only;
- `prerender-routes.json` (or equivalent): every visitor route that must exist as static HTML.

Build verification must check both sets and preserve genuine unknown-route HTTP 404 behavior.

## 6. Upgrade shared renderers, not dozens of pages

For data-driven sites, add capabilities once in the shared template:

- tour Quick Answer;
- visible facts/price-basis table;
- policy summary from centralized booking facts;
- article source registry and visible source section;
- `Article.citation` URLs;
- visible author and updated date;
- metadata compaction helper;
- no review schema without primary evidence.

A source registry can map article slug to named sources with publisher, URL, and a short statement of what each source supports. Citations should be relevant; two generic links repeated everywhere do not prove every numerical claim.

## 7. Generated-site acceptance checks

After each slice’s focused checks, the final build must prove:

- every prerender-manifest route has a static artifact;
- every sitemap route is indexable, canonical, and returns 200;
- incomplete locale artifacts contain `noindex,follow` and no hreflang promise;
- deliberately unknown routes return a real 404 on production-like static hosting;
- all internal route links resolve against the prerender manifest;
- every tour has a Quick Answer and factual table;
- every article has visible source links, author/date signals, and citation schema;
- quote-only products have no numeric offer;
- no stale rating/review/founding/licence/insurance/response-time claim remains in generated HTML;
- titles/descriptions stay within project-defined limits without broken word truncation;
- the largest initial JavaScript chunk stays under the project budget;
- schema parses and duplicate entity graphs are absent;
- typecheck, targeted regression tests, build, static-host test, and diff whitespace check pass.

Do not report completion from source edits alone. If the full build has not run, state that the working tree is incomplete and not ready to deploy.

### 7a. Post-fix verification recipe: re-grep `dist/` for every audit item

After any reported "fix" (your own edit, a partner agent's push, or a sub-task completion), do not trust the claim until you rebuild and grep the *generated* HTML. The most common false-positive failure modes:

| Audit item | Verification grep (run after `npm run build`) |
|---|---|
| Masked phone removed | `grep -ro '+212\*\*\*\*[0-9]\{4\}' dist/ --include='*.html'` → expect 0 |
| i18n keys not leaked as literals | `grep -roE 'nav\.(about\|blog\|tours\|excursions\|activities\|packages\|transfers\|contact\|reviews)' dist/ --include='*.html'` → 0; same pattern for `footer\.` and any other namespace prefix you touched |
| Conflicting address / "medina" / "family-run" gone | `grep -roEi 'palmeraie . 31 rue\|medina\|family.run' dist/ --include='*.html'` → 0 (allow tour-name "Palmeraie — Quad & Camel" by scoping to footer/main only) |
| Hard-coded hours gone | `grep -roE 'Lun.Dom\|Mon.Fri\|08:00 . 22:00' dist/ --include='*.html'` → 0 |
| Bare language-prefix hrefs fixed | `grep -roE 'href="/(fr|es)"[^a-z]' dist/ --include='*.html'` → 0 |
| Schema no longer emits AggregateRating/Review | `grep -roE 'AggregateRating\|"@type":\s*"Review"' dist/ --include='*.html'` → 0 |
| Unsourced rating numbers gone | `grep -roE '[0-9]\.[0-9].*[0-9]{2,}.*reviews\|/5\b' dist/ --include='*.html'` → review each match |

Always re-run the full build (`python generate_sitemap.py && vite build && node prerender.mjs && node verify-seo-build.mjs`) and the four regression scripts (`test:seo`, `test:production`, `test-content-contract`, `test-internal-links`) before declaring an audit cycle complete. A green source tree and a stale `dist/` count as not verified.

### 7b. Three places entity claims hide — search all of them

When scrubbing a conflicting claim (e.g. "family-run travel agency in Marrakech medina"), grep three places, not one:

1. The localized JSON resources — `home_en.json`, `home_es.json`, `home_fr.json`, `site_chrome_*_*.json`.
2. The inline `defaultValue:` arguments inside `t(..., { defaultValue: "..." })` in every TSX component. These render as English fallbacks whenever i18n key resolution misses.
3. The hard-coded JSX copy in shared components (`AboutSection.tsx`, `Footer.tsx`, `ContactSection.tsx`).

A fix that removes the claim from the translated JSON but leaves it as an English `defaultValue` re-introduces it on every language. The audit grep must be by exact phrase, not by key name.

### 7c. i18n double-namespace collision (`footer.eyebrow` in two bundles)

When a Footer/Header reads `t("footer.eyebrow")` and the same key exists in two separate resource bundles (e.g. `src/i18n.ts` inline EN definitions and `site_chrome_*.json` external JSON), the bundle loaded last wins. Some pages only load one bundle, so the keys from the other don't resolve → raw `footer.eyebrow` strings render in HTML.

Fix:
- Consolidate to one namespace. Move all Footer/Header keys into the JSON files and let `src/i18n.ts` only load them.
- Or fail-closed in the component: read the key from a typed constant with a default literal, not from `t()`.
- Always re-grep after the fix: `grep -roE '(footer|nav)\.[a-zA-Z]+' dist/ --include='*.html'` should return zero hits across all generated HTML.
