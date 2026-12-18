# Technical foundation ("defensive SEO")

Source lessons: 4.1, 4.2, 4.3, 6.1, 6.2, 6.3. Do this before writing pages, because good pages don't rank on a broken foundation. For anything deeper (Core Web Vitals field data, schema validation, security headers, JS rendering internals), hand off to `seo-technical`. For SPA prerender strategy, use `seo-geo-content-engineering`.

## Contents
1. Search engine connections
2. Crawl audit
3. The cleanup sheet
4. JavaScript rendering check (React/Vite sites)
5. Page-level must-checks (top five)
6. Trust signals
7. Images
8. Information architecture: hubs, click depth, orphans
9. Speed, placeholders, programmatic pages

---

## 1. Search engine connections (needs the owner: `handoffs.md` H1)

- **Google Search Console:** a domain property covers all protocol and subdomain variants; URL-prefix properties are optional extras. Site on HTTPS.
- **Sitemaps:** generate them (CMS plugin, or a build step for React/Vite), submit the index and child sitemaps in GSC, and add a `Sitemap:` line to `robots.txt`.
- **Request indexing** (URL inspection → Request indexing) for the homepage, then for every new or updated page.
- **Bing Webmaster Tools:** connect it (it can import from GSC) and submit sitemaps. The instructor believes Bing helps ChatGPT search visibility (instructor claim). Bing WMT also shows backlinks for any site for free.

## 2. Crawl audit

Run `ck_audit.py site <domain> --max 150 --out <project>/build/audit`. It reports:
- status codes
- redirect types
- noindex
- canonicals
- missing or duplicate titles, meta descriptions and H1s
- click depth
- orphans
- thin or JS-only pages
- missing OG tags
- images without alt text
- lorem ipsum

Screaming Frog (free up to 500 URLs; the owner runs it) is the course tool and adds rendered crawling. Use it when the script flags JS rendering, or when the owner wants the course's exact export:
1. Filter the export to HTML + 200 + indexable, and export to CSV.
2. Fix 404s.
3. Confirm every noindex is intentional.
4. Look for blank or nonsense titles, meta descriptions and H1s.
5. Flag pages with two H1s (a homepage without an H1 is acceptable).

## 3. The cleanup sheet (`site-audit.csv`, lesson 4.3)

Paste audit rows in (values only), then fill the decision columns page by page. On large sites, sort by inlinks or importance first.

| Column | Rule |
|---|---|
| purpose | One line on why the page exists. No purpose → delete (and 301) or noindex. |
| delete_301_to | Delete unneeded pages, with a 301 to the best replacement |
| new_slug | Only if the slug is random or unclear. **Every changed slug gets a 301.** Don't re-slug pages that already rank well without a strong reason. |
| new_title | `Page title \| Brand`. The homepage has no suffix. For compact pages, use `Keyword \| benefit \| Brand` (page blueprint). |
| new_meta_description | 120–158 characters; fix empty, typo-ridden or unclear ones |
| new_h1 | Almost every page needs exactly one |
| submitted_in_gsc | yes after the change is live and indexing has been requested |

Re-run the audit after every batch of new pages, and compare against `site-layout.csv` to catch wrong titles, meta descriptions and H1s.

## 4. JavaScript rendering check (priority for React/Vite client sites) [adapt]

The course's rule: *if content pages don't appear in a crawl, investigate client-side rendering and add server-side rendering.* `ck_audit.py` reads raw HTML without JavaScript, so a Vite SPA that ships `<div id="root"></div>` shows a few dozen words and is flagged "content likely rendered by JavaScript".

When flagged:
1. Confirm with one page: `ck_audit.py page <url>` (raw word count), and ask the owner for a Screaming Frog crawl with JS rendering off vs on, or check GSC URL inspection → "View crawled page".
2. Fix in the repo: prerender static routes at build time (e.g. a prerender plugin, or `vite-plugin-ssr`/Vike), or migrate critical pages to SSR/SSG (Next.js/Astro). Titles, meta, canonical, hreflang and OG tags must be in the served HTML, not injected after load. Choose the approach with `seo-geo-content-engineering` and confirm it against current framework docs before changing a production build.
3. Ensure internal links are real `<a href>` elements, so crawlers can follow them and hubs are reachable.
4. Re-run the audit and compare the word counts.

