# Keyword research: finding and choosing compact keywords

Source lessons: 2.1, 2.2, 3.1, 3.3, 7.1–7.8 (paths in `course-map.md`). Tourism adaptations are marked **[adapt]**.

## Contents
1. What makes a keyword compact
2. Classify by funnel stage
3. Where keywords come from (6 sources)
4. Reading the SERP
5. Decision rules (build / later / skip)
6. Prioritising
7. The keywords sheet
8. Multilingual research [adapt]
9. Worked tourism example [adapt]

---

## 1. What makes a keyword compact

"Compact" describes the keyword's properties, not its length. Check all five:

| Property | Test |
|---|---|
| Bottom of funnel | The searcher already knows the solution they want and is choosing a provider |
| Low competition | Few pages target the exact phrase in title and URL |
| Few words needed | A 400–500 word page can satisfy it (pages of ~215–250 words have ranked #1) |
| Low authority needed | Low-DA sites (teens to 30s, sometimes under 10) appear in the top results |
| Misleadingly low volume | The tool shows 0–10 or "no data", but one #1 page also ranks for many sibling phrases. In the course's example, an estimated 11–50/month page got ~400 clicks in a month. |

Treat blank or "no data" volume as **1**, never as zero value.

## 2. Classify by funnel stage (from the wording)

| Stage | Wording signals | Use |
|---|---|---|
| Top (awareness) | how, what is, why, things to do, guide, tips, best time, is it safe · FR: comment, que faire, conseils · ES: cómo, qué hacer, consejos | Skip for compact pages. Only an authority play if high-leverage. |
| Middle (consideration) | best, top 10, vs, reviews, comparison, pros and cons, itinerary · FR: meilleur, comparatif, avis, itinéraire · ES: mejor, opiniones, itinerario | Skip or later: comparison lists are long to write and convert worse |
| Bottom (decision) | the exact solution plus qualifiers (who, what, where, format): private, with pickup, from Marrakech, price, book, day trip, transfer · FR: privée, depuis, avec transfert, prix, réserver · ES: privada, desde, con recogida, precio, reservar | **Target these** |

Adding specificity (audience, feature, place, format) pushes a keyword deeper into the decision stage and lowers competition. Example: "desert tour" → "private 3-day desert tour from Marrakech to Merzouga for families".

`scripts/ck_common.py` holds these patterns; `ck_keywords.py` and `ck_gsc_triage.py` apply them. The wording guess is only a first pass. The SERP decides.

## 3. Where keywords come from

Run them in this order; each adds rows to `keywords.csv`.

1. **Search Console mining (lesson 7.5).** Needs GSC access, so the owner exports it (`handoffs.md` H2). Take 12 months of queries at positions 6–25:
   - **6–13:** strengthen the page that already ranks. Add 2–4 sentences using the exact query in the relevant section; no new page unless the keyword is very competitive.
   - **13–25**, or hard to fit into the ranking page: build a dedicated page and link to it from the ranking page.
   - Run `ck_gsc_triage.py Queries.csv --brand <brand>`.
   - Discovery tactic: publish one broad bottom-of-funnel page, wait a few months, then split out what it ranks for.
2. **"It's toasted" (7.1).** List everything the business does or includes, *especially* the obvious things every competitor also does. Buyers search for those details. **[adapt]** For tours: hotel/riad pickup, private vs shared, guide languages, lunch included, camel ride included, small group, child-friendly, same-day booking, pay on arrival.
3. **High-leverage qualifiers (7.2).** Swap in plural or decision-maker audiences: "[solution] for groups / families / companies / schools / wedding parties / travel agencies". Tiny volume, big basket, almost no competition, so put these first. Feature keywords that earn links (embeds, tools) also count.
4. **Competitor rabbit hole (7.6, 7.7).**
   1. Google the seed keyword and note *small* competitors (not OTAs).
   2. Put each competitor domain into a keyword tool's "explore by site" and export its ranking keywords.
   3. Filter out the competitor's brand name, set blank volumes to 1, and move promising rows to the sheet.
   4. For each new competitor you find, repeat.
   5. Without Moz or Ahrefs, the owner can use the limited free queries (`tools.md`), or Claude reads SERPs via web search.
5. **Customer language [adapt].** WhatsApp questions, reviews on Google/TripAdvisor, and the words the client says customers use (`client-facts-form.md` Q11–12).
6. **AI brainstorm (7.7).** Describe the business to ChatGPT or Claude and ask for searches where people describe the use case but don't know the brand. Every idea still goes through the SERP check.

Service and local businesses (7.5): one page per real service; add a location modifier when the service is local or the niche is competitive. Only clone pages for other locations when the service is genuinely delivered there and the copy is adapted. Otherwise they become doorway pages.

## 4. Reading the SERP (7.3, 7.6, 7.7, 3.3)

For each shortlisted keyword, look at the top ~10 results and record in the sheet:

- `top_da`: authority of the strongest results (Moz DA / Ahrefs DR). If no tool is available, record the domains in `top_domains` and judge by who they are.
- `exact_match_count`: how many results put the exact phrase at the start of the title **and/or** in the URL. Moz's page score shows it; otherwise inspect manually.
- `serp_type`: `products`/`services` (people buying) · `listicle` ("best/top N") · `informational` (how-to or definitions) · `ota` (GetYourGuide, Viator, TripAdvisor, Booking dominate) · `mixed` · `different-product` (results sell something else).
- `notes`: anything notable. For example, a low-DA site ranking only because of exact-match anchor links; check its anchors before assuming the SERP is easy.

**"Wide open" SERP:** modest authority, low page-optimisation scores, and nobody has the exact phrase in title or URL. A short, well-targeted page can rank quickly.

**Authority doing the work:** high-DA pages rank *without* targeting the phrase. A low-DA site cannot beat that yet.

**Ignore** tool "difficulty" scores when the product is an exact fit; the course's instructor distrusts them.

## 5. Decision rules

| Situation | Decision |
|---|---|
| Bottom-of-funnel, good fit, open SERP | **build** |
| Many high-DA sites with the keyword in title and URL | **later**: needs authority |
| Page scores mediocre, but results mostly DA 70+ | **later**: wait until site DA is ~30 (maybe 20), or win it with a YouTube Short/Reel titled with the keyword |
| Mostly "best / top N" lists | **later** (comparison intent, long to build) |
| How-to or informational #1 result | Relevance lowered; build only if easy, or add a benefits/how-it-works section (mixed intent) |
| OTA-dominated **[adapt]** | **later** for the site page: try a narrower variant, a keyword-first GBP/OTA listing title, or a video |
| Results are a different product type | **skip** |
| High volume but scattered use cases | **later**, in favour of lower-volume tightly related keywords |
| Near-identical variant whose SERP matches a keyword you already plan | **merge** onto that page |
| The site already has a page (tour, service, blog post) leading with this phrase | **strengthen or retarget the existing page**, never a second page; if two existing pages compete, consolidate |

Keep competitive bottom-of-funnel keywords in the sheet with notes; revisit as authority grows. Never chase top-of-funnel for compact pages.

To win a harder, on-brand keyword (7.3):
1. Put the keyword in the title, meta description, first image alt and copy.
2. Link to the page from the footer with related anchor text.
3. Submit the business to real niche directories using keyword-related wording that points to the page.
4. Make the page more useful than the thin competitor.

## 6. Prioritising

1. Clear intent + decent volume + low authority + nobody targeting the exact phrase = sweet spot.
2. High-leverage (groups, private, corporate, family, events) goes first even with tiny volume.
3. When two keywords are equally open, pick the higher volume. In competitive niches, open 0–10 keywords are still worth it.
4. A competitor with one broad page (e.g. "Marrakech day trips" covering four destinations): either build the broad page too and split out narrower pages, or pick the niches it doesn't cover.

`ck_keywords.py keywords.csv --site-da N` applies sections 5–6 and writes `keywords-scored.csv` and `keywords-decisions.md`, with reasons and merge suggestions. Treat its output as a draft: a human confirms each `build` on the live SERP.

## 7. The keywords sheet (`assets/keywords.csv`)

The column names are strict: the scripts read them, so never rename them.

| Column | Meaning |
|---|---|
| keyword | As searched, lowercase is fine |
| language | en / fr / es |
| category_1 | Hub the page will live under (excursions, activities, transfers, services, rooms...) |
| category_2 | Optional modifier (desert, mountains, family, product line) |
| funnel_stage | top / middle / bottom (blank = script guesses) |
| volume, volume_min, volume_max | From the tool or GSC impressions; blank = 1 |
| top_da, exact_match_count, serp_type, top_domains | SERP read (section 4) |
| relevance | **1 = perfect fit for the business, 10 = poor fit** (course convention); blends fit and ease |
| leverage | yes if the keyword brings more than one sale, a decision maker or links |
| notes | SERP observations; revisit before deciding |
| target_url | Planned or existing URL |
| targeted | no → yes once the page is live and tracked |

Work a long list by sorting on relevance, filtering by category to batch pages on one topic, and filtering out `targeted = yes`.

## 8. Multilingual research [adapt]

- Research each language separately in its own SERP (google.fr / google.es, or language settings). French and Spanish travellers phrase tours differently; never translate the English keyword list literally.
- Each language version is its own row, with its own URL, and is linked to its siblings with hreflang.
- A keyword-first title may be ungrammatical in FR/ES. The course allows natural phrasing when the exact order reads badly; keep the exact phrase in the slug.

## 9. Worked tourism example [adapt]

Seed: example-tours.com offers an Agafay desert dinner.

| Keyword | SERP read (hypothetical until checked) | Decision |
|---|---|---|
| agafay desert dinner | Mixed: OTAs + camps, several target it | later / needs SERP check |
| private agafay desert dinner with hotel pickup | Few exact matches, small operators | **build** (leverage: private) |
| agafay dinner for groups / team dinner agafay desert | Almost no exact matches | **build** (high-leverage) |
| best agafay desert camp | Listicles | skip (middle of funnel) |
| what to wear agafay desert | How-to | skip (top of funnel), or an FAQ line on the page |
| dîner privé désert d'agafay avec transfert (fr) | Research separately on google.fr | build if open |

Numbers and SERP reads in this table are illustrations, not findings. Fill real data before deciding.
