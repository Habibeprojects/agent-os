# Page blueprint: planning, writing and building a compact page

Source lessons: 5.1, 5.2, 5.3, 8.2, 10.1, 7.7, 9.2. For AI-citable phrasing use `geo-writer`; for schema (TouristTrip, Product/Offer, LocalBusiness, FAQPage) use `schema-smith`. This blueprint's rules on length and structure take priority for compact pages.

## Contents
1. Plan pages in batches of five
2. Keyword placement: the six spots
3. Title, meta description, H1
4. Page anatomy and mobile order
5. Copy rules
6. Reusable sections
7. Awkward and multilingual keywords
8. Retargeting an existing page instead of building a new one
9. Build notes for React/Vite and WordPress
10. Worked examples (input → output)

---

## 1. Plan pages in batches of five (8.2)

0. **Inventory existing pages first:** load the site audit rows into `site-layout.csv`, and for each keyword search the sitemap, the audit's overlap flags and `site:domain "keyword"`. A keyword that already has a page gets a retarget row (§8), not a new page.
1. Pick ~5 related `build` keywords from the keywords sheet and plan them together in `site-layout.csv`. Merge close variants onto one page.
2. Fill in the layout sheet:
   - **hub (category_1) and hub_category:** where the page lives and which hub section lists it.
   - **words_to_include:** split into must-have and optional. Sources: keyword suggestions, "People also ask", the top-ranking competitor page (borrow useful vocabulary, never copy), and client facts.
   - **URL:** `/hub/keyword-slug`.
   - **Title, meta description, H1, first four H2s:** this is the skeleton, and the copy mostly writes itself from it. Leave OG title/description blank unless you want social-specific copy.
3. Write one brief per page from `assets/landing-page-brief.md` into `<project>/briefs/`.
4. Missing client facts are marked `[NEEDS CLIENT: ...]` and turned into an action card (`handoffs.md` H4). Don't write around them with invented details.

## 2. Keyword placement: the six spots

| Spot | Rule |
|---|---|
| URL slug | Contains the keyword, inside the hub folder |
| Page title | Keyword at the **start** |
| Meta description | Starts with the keyword |
| H1 | The keyword (phrased naturally) |
| First sentence | Starts with, or opens with, the keyword |
| First image alt | Contains the keyword (usually) |

Everywhere else, use natural variants. Bold/strong is for genuine emphasis only. **Don't over-optimise:** on Moz's grader the instructor aims for 96–98, not 100. When a page is already heavily targeted, drop one spot, e.g. the alt text, or use a variant in the first sentence. Keep the essentials: title, URL, meta, H1, opening sentence. `ck_audit.py page <url> --keyword "..."` checks all six plus repetition.

## 3. Title, meta description, H1

- **Title:** `Keyword | true benefit or CTA | Brand` (or `Keyword | Brand` when the SERP is empty of competitors).
  - The benefit must be true: "Hotel Pickup Included", "Private Tour", "Free Cancellation 24h", "Small Groups".
  - A middle segment can also carry a secondary keyword.
  - Check truncation (about 600px, roughly 55–60 characters). The keyword and benefit must be visible; a cut-off brand is acceptable.
  - Title Case is style, not a ranking rule.
- **Meta description:** keyword first → key benefits → CTA. 120–158 characters. Sentence case. Google may rewrite it anyway.
- **H1:** the keyword, natural.

## 4. Page anatomy and mobile order (5.2, 5.3)

Desktop:
1. **H1**
2. **Intro:** 2–3 short sentences tailored to the keyword; the first contains the keyword and states plainly what the searcher gets
3. **Primary CTA** button (tourism: WhatsApp / booking)
4. **Hero image**, directly relevant
5. **Sections:** H2 + short copy, alternating image right / image left, occasional centred text-only section, divider lines. Optional video/GIF, internal and external links.
6. **Reusable/trust sections** (reviews, how booking works, FAQ)
7. **Closing CTA** to the same destination as the top one

Mobile: **H1 → intro → CTA → image**; within each section, text before its image.

Service CTA = "Contact us" → dedicated form or WhatsApp. Product CTA = straight into using or buying.

## 5. Copy rules (5.3)

- **400–500 words** including headings (~415 ideal). 250-word pages can rank. Length should satisfy intent, reassure the undecided, and explain the page to Google.
- Short punchy sentences; paragraphs of 1–3 sentences, mostly one; bullets for use cases and details.
- **Neutral tone:** no sensational words, no superlatives ("best", "greatest", "unforgettable", "magical"). Positive emphasis is fine when true ("completely private", "hotel pickup included"). The instructor says neutral copy converts better and is more likely to be cited by AI chatbots (instructor claim, unverified). It also matches the owner's GEO pitch.
- **AI drafts:** the instructor writes copy by hand and treats unedited AI landing pages as a penalty risk. the owner's safe workflow: real brand and tour facts → AI draft → human edit for accuracy and voice → native-speaker check for FR/ES → run the "list errors, don't rewrite" prompt → publish. Never mass-publish unedited pages. Run `no-ai-slop`/`self-audit-qa-gate` before shipping.
- Mixed intent (9.2): keep the bottom-of-funnel opener, then add a "why / benefits" section and a "how it works" section.

