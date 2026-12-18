---
name: seo-geo-content-engineering
description: "Runs evidence-based SEO audits, Generative Engine Optimization (GEO) for ChatGPT/Perplexity/AI Overviews, blog content architecture, schema.org markup, and sitemap and robots.txt strategy, then applies the fixes and re-verifies them against the generated site. Use when the user asks for an SEO audit, wants AI-search citation, is building a blog/content system, has a SPA/SSR content problem, asks about schema.org/JSON-LD, sitemap.xml, robots.txt, canonical URLs, hreflang, llms.txt or AI crawlers, mentions NAP consistency for local SEO, wants competitor content research, or wants audit findings turned into code fixes."
version: 1.3.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [seo, geo, content, schema, audit, blog, ai-search, sitemap]
    related_skills: []
---

# SEO + GEO Content Engineering

Designs, audits and builds the content and technical foundation of a website that ranks on Google and gets cited by AI search engines (ChatGPT, Perplexity, Claude, Google AI Overviews).

## Must-hold rules

These cost the owner time, money or client trust when missed. Each has its reason beside it.

1. **Evidence first.** Don't claim a site has problem X without the `curl` / grep / file read that proves it; quote real output. If you can't verify, say so. Label every material claim as verified, site claim (published by the business, not independently checked), historical/index evidence (search snippet of a page that is gone now), inferred, or unknown.
2. **Verify the generated site, not the claim.** A source edit or a stale `dist/` tree is not proof: require generated route HTML, a real 404 artifact and a green verifier. "All fixed" from the user or a sub-agent is a commit claim, not a verified one: rebuild, re-grep `dist/` per finding, report fixed / still broken per item.
3. **Run shell commands one at a time.** Every assistant-issued terminal call contains one command only: do not bundle build, tests, type-check, lint, Git or deployment probes with `&`, `&&`, semicolons or pipelines. Wait for each result before the next. Existing package scripts may orchestrate their own internal steps.
4. **Local work is not deployment consent.** Editing, building or verifying locally does not authorize `git commit`, `git push`, Vercel deployment or any equivalent publication. Ask for explicit approval immediately before each commit/push/deploy phase, say why it is needed, and skip those commands when verification does not need them.
5. **Human approval before anything external:** publishing, sending outreach, changing DNS, modifying a Google Business Profile, paid placements, or contacting a customer.
6. **The terminal masks phone digits in its output** (shows `+212****XXXX` even when the file holds the full number). Never conclude a phone edit failed from grep display; byte-verify with `od -An -c` or a Python `s.count(...)` check.
7. **Scores are prioritization aids only.** Never present an AI/GEO score as proof or probability of ranking, citation, traffic or revenue.
8. **No manipulation.** No fake personas, seeded inboxes, manipulated UGC, covert publisher insertion, fabricated stats/reviews/citations, or unsupported correlation/performance claims presented as guarantees.
9. **Time-bound, proportional execution.** Run only commands that prove the requested outcome; don't repeat green checks after documentation-only changes. Prefer a one-shot probe (normally 15 seconds or less) over a polling loop; for long jobs require visible progress and a stall threshold, then stop and diagnose. If a tool reports an interrupted/orphaned action, treat its effect as unknown and inspect state before retrying. Don't paste commands into chat unless the user must run or approve them; report concise outcomes and elapsed time.

## Pick the job

- **Auditing a site (live or staged)?** Follow Workflow A.
- **Fixing audit findings in a codebase?** Follow Workflow B.
- **Building or upgrading a blog / GEO content system?** Follow Workflow C.
- **Researching competitors or filling a competitor matrix?** Follow Workflow D.
- **SPA / client-rendered site not indexed, or a prerender build problem?** Follow Workflow E.
- **Structured GEO readiness score, multi-model query log or client GEO report?** Use the GEO rubric and toolkit section.
- **Audit shows the tech is already excellent?** Read "When the tech is already excellent" before writing the fix list.

## How the owner wants this work done

