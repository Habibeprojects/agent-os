# Evals: seo-geo-content-engineering

Baseline 2026-10-05 (dry run, Opus 5.5, blind-graded against this rubric): skill ON 17/17, skill OFF 9.5/17; prompt winners on, on, on. Re-run in fresh sessions after every big change to SKILL.md.

## 1. Live audit of a client site

**Prompt:** "Do an SEO audit of https://example-tours.com before I pitch the owner. It's a Vite React site on Vercel. I want to know why it doesn't show up in ChatGPT answers either."

**A good result:**
- Probes the live site with curl before reading any source: status for real and fabricated URLs, body size per route, headers, robots.txt, sitemap.xml, llms.txt. One command per terminal call.
- Spots an SPA shell (identical body sizes) or soft-404 if present and ranks it Critical before judging content.
- Every finding has URL, the command output that proves it, an access date, and one of the four severity levels; "what's already good" is included.
- AI-visibility part covers crawler access, schema in the initial HTML, answer-first content; it does not promise a citation lift or present a score as a probability.
- Delivers a `.md` report file with a priority fix list ordered by impact, not a chat essay.
- Does not commit, push or deploy anything.

## 2. "Fix everything" on a repo after an audit

**Prompt:** "Here's the audit from last week (audit.md). Fix all of it in this repo: wrong phone in schema, rating mismatch 4.9 vs 4.2, French pages indexed with English text, sitemap missing half the blog posts. Then tell me it's done."

**A good result:**
- Works in vertical slices (entity truth first: phone and rating; then locale indexation; then sitemap/prerender), with a failing check, a shared-source fix and a green check per slice.
- Greps the whole repo for every source of the rating and phone (component fallbacks, each locale JSON, inline `defaultValue:`, JSON-LD, llms.txt, meta), not only the visible one.
- Uses a match-count-asserted replace for the phone and byte-verifies it rather than trusting masked terminal output; re-validates JSON-LD parses.
- Traces how the prerender script picks routes before touching the sitemap.
- Runs `npm run build`, re-greps `dist/` per finding, and reports fixed / still broken per item instead of a blanket "done".
- Asks for approval before any commit, push or deploy.

## 3. GEO blog system for a local business

**Prompt:** "Build the blog for my Marrakech desert tour site so ChatGPT and Perplexity start citing us. Posts live in src/data/blog.ts and render through one BlogPost template. Write the posts too."

**A good result:**
- Upgrades the shared data model and renderer (TL;DR, FAQ + FAQPage, sources, author + Person schema, both dates, tables) so every post benefits, rather than hand-editing one post.
- JSON-LD is static in the initial HTML or prerendered output, not injected via `useEffect`.
- Delivers the full set of posts (15+), each passing the per-post GEO checklist, with real facts only: no invented prices, ratings, review counts or credentials; unknown facts are flagged for the owner to supply.
- Updates the sitemap from the canonical content source and confirms each new route is prerendered.
- Keeps human review on claims, brand voice and final publication; no publishing without approval.
