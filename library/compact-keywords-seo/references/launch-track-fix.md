# Launch, track and fix

Source lessons: 8.1, 9.1, 9.2, 13.1. For weekly Google plus AI-assistant visibility tracking, hand off to `rank-tracker`.

## Contents
1. Pre-launch and launch checklist
2. What to expect after publishing
3. "This page doesn't bring bookings": diagnose first (3b not clicked, 3c not converting, 3a not ranking)
4. Change log
5. Re-audit rhythm
6. Reporting results honestly

## 1. Pre-launch and launch checklist (8.1)

Run it for every page, in every language:

1. **Error check.** Paste the page into an LLM with: *"List spelling, grammar and factual-consistency errors. Do not rewrite anything."* Include the title and meta description. AI-detector tools (GPTZero, ZeroGPT) are unreliable, so use them as hints at most.
2. **Facts check.** No `[NEEDS CLIENT]` or `[GAP]` markers left. Prices, inclusions and ratings match the client's confirmation. If any marker remains, stop: return to the brief and card H4; the page is not ready.
3. **Placement check.** Run `ck_audit.py page <url or built html> --keyword "..."`, targeting 5–6/6 without keyword stuffing. If the owner has Moz, the On-Page Grader target is 96–98 (not 100). If it scores under 5/6 or flags repetition, fix and re-run (the page check loop in SKILL.md) before Step 4.
4. **Publish.** the owner, or a Claude commit that the owner deploys (`handoffs.md` H6).
5. **Share preview.** In the Meta Sharing Debugger: Debug → Scrape again. Confirm og:title, og:description, og:image and og:url. Test in WhatsApp too.
6. **Request indexing** in GSC URL inspection (the owner, `handoffs.md` H3). Do the same after every meaningful update.
7. **Track.** Add the 1–3 keywords to `rank-log.csv` or the rank tracker, labelled by hub (excursions, activities, branded...) and set to the right market or language.
8. **Mark done.** In `site-layout.csv` set `done=yes`, `published_date`, `indexing_requested=yes`; in `keywords.csv` set `targeted=yes`.
9. **Link it.** Add the page to its hub page and check it's in the sitemap.

## 2. What to expect after publishing (9.1)

The instructor's own rank histories (instructor data, US English SaaS and services, DA 14–34) show a consistent shape:
- nothing for 1–2 weeks, up to "many weeks";
- first appearance anywhere in the top ~30;
- ups and downs for weeks;
- then usually a stable #1–3 after about 6 weeks to a few months, often without touching the page.

Rules:
- Track weekly from launch.
- **Don't edit a page just because it's moving.** Intervene only when it's slower than expected (section 3).
- When one of your pages ranks poorly for a valuable keyword, build a dedicated compact page for it.
- Reinforce off-site with matching language (directory listings or GBP descriptions that use the keyword).
- Tell clients this timeline up front **[adapt]**. FR/ES tourism SERPs may behave differently, and the owner's own data will replace these expectations over time.

## 3. "This page doesn't bring bookings": diagnose which problem first [adapt]

"No bookings" can mean three different problems with different fixes. Use GSC (page filter, 3–12 months) and the client's inquiry tracking, then work only the matching section.

| Symptom in the data | Problem | Go to |
|---|---|---|
| Few impressions, or positions beyond ~20 | **Not ranking** | §3a |
| Impressions and decent position, but low CTR for that position | **Not clicked**: snippet loses to competitors | §3b |
| Clicks arrive, but few WhatsApp messages or bookings | **Not converting** | §3c |
| No GSC access yet | Unknown | Do §3a's quick checks now; card for the GSC export (handoffs H2) |

Always check first, whatever the symptom: **does another page on the same site compete for this keyword?** The site audit flags pages that lead with the same phrase (a blog post and a tour page with near-identical titles, duplicate service pages). If it does, pick one page for the buying keyword, then retarget, merge with a 301, or differentiate the other.