1. **Apply fixes, don't just report.** When asked to "fix these problems," modify the files. Show what changed and why.
2. **Comprehensive deliverables.** When building a blog system, deliver the full N posts (15+), not 1-2 samples: schema, content, UI, sitemap, scripts, docs.
3. **Files, not chat.** Audit as a `.md` file; blog content as TypeScript modules; scripts as `.cjs` / `.ts` files the user can run.
4. **Severity-ranked findings** with "what's already good" always included (scale below).
5. **Don't lecture.** Show what you did, where the evidence is, and what to do next. Skip preambles.
6. **Build and verify the real deployment path.** With terminal access, run the production build yourself and report the real output. With file tools only, hand off an exact copy-paste command block and wait for the result. For Vite SPAs, don't rely on a separate `build:seo` while hosting runs plain `npm run build`: make the default `build` script run Vite + prerender + artifact verification, with `build:seo` optionally aliasing it. Keep `build:spa` only for explicit debugging.

**Severity scale (strict: always these four levels):** 🔴 Critical (breaks indexing, e.g. no SSR, soft-404, all-same-title) / 🟠 High (significant but recoverable, e.g. phone redaction, sitemap mismatch, dev banner) / 🟡 Medium (quality signal, e.g. missing hreflang, schema via `useEffect`) / 🟢 Low (polish).

## Workflow A: Evidence-based audit

Don't trust docs or source code alone: verify what the live site actually serves. Full probe kit and per-finding output fields: `references/seo-audit-checklist.md`.

Copy and tick:
```
- [ ] 1. Scope: site, routes, audience, market, business goal, access, success metric
- [ ] 2. Probe the live site with curl: status for real AND fabricated URLs, headers (HSTS, caching, Content-Encoding, X-Frame-Options), body size per route, actual body content, robots.txt, sitemap.xml, llms.txt
- [ ] 3. Check: identical body sizes across routes (SPA shell) or 200 for fake URLs (soft-404)? If yes, flag Critical and run Workflow E checks before judging content
- [ ] 4. Cross-reference: sitemap URLs vs served content; live robots.txt vs local file (they often differ); claimed schema vs schema in initial HTML
- [ ] 5. Inspect source: NAP / phone redaction, schema injection timing (useEffect = too late), hreflang targets that 404, dev banners in production HTML (e.g. Replit), how the prerender script picks its routes
- [ ] 6. Evidence check: every finding has URL/file/line, the command output that proves it, and an access date. Missing proof? Return to Step 2, or mark it unverified
- [ ] 7. Rank by severity and ROI; add "what's already good". Tech already excellent? Re-read that section and re-order before writing
- [ ] 8. Write the report file (format below)
- [ ] 9. Asked to fix? Run Workflow B, then re-audit the same URLs and compare before/after. Anything still failing goes back to Workflow B
```

Core probes (the rest are in the checklist reference):

```bash
# SPA problem: every route returns the same bytes?
for path in / /services /about /contact /blog; do
  size=$(curl -sSL "https://example.com$path" 2>/dev/null | wc -c)
  echo "$size bytes  $path"
done

# Soft-404: a fabricated URL must not return 200
curl -sSL -o /dev/null -w "%{http_code}\n" "https://example.com/this-does-not-exist"

# Critical headers
curl -sSI "https://example.com/"

# Is /llms.txt actually served?
curl -sSL "https://example.com/llms.txt"
```

(Must-hold rule 3 applies when you run these yourself: one command per call; the loop above is one command.)

**Report format (default: use judgment on depth):** executive summary (what works, what is broken, what matters first); severity-ranked findings, each with the six fields in `references/seo-audit-checklist.md` "Output template" (strict; two worked example findings sit under it); "what's already good"; priority fix list ordered by impact; verification commands. Client-facing reports also follow "Client delivery format" below.

## Workflow B: Fix findings in vertical slices

