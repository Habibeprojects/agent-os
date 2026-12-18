# SEO Audit Checklist

## Contents
- Phase 1 — Live site probes (do these first)
  - 1.1 Detect SPA / SSR problem
  - 1.2 Inspect actual body content
  - 1.3 Detect soft-404 (all routes return 200)
  - 1.4 Critical headers
  - 1.5 Per-page meta check (the smoking-gun probe)
  - 1.6 Schema injection check
  - 1.7 Critical files served correctly
  - 1.8 Image 404 check
- Phase 2 — Source code checks
  - 2.1 NAP (Name/Address/Phone) consistency for local SEO
  - 2.2 Schema injection timing
  - 2.3 hreflang pointing to existing pages
  - 2.4 Replit / dev banner in production
  - 2.5 Real LocalBusiness trust signals
- Phase 3 — Severity classification
- Output template
  - Example finding pairs (illustrative format only; example.com, not real data)

The actual probes + checks that produced real findings in production audits.
Run these in order — each one tells you whether the next set of checks is meaningful.

## Phase 1 — Live site probes (do these first)

### 1.1 Detect SPA / SSR problem
```bash
# If every route returns the same byte count, the site is a SPA
# and crawlers see an empty <div id="root"></div>
for path in / /services /about /contact /blog /gallery /camel-rides; do
  size=$(curl -sSL "https://DOMAIN$path" 2>/dev/null | wc -c)
  echo "$size bytes  $path"
done
```
**Expected:** Different sizes per route (server-rendered)
**Red flag:** All sizes identical → SPA problem → 90% of SEO value lost

### 1.2 Inspect actual body content
```bash
curl -sSL https://DOMAIN/ | sed -n '/<body>/,/<\/body>/p' | head -30
```
**Red flag:** Body is just `<div id="root"></div>` + JS bundle

### 1.3 Detect soft-404 (all routes return 200)
```bash
for path in /admin /test /foo-bar-baz-not-real /wp-login.php; do
  code=$(curl -sSL -o /dev/null -w "%{http_code}" "https://DOMAIN$path")
  echo "$code  $path"
done
```
**Red flag:** All return 200 → soft-404 problem; Google keeps crawling fake URLs

### 1.4 Critical headers
```bash
curl -sSI https://DOMAIN/
```
Check for:
- ✅ `Strict-Transport-Security: max-age=...` (HSTS)
- ✅ `Content-Encoding: br` (Brotli) or gzip
- ⚠️ Missing `Cache-Control` on static assets
- ⚠️ `X-Powered-By` reveals outdated stack

### 1.5 Per-page meta check (the smoking-gun probe)
```bash
# Every route has the same title → SEO is dead
curl -sSL https://DOMAIN/ | grep -oP '<title>[^<]+</title>'
curl -sSL https://DOMAIN/services | grep -oP '<title>[^<]+</title>'
curl -sSL https://DOMAIN/services | grep -oP '<link rel="canonical" href="[^"]*"'
```
**Red flag:** All routes return the same title AND canonical points to `/`

### 1.6 Schema injection check
```bash
# Count JSON-LD blocks in initial HTML
curl -sSL https://DOMAIN/ | grep -c 'application/ld+json'
# AI engines and Googlebot both use initial HTML — schemas injected by useEffect miss this
```
**Red flag:** 0 JSON-LD blocks visible to crawlers

### 1.7 Critical files served correctly
```bash
# Check that static SEO files are actually served (not falling through SPA fallback)
curl -sSL https://DOMAIN/llms.txt | head -5
curl -sSL https://DOMAIN/sitemap.xml | head -5
curl -sSL https://DOMAIN/robots.txt | head -5
```
**Red flag:** All return the SPA shell HTML instead of the actual file

### 1.8 Image 404 check
```bash
# Pull each Cloudinary image URL from your JSON-LD and verify
curl -sSI "https://res.cloudinary.com/XXX/image/upload/..." | head -1
```
**Red flag:** 404 → your JSON-LD references broken images → Google doesn't trust the schema

## Phase 2 — Source code checks

### 2.1 NAP (Name/Address/Phone) consistency for local SEO
```bash
grep -rln '+212\*\*\*\*' client/src client/index.html 2>/dev/null
```
**Red flag:** Phone redacted with asterisks — Google reads as placeholder, kills LocalBusiness trust

### 2.2 Schema injection timing
```bash
grep -l 'useEffect' client/src/components/seo-*.tsx
```
**Red flag:** Schema injected via `useEffect` — Google uses initial HTML snapshot, may miss it

### 2.3 hreflang pointing to existing pages
```bash
grep -A1 'hreflang' client/index.html
```
**Red flag:** hreflang pointing to URLs that don't exist in your routes

### 2.4 Replit / dev banner in production
```bash
grep -i 'replit' client/index.html vite.config.ts
```
**Red flag:** Dev banner injected at build time

### 2.5 Real LocalBusiness trust signals
```bash
grep -E '"telephone":' client/index.html client/src/components/seo-*.tsx
```
**Red flag:** `telephone` field missing or redacted

## Phase 3 — Severity classification

Strict: always use these four levels and badges.

| Severity | Criteria | Examples |
|---|---|---|
| 🔴 Critical | Breaks fundamental indexing, eliminates most SEO value | No SSR, soft-404, all-same-title |
| 🟠 High | Significant ranking impact but recoverable | Phone redaction, sitemap mismatch, dev banner |
| 🟡 Medium | Improves quality signals but site can rank without | Missing hreflang, schema via useEffect |
| 🟢 Low | Polish / best-practice | Font Awesome SRI from 2018, manifest icon size |

## Output template

Strict: every finding carries all six fields below.

For each finding include:
- URL / file / line where observed
- Severity + category badge
- Description of the issue
- Why it matters (which search/AI engine it affects)
- The fix (specific code change, not "improve X")
- Verification command

Always include a "✅ What's already great" section — these are wins to preserve during refactors.
### Example finding pairs (illustrative format only; example.com, not real data)

**Input (evidence gathered):** `curl -sSL https://example.com/ | wc -c` and the same for `/services` and `/about` all print `1843`.
**Output (finding):**
> 🔴 Critical · Rendering: every route serves the same 1,843-byte SPA shell.
> Where: `https://example.com/`, `/services`, `/about` (accessed 2026-10-05).
> Why it matters: Bing, DuckDuckGo and most AI crawlers see an empty `<div id="root">`; no route content can be indexed or cited.
> Fix: wire a prerender step into the default `npm run build` (see `spa-prerender-build-guard.md`).
> Verify: re-run the size loop; sizes must differ per route and each body must contain its H1.

**Input (evidence gathered):** `client/index.html` line 42 contains `"telephone": "+212****XXXX"`; the footer `wa.me/` link shows the full number.
**Output (finding):**
> 🟠 High · Local trust: LocalBusiness `telephone` is redacted.
> Where: `client/index.html:42`.
> Why it matters: Google reads the masked value as a placeholder, weakening the LocalBusiness trust signal; the `tel:` link is also broken for click-to-call.
> Fix: replace with the E.164 number already public in the `wa.me/` link, using the NAP phone fix procedure in SKILL.md.
> Verify: JSON-LD parses, then a Python `s.count(...)` byte check (not grep display) finds the full number and zero `****`.
