# Facebook playbook (Reels, video, Page posts, Groups)

Researched 2026-10-16. OFFICIAL = Meta/Facebook pages; OBSERVED = studies; UNCONFIRMED = not verified.

## Ranking signals
- OFFICIAL (Jul 2025): accounts that repeatedly reuse others' content lose monetisation and get reduced distribution on
  everything they share; duplicate videos are detected and the copies demoted. Facebook's own data: posts with **no
  links, minimal capitalisation and ≤5 hashtags performed best**. https://creators.facebook.com/blog/combating-unoriginal-content
- OFFICIAL (13 Mar 2026): original = filmed or produced by the creator; unoriginal = react/watch-along with nothing
  added, stitched clips, re-uploads, border/caption/speed-only edits; repeat offenders become non-recommendable.
  Original-Reel views and time roughly doubled H2 2025 vs H2 2024. https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook/
- OFFICIAL (Apr 2025): spam crackdown on accounts flooding Feed. https://about.fb.com/news/2025/04/cracking-down-spammy-content-facebook/
- OFFICIAL: demoted categories: clickbait links, engagement bait, fact-checked misinformation (updated 2 Jul 2025).
  https://transparency.meta.com/features/approach-to-ranking/types-of-content-we-demote/ Calls for help, advice or
  recommendations are not demoted.
- OFFICIAL (Jun 2025): every new video publishes as a Reel; length limits removed; horizontal allowed; recommendations unchanged.
- OBSERVED: Friends tab (friends-only feed, US/CA, Mar 2025) re-emphasises friend content; distribution has long been
  driven by shares into friend graphs and Groups.

## Formats
Reels = all video (short, long, horizontal). Original Reels are the rewarded unit. Text posts: no links in the body,
≤5 hashtags, no caps. Groups: no 2025 ranking statement found (UNCONFIRMED); still where Marrakech travel-planning and
local community shares land.

## Hooks (patterns to test; no public Reel URLs could be verified)
Story opener ("Last week a guest asked me…", never patient details); local hook ("If you live in <city> and can't get
a psychiatry appointment…"); price/time anchor ("3 days, Marrakech to Merzouga, what it really costs"); plain-English
explainer in 60 s; "tag someone who…" (earnest, specific); contrast ("tourist Marrakech vs local Marrakech");
behind-the-scenes; serial episodes ("Day 12").

## Health content (the clinic)
Organic education is allowed; keep "educational, not medical advice" and a crisis line, never a patient. Paid: Meta's
Advertising Standards restrict prescription-drug and online-pharmacy/telehealth ads to certified advertisers (LegitScript
or written permission): read the current policy text before any paid campaign (policy names verified, wording UNCONFIRMED).

## Length and pacing
No official first-seconds or length guidance (vendor numbers UNCONFIRMED). Length limit removed.

## Captions and CTAs
"Share this with a friend planning Morocco" (specific, earnest) is safe; "LIKE if you agree" is engagement bait.
Comment→Messenger flows only with a real deliverable; like/share-gating is barred by spam policy. Links: first comment
or the Page CTA button.

## Cadence and timing (OBSERVED)
1-2 posts/day (Hootsuite); Tue/Thu best, weekends and Monday lowest (ContentStudio); weekday 9-10 am (ChartLocal).

## Viral triggers
Shares to friends and Groups; local, emotional, story-first content; originality (official boost since 2025).

## What not to do
Watermarks, recycled content, react/stitch with nothing added, re-uploads (OFFICIAL); clickbait links and engagement
bait (OFFICIAL); bought engagement (500k accounts actioned H1 2025); >5 hashtags, links in the body, ALL CAPS (OFFICIAL data).

## Search queries
In-app: search → **Videos** → **Reels** filter (there is no /search/reels/ URL) → **Date posted**: a custom range
(e.g. the last 60 days; "This month" means the calendar month); Sort By offers only Relevance / Most recent. Then open
each candidate Page's **Reels** tab: plays show there, and that grid gives the Page median for the outlier rule.
Worked 2026-10-16: `riad marrakech`, `ADHD psychiatrist`, `vibe coding`.
| Niche | In-app | Pages / Groups to mine |
|---|---|---|
| riads / tours | `desert tour from Marrakech`; `riad tour Marrakech` | /saharadeserttoursfrommarrakech, /moroccodesertcamps (marrakeshdeserttour and traveltomoroccoooo have almost no reels); Groups: "Morocco Travel Tips" (verify names in-app) |
| clinic | `ADHD psychiatrist` (worked); `psychiatrist explains anxiety`; `telehealth psychiatry <state>` (untried) | local community and parents' groups (verify in-app) |
| brand | `AI agent built with Claude`; `build in public developer` | AI builder groups |
Google: `"facebook.com/reel" Marrakech desert tour`, `facebook.com/groups Morocco travel planning`.

## Real examples logged
`node scripts/log.mjs top --platform facebook`. Public Page posts show reactions/comments/shares; Reel plays show on
the Page's Reels tab. Saves are never shown (log 0). Captions may be Facebook's auto-translation: say so in notes.
Logged 2026-10-16: a hosted riad reveal tour (922k plays vs a ~1.5k Page median), a clinician playing both conditions
in a split-screen comparison (989k vs ~5k), a comment-gated tool list with a 1/4-4/4 counter (221k vs ~1.1k; more
comments than likes).