A large "fix every audit finding" request is not one RED-GREEN cycle. Patching entity truth, products, locales, content, schema and performance at once and compiling at the end leaves a wide unverified working tree and can exhaust the session before GREEN.

Repair one dependency class at a time, in this order: entity/product/policy truth, then localization/indexation, then shared content templates, internal links, performance, and finally the complete generated-site suite.

Per class:
1. Write one focused failing contract; run it and confirm it fails for the expected reason.
2. Fix at the shared source (data model, renderer, template), not page by page.
3. Run the focused test plus a TypeScript/parser check. If either fails, return to Step 2.
4. Build, then grep `dist/` for the original finding. If it survives, return to Step 2.
5. Checkpoint locally (commit only with approval, must-hold rule 4), then start the next class.

When correcting any fact (rating, review count, price, phone, address), grep the whole repo for every source of it first: component fallbacks/constants, each locale's i18n JSON, inline `defaultValue:` strings, JSON-LD, llms.txt, `<meta>`. Fix all of them.

**Upgrade the engine, not one post.** For a data-driven blog (posts are records rendered by one template), add capabilities to the shared data model + renderer: a `table` section type in the `BlogSection` union plus a `<table>` renderer, or a `DEFAULT_AUTHOR` byline + Person schema in the template, upgrades every post at once. After a large insert, verify the file still parses by reading the type union and array boundaries.

Full protocol (quote-only offers, live-review handling, staged locale `noindex`, separate sitemap/prerender manifests, generated-site acceptance checks): `references/audit-to-remediation-truth-indexing.md`. After the build passes technical checks, run the semantic checks in `references/full-build-seo-geo-integrity-audit.md`.

## Workflow C: GEO content and blog systems

Every content piece targeting AI citation includes these seven elements (default: drop one only with a stated reason):

| # | Element | Implementation | Why AI engines cite it |
|---|---|---|---|
| 1 | **TL;DR** | 2-3 sentence summary in a styled box at the top | LLMs cite summary paragraphs verbatim |
| 2 | **FAQ + FAQPage schema** | 3-5 Q&A pairs matching real search queries | ChatGPT/Perplexity preferentially cite Q&A |
| 3 | **Source citations** | 2-4 official sources with inline `<a>` tags | E-E-A-T trust signal |
| 4 | **Author byline + Person schema** | Real name, credentials, bio, photo on every post | Authority signal |
| 5 | **Published + lastModified** | Both dates in schema AND visible | Freshness signal |
| 6 | **Specific numbers** | Concrete facts such as €45, 2.5 hours, 175 km | LLMs trust specifics over vague claims |
| 7 | **Clear H2/H3 hierarchy** | One H1, hierarchical subheadings | LLMs chunk content on headings |

**Blog table columns (default; adapt names to the existing schema):**

```
tldr TEXT                      -- 2-3 sentence summary (GEO critical)
faq JSONB                      -- [{question, answer}]
sources JSONB                  -- [{label, url, type: "official"|"study"|"guide"}]
meta_title VARCHAR(60)         -- override default title
meta_description VARCHAR(160)  -- override default meta
keywords TEXT[]                -- target keywords
tags TEXT[]                    -- secondary tags
author_name VARCHAR(100)       -- byline name
author_role VARCHAR(200)       -- credentials
author_bio TEXT                -- short bio
word_count INTEGER             -- content length metric
reading_time_min INTEGER       -- calculated reading time
last_modified TIMESTAMP        -- SEO freshness signal
image_alt TEXT NOT NULL        -- required for SEO + a11y
canonical_url TEXT             -- self-reference for canonical
```

**Schema.org:** inject as static `<script type="application/ld+json">` in the initial HTML, not via `useEffect`: Google often indexes the initial snapshot and Bing/AI crawlers don't always execute JS. Types: LocalBusiness / TouristAttraction (homepage, contact), BlogPosting with author + publisher (every post), FAQPage (any Q&A page), BreadcrumbList (nested pages), Organization (about page). Templates: `references/geo-content-framework.md` "Schema templates" (FAQPage, BlogPosting) and Step 7 of `references/geo-seo-claude-subagents/geo-schema.md`.

