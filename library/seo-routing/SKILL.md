---
name: seo-routing
description: "Entry point for SEO work: picks which SEO skill handles a task (seo-technical, seo-geo-content-engineering, content-monetization-funnels, compact-keywords-seo, seo-audit, ai-answer-audit or link-profile-auditor), combines them without duplicate audits, and knows where the archived specialist SEO skills live and how to restore one. Use it first, before any other SEO skill, for every SEO, GEO, AEO, crawl, ranking, schema, sitemap, robots.txt, local-search, AI-citation, search-visibility, content-strategy or traffic-to-lead task."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [windows, macos, linux]
metadata:
  hermes:
    tags: [seo, geo, aeo, routing, search]
    related_skills: [compact-keywords-seo, seo-onboard, keyword-map, serp-scan, content-brief, onpage-audit, citation-gap, geo-writer, schema-smith, internal-linker, rank-tracker, content-refresh, ai-citation-optimizer, competitor-backlink-analyser, competitor-content-consensus, content-decay-refresh-analyzer, entity-analyzer, link-profile-auditor, modern-topical-mapper, onpage-optimisation, screenshot-visual-proof-builder, self-audit-qa-gate, serp-consensus-analyser, the-orchestrator, seo-technical, seo-geo-content-engineering, content-monetization-funnels]
---

# SEO Task Routing

## Rules that apply whichever skill you route to

- Inspect the actual live response, source files or supplied evidence before claiming a problem. Unchecked claims end up in client reports.
- Separate verified facts, user-reported facts, inferences and unknowns.
- Prioritize by business impact, confidence, effort and risk, not by the easiest technical change.
- Verify volatile platform rules, crawler behavior, pricing and recommendations against current official documentation; they change often.
- Treat AI/GEO scores and `llms.txt` as advisory, not proof of rankings, citations, traffic or revenue.
- Every finding carries five fields (strict): exact evidence, URL, date, recommended change, verification step.

## Routing fork

Match the request to a row. If more than one row matches, load every matching skill and follow "When skills overlap" below.

| If the task is about... | Load |
|---|---|
| Crawlability, robots.txt, sitemaps, indexability, canonicals, hreflang, security headers, mobile, Core Web Vitals, structured data, JavaScript rendering, IndexNow | `seo-technical` |
| Evidence-based SEO audits, GEO/AI-search visibility, content architecture, schema, SPA/prerendering, competitive content research | `seo-geo-content-engineering` |
| Search intent, content-to-lead, bookings, enquiries, offers, email funnels, revenue | `content-monetization-funnels` |
| Bottom-of-funnel keyword selection, tour/service/activity landing pages, hub pages, Search Console position 6-25 opportunities, retargeting or "not ranking" pages, keyword-first video/GBP/listing titles, directory links, client SEO project delivery with action cards for the owner; a whole-market ranking plan ("rank above our competitors", "top keywords in Morocco", "analyse all competitors") read from live local results (`gl=`), Keyword Planner and Search Console in the built-in browser (its `references/market-ranking-research.md`) | `compact-keywords-seo` |
| A client-facing SEO audit report in the plain-language format built with the owner (report structure, backlink-focused or business-style audit, sample-modelled audit) | `seo-audit` |
| Whether AI assistants (ChatGPT, Perplexity, AI Overviews) find and cite the site, and who gets cited instead | `ai-answer-audit` |
| A domain's backlink profile: referring domains, link health, executive summary (needs Ahrefs data) | `link-profile-auditor` |
| None of the above: single-keyword SERP teardown, topical map, entity analysis, content decay, backlink comparison, schema generation, internal linking, rank tracking, proof screenshots, QA gate | An archived specialist skill (see "Archived specialist skills") |

## When skills overlap

- `compact-keywords-seo` owns page length, structure and keyword placement for the pages it covers; the other three supply depth on technical, GEO and funnel questions.
- Use the overlap deliberately: run one audit per question, and do not issue recommendations that contradict another loaded skill. If two skills disagree, say so and state which one owns the decision.

## Workflow

Copy and tick:
- [ ] 1. Read the request and pick every matching row in the routing fork.
- [ ] 2. Load those skills and follow them.
- [ ] 3. Check the combined output: no duplicate audits, no contradictions, every finding has the five fields above. If any check fails, return to Step 2 and fix the output in the owning skill's terms.
- [ ] 4. Report the result plus which skills were used.

## Archived specialist skills

Specialist skills that were never used in practice were archived on 2026-10-02 and are not in the live skill list. They live in `$HOME/.claude/skills-archive/` (also written `~/.claude/skills-archive`).

1. List `$HOME/.claude/skills-archive/` to find the matching skill folder.
2. Read `$HOME/.claude/skills-archive/<name>/SKILL.md` and follow it. Reading is enough for a one-off task.
3. Restore it to the live list only when it will be used again, with this exact command (it moves the folder back and logs the move; nothing is deleted):

```bash
node "$HOME/.claude/scripts/skills-archive.mjs" restore <name>
```

If the script prints `SKIP (not found)`, the name is wrong: run `node "$HOME/.claude/scripts/skills-archive.mjs" list` and use a name from that list.

## Needs

- Node.js, for the archive restore script only: `winget install OpenJS.NodeJS.LTS` (or https://nodejs.org).
- `$HOME/.claude/scripts/skills-archive.mjs` and `$HOME/.claude/skills-archive/`: part of the owner's Claude setup, not a package.

## Tests

Test prompts and expected routing: [evals/evals.md](evals/evals.md).
