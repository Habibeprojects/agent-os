# X (Twitter) playbook

Researched 2026-10-16 against X's open-sourced 2026 ranking code (github.com/xai-org/x-algorithm, `home-mixer/params/param.rs`).
The catalog skill `twitter-algorithm-optimizer` (2023 weights: 13.5, 75, −369, "150× a like") is outdated: use this file.

## Ranking signals (OFFICIAL unless marked)
- Score = Σ weight × P(action). Positive: Reply 5.0, Quote 5.0, Share via copy-link 20.0, Share via DM 5.0, Share 2.0,
  Follow author 4.0, Retweet 1.0, Favorite 0.66, click-then-dwell 0.4, Open link 0.2, Profile click 0.0, Video open 0.02,
  video quality view 0.0. Negative: Report −234, Mute −58.8, Not interested −52.3, Block −31.2, Not dwelled −0.02.
  A reply from a mutual follower gets +15.0 (≈30× a like). Weights multiply probabilities, not counts.
- Candidates older than 48 h are filtered; cold start up to 2 h. Repeated posts from one author in a feed decay to a
  floor (author diversity). Out-of-network posts get a discount; new authors below an impression threshold get a boost.
- For You = in-network ("Thunder") + out-of-network (Phoenix retrieval + SimClusters + popular); Following = in-network only.
- Links: no penalty rule in the code; Musk (29 Jul 2026): "we haven't [penalised links] for over a year". Third-party
  tests still show 30-94% fewer views with body links (method undisclosed): measure on our own account.
- Premium: official wording is "reply prioritization" (Basic < Premium < Premium+); nothing in the code about Premium
  boosting posts. Reply downvotes (Mar 2026) are a training signal.
- Grok-based spam/category/brand-safety classifiers run before ranking (OBSERVED, May 2026 commits).

## Formats (OBSERVED: Ordinal, 87k posts, Jan 2024-May 2026, engagement ÷ impressions)
Threads 1.89% (highest engagement rate; every self-reply and answered comment is a scored reply); text 0.67% but the
largest impressions; image + text (screenshots of terminal output, calendars, dashboards) middle; video 0.53% (lowest;
no published video boost, UNCONFIRMED). Long posts (Premium, 25,000 chars) and Articles: no ranking evidence either way.

## Hooks (real posts)
1. Vulnerable confession from an authority: "I've never felt this much behind as a programmer." (Karpathy, 3.6M views, 22k likes)
   https://x.com/karpathy/status/2004607146781278521
2. Roll call / in-group pride: "In the last couple weeks, X has been joined by: …" (Nikita Bier, ~1.5M views)
   https://x.com/nikitabier/status/2081790015995248960
3. Plain announcement with an artefact everyone wants: "We have open-sourced our new X algorithm" (1,600 GitHub stars in 6 h)
   https://x.com/Engineering/status/2013471689087086804
4. Workflow thread "my setup is surprisingly vanilla" (Boris Cherny, 8.1M views, 104k bookmarks; URL not captured)
5. Build-in-public number with a screenshot ("$20K MRR in 83 days"); 6. contrarian claim; 7. deadpan reply to a big
   account; 8. question that forces a side: patterns, no verified URLs.

## Length and pacing
Hook in the first ~120 characters. Threads 5-8 posts, one idea each, end with a question and a copy-link-worthy summary.
Be there 30-60 min after posting; the 2 h cold start and 48 h filter are the hard bounds.

## Captions and CTAs
"Bookmark this" has no weight: ask for it only as a human nudge. Ask for replies ("reply with your X"), DM shares
("send this to…"), copy-link shares (give a thing worth linking: repo, checklist, template). Quote a big account's post
with a real addition (quote 5.0). Links: test body vs first reply on our account; pin the reply. Never bait
("like if you agree"): spam classifiers run first.

## Cadence and timing (OBSERVED)
Buffer (8.7M posts, Mar 2026): Tue 9 am, Wed 9-10 am; 9-11 am weekdays reliable; evenings and Saturday weakest; daily;
answering comments ≈ +8% engagement. Sprout: Tue-Thu 12-6 pm. Spread posts out (author-diversity decay) or use one thread.
Clinic: convert posting times to the audience timezone. Morocco: 9-11 am ET = 2-4 pm.

## Viral triggers
Hot takes and contrarian claims (replies and quotes at 5.0); build-in-public numbers with screenshots; replies under
big in-niche posts (replies travel further than our own posts out of network; mutuals' replies +15); shareable
artefacts (copy-link 20.0); vulnerability from credentialed people; for riads, native video plus a cost or
"what nobody tells you" line; for the clinic, myth-busting with a clear boundary ("not medical advice") to avoid reports.

## What not to do
Anything that draws reports (−234), mutes, "not interested": rage bait, medical over-claims, spam tagging. Five standalone
posts in an hour (diversity decay). Pods and bots (classifiers). Treating Premium as a post boost. Quoting the 2023
weights. Clinic: never imply a diagnosis or name a patient in replies.

## Search queries (X advanced search)
| Niche | Queries |
|---|---|
| brand | `("Claude Code" OR "claude skills") min_faves:500 since:2026-01-01 lang:en -filter:replies`; `("built with Claude" OR "Claude Code") MRR min_retweets:100 since:2025-10-01`; `("AI agent" OR agents) ("in public" OR shipped) min_faves:1000 since:2026-01-01 filter:images`; `SKILL.md OR "skills for Claude" min_faves:200 since:2026-01-01` |
| clinic | `(psychiatrist OR "psych NP" OR PMHNP) min_faves:1000 since:2025-10-01 lang:en -filter:links`; `(telehealth OR telepsychiatry) (<state> OR <city>) min_faves:50 since:2025-10-01`; `(ADHD OR SSRI OR "med management") psychiatrist min_retweets:200 since:2025-10-01 lang:en`; `(psychiatry OR "mental health") "private practice" min_faves:300 since:2025-10-01 filter:videos` |
| riads | `(Marrakech OR Marrakesh) riad min_faves:500 since:2025-10-01 filter:videos`; `(Morocco OR Maroc) (Sahara OR Merzouga OR Agafay) min_faves:1000 since:2025-10-01 filter:native_video`; `Marrakech ("what nobody tells you" OR scam) min_faves:300 since:2025-10-01 lang:en`; `(Marrakech OR Maroc) riad min_faves:300 since:2025-10-01 lang:fr` |
Google: `site:x.com "Claude Code" skills thread 2026`, `site:x.com Marrakech riad video 2026`, `site:x.com psychiatrist telehealth thread 2026`.

## Real examples logged
`node scripts/log.mjs top --platform x`. X needs login for almost everything; read views/likes/reposts in the user's
Edge and record the date. No clinic or Marrakech examples were found from the open web: run the queries above in-app.
