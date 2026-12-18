# Account audit checklist (Search)

Condensed from thatrebeccarae/claude-marketing (`google-ads/CHECKS.md`, 74 checks) and coreyhaines31/marketingskills (`audit-guardrails`), keeping only checks that apply to Search accounts for local service and travel businesses. Run it at step 1 for an existing account and monthly on live ones.

## Contents
- Scoring rules
- Tracking
- Structure and settings
- Keywords and waste
- Ads and assets
- Landing pages
- Bidding and budget

## Scoring rules
Each check is Pass, Warn, Fail, Unknown or Not applicable. Unknown lowers coverage, never the score. A data source that failed is "partial audit", not zero. Report: number passing, number failing, the worst three problems, and a Missing data list.

## Tracking
- Primary conversion exists and recorded conversions in the last 30 days (Fail if none; for a new account, Warn until the live tag check passes).
- Only real leads are **Primary** (WhatsApp click, call, form). Micro actions (page views, an unused "Phone call lead" goal) are Secondary so they don't steer bidding.
- No double counting: the same action is not counted by both a GA4 import and the native Google Ads tag.
- Tag fires on every page with a WhatsApp or call button (live check per page type: home, offer, hub).
- Enhanced conversions: on if the site has a form with email or phone; Not applicable for WhatsApp-only sites.
- Consent Mode v2 with a consent banner: required before targeting the EU/EEA (Moroccans abroad). Not applicable for Morocco-only targeting.
- Conversion window fits the sales cycle (30–90 days for trips booked weeks ahead).
- GA4 linked and its `whatsapp_click` numbers roughly match Google Ads conversions.

## Structure and settings
- Campaign and ad group names follow one pattern: `Product - Search - Country`; ad groups named by theme and language (`Prix Omra AR`).
- Brand is separate from non-brand when brand searches exist (own budget).
- Ad groups hold 5–15 related keywords with one landing page.
- Search only: Search Partners and Display off. Location "Presence". End dates match the last bookable day.
- AI Max, text customization, final URL expansion and broad match off unless the owner approves a test.
- Ad schedule matches when the business answers (Client A: Mon–Fri 9–19, Sat 9–13). Either schedule ads to those hours plus a margin, or keep 24/7 and confirm night WhatsApp leads get answered next morning. Record the choice.
- Account-level assets carry only the client's phone numbers and URLs.

## Keywords and waste
- Search terms reviewed in the last 14 days (Warn up to 30, Fail beyond).
- Negative list applied to every campaign; at least the starter list.
- No negative blocks an enabled keyword (Fail if any). Save every negative (Negative keywords tab, shared lists, account level) as `{"negatives": [{"campaign": "name or *", "keyword": "...", "match": "broad"}]}`, then run `python3 scripts/check_negatives.py --plan negatives.json --keywords keywords.csv --terms terms.csv --problems-only`. An ad-group negative is tested against its whole campaign: check the ad group before calling it a conflict.
- Irrelevant spend under 5% of cost (Warn 5–15%, Fail above).
- No keyword with 100+ clicks and 0 conversions (a review trigger; pause only past the minimum clicks in `references/low-volume.md`).
- Each keyword lives in one ad group only; the same query does not compete across ad groups.

## Ads and assets
- 2–3 responsive search ads per ad group, each with 15 headlines and 4 descriptions (Warn under 8 headlines or under 3 descriptions).
- Ad strength Good or Excellent; no Poor.
- Headlines contain the keyword variants of their ad group.
- Pinning only when needed (1–2 positions).
- Sitelinks at least 4, callouts at least 4, structured snippets at least 1 per campaign.
- Call assets with the client's numbers (owner verification done if Google asks).
- Image assets added (real offer photos the client owns or has licensed).
- Copy refreshed when departures, prices or cutoffs change; no expired dates live.

## Landing pages
- Message match: the page headline repeats the ad promise and language (`/ar/` for Arabic ads).
- Mobile LCP under 2.5 s (Warn 2.5–4 s, Fail above 4 s). Measure with PageSpeed Insights on the main landing pages and record the date.
- Price, dates and inclusions on the page equal the ad and the latest flyer.
- One clear action (WhatsApp button) above the fold.

## Bidding and budget
- Bid strategy matches conversion volume (`references/operations.md` §Bid and budget rules).
- Target CPA within 20% of real history when used.
- Lost impression share (budget) vs (rank) read and explained.
- Campaigns that convert are not capped by budget while weak ones have spare budget.
