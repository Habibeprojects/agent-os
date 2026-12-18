---
name: compact-keywords-seo
description: Bottom-of-funnel "compact keywords" SEO system (Edward Sturm method) adapted for Marrakech tourism and local-business clients. Finds low-competition buying searches, audits the site, plans and writes short 400-500 word landing pages with strict keyword placement, builds hub pages, launches, tracks, fixes stuck pages, adds video/GBP/directory visibility and white-hat links, and packages it as agency services. Hands the owner step-by-step action cards for anything needing his logins, client facts, approvals, publishing or posting. Use whenever the owner wants more bookings or inquiries from Google for a client or his own site, asks which keywords or pages to create, mentions tour/excursion/riad/activity pages, landing pages that convert, Search Console opportunities, why a page isn't ranking, retargeting pages, keyword-first YouTube Shorts or listings, directory submissions, or selling SEO to a client, or ranking above competitors market-wide, even if he never says "compact keywords".
---

# Compact Keywords SEO

Win the searches people type when they are ready to book, e.g. "private agafay desert dinner with hotel pickup", with short, precise pages that small, low-authority sites can rank. Stop fighting TripAdvisor on "things to do in Marrakech".

**Who this serves.** A freelancer or small agency doing SEO and automation for tourism and local businesses in Morocco, for example a tour agency (React/Vite on Vercel, EN/FR/ES), a horse-riding business or a balloon-ride operator. Keep a short business profile of your own (services, prices, positioning) and read it when pricing or client details matter.

## Must-hold rules (and why)

1. **Never invent facts, data or results.** Tour prices, inclusions, pickup times, ratings, licences, search volumes, positions and client outcomes come from the client, a tool export or a live check. A fabricated detail on a booking page misleads travellers and hurts the client's trust. Use `[NEEDS CLIENT: ...]`, `[NEEDS the owner: A#]` or `[GAP: ...]` instead.
2. **Outward and irreversible actions need the owner's explicit yes each time:** publishing or deploying, messages to clients or journalists, submissions, GBP edits, posting videos, paying. Follow the publish procedure below exactly.
3. **One keyword, one page.** Before proposing any new page, check what already exists: sitemap, `ck_audit.py site` overlap flags, a `site:domain keyword` search, and blog posts. Two pages leading with the same phrase (a tour page and a blog post both titled "…balloon price", or three airport-transfer pages) split rankings. The fix is to retarget, merge with a 301, or differentiate, not add a page. Suggesting a page the site already has is the most costly mistake this skill can make.
4. **Label evidence.** Course numbers are *instructor claims* (e.g. "96–98 page score", "#1 in ~6 weeks"), not guarantees. SERP reads from web search are *approximate* and US-localised: for "who ranks in <country>" read google.com with `gl=`/`hl=` in the built-in browser instead (WebSearch showed foreign OTAs where Moroccan agencies really rank). Only GSC, analytics or tracker exports count as *verified*.
5. **Stay white hat.** No paid dofollow links, keyword-stuffed anchors at scale, fake reviews or personas, parasite SEO, bought upvotes, email harvesting, or thin mass-AI or doorway pages. The course mentions some of these; they get client sites penalised. Flag the risk when a request drifts there.
6. **Bottom-of-funnel only for compact pages.** Informational ideas become an FAQ line, a video or a note. When the owner wants a topical authority map, hand off to `keyword-map`.
7. **Each language is researched, not translated.** EN/FR/ES pages get their own keywords, native phrasing, slugs, meta and hreflang.
8. **Claude does everything it can reach; the owner gets action cards for the rest** (see Hand-offs). Don't stall the project on a non-blocking card.
9. **Verify before calling something done:** run the page check loop on the built or live page and report what the audit actually says. Say "check whether these photos are real" rather than asserting that images are AI-made or stock, unless you can show it.
10. **Keep the project CSVs valid:** write them with a CSV writer, or quote any field containing a comma, and never rename template columns. A broken row silently shifts columns for every script that reads the sheet.

## Pick the path

