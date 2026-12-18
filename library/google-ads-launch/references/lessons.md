# Lessons from the first launch (Client A, 19 Nov 2026)

## Contents
- A budget raise that changed nothing, and pushing one date (8–11 Dec 2026)
- Running a live account (23–27 Nov 2026)
- Highlights (what worked, repeat it)
- Money and tracking
- Offer facts and copy
- Google Ads screens
- Policy and serving
- Research
- Code, sandbox and deploy

## A budget raise that changed nothing, and pushing one date (8–11 Dec 2026)
What happened on Client A's Turkey campaign. The rules drawn from it are in `operations.md` (§ Budget raised, no more results; § Pushing one departure date), `change-workflow.md` and `ui-recipes.md`.
- **Budget 70 → 200 DH/day on 9 Dec brought no extra clicks.** Spend stayed at 94–126 DH/day with 0% of impressions lost to budget and 43–46% lost to rank under Target CPA 40. About 300 eligible searches a day, shown on about half. The raise was made without reading lost IS (budget) first.
- **The "Limited by budget" label showed the whole time.** Quote lost IS (budget), never the label.
- **Nine 29 Dec ads were live and almost never shown:** 21 impressions and 2 clicks in 11 days. Pinned date headlines gave "Poor" ad strength, and the unpinned generic ad in the same ad group took about 95% of impressions. They were reported "live" on 9 and 10 Dec from their status alone; nobody read their impressions. Approved is not served.
- **Mistake on 10 Dec:** the family ad swap paused the only dated ad Google was showing (84 impressions, 26% CTR) and enabled an untested one (9 impressions, 0 clicks). Nobody read per-ad impressions before choosing which ad to pause.
- **Fix on 11 Dec, with the owner's yes:** in the two ad groups that carry the traffic, the generic ad and the family ad were paused and the "28 et 29 décembre" promo ad was enabled again, until the booking cutoff. A one-time rule re-enables the generic ads one hour before the rule that pauses the dated ads. The first plan put both rules in the same hour, which could have left the groups with no ad. The effect was not measured when this was written.
- **The promo ad names two dates with different cutoffs,** so it runs one day after the 28 Dec departure closes. One date per ad avoids that.
- **A booking request sat unanswered in the lead sheet** while the ads were being tuned. The lead sheet is read in every check.
- **Funds:** runway was given at the cap only; at the real spend it was almost twice as long. Give both.
- **Screens:** Segment → Day is greyed out on a 30-day range; the Ads table search box does not filter by headline; a `find` ref went stale after the status menu opened and the click missed; the built-in browser refused docs.google.com, and the Sheets connector read the lead sheet.