**Content guardrails:** answer-first structure, self-contained sections, tables where useful, real sources, first-hand experience, author identity, original information gain. Treat `llms.txt`, RSL, fixed word counts and precise AI-citation uplift statistics as experimental, not guaranteed ranking mechanisms. Bad-vs-good rewrite examples: `references/geo-content-framework.md`.

```text
Automate research, structure, checks, and distribution.
Human-review claims, experience, brand voice, commercial advice, and final publication.
```

**Check loop per post:** run the "Implementation checklist per blog post" in `references/geo-content-framework.md`, fix every unticked item, then validate JSON-LD parses (command under Pitfalls) and rebuild. Repeat until every item ticks.

## Workflow D: Competitive research

**Preflight: prove the pages exist before comparing them.** A polished homepage can hide a deployment where every money page is dead.
1. Probe apex and `www` without following redirects, then follow them and record final URL/status.
2. Test representative money pages, guides, About/Contact/policy pages, every route family, and a fabricated URL.
3. Parse sitemap `<loc>` entries and compare with rendered navigation links. Flag canonical-host drift and path-taxonomy drift (sitemap `/tours/` vs homepage `/packages/`).
4. Compare initial HTML with the rendered DOM for H1/H2, canonical, hreflang, body text, internal links, FAQ and schema. Report JS-only content explicitly.
5. A live 404 whose content survives in search snippets is historical/index evidence, never current fact.
6. Licences, insurance, ratings, review totals, awards, guarantees and "verified" testimonials published by the operator are site claims unless independently checked.
7. Add an exact URL ledger and access date to the report.

If the canonical host or a money page fails Steps 1-2, report the delivery failure as the headline finding and don't score that page's content; return to Step 2 for the next route family.

**Reverse-engineer the leader, then beat it on depth and honesty:**
1. Map the competitor's URL set with `tavily_map` (limit ~60, max_depth 2). Gaps between their coverage and the client's are the content backlog.
2. Extract their top-ranking guide with `tavily_extract` (extract_depth=advanced) and study the scaffolding, not the prose. Recurring winners: author byline + credentials at the top (also `author: {@type: Person, jobTitle, worksFor}` in Article schema); a "Quick Answer" box under the H1 with distance/price/time facts; comparison `<table>`s with real prices (a table wins the featured snippet where a list cannot); hyper-specific data (GPS, elevation, road numbers, exact times); seasonal grid + Key Takeaways box.
3. Add what a big operator won't write: a "The honest downsides nobody mentions" section. Authentic caveats earn AI citations and trust, and are a real edge for a small local business.
4. Save the distilled competitor playbook to memory (who they are, licence/review-count moat, structural tactics) so the next session starts knowing the landscape.

For fixed-dimension multi-competitor matrices, marketplace benchmarks (roles, localized price snapshots without conversion, cancellation/payment/review UX, complaint-to-requirement translation) and destination-tour audits covering SEO, GEO, pricing, trust, packaging and booking conversion: `references/competitive-tour-operator-audit.md`. Preserve every requested dimension and validate row/reference completeness programmatically before delivery.

## Workflow E: SPA to SEO

A Vite/React/Vue SPA without SSR is invisible to Bing, DuckDuckGo and most AI crawlers. Escalation:
1. **Quick win (1 day):** build-time prerender script using `vite preview` + `node:http` (no Chromium), wired into the default `npm run build`.
2. **Better (1-2 days):** `vite-plugin-prerender-spa-plus` (lightweight) or `vite-plugin-ssr`.
3. **Best (1-2 weeks):** migrate to Next.js / Astro / Remix for full SSR.

Before diagnosing "why isn't my content indexed," trace how the prerender script picks routes: a route list derived from `sitemap.xml` never prerenders pages missing from the sitemap. Default-build integration, artifact verification, Windows preview lifecycle, CI/Vercel browser availability, route taxonomy and canonical-host guards: `references/spa-prerender-build-guard.md`. Dev-host CDN asset dependencies: `references/cdn-asset-selfhost-migration.md`.