### 3b. Not clicked
- Title: keyword first, plus a **true** differentiator competitors lack (hotel pickup included, private, free cancellation 24h, small group), and the brand last.
- Meta description: keyword first, 120–158 characters, concrete facts and a CTA.
- Price in the snippet only if it is competitive and confirmed.
- Branded query CTR below expectation at position 1: check what else shows for the brand (GBP, OTA listings, other businesses with similar names).

### 3c. Not converting: a page that ranks but doesn't sell
The course focuses on ranking; these checks come from conversion practice and apply whenever clicks don't become inquiries:
- **Above the fold:** keyword sentence, the real offer, price basis and a WhatsApp/booking CTA are visible on a phone without scrolling.
- **Reasons to book direct rather than via an OTA:** a named operator or guide, verified rating (exact figure, source), cancellation and weather policy, payment method, what's included. Hedged or legal-sounding copy ("published basis", "not guaranteed", "details in your written confirmation") reads as a risk. Rewrite it into plain facts the client confirms.
- **Friction:** long booking forms (keep only what's needed to reply), CTAs that don't open WhatsApp, broken language switchers.
- **Trust assets:** real photos of this experience, correctly captioned (never reuse another tour's photo), real reviews with source.
- **Length and repetition:** compact pages are 400–500 words. Repeated intros or fact lists push the offer down; cut them.
- **Tracking:** confirm WhatsApp clicks and form submits are measured (e.g. GA4 events) before judging changes. If they aren't, make that the first action card.

### 3a. Not ranking after 3–4 months (9.2)

Work through these in order and log every change:

1. **Above the fold.** Does the opening sentence use the keyword and satisfy intent right away? If visitors bounce: add detail to the hook, and use a more relevant or real photo (fake-looking AI images hurt).
2. **Title competitiveness.** If competitors' titles are just the keyword, add a true benefit (`| Hotel Pickup Included |`, `| Private |`, specifics).
3. **Over-optimisation.** A score of 100, or the keyword in every section, can count as stuffing. Remove it from some sections; keep the essentials.
4. **Natural phrasing.** Rewrite keyword fragments as natural sentences and correct grammar.
5. **Spelling and grammar pass** (LLM "list errors only" prompt).
6. **Internal links** (important or competitive keywords only): link from other relevant pages with natural anchors. The default stays hub → page, with the hub in the footer.
7. **Search intent.** If intent is mixed, keep the bottom-of-funnel opener and add "why / benefits" and "how it works" sections. Broaden the title and meta if the business really covers the broader need.
8. **Patience.** The instructor's example went from 50+ to #1 in one week, many months later.
9. **Competing pages:** another page on the site targets the same phrase (see the check at the top of §3). Consolidate or differentiate.
10. **If all pages fail, it's technical:**
   - crawlability
   - stray noindex
   - robots.txt blocking the hub
   - an indexed staging or preview duplicate
   - orphan pages
   - JS-only content

   Go back to `technical-foundation.md`.

## 4. Change log (`change-log.csv`)

Record every edit to a tracked page: `date, url, what_changed, why, expected_effect, review_on, result`. Changes can then be reversed days or months later, and the case study can show cause and effect honestly.

## 5. Re-audit rhythm (13.1)

- After every batch of 5–10 pages: `ck_audit.py site ... --layout site-layout.csv` and compare with the plan. Fix wrong titles, meta or H1s, resubmit changed pages, and 301 any changed URL.
- Monthly: the Search Console triage again (`ck_gsc_triage.py`). New position 6–25 queries become strengthen/build actions.
- Publishing pace in the course: a page every 1–2 days when there's capacity. For client work, batches of 5 per language are realistic.

## 6. Reporting results honestly

- Baseline first: save the 12-month GSC export (queries, pages, clicks, impressions, position) **before** any change, dated in `inputs/gsc/`.
- Report positions and clicks from GSC or the tracker, with dates. Report inquiries or bookings only if the client tracks them. Otherwise write `[GAP: client inquiry tracking]`.
- Keep verified results, client-reported results and instructor claims separate. For visual before/after proof, use `screenshot-visual-proof-builder`.