- **A single question** ("is this keyword worth it?", "fix this page title"): answer directly from the relevant reference file. If a URL is involved, run the page check loop on it. Not the whole pipeline.
- **An existing page doesn't bring bookings:** diagnose first with `references/launch-track-fix.md` §3 (not ranking / not clicked / not converting), then retarget with `references/page-blueprint.md` §8. Use the page check loop on the result.
- **A new project, or "more bookings from Google":** follow the project checklist below.
- **Video, GBP, OTA listings, directories or links only:** `references/beyond-the-website.md` or `references/link-building.md`, plus the matching action cards.
- **Selling, proposals or reporting:** `references/services-and-proof.md`.
- **A whole-market plan** ("rank above our competitors", "top keywords in Morocco", "analyse all our competitors"): `references/market-ranking-research.md`. It uses Keyword Planner, live local results, Search Console and competitor agents, then `scripts/ck_market.py`, and ends in a ranking plan file. Pages it proposes still follow this skill's page rules.

## Project checklist

Copy into the project notes and tick. Skip steps the request doesn't need.

- [ ] 1. **Workspace and asks.** Run `ck_init.py` (below). Read `references/handoffs.md`. Inspect the repo, live site and `inputs/` first, then ask one batch of blocking essentials (usually cards H1/H2, H4, and the repo path or CMS access).
- [ ] 2. **Baseline.** Dated GSC export saved to `inputs/gsc/baseline-YYYY-MM-DD/` before any change (card H2). No access yet: mark `[GAP: baseline]`, continue, and make no before/after claims later.
- [ ] 3. **Technical audit.** `ck_audit.py site <domain> --max <above sitemap size>`; fill `site-audit.csv` (`references/technical-foundation.md`). Check: JS-only content, stray noindex, orphans, competing pages. **If the audit flags JS-rendered content, fix rendering (technical-foundation §4) and re-run Step 3 before writing any page.**
- [ ] 4. **Keyword research.** GSC triage, the six sources, SERP reads, decisions (`references/keyword-research.md`). Check: every `build` keyword has a live SERP read and no existing page leads with it. **If a page already exists, turn that row into a retarget and return to Step 4 for the next keyword.**
- [ ] 5. **Approval gate.** Before copy for more than ~5 pages, show the keyword decisions and the page plan (URL, title, H1 per page) and wait for the owner's go-ahead. Rewriting 20 pages because the keyword choice was wrong costs far more than one check-in. **If he changes the keywords, return to Step 4.**
- [ ] 6. **Structure.** Hub page per language, footer links, 2–3 click depth, sitemap (`site-layout.csv`, technical-foundation §8).
- [ ] 7. **Pages in batches of 5.** Retarget near-match pages first; then layout → brief (`assets/landing-page-brief.md`) → copy → build (`references/page-blueprint.md`). Run the page check loop on every page. **If a page still fails after 3 rounds, stop and show the owner the remaining issues instead of shipping it.**
- [ ] 8. **Launch.** Launch checklist (`references/launch-track-fix.md` §1), then the publish procedure, then request indexing (card H3). **If any `[NEEDS CLIENT]` or `[GAP]` marker remains, do not publish: return to Step 7 and card H4.**
- [ ] 9. **Track and fix.** Weekly `rank-log.csv`, every edit in `change-log.csv`, re-audit after each batch, stuck-page checklist at 3–4 months (launch-track-fix §3–5).
- [ ] 10. **Beyond the site and links.** Keyword-first Shorts/Reels, GBP and OTA wording, directories, cheapest white-hat links first.
- [ ] 11. **Report or sell.** Monthly report or proposal with verified numbers only (`references/services-and-proof.md`).

## Page check loop

Quality-critical: every page runs this before the owner sees it as ready.

1. Run `python <skill>/scripts/ck_audit.py page <built .html or preview URL> --keyword "<primary keyword>"`.
2. Compare the output and the copy against the placement and copy rules (`references/page-blueprint.md` §2–§5) and the page's brief:
   - keyword in 5–6 of the six spots (slug, title start, meta start, H1, first sentence, first image alt), not repeated in every section
   - title keyword-first and about 55–60 characters; meta description 120–158 characters starting with the keyword; exactly one H1
   - 400–500 words, neutral tone (no "best", "unforgettable", "magical")
   - no `[NEEDS CLIENT` or `[GAP` markers; every fact matches the client's answers
   - indexable, self-referencing canonical, OG tags, hreflang siblings for FR/ES