## Running a live account (23–27 Nov 2026)
- **A negative added earlier can block a later ad group** (found on Client A, 30 Nov 2026). Broad "ramadan" and "رمضان" negatives on the Omra campaign blocked all 11 keywords of its Ramadan 2027 ad groups, while Google showed them "Eligible". Before adding ad groups or keywords to a live campaign, and at every audit, run the existing negatives against them (`audit-checklist.md` § Keywords and waste).
- **Check that the budget is the limit before raising it.** Merzouga and Ifrane spent 25.56 DH in 3 days against 100 DH/day allowed. Raising them to 100 each changed nothing; Ad Rank and search volume were the limits. Say this first, then do what the owner asks.
- **Rare keywords plus a low bid limit = no impressions** (1 and 3 impressions in 4 days). The fixes:
  - add the place-name head terms (merzouga 27,100/month, ifrane 90,500) as exact match with strong negatives;
  - raise max CPC 3.50 → 6 (with the owner's yes);
  - rebuild the ads.

  The French ads showed the same day; single-word Arabic searches stayed "low Ad Rank".
- **Funds runway is part of every budget answer.** 607 DH at 250 DH/day max = about 2.5 days. Tell the owner the stop date; he decides on funds.
- **A temporary raise gets an automatic revert rule** the same minute (`ui-recipes.md` § Budgets). Otherwise "for two days" becomes permanent.
- **Rebuilt ads: two angles per ad group.**
  - Offer angle: price, dates, departure times, what's included, the real Google rating.
  - Experience angle: stops, options, exclusions stated honestly.

  Wording rules from that rebuild:
  - no "tout compris" when lunches aren't included;
  - "Ski à Michlifen si neige", never a snow promise;
  - options (4x4, extra meals) listed as options.
- **Arabic ads must use the spellings people type** (الى, اسطنبول, افران without hamza) in some headlines. Formal spellings alone got low Ad Rank.
- **Assets already existed.** Before "adding images and extensions", read the associations report. Both campaigns already had images, 4+4 sitelinks, callouts, a snippet and a WhatsApp asset. The real gaps were Arabic callouts on Arabic ad groups and a reviews sitelink.
- **Old ads: pause, never delete;** at most 3 enabled responsive search ads per ad group. An ad under appeal stays paused.
- **"Destination URL isn't working"** in Ad preview right after upload cleared after review with no change. Check with an AdsBot user agent before touching anything.
- **Same-named draft campaigns** make bulk uploads fail with "Missing value in Campaign ID" on every row: add a `Campaign ID` column.
- **Mid-turn instructions from the owner win:** "no need to fix the Meta ad" stopped a planned edit. Re-read the latest message before each outward action.
- **New Year price cut done honestly:**
  - `wasPrice` only on the cells the agency actually reduced (9,100 → 8,950);
  - "Avant 9 100 DH, 8 950 DH" passed review where "9 100 DH → 8 950 DH" was limited ("Punctuation and symbols");
  - an automated rule paused the dated ad groups at the booking cutoff.

## Highlights (what worked, repeat it)
- **Bulk upload beats clicking.** 8 ad groups, 66 keywords, 8 responsive search ads, 100 negatives and 23 sitelinks went in through 5 CSV uploads, each previewed with 0 errors before applying. Templates: `references/ui-recipes.md`.
- **Copy a campaign to clone settings.** Copying the configured campaign gave Turkey the same location, network, bidding and AI Max state. Then rename it and change the budget and end date.
- **Keyword Planner exact volumes.** An account with spend history shows exact numbers (1,300), not ranges.
- **Live tag check.** Clicking the WhatsApp link with `preventDefault` proved the conversion fires without opening a chat.
- **Ad preview and diagnosis is the truth.** It showed "Your ad is showing" while the campaign row still said "no ad groups".
- **Appeal quickly.** One "Dispute decision" appeal for all affected ads cleared 6 false "Unsupported language" flags within an hour.

## What the top public skills added (19 Nov 2026)
Compared with coreyhaines31/marketingskills (61K stars), AgriciDaniel/claude-ads (11K), jdrhyne/agent-skills and thatrebeccarae/claude-marketing. The first version stopped at launch. Added: weekly operations and search-terms review (`references/operations.md`), bid and budget rules (Turkey's 35 → 65 DH jump would break the ~20% rule on a campaign with history), a preview-and-readback change workflow (`references/change-workflow.md`; it would have prevented the coordinate misclick on AI Max), an audit checklist (ad schedule vs business hours, mobile speed, image assets, Primary vs Secondary conversions, impression share), 2–3 ads with 15 headlines per ad group (Client A launched with one ad of 10–14 headlines per group), a small brand campaign, and Facts / Hypotheses / Missing data endings.

## Money and tracking
- The reused campaign had spent 301 DH (152 clicks, CPC 1.98 DH, CTR 23.6%) with **0 conversions** because the site's `send_to` was empty. Fix: step 4 of the skill, before any spend.
- The site also needed `gtag('config', 'AW-…')`; firing only `gtag('event','conversion')` is not enough.
- Turkey showed "low Ad Rank" at a max CPC of 4 DH on a new campaign. Raising it to 6 DH fixed it without changing the daily budget.
- Budget words: "100 DH each day" meant the total across campaigns. When the owner later said "65 for Turkey also", the total rose to 130/day. Restate the total every time a budget changes.

## Offer facts and copy
- The site's Omra "Confort" prices were 2,000–2,700 DH lower than the agency's flyer, and the economy hotel name was wrong. Ask for the latest flyer before writing ads, and fix the site first.
- Never put a price that expires inside the campaign window: 7,950 DH Istanbul was only bookable until 5 Dec (15-day cutoff) while ads ran to 9 Jan, so the Turkey ads carry no price.
- Dated headlines ("Départs 7 déc. et 3 janvier") need a reminder date to edit them.
- A research subagent assumed the client's 29/30 Dec price was 7,950; it was unknown. It also claimed "nobody sells direct from Agadir", which the Meta ads disproved. Always check subagent claims.
- Year-end departures (29/30 Dec) not on the site and with no price: no ads until both exist.
- Callouts are limited to 25 characters, snippet values to 25, sitelink text to 25 with descriptions of 35, headlines to 30, descriptions to 90 and paths to 15. `scripts/build_bulk.py` checks all of them.

## Google Ads screens
- The settings side panel lazy-loads; a coordinate click landed on the AI Max section after the layout shifted. Use `find` refs, and re-read the panel after each save.
- The reused campaign had **AI Max ON** and an **end date of 20 Dec**: both were found only by reading every row of the settings.
- There is no campaign "Languages" row in this UI; Google picks language automatically. Separate Arabic and French ad groups with matching landing pages.
- The campaign name link can open a rename popover instead of the campaign. "Fix campaign" opens the AI Advisor chat, not diagnostics.
- An account-level call asset carried a number that was not the client's (07 79 00 47 66). Account-level assets show on every campaign: audit them. Deleting was blocked, so it was paused.
- Call assets for Moroccan numbers: country Morocco, no call reporting. Google may ask the owner to verify by code.
- **Image assets:** Assets → + → Image → pick the campaign. In the picker, "Upload" takes local crops (use the main file input; a second hidden one does nothing). "Free stock images" gives destination photos licensed for Google Ads with no credit (Kaaba, Medina, Istanbul). Each pick adds square and landscape ratios. Click the picker's Save, then the form's Save. Never use Creative Commons site photos in ads. Crop the client's own photos to 1200×1200 and 1200×628 with sharp (sips can't write temp files in the Mac sandbox).
- The ads table is virtualised and paginated (10 per page): count with the "1 - 10 of N" label and read every page before you report a readback. Set "Show rows" to 100, scroll `div.main`, key rows by ad text (never by status), and rescan after a change settles, or one ad counts twice.
- **WhatsApp message asset** (Assets → + → Message, beta): a "WhatsApp · Send message" button inside the ad, which suits WhatsApp-first businesses. Make one per campaign so the starter message names the offer, write it in Darija and French, and end it with "(Google)" so the agency knows the source. Leave "Optimize for message ads" ticked: it adds a "leads from messages" conversion.
- **Price assets don't offer MAD** (only EUR, USD and similar). Don't show Moroccans euro prices; keep prices in the headlines.
- **At most 3 enabled responsive search ads per ad group.** Pause an old one before uploading a fourth, or the upload row fails with "The number of Ad exceeds a limit".
- **Campaign-level callouts, snippets and sitelinks show with every ad group.** Audit them against each offer in the campaign: "Visa Omra inclus" was true for Saudia but showed with the Ramadan ads too. Arabic ad groups need their own ad-group-level Arabic sitelinks, or the French campaign ones show on Arabic ads.
- Bulk upload file input: the "Upload a file" option opens a native picker. In the page, first override `HTMLInputElement.prototype.click` so a file input is only attached (not opened), then click the option, `find` the input and use `file_upload`.
- A keyword can be edited by bulk upload with `Action: Edit` plus campaign, ad group, keyword text and match type (status or final URL). The preview names each change, for example "status changed from enabled to paused".
- To check serving, set the date range to **Today** on the campaigns page; the default "Last 30 days" ends yesterday. On Client A the Omra campaign showed "Campaign has no ad groups" plus an "inactive" banner while it had 158 impressions and 28 clicks that day. Ad preview can also return "no keywords matched" for every query late in the day, once a campaign has spent its daily budget. Spend and impressions for Today are the truth.
- **A price that expires inside the campaign window can still run** if an automated rule switches it off: select the price ads → Edit → Create an automated rule → Pause ads → Frequency **Once** (the default is Daily, which pauses them tonight), set the last booking day and 22:00–23:00 → Save. Check it under Tools > Bulk actions > Rules (`/aw/bulk/rules/management`).
- Competitor check the normal way: Google search with `&hl=fr&gl=ma` (or `hl=ar`) in the client's Chrome, read `[data-text-ad]` and the "Sponsorisé" labels, and never click a competitor ad. The account owner also sees a "Votre résumé Google Ads" panel at the top. It repeats the stale campaign status and can show old removed ads; ignore it. One evening snapshot can show zero ads, so repeat it in the daytime.
- Competitor pages that redirect break the Chrome extension's text read ("navigated to a different domain"). Read them in the built-in browser pane instead.
- PageSpeed Insights stalls when the browser pane is hidden. Wait about 2 minutes once, then record MISSING. A single run's LCP can disagree with its own LCP breakdown, so confirm with a second run before you act.
- **Applying recommendations can raise a budget.** On 19 Nov a recommendations session applied "HOLISTIC_BUDGET_RAISING" (Omra 65 → 114.80 DH/day) although the budget raise was meant to be declined. After any recommendations session, read the Budget column and Change history (filter text "budget") before reporting.
- "Calls from ads" counts real phone calls from the ad, so keep it Primary even when call reporting can't record Moroccan numbers.
- Low Ad Rank on a brand-new ad group or ad: wait about 24 hours of data before raising the bid limit, and ask first.

## Policy and serving
- "Disapproved (Unsupported language)" hit French and Arabic ads whose headlines were each "Eligible". It was an automated check. Appeal: Dispute decision → all affected ads in specific campaigns → select all → confirm → Submit. New ads added later fall under the same open appeal ("Track appeal" only).
- Campaign status "Campaign has no ad groups" stayed for hours after the ad groups were eligible. Do not trust the campaign row; use Ad preview.
- An ad group whose ads are all disapproved is "Not eligible: All ads disapproved", and its keywords show nothing ("voyage organisé turquie" got no ad for hours). Don't wait for the appeal: add a freshly written 15-headline ad. On Client A, rewritten ads passed review within minutes while the appeal was still open.
- Check every dated phrase against the booking cutoff, not the departure date: "Départs décembre et janvier" broke on 13 Dec because the 28 Dec departure closes 15 days before. Write "Départs jusqu'au 25 janvier" instead.
- An inclusion that is true for one offer is false in a mixed ad group. Tie it to its offer in the same line ("Saudia : visa Omra inclus"), or leave it out.

## Research
- Keyword Planner CSV downloads went to Chrome's own download folder, not the Mac's `~/Downloads`. Read the rows from the page instead (`references/research.md`).
- Meta Ad Library: Facebook clears `localStorage` between searches, so extract each search before navigating. The infinite scroll stalls around 150 cards on big queries; the top cards by impressions are enough.
- The Transparency Center undercounts: the client's own domain showed 0 ads although its campaign had 644 impressions. "0" is not proof.
- "istanbul" and "إسطنبول" in Meta are flooded by clinics, universities and airlines; use "voyage turquie" and competitor names.

## Code, sandbox and deploy
- On the Mac, the Edit tool rewrote `analytics.ts` with CRLF line endings (1,222-line diff). After any edit, run `git diff --stat`; convert back with python if a file explodes.
- Bash sandbox: github.com and the client domain need `allowed_domains`. `npm ci` failed on `~/.npm` (EPERM): use `--cache "$TMPDIR/npm-cache"`. `npm run build` failed on the tsx IPC pipe: run `npx vite build`, then `node --import tsx scripts/prerender.tsx`, then `node --import tsx scripts/verify-seo-build.ts`.
- The repo's git email was broken (no domain in the address) and Vercel refused the deploy. Commit with `git -c user.name="Your Name" -c user.email=you@example.com commit …`.
- Writes to `~/.claude/projects` and `~/.claude/skills` fail from Bash: use the Write/Edit tools.
