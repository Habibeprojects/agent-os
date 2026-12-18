# TikTok playbook

Researched 2026-10-16. OFFICIAL = TikTok Newsroom, Creator Academy, Ads help, policies; OBSERVED = studies; UNCONFIRMED = not verified.

## Ranking signals
- OFFICIAL (newsroom, canonical page): signals = interactions (likes, shares, follows, comments, what you post), video
  info (captions, sounds, hashtags), device/account settings (weaker). Finishing a longer video is "a strong indicator
  of interest". The first likes, comments and replays start an early round of recommendations to people whose
  interests match, not followers. Follower count and past hits are not direct factors. "Not interested", hiding a
  creator or sound and reporting feed future recommendations. https://newsroom.tiktok.com/en-us/how-tiktok-recommends-videos-for-you
- OFFICIAL: search matters: Creator Search Insights shows searched topics, "content gap" topics and a search value that
  feeds Creator Rewards. https://newsroom.tiktok.com/en-us/creator-search-insights. Add only relevant text; no stuffing.
- OFFICIAL: For You eligibility: unoriginal/reproduced content, extremely short clips and GIF-only posts are ineligible.
  https://www.tiktok.com/safety/en/policies-and-engagement/fyf-standards
- OBSERVED: a 200-300-account test batch gated on completion (vendor claim); >50% average completion gets more
  distribution (Socialinsider). No point system has ever been confirmed.

## Formats
Short video is the unit; carousels/photo mode appear in For You, Explore and Search (seller docs); "carousels get
pushed" is creator folklore (UNCONFIRMED). TikTok's own travel narratives: vlog, skits, room tour, stop motion, zoom
in, local song, duet; staff-POV "builds trust" (TikTok for Business travel tips). Stitch/duet need real commentary or
they count as unoriginal (Creator Academy). Green-screen reuse of others' footage reported to trigger the flag (UNCONFIRMED).

## Hooks (real videos; view counts not readable off-platform, verify in-app)
1. Speed/outcome: "builds Tinder for movies in 2 prompts" https://www.tiktok.com/@rileybrown.ai/video/7591735797984906526
2. Contrarian: "vibe coding… bad for front end engineers" https://www.tiktok.com/@rileybrown.ai/video/7532564726652456222
   (caption "Don't comment anything, nothing will happen": inverted comment bait)
3. Myth-bust by a clinician: "Your medication isn't supposed to fix your life" https://www.tiktok.com/@shellyelise/video/7631393071372045599
4. Credential + numbered list: "I'm a consultant psychiatrist. Here are my top 3 anti anxiety meds" https://www.tiktok.com/@profahmedhankir/video/7620047303503760662
5. Search-intent title: "How to build an iOS app with claude code" https://www.tiktok.com/@rileybrown.ai/video/7538163985804283166
6. Result-first tutorial ("the map that hit 100k views, in 3 steps"); 7. question ("What's it like to travel with
   strangers?", TikTok's own travel example); 8. hidden-gem reveal ("hidden luxury riad"): URLs not captured.
Discover pages to mine in-app: tiktok.com/discover/best-riad-marrakech, /discover/marrakech-3-day-trip, /discover/claude-vibe-code-app.

## Length and pacing
- OFFICIAL (ads guidance): hook within 6 s, key message within 3 s; 63% of top-CTR ads show the key message in the
  first 3 s; captions and on-screen text at 5-10 words per second so it lands with sound off.
  https://ads.tiktok.com/resources/help/article/creative-best-practices
- OBSERVED (Socialinsider 2026): under 30 s = highest engagement rate (6.0%); 2-3 min = most views (median ~11k);
  30-60 s is the most common published length. Make it as long as the story, not longer.

## Captions and CTAs
2-3 keywords in caption, on-screen text and speech (search); 3-5 hashtags; Creator Search Insights "content gap" is
the official trend finder. Comment-gated CTAs and "part 2" loops: no official statement (UNCONFIRMED penalty). CTA at
the end, sometimes mid-video for travel (TikTok tips). Never make deceptive claims (Branded Content Policy, 2026).

## Cadence and timing (OBSERVED, Buffer)
2-5 posts/week = +17% views per post vs 1/week; 6-10 = +29%; 11+ = +34%; median views per post stay flat (~500), more
posts raise the odds of a breakout. Timing claims conflict (Sunday 9 am / evenings); test.

## Viral triggers
Local or energetic sounds from the Commercial Music Library (business accounts); search-gap topics; replays; a serialised
controversy (a non-clinician's "in love with my psychiatrist" series passed 2M views: a warning for clinics about
parasocial content); "nobody talks about" reveals; TikTok says 50% of travel viewers act within a week.

## What not to do
- Watermarks, reposts, CapCut trial marks, re-uploads without real edits → For You ineligible; repeat → account-wide
  suppression (OFFICIAL). Extremely short or GIF-only posts = low quality (OFFICIAL).
- **Clinic:** telehealth providers and therapy/mental-health consulting are PROHIBITED industries for paid Branded
  Content (policy effective 31 Aug 2026); prescription medicine ads not allowed; harmful medical misinformation removed.
  Organic education is fine with a "not medical advice" line and no individual treatment advice.
  https://www.tiktok.com/legal/page/global/bc-policy/en
- Trending label music on a business account for business purposes (licence; see evidence.md).

## Search queries
In-app filters: **Date posted: This month**, **Sort: Most liked**.
| Niche | In-app | Hashtags |
|---|---|---|
| brand | `claude code`; `ai agents tutorial`; `vibe coding app store` | #claudecode #vibecoding #aiagents |
| clinic | `psychiatrist explains`; `psychiatric nurse practitioner adhd`; `psychiatrytiktok` | #psychiatrytiktok #mentalhealth #adhdtiktok |
| riads | `riad marrakech`; `morocco desert tour`; `marrakech 3 day` | #marrakech #moroccotravel #riad #agafay #merzouga |
Google is unreliable for tiktok.com; use in-app search and the Creative Center
(https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en, login may be needed).

## Real examples logged
`node scripts/log.mjs top --platform tiktok`. Views, likes, comments, shares and saves are visible on a video page by
opening it from search results (a pasted direct URL often loads an error page). Logged-out search works (~12 results
per query); only the date/sort filters need login. Views, shares and follower counts are in the page's item data.
Results follow the browser locale (French/Arabic here). Worked 2026-10-16: `claude code`, `ai agents tutorial`,
`psychiatrist explains`, `psychiatrist adhd medication`, `psychiatrytiktok`, `riad marrakech`, `morocco desert tour`.
Logged: laptop-screen proof shots of a Claude-built result (88-124x followers), a one-person patient/clinician skit
(198x; creator not a clinician: the clinic version needs a real clinician), a riad's own group-split price anchor
("share this with your friends", 35x).