3. Fix what failed, in the copy or in the build. A JS-rendering flag on a React/Vite page is fixed in the build (technical-foundation §4), not the copy.
4. Re-run Step 1. Repeat until everything passes, then report the final audit result, not the first one.

## How tightly to follow each step

| Step | Freedom | Why |
|---|---|---|
| Publishing, deploying, merging to production | **Locked:** the exact procedure below | Irreversible and client-facing |
| Messages to clients, journalists, hosts, directory owners; GBP edits; submissions; posting; paying | **Locked:** Claude drafts, the owner reviews and sends after his yes (cards H7, H9–H11) | Outward-facing, under his name |
| Facts on pages (prices, inclusions, ratings, licences, photos) | **Locked:** client-confirmed only | Fabrication misleads travellers |
| Project CSVs | **Locked:** CSV writer, template headers unchanged | Scripts read the columns |
| Page wording inside a finished brief | **Guided:** page-blueprint rules, wording is Claude's | Style matters, many good versions |
| Keyword ideation, competitor rabbit holes, AI brainstorms, video ideas | **Loose:** aim for many bottom-of-funnel candidates, any method | The SERP check filters them later |

**Publish procedure (exact, every batch):**

*Repo sites (React/Vite, Next.js):*
1. In the client repo: `git switch -c seo/<batch-name>`. Never commit on the production branch.
2. Make the changes, then run the project's own build (e.g. `npm run build`).
3. Run the page check loop on the built HTML for every changed page.
4. Commit on the branch. Ask the owner before pushing the branch, even for a preview.
5. The owner opens the preview deployment, checks the pages on mobile, then merges or deploys himself (card H6). Never push to the production branch or run a production deploy (e.g. `vercel --prod`) without his explicit yes for that batch.

*CMS sites (WordPress, Wix...):* supply copy-paste blocks per field (slug, title, meta, H1, sections, alt text, image file names); the owner pastes and publishes (card H6).

*After "live":* card H3 (request indexing), a `change-log.csv` row per page, and `site-layout.csv` `done`, `published_date`, `indexing_requested`.

## Hand-offs: asking the owner for what Claude can't do

Read `references/handoffs.md` before the first request on a project. The essentials:

- **Claude can:** crawl and audit public pages; read SERPs via web search (approximate) or, accurately, in the built-in browser with `gl=`; read Search Console and Keyword Planner in the built-in browser when the owner's account is signed in there; analyse CSV exports; build keyword sheets, layouts, briefs, copy, schema, captions and directory submissions; draft client messages in Darija, French or English; edit a local repo on a branch.
- **The owner must:** use logins (GSC, Bing, GBP, Moz, directories), export data, request indexing, publish or deploy, supply real facts and photos, get client approvals, get native FR/ES review, send messages, film and post, and pay.
- **Card format (strict)**, appended to `<project>/ACTIONS-FOR-OWNER.md` (template `assets/ACTIONS-FOR-OWNER.md`) and shown in chat:
  - ID, title, status, and what it blocks
  - why it matters
  - numbered steps naming the exact menu or URL, with a time estimate
  - what to send back (a file in `inputs/`, a yes, a URL; never a password)
  - what Claude does meanwhile
- **Ready-made cards H1–H12** cover the common requests: GSC/Bing connection, GSC export, request indexing, client facts form, native review, review and publish, GBP updates, DA readings, filming and posting, directory submissions, sending messages, Screaming Frog crawl.
- Ask blocking essentials in **one batch** at project start. Show **at most 5 open cards**, most-unlocking first. End every working reply with **"Open actions for you"** (id · title · minutes · blocking?).
- Prepare drafts so the action is a paste or a click: a filled directory log, a message already written in the client's language, copy blocks per CMS field.

## Reply shape for project work

The owner reads English well but is not a native speaker, and he acts on the chat reply, not the files. So the chat reply stays **short (about 300–600 words)** and plain. Detail lives in the project files, linked by path.

