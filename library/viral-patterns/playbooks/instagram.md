# Instagram playbook (Reels, feed, carousels)

## Contents
- Ranking signals
- Formats
- Hooks
- Length and pacing
- Captions and CTAs
- Cadence and timing
- Viral triggers
- What not to do
- Search queries
- Real examples logged

Researched 2026-10-16. OFFICIAL = Instagram/Meta pages or Mosseri quoted by press; OBSERVED = studies; UNCONFIRMED = not verified.

## Ranking signals
- OFFICIAL (Mosseri, 22 Jan 2025): the three signals that matter most are **watch time, likes and sends**; watch
  "average watch time, likes per reach, and sends per reach". Likes matter slightly more for followers, sends for
  non-followers. https://www.socialmediatoday.com/news/instagram-shares-algorithm-2025/738034/
- OFFICIAL: Reels predictions = reshare, watch all the way through, like, go to the audio page.
  https://about.instagram.com/blog/announcements/instagram-ranking-explained
- OFFICIAL: a new Reel is shown to a small audience first; winners get wider distribution. **Trial Reels** test on
  non-followers before followers see it. https://creators.instagram.com/blog/the-latest-with-instagram (Jan 2025)
- OFFICIAL: recommended less: reposts of Reels already on Instagram, visible watermarks, aggregator accounts; Reels must
  be ≤3 minutes to be recommended. https://creators.instagram.com/blog/tips-for-improving-your-reach
- OFFICIAL (30 Apr 2024): originality: reposts replaced by the original in recommendations; accounts with 10+ reposts in
  30 days lose recommendation; edits, remixes and voice-overs are exempt.
  https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through
- OBSERVED (Apr 2026, press): the repost rule extended to photos and carousels. UNCONFIRMED details.
- OFFICIAL (Jun 2024): engagement bait = prompting interactions only to inflate counts; earnest comment/DM exchanges
  and keyword triggers are not bait. "Sends weighted 3-5× likes" is folklore: UNCONFIRMED.

## Formats
| Format | Evidence |
|---|---|
| Reels | reach 36% more people than carousels (Buffer, 4M posts); ≤3 min eligible; only as long as the story needs |
| Carousels | highest engagement per post and most saves (Socialinsider 2025, 0.55% vs Reels 0.52%; Fanpage Karma ≈1.5× Reels); best for lists, "what to expect" steps, room-by-room tours |
| Photo dumps / text-on-image | own photos only (originality rule); text covering most of the frame shown less (creator guidance, verify before quoting) |
| Trial Reels | test every new hook on non-followers first (OFFICIAL) |

## Hooks
No Reel-level URLs could be verified from the open web (login wall); the browser pass fills the log. Patterns to test,
mapped to the evidence file: result-first (proof_first), myth-bust by a clinician (contrarian), POV walk-in to the riad
(pov), "3 skills I use daily" (list), warning before a visit (secret), before/after agent run (before_after),
"what a Marrakech guide won't say" (secret), question to camera (weakest: question).
Accounts to mine in-app: @thepsychdoctormd, @talkmental.health, @mountsinaipsych (psychiatry); @bemarrakech (134k),
@leriadyasmine, @casalalla (riads); @claudeai runs "Comment CLAUDE" gates. (@codewithclaude checked 2026-10-16: a
BLACKBOX AI growth account at 5-10k plays per reel, not a fit.)

## Health content (the clinic)
Same as Facebook (Meta policies): organic education with the required lines; paid prescription-drug and telehealth ads
need certification: verify the policy text before spending.

## Length and pacing
No official first-seconds figure. ≤3 min eligible; shorter advised. Average watch time = watch time ÷ initial plays
(creator-only metric; ask the client for Insights screenshots). Keywords in caption, bio and hashtags feed search (OFFICIAL).

## Captions and CTAs
- Give a **reason to send**: "send this to the friend planning Morocco", "show this to whoever refers your patients".
  Sends per reach is the named non-follower signal.
- Comment-gated DMs ("comment CLAUDE") are allowed when the reply is real; vary the reply wording (Meta spam rules on
  repetitive replies). Link in bio is the only clickable surface; no penalty documented.
- Saves come from reference value: carousels, checklists, itineraries.

## Cadence and timing (OBSERVED)
Buffer (2M posts): the biggest reach jump is from 1-2 to 3-5 posts/week (~12%); gains shrink after. Weekday
mid-morning to mid-afternoon, Mon-Thu (SocialPilot). Instagram publishes no frequency rule.

## Viral triggers
Useful-to-a-specific-person content (sends); reference content (saves); full watch-through and audio-page visits
(Reels predictions); originality is a hard gate.

## What not to do
Watermarks, reposts, aggregation (OFFICIAL); Reels over 3 min (OFFICIAL); engagement bait that only farms counts
(OFFICIAL); bought followers (Meta Inauthentic Behavior policy); trending label music on a business account for a
business purpose (licence, see evidence.md); hashtag overuse (no IG number; Facebook found ≤5 best).

## Search queries
In-app: Reels tab → search → **Reels** filter; Top by default, scroll for Recent. Hashtag pages: **Top** vs **Recent**.
| Niche | In-app | Hashtags |
|---|---|---|
| brand | `claude code tutorial`; `ai agent built in a day`; `build in public developer` | #claudecode #buildinpublic #aiagents |
| clinic | `psychiatrist explains`; `what to expect telehealth psychiatry`; `psychiatric nurse practitioner adhd` | #psychiatry #telepsychiatry #mentalhealthawareness |
| riads | `riad marrakech tour`; `marrakech itinerary`; `morocco desert camp`; `marrakech souk pov` | #riadmarrakech #marrakechtravel #moroccotravel #saharadesert |
Google (quotes, not site:): `"instagram.com/reel" "Claude Code"`, `"instagram.com/reel" riad Marrakech rooftop`, `"instagram.com/reel" psychiatrist telehealth`.

## Real examples logged
`node scripts/log.mjs top --platform instagram`. Reel plays are visible only logged in: read them in the user's Edge,
record `seen_date`, never automate likes or follows. In-app keyword search is unreliable: single short queries
(`riad marrakech`) work, multi-word ones soon return no results and profile lookups rate-limit (HTTP 429); then mine
the Reels grids of named accounts instead, which also gives the account median. Shares and saves are not shown (log 0).
Logged 2026-10-16: a door-knock POV loop that ends on the same door (158.6k vs ~7.4k median), a clinician habit
reframe from a podcast clip (775k vs ~94k), a riad owner's real-costs confession (308k, only 2.7x: below the bar), a
paid #ClaudePartner transformation film (2.29M: paid reach, discount it).