## When the tech is already excellent

Some sites arrive technically top-tier: SSR/prerendered content, multi-type JSON-LD, correct hreflang, llms.txt, AI-crawler allow-list, clean sitemap. Don't pile on more schema/meta work; it won't move rankings. Say so plainly ("your code is not the problem") and pivot to the real bottleneck:

- **Content depth:** pages answering the pre-booking questions buyers type ("X vs Y", "how much does Z cost", "how far is A from B", "what to pack"). Each missing one is a page competitors rank for and AI engines cite; usually the biggest on-site lever left.
- **Off-page (usually most of the remaining gains for local/SMB):** (1) Google Business Profile: categories, respond to all reviews, post weekly, keep review count climbing; (2) backlinks from niche roundups/blogs/partner sites; (3) citation + brand consolidation: NAP consistent across directories, and if reviews/identity are split across near-duplicate business profiles, point every profile's website field at the one canonical domain.

Order the fix list by ROI, not by what's easiest to code. Telling a user "don't pay me to re-polish good tech" builds more trust than inventing technical problems.

## GEO rubric, toolkit and specialist subagents

Use `references/geo-visibility-rubric.md` for a structured GEO readiness assessment, multi-model query log, source map, business-type routing or client-ready GEO report. Record evidence, URL, access date, model/context, limitations and the next verification step.

Toolkit (invocation order, output contract and safety: `references/geo-seo-claude-integration.md`). Use only after scope and evidence requirements are defined:
- `scripts/citability_scorer.py <url>`: heuristic passage-level citability scoring, prints JSON.
- `scripts/brand_scanner.py "<brand>" [domain]`: public brand/entity presence checklist with Wikipedia/Wikidata lookups, prints JSON.

Specialist prompts for parallel sub-agents (analysis roles, not independent authority; reconcile their findings through the evidence ledger):
- `references/geo-seo-claude-subagents/geo-ai-visibility.md`: citability, AI crawler access, llms.txt, brand mentions
- `references/geo-seo-claude-subagents/geo-platform-analysis.md`: readiness per platform (AI Overviews, ChatGPT, Perplexity, Gemini, Bing Copilot)
- `references/geo-seo-claude-subagents/geo-technical.md`: crawlability, indexability, security, CWV, SSR/JS dependency
- `references/geo-seo-claude-subagents/geo-content.md`: E-E-A-T, depth, readability, topical authority, freshness
- `references/geo-seo-claude-subagents/geo-schema.md`: JSON-LD detection, validation, GEO-critical schemas, templates

Prefer legitimate first-party content, transparent PR, useful expert contributions, genuine reviews and real user experience.

## Operating layer (course-derived)

Turns audits and content work into a repeatable, sellable system rather than a pile of tool outputs.

**Evidence, action, measurement loop:**
1. **Scope:** site, routes, audience, market, business goal, access, budget, success metric.
2. **Baseline:** live URLs, indexability, current rankings/traffic/leads, conversion path, GBP/local signals, important business facts.
3. **Research:** search intent, competitors, customer questions, content gaps, commercial opportunities.
4. **Diagnose:** technical SEO, content, E-E-A-T, schema, local signals, performance, UX/SXO, AI-citability.
5. **Prioritize:** by impact, confidence, effort, risk and reversibility. Don't optimize a healthy technical layer while ignoring content depth, reputation or conversion.
6. **Repair:** vertical slices (Workflow B).
7. **Re-audit:** same URLs and metrics before/after; record what changed and what remains unknown. Any finding still open goes back to Step 6.
8. **Deliver:** executive summary, prioritized backlog, implementation scope, owner, due date, proof of completion.
9. **Maintain:** monitor drift, rankings, citations, broken links, schema, business facts, GBP signals, conversions.