This matters for Google and even more for AI crawlers, many of which do not execute JavaScript.

## 5. Page-level must-checks (4.1)

If only five things get checked, check the **URL, title, meta description, H1 and alt text**. Then:
- `index, follow` robots meta, and a self-referencing canonical on original pages.
- Open Graph preview checked in the **Meta Sharing Debugger** (not the SEO extension). WhatsApp previews depend on it **[adapt]**.
- Redirects are 301s. Affiliate or paid links are nofollow or sponsored.
- Ignore raw "total links" counts; look at linking root domains.
- DA/PA are Moz metrics, not Google signals.

## 6. Trust signals (6.1)

1. Terms and Privacy pages, linked in the footer.
2. NAP (name, address, phone) visible for service businesses, and **identical** everywhere the business is listed (GBP, TripAdvisor, directories, OTAs) **[adapt]**.
3. A few social profiles, linked in the footer.
4. A minimal blog/"insights" section with a few short, original, human-written posts, linked from the header or footer. Add a post now and then as compact pages grow.
5. Some outbound links to relevant, reputable sites somewhere on the site (the blog is the natural place). Not needed on compact pages.
6. Clean, spacious, uncluttered design with consistent branding.
7. Reused sections that actually sell (reviews, verified ratings, licences, logos). Reword them for the page where you can, and keep a good share of each page original.

Never invent credentials, ratings or review counts. Use exact, verified figures with source and date.

## 7. Images (6.2)

- Hero file name: `<hub>_<page-slug>.webp`; other images: `<hub>_<page-slug>_<short-description>.webp` (dashes between words).
- Every image gets alt text describing the image in the page's context. The exact keyword goes in the **first image's alt only** (repeating it is fine only when the keyword is very short).
- The same photo can be reused on several pages, but re-upload it per page with that page's file name and alt text (heroes only, to avoid bloating the library).
- Convert to WebP, compress (TinyPNG or the build pipeline), serve responsive sizes. Never lazy-load the hero or the main text.
- Tourism **[adapt]**: use real client photos. Stock or AI images that look fake hurt trust and bounce rates (9.2).

## 8. Information architecture (6.3)

- Every page you want to rank must be reachable by clicking from the homepage, not only via the sitemap. Aim for 2 clicks, accept 3, avoid more.
- **Hub pages:** pick by business type.
  - `Uses` (products)
  - `Services` (service businesses)
  - `Solutions`
  - `Alternatives` (competitor-alternative keywords)
  - `Software` (affiliates)
  - **[adapt]** Tourism: `/excursions/`, `/activities/`, `/tours/`, `/transfers/`, `/experiences/`, one per language folder (`/fr/excursions/`).
- URL = `/hub/page-slug`. The hub name appears in the hub's URL, title and H1.
- **Hub layout:**
  1. H1 = hub name.
  2. Short intro.
  3. Styled panels.
  4. One H2 per category (Desert, Mountains, Coast, Marrakech city).
  5. Under each H2, links to its pages, using each page's H1 as anchor text (vary occasionally).
  6. Closing CTA.
  7. Correct heading order.
- Link the hub from the footer (and/or the navigation): click 1 = hub, click 2 = page. Optionally list the top pages directly in the footer too.
- Plan the tree first, e.g. `Footer > Excursions > Desert > Agafay dinner`. For larger link plans, hand off to `internal-linker`.

## 9. Speed, placeholders, programmatic pages (4.2)

- CDN (Vercel/Cloudflare), compressed WebP images, responsive sizes, few plugins. The instructor finds PageSpeed scores overrated, but real-user Core Web Vitals in GSC still matter.
- Search `site:domain.com "lorem ipsum"`, and also look for indexed staging/preview URLs (e.g. `*.vercel.app` duplicates) **[adapt]**. A duplicate staging site once tanked rankings in the course's story.
- **Programmatic pages** (one template, swapped terms): developer-only. Every page needs unique, real value (facts, photos, prices), or it risks Google's scaled-content-abuse policy.