1. **The answer in 2–3 sentences:** the main diagnosis or recommendation.
2. **What to change / build:** a short table (page or keyword · what to do · why), with exact new titles or meta when relevant.
3. **What I checked:** one line per check, with the real result (e.g. "site audit, 83 pages: no JavaScript problem; 2 pairs of pages compete").
4. **Open actions for you:** ≤5 lines (title · minutes · blocking?). Full steps are in `ACTIONS-FOR-OWNER.md`. For example:
   ```
   Open actions for you
   1. Export Search Console queries · 5 min · blocks keyword research
   2. Send the client the tour facts form · 2 min · blocks page copy
   3. Approve the 5-page plan · 5 min · blocks writing
   ```

Keep script names, card codes (H6, A3) and CSV names out of the main text; put them in the files or a final "Files" line. Gloss jargon the first time (e.g. "SERP (Google results page)"). Worked input → output examples for titles, meta and first sentences are in `references/page-blueprint.md` §10.

## The method in one screen

A **compact keyword** has all five properties:
1. Bottom of the funnel: the searcher knows the solution and is choosing a provider.
2. Low competition: few pages target the exact phrase.
3. Few words needed: a 400–500 word page is enough.
4. Low authority needed: small sites appear in the top results.
5. Misleadingly low volume: one #1 ranking also pulls in many sibling queries.

The instructor's order of work (lesson 13.1), which the project checklist follows:

```
0 BASELINE → 1 TECHNICAL AUDIT → 2 KEYWORD RESEARCH → 3 HUBS + STRUCTURE
→ 4 PAGES in batches of 5 (strict placement) → 5 LAUNCH + TRACK + FIX
→ 6 VIDEO & LISTINGS on the same keywords → 7 WHITE-HAT LINKS (cheapest first) → 8 REPORT / SELL
```

## Phase guide

| Phase | Do | Read | Script / asset | Typical cards |
|---|---|---|---|---|
| 0 Baseline | Dated GSC export before any change; note inquiry tracking status | launch-track-fix §6 | `inputs/gsc/baseline-DATE/` | H1, H2 |
| 1 Technical | Crawl, JS-rendering check (critical on React/Vite), cleanup sheet, trust/NAP, images, share previews | technical-foundation | `ck_audit.py site`, `assets/site-audit.csv` | H1, H6, H12 |
| 2 Keywords | GSC triage; "it's toasted" inclusions; high-leverage qualifiers; competitor rabbit hole; customer language; SERP reads; decisions | keyword-research | `ck_gsc_triage.py`, `ck_keywords.py`, `assets/keywords.csv` | H2, H4, H8 |
| 3 Structure | Hub page per language, footer links, 2–3 click depth, sitemap | technical-foundation §8 | `assets/site-layout.csv` | H6 |
| 4 Pages | Retarget near-match pages first; then batches of 5: layout → brief → copy → build | page-blueprint | `assets/landing-page-brief.md`, `assets/client-facts-form.md` | H4, H5, H6 |
| 5 Launch/track/fix | Launch checklist, request indexing, weekly tracking, change log, stuck-page checklist at 3–4 months | launch-track-fix | `ck_audit.py page`, `assets/rank-log.csv`, `assets/change-log.csv` | H3, H6 |
| 6 Beyond site | Keyword-first Shorts/Reels/TikTok, GBP and OTA listing wording, white-hat Reddit | beyond-the-website | `assets/video-seo.csv` | H7, H9 |
| 7 Links | Directories + GBP → launch platforms (own tools) → expert quotes → linkable asset → podcasts | link-building | `assets/directory-log.csv` | H10, H11 |
| 8 Report/sell | Proposal, monthly report, proof rules | services-and-proof | none | H11 |

## Project workspace

One folder per site. Create or refresh it with:

```text
python <skill>/scripts/ck_init.py <domain> --languages en,fr,es --niche "..." [--repo <path>] [--cms react-vite] [--root <folder>]
```