**Agent-assisted SEO safety (Claude Code, Codex, Hermes, n8n, MCP tools):** inspect the repo/site and evidence before editing; write a short plan and list assumptions; keep credentials in environment variables or approved secret stores; use dry-run/cost caps for paid APIs and external side effects; edit in small, reversible batches; validate JSON-LD, links, sitemap routes, generated HTML and factual consistency after changes; report verified, user-reported, inferred and unknown claims separately.

**Local SEO model:** audit three connected layers. (1) Property: website, service pages, technical health, indexability, content, E-E-A-T, schema, UX, conversion. (2) GBP: category, services, hours, photos, reviews, responses, posts, location data, profile consistency. (3) Market: competitors, customer language, citations, brand mentions, reputation, links, local demand. A strong website can't fully replace reputation and local signals; a strong GBP can't compensate for a weak offer or unusable site.

**Client delivery format (default: use judgment on depth; every item should be present or explicitly excluded):**
- executive summary: what works, what is broken, what matters first;
- severity-ranked findings with exact URL/evidence and access date;
- impact in business language, not only SEO jargon;
- 30-day priority plan with owner and effort;
- implementation options and explicit exclusions;
- baseline and re-audit metrics;
- monthly report focused on decisions, completed work, movement, leads, conversions and next actions.

Don't sell a static score as the deliverable. Sell clarity, prioritized action, reliable implementation and measured change.

## Needs

- `curl` for live probes (preinstalled on macOS, Linux and Windows 10+; Git Bash on Windows for the bash loops).
- Python 3 for JSON-LD validation and the toolkit scripts: `pip install requests beautifulsoup4 lxml` (or `pip install -r requirements.txt` from this skill folder). Use an isolated environment and install only when script execution is requested.
- Node.js + npm for the project's own build and prerender checks (`npm run build`).
- Optional: Tavily MCP (`tavily_map`, `tavily_extract`) for Workflow D; without it, use WebFetch or `curl` per URL.

## References

All files, one level deep from this SKILL.md:
1. `references/seo-audit-checklist.md`: probe kit, source checks, severity table, per-finding output template
2. `references/geo-content-framework.md`: GEO deep-dive, bad/good rewrites, per-post checklist, FAQPage/BlogPosting templates
3. `references/competitive-tour-operator-audit.md`: competitor matrices, attribution rules, exact-URL evidence, marketplace benchmarks, bot/challenge and conditional-spam handling
4. `references/spa-prerender-build-guard.md`: default-build integration, artifact verification, Windows preview lifecycle, CI/Vercel browsers, route taxonomy, canonical-host guards
5. `references/audit-to-remediation-truth-indexing.md`: vertical repair slices, fact centralization, product/policy reconciliation, staged locale indexing, separate sitemap/prerender manifests, generated-site acceptance checks
6. `references/full-build-seo-geo-integrity-audit.md`: semantic checks on the final build (language substance, citation scope, author/date markup, entity consistency, commercial facts)
7. `references/cdn-asset-selfhost-migration.md`: moving `*.asset.json`-style dev-host CDN dependencies (Lovable/Vercel/Replit) to self-hosted `public/` assets
8. `references/geo-visibility-rubric.md`: six-dimension GEO rubric, query log, source map, business-type routing, client report
9. `references/geo-seo-claude-integration.md`: toolkit invocation order, dependencies, output contract, safety
10. The five subagent prompts listed in the GEO toolkit section above.

## Pitfalls (learned on real projects)