## 6. Reusable sections (5.3, 6.1)

- Save shared blocks (reviews, how booking works, pickup areas, FAQ, trust) as components or templates. Updating one updates all pages.
- When reusing, put **~80% of the unique copy and images near the top**, with the remaining unique content spread lower. Each page keeps a real unique core (itinerary, inclusions, photos, price), or near-identical pages look thin or like doorway pages.

## 7. Awkward and multilingual keywords (5.3, 9.2) [adapt]

- Keyword fragments ("students record themselves reading") become natural sentences in the title and H1 ("Have Your Students Record Themselves Reading"). Keep the exact phrase in the slug. Fix grammar or spelling even if the score drops.
- FR/ES: write natural H1s ("Excursion d'une journée à Essaouira depuis Marrakech"); keep keyword order in the slug where it reads well.
- Each language page has its own title, meta, H1, alt text, OG tags and `hreflang` alternates (+ `x-default`). Translations need a native check (`handoffs.md` H5).

## 8. Retarget an existing page first (10.1, 7.5)

This is the cheapest win, done in about two days in the course's case study:
1. Find 3–5 existing pages that almost serve a specific high-intent need (GSC queries at positions 6–25, or pages already about the tour).
2. Choose one specific bottom-of-funnel keyword per page.
3. Put the keyword in the URL, with a **301 from the old URL**. Only change the slug if the gain is clear; a page already ranking well may just need the other spots.
4. Put the keyword at the start of the title, meta description and H1, and in the first sentence.
5. Make light copy changes, e.g. the intro.
6. Make the page easier to reach from the homepage (hub or footer links).
7. Log every change in `change-log.csv` and request indexing.

## 9. Build notes

- **React/Vite [adapt]:** one reusable `TourLandingPage` component that takes the brief fields. Per-route `<title>`, meta, canonical, hreflang and OG tags must be in the prerendered HTML (see technical foundation §4). Link each page from its hub with a real `<a href>`. Add the route to the sitemap build. Work on a branch; the owner reviews and deploys (`handoffs.md` H6).
- **WordPress:** Yoast/RankMath for the title template (`%title% | %sitename%`) and sitemaps; Elementor or Gutenberg saved sections for reusable blocks.
- **Place pages in a logical folder:** `/excursions/<keyword>`, `/services/<service>`, `/alternatives/<competitor>` (keep alternatives pages factual).

## 10. Worked examples (input → output, illustrative) [adapt]

All three are illustrations of style, not findings: keywords still need a SERP check and every fact needs the client's confirmation. Bracketed markers stay until the client answers.

### Example 1: new English page

Input: keyword `hot air balloon ride marrakech with hotel pickup` (en), brand Example Balloons.

Output:
- URL: `/experiences/hot-air-balloon-ride-marrakech-hotel-pickup`
- Title: `Hot Air Balloon Ride Marrakech | Hotel Pickup Included | Example Balloons`
- Meta: `Hot air balloon ride in Marrakech with hotel pickup, sunrise flight over the Atlas foothills and Berber breakfast. Check dates and book on WhatsApp.` (about 150 characters. The flight details are placeholders until the client confirms them.)
- H1: `Hot Air Balloon Ride in Marrakech with Hotel Pickup`
- Intro: `A hot air balloon ride in Marrakech with hotel pickup starts before sunrise, [NEEDS CLIENT: pickup time] from your riad or hotel.` + one sentence on the flight + `[Book on WhatsApp]`
- H2s: `What the morning looks like` · `Pickup areas and timing` · `Private basket or shared flight` · `Prices, weather and how to book`
- Reusable lower blocks: verified reviews (exact rating, source, date), how booking works, FAQ.

### Example 2: French sibling page (researched, not translated)

Input: keyword `dîner privé désert d'agafay avec transfert` (fr, from the google.fr SERP read), brand Example Tours, English sibling `/excursions/agafay-desert-dinner`.

Output:
- URL: `/fr/excursions/diner-prive-desert-agafay-avec-transfert` (keyword order kept in the slug)
- Title: `Dîner privé désert d'Agafay avec transfert | Example Tours` (add a middle benefit only once the client confirms it)
- Meta: `Dîner privé dans le désert d'Agafay avec transfert depuis votre riad ou hôtel. [NEEDS CLIENT: durée, inclus]. Réservez sur WhatsApp.`
- H1: `Dîner privé dans le désert d'Agafay avec transfert` (natural French, so "dans le" is added)
- hreflang: links to the EN sibling and `x-default`; card H5 (native check) before publishing.

### Example 3: rewriting a hype intro into a compact first sentence

Input: keyword `private agafay desert dinner with hotel pickup`; draft intro `Experience the most magical, unforgettable night of your life under the stars of Agafay!`

Output: `A private Agafay desert dinner with hotel pickup collects you from your riad or hotel at [NEEDS CLIENT: pickup time] and is just your group at the table. [NEEDS CLIENT: one sentence on the menu and setting.]` then `[Book on WhatsApp]`.

Why: the keyword opens the first sentence, superlatives are gone, the sentence states what the traveller gets, and unknown facts are marked instead of guessed.