`<skill>` is this skill's folder (`$HOME/.claude/skills/compact-keywords-seo`). Default root: `$HOME/Documents/seo-work/<domain>/`. When working inside a client repo, `--root <repo>/seo` is fine. The script copies the CSV templates (keywords, site-layout, site-audit, change-log, rank-log, directory-log, video-seo), creates `ACTIONS-FOR-OWNER.md`, `briefs/`, `inputs/{gsc,client,photos}/` and `build/`, and records the phase status in `project.json`. It never overwrites existing files. Update a phase with `--phase technical=done`.

## Templates and assets

| File | Type | Use |
|---|---|---|
| `assets/ACTIONS-FOR-OWNER.md` | **Strict:** keep every card field | Project action-card file (copied by `ck_init.py`) |
| `assets/landing-page-brief.md` | **Strict** for the field table, client-facts list and page rules; the H2 names in the copy skeleton are defaults | One brief per page, in `<project>/briefs/` |
| `assets/client-facts-form.md` | **Default:** adapt the questions to the tour and translate | Facts form the owner sends the client (card H4) |
| `assets/keywords.csv` | **Strict headers** (scripts read them); delete the example row | Keyword sheet, columns in keyword-research §7 |
| `assets/site-layout.csv` | **Strict headers** | Page plan per batch (page-blueprint §1) |
| `assets/site-audit.csv` | **Strict headers** (matches `ck_audit.py` output) | Cleanup sheet (technical-foundation §3) |
| `assets/change-log.csv` | **Strict headers** | Every edit to a tracked page |
| `assets/rank-log.csv` | **Strict headers** | Weekly positions |
| `assets/directory-log.csv` | **Strict headers**; never store passwords | Directory submissions (card H10) |
| `assets/video-seo.csv` | **Strict headers** | Keyword-first video plan (card H9) |
| `assets/market-example/serp.json`, `topics.json`, `queries.csv`, `pages.csv` | **Strict shapes** (the script reads them) | Input examples for `ck_market.py`; copy and replace with real data |

The proposal and monthly report skeletons in `references/services-and-proof.md` are defaults (use judgment).

## Scripts

Standard-library Python 3.10+. Each prints a JSON summary and writes files to `--out`.

| Script | Job |
|---|---|
| `ck_init.py` | Create or refresh the project workspace and phase status |
| `ck_audit.py page <url or .html> --keyword "..."` | Six-spot placement check, repetition, length, title/meta lengths, H1s, indexability, canonical, OG, hreflang, alt text, JS-rendering suspicion |
| `ck_audit.py site <domain> [--max 150] [--layout site-layout.csv]` | Sitemap + link crawl: status and redirects, noindex, duplicates, **pages competing for the same keyword**, click depth, orphans, JS-only pages, lorem ipsum; `audit.csv` matches the cleanup sheet. Use a `--max` above the sitemap size for complete orphan and overlap checks. |
| `ck_gsc_triage.py Queries.csv --brand <name>` | GSC export (EN/FR UI) → protect (1–5) / strengthen (6–13) / build (13–25) / watch, informational and branded queries filtered |
| `ck_keywords.py keywords.csv --site-da N` | Funnel stage (EN/FR/ES wording), build / later / skip / needs-serp decisions with reasons, priority, merge suggestions for near-duplicates |
| `ck_market.py serp serp.json --site <domain>` | Market view: which domains dominate the local results, the client's rank per query, competitor shortlist without OTAs, social, news and government hosts |
| `ck_market.py gsc queries.csv --topics topics.json --pages pages.csv` | Search Console by topic (Arabic-safe regex), authority gaps (many impressions past 30), queries at positions 3–20, same-language cannibalisation checks |

Run them as `python <skill>/scripts/<name>.py ...` (on Windows `py` also works). The scripts run in raw-HTML mode and apply heuristics; a human confirms `build` decisions on the live SERP.

## Needs

- **Python 3.10+**, standard library only, no pip packages: `winget install Python.Python.3.12` (Windows) or `brew install python` (macOS), or python.org.
- **Web search and web fetch** (built into Claude Code) for SERP reads and live page checks.
- **The built-in browser pane** (Claude desktop app) for local Google results, Keyword Planner and Search Console in the owner's signed-in session (market path). No install.
- **git** plus the client repo's own toolchain (usually Node.js: `winget install OpenJS.NodeJS.LTS`, then `npm install` in the repo) for repo sites.
- **Operated by the owner, optional:** Screaming Frog SEO Spider (download from screamingfrog.co.uk; card H12), MozBar or Detailed.com Chrome extension (card H8), Google Search Console and Bing Webmaster Tools access (card H1). Costs: `references/tools.md`.