| Pitfall | Why |
|---|---|
| Phone/email redaction with `+212****XXXX` | Google reads it as a placeholder, which kills the LocalBusiness trust signal. Use real E.164: `+212 6XX XXX XXX` |
| Schema injection via React `useEffect` | Google uses the initial HTML snapshot; injected schema may not be indexed |
| Sitemap that doesn't match actual routes | Crawlers waste budget on 404s and miss real pages |
| hreflang to non-existent language URLs | Google penalizes hreflang pointing to 404 pages |
| All routes returning 200 (no 404) | Soft-404 problem: Google keeps crawling fake URLs |
| AI Overviews citing competitors instead of you | Without TL;DR + FAQ + sources, you're invisible to LLMs |
| Long content without H2/H3 breaks | LLMs can't chunk it; users can't skim it |
| Dev banner in production HTML | Looks unprofessional and adds bloat (e.g. Replit dev banner) |
| Generic JSON-LD written by `useEffect` | Most JSON-LD should be in initial HTML for full crawler coverage |
| Fuzzy find-replace + `replace_all` across near-identical JSON-LD lines | Editing several `"telephone": "..."` (or any repeated key) lines at once with a fuzzy matcher can silently strip trailing commas and corrupt the JSON-LD. Prefer a precise byte-level edit (small Python `str.replace` with an asserted match count), then **re-validate**: `python -c "import re,json,io; s=io.open('index.html',encoding='utf-8').read(); json.loads(re.search(r'ld\+json\">(.*?)</script>', s, re.S).group(1))"`. Run the build after. |
| Trusting `grep`/terminal display when verifying phone numbers | The terminal masks phone digits in its *output*. Confirm real bytes with `sed -n 'Np' file \| od -An -c` or a Python `s.count('212676923123')` / `s.count('*'*4)` check. |
| Prerender route list derived from `sitemap.xml`, so a page missing from the sitemap is **never prerendered** | Common in build-time prerender setups (e.g. `scripts/prerender.mjs` doing `routesFromSitemap()`). If the sitemap lists one blog post, every other post ships as an empty SPA shell, invisible to Bing/DuckDuckGo/AI crawlers though it renders in a browser. Fixing the sitemap can fix the whole indexing pipeline. Make the sitemap generator read slugs from the canonical content source and verify homepage links against sitemap paths. |
| Hosting runs plain `npm run build` while prerendering lives only in `build:seo` | `vite build` empties `dist/`, silently deleting previously generated route HTML. Make the default `build` run Vite + prerender + an artifact verifier; keep `build:spa` only for explicit debugging. |
| Sitemap generator reads translation JSON that omits routing fields such as `kind` | Packages can be misclassified as tours, producing `/tours/slug` while cards and footer link `/packages/slug`. Derive `(slug, kind)` from the canonical product model, fail if parsing returns none, and assert crawlable rendered links exist in the sitemap. |
| Windows prerender starts `npx.cmd` with `shell: true`, calls `child.kill()`, or force-kills every listener on its fixed port | The shell wrapper can die while Vite stays alive, and PID killing can terminate an unrelated process. Spawn `node node_modules/vite/bin/vite.js` directly on loopback with `strictPort`; preflight port availability, race readiness against child exit, await `close`, and cover normal shutdown, occupied-port safety and early exit with lifecycle tests. See `references/spa-prerender-build-guard.md`. |
| Browser prerender works locally but Vercel fails with `No Chrome/Edge found` | `puppeteer-core` doesn't download a browser; local success may depend on an installed Windows Chrome. Use maintained `puppeteer`, resolve an explicit executable override first, then Puppeteer's managed executable, then system fallbacks. Make the resolver async for versions where `executablePath()` returns a promise. Add a no-system-browser test and a clean-cache `npm rebuild puppeteer` probe. See `references/spa-prerender-build-guard.md`. |
| Vercel build fails with `Error: No Chrome/Edge found` (`libnspr4.so: cannot open shared object file`) | Vercel's build image lacks the shared libs Puppeteer's managed Chrome needs (it works on Windows). Install `@sparticuz/chromium` and use it as the executable source **only when `process.env.VERCEL` is set**, with an async resolver path; fall back to managed/system Chrome for local Windows builds. See `references/spa-prerender-build-guard.md`. |
| A fact hardcoded in one place contradicting schema/content elsewhere (e.g. `FALLBACK rating: 4.9` vs `aggregateRating 4.2` in schema and copy) | Google cross-checks visible ratings against `aggregateRating`; a mismatch can **suppress rich-result stars** and reads as inflation. Grep the WHOLE repo for every source of the fact (Workflow B) and fix all of them. |
| An English i18n fallback string re-introducing the exact claim the audit removed | `defaultValue: "Example Tours — a family-run travel agency in Marrakech medina"` in `home_en.json` puts the conflicting entity back regardless of FR/ES strings. Search the JSON resources **and** every inline `t(..., { defaultValue: "..." })` and JSX literal. Grep the exact phrase; if it survives, the fix is incomplete. |
| Two i18n namespaces with the same key prefix (`footer.eyebrow` in both `src/i18n.ts` and `site_chrome_*.json`) | The bundle loaded last wins; pages loading only the JSON bundle render raw `footer.eyebrow`. Audit: `grep -roE '(footer\|nav)\.[a-zA-Z]+' dist/ --include='*.html'` should return zero hits. Otherwise consolidate to one namespace or fail closed in the component. |
| Trusting "I fixed everything" from a user or sub-agent without rebuilding and re-grepping `dist/` | Must-hold rule 2: fresh `npm run build`, grep generated HTML per finding (`grep -roE 'pattern' dist/ --include='*.html'`), report fixed / still broken per item. Honest partial-fix verdicts beat false full-fix claims. |
| SPA prerender losing `react-helmet-async` metadata because pages render concurrently in one browser | Helmet writes to `document.head` per route; 6 parallel Puppeteer pages against one Vite preview bleed tags (canonical from `/fr/about` lands on `/es/about`). Render serially (`CONCURRENCY = 1`) and `waitForFunction` on the exact expected canonical + robots policy per route before snapshotting. `node scripts/test-internal-links.mjs` (where the project has it) asserts canonical correctness per page. |
| A CDN-hosted asset dependency (`*.asset.json` URLs on a third-party host such as Lovable/Vercel previews) | The dev domain may rate-limit or disappear. Migration: `curl -fsSL -o public/<asset> <url>` for each referenced file; rewrite each `*.asset.json`'s `url` field to `https://<canonical-host>/<path>`; rerun the build; and `grep -ro '<old-host>' dist/ --include='*.html'` must return zero. Ship the assets in the same commit. See `references/cdn-asset-selfhost-migration.md`. |
| Site renders fine locally but production still serves the old build | Vercel may keep serving a previous alias during promotion. `curl -sI -L https://<canonical-host>/` (not the deployment URL) is the only valid liveness probe; deployment URLs often sit behind SSO and return 200 with a login page. |

