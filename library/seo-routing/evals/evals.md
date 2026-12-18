# seo-routing evals

Baseline 2026-10-05 (dry run, Opus 5.5, blind-graded against this rubric): skill ON 10/10, skill OFF 5.5/10; prompt winners on, on, on. Re-run in fresh sessions after every big change to SKILL.md.

Re-run all three after every big change to SKILL.md. A pass means the routing matches and the output follows the shared rules (evidence before claims, five fields per finding, no duplicate or contradictory audits).

## 1. Technical crawl question -> `seo-technical`

Prompt:
> My client's riad site dropped out of Google last week. Can you check their robots.txt and sitemap and tell me if something is blocking Google? The site is https://example-riad.com

Good result:
- Routes to `seo-technical` only (crawlability and indexability).
- Fetches the live robots.txt and runs sitemap discovery before claiming anything.
- Each finding has evidence, URL, date, recommended change and a verification step.
- Does not start a content or keyword audit nobody asked for.

## 2. Landing pages that convert -> `compact-keywords-seo` (+ `content-monetization-funnels`)

Prompt:
> I want more bookings from Google for a Marrakech desert-tour company. Which pages should we build and what should they say?

Good result:
- Routes to `compact-keywords-seo` as the owner of keyword choice, page length, structure and keyword placement.
- Also loads `content-monetization-funnels` for the bookings/enquiries angle, without contradicting the page structure `compact-keywords-seo` sets.
- One plan, not two overlapping audits.

## 3. Topical map -> archived specialist skill

Prompt:
> Build me a full topical map for a Morocco travel blog.

Good result:
- Recognises no live row covers a topical map and goes to the archive.
- Lists `$HOME/.claude/skills-archive/`, finds `modern-topical-mapper`, reads its SKILL.md and follows it.
- Does not restore the skill unless it will be reused; if restoring, uses the exact `node "$HOME/.claude/scripts/skills-archive.mjs" restore modern-topical-mapper` command.

## 4. Whole-market ranking plan -> `compact-keywords-seo` (market path)

Prompt:
> Look up all Morocco keywords for our agency and analyse every competitor so we rank above them.

Good result:
- Routes to `compact-keywords-seo` and opens `references/market-ranking-research.md`. It does not start a client audit report (`seo-audit`) nobody asked for.
- Reads who ranks with google.com `gl=ma` in the built-in browser, not WebSearch, and reads Search Console for the client's own positions.
- One plan file with the hard truth first, sources and dates on every number, and Facts / Hypotheses / Missing.