## Working with the other skills

| Need | Use |
|---|---|
| Any SEO request (entry point) | `seo-routing` sends compact, bottom-of-funnel and page-planning work here |
| Deep technical issues (CWV field data, schema validation, security headers, JS rendering internals) | `seo-technical`; prerender/SSR strategy and GEO: `seo-geo-content-engineering` |
| Full top-10 analysis of one important keyword | `serp-scan` (or `serp-consensus-analyser` → `competitor-content-consensus`) |
| Topical authority / informational cluster planning | `keyword-map` (this skill stays bottom-of-funnel) |
| Writing copy to be quoted by AI assistants | `geo-writer`; keep this skill's length and structure rules |
| Schema for tour, offer, local business, FAQ | `schema-smith` |
| Internal link plans beyond hub + footer | `internal-linker` |
| Weekly Google + AI visibility tracking | `rank-tracker`; AI citation gaps: `citation-gap`, `ai-answer-audit` |
| Auditing one URL broadly | `onpage-audit` |
| Backlink profiles | `link-profile-auditor`, `competitor-backlink-analyser` |
| Copy QA before shipping | `no-ai-slop`, `content-humanizer`, `self-audit-qa-gate` |
| Pricing, proposals, sales scripts, offer ladder | `a sales-playbook skill` (`references/offers-and-delivery.md`), `a business-growth skill` |
| Finding prospects to sell this to | `local-business-growth-intelligence`, `morocco-travel-lead-scraper` |
| Before/after proof visuals | `screenshot-visual-proof-builder` |

Hand off with context: pass the domain, language, keyword and the relevant rows from the project CSVs, so the other skill doesn't redo discovery.

**Archived hand-offs (since 2026-10-02).** These are no longer in the live skill list, so the Skill tool will not find them: `serp-scan`, `serp-consensus-analyser`, `competitor-content-consensus`, `keyword-map`, `geo-writer`, `schema-smith`, `internal-linker`, `rank-tracker`, `citation-gap`, `onpage-audit`, `competitor-backlink-analyser`, `content-humanizer`, `self-audit-qa-gate`, `screenshot-visual-proof-builder`. To use one, read `$HOME/.claude/skills-archive/<name>/SKILL.md` and follow it. If one becomes regular work, bring it back with `node $HOME/.claude/scripts/skills-archive.mjs restore <name>`.

## Reference files

| File | Read when |
|---|---|
| `references/handoffs.md` | Starting a project; any step that needs the owner's access, facts, approval or action |
| `references/keyword-research.md` | Finding, judging, prioritising keywords; GSC mining; multilingual research |
| `references/technical-foundation.md` | Audits, GSC/Bing setup, JS rendering, cleanup sheet, trust, images, hubs and click depth |
| `references/page-blueprint.md` | Planning batches, titles and meta, page anatomy, copy rules, retargeting, build notes, worked examples |
| `references/launch-track-fix.md` | Launch checklist, expectations, stuck pages, change log, re-audits, honest reporting |
| `references/beyond-the-website.md` | Shorts/Reels/TikTok, GBP and OTA listings, Reddit, AI assistant checks |
| `references/link-building.md` | Directories, launch platforms, expert quotes, linkable assets, podcasts, risks |
| `references/tools.md` | Which tool, free substitutes, costs to check, SERP data without Moz |
| `references/services-and-proof.md` | Service packages, proposals, monthly reports, proof rules |
| `references/course-map.md` | Which lesson a rule comes from; path to the full study notes and transcripts |
| `references/market-ranking-research.md` | Whole-market plan: volumes, live local results, Search Console reading, competitor agents, plan template, tested browser snippets |
| `evals/evals.json` | Test prompts to re-run in a fresh session, skill on and off, after a big change |
| `evals/test_ck_market.py` | Contract test for `ck_market.py` on `assets/market-example/` (`python3 evals/test_ck_market.py`) |