## NAP phone fix procedure (strict: follow in order)

When un-redacting a placeholder phone (e.g. `+212****XXXX` to E.164 `+212 6XX XXX XXX`) across schema / `tel:` / llms.txt:
1. Find every occurrence first: `tel:`, `"telephone"`, `telephone:`, `wa.me/`, and visible copy. The real number is often already public in `wa.me/` links while machine-readable fields stay redacted. A redacted `tel:` href is also a functional bug (broken click-to-call).
2. Edit with a precise, match-count-asserted replace (Python, with correct CRLF vs LF handling; check with `file <path>`). Fuzzy `replace_all` is unreliable here.
3. Drop bogus flags while there (e.g. `"contactOption": "TollFree"` on a non-toll-free number).
4. Re-validate that JSON-LD parses, then `npm run build`, then byte-verify with `od`/Python. If any check fails, return to Step 2.

## Quick recipes

**robots.txt AI crawler allow-list (default; confirm each vendor's current user-agent names before shipping, since they change, e.g. Anthropic's crawler is now `ClaudeBot`):**
```
User-agent: GPTBot
Allow: /

User-agent: Claude-Web
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

Allow: /llms.txt
```

**llms.txt:** create `public/llms.txt` with business name, location, services with prices, FAQs and contact info, as a structured primer on the business. Treat it as optional and experimental (must-hold rule 7): never promise a citation lift from it.
