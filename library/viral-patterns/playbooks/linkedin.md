# LinkedIn playbook (personal profile)

## Contents
- Measured: 88 video posts (2026-10-20), 42 animated (2026-10-21)
- Ranking signals
- Formats
- Hooks
- Length and pacing
- Captions and CTAs (comment-gating)
- Cadence and timing
- Viral triggers
- What not to do
- Search queries
- Real examples logged

Researched 2026-10-16. OFFICIAL = LinkedIn's own pages; OBSERVED = creator/agency studies; UNCONFIRMED = not verified.

## Measured: 88 video posts (2026-10-20), 42 animated (2026-10-21) (ours, OBSERVED)
Seven searches, past month, Top match. Engagement per follower is adjusted for account size. Study:
your research notes. The audit built on it:
references/linkedin-video-checklist.md.
- **Who speaks and what happened decided the most.** Compared with an account of the same size:
  - first-person first line ~4.5×;
  - a real moment in the text ~4.7×;
  - a person rather than a company page ~5.5×;
  - no link in the body ~1.7×;
  - hashtag piles were worse.
- **Editing pace did not rank posts:** cuts, moving share, frozen stretches, length. Vertical was not better than 16:9
  in this sample. Keep craft as hygiene, not as the lever.
- **Our two posts score the same on caption rules (~80/100) and differ 128× in impressions** (council 27,172 vs a third-party product
  212). The content items separate them: whose win, own numbers, a gift, ad smell.
- **A blind reviewer agent ranked 53 held-out posts at rho 0.47 against real engagement** (0.51 with the automated
  score). Use both before posting: `scripts/score_post.mjs` plus the reviewer prompt in the checklist.
- **Animated films (42 posts, last 3 days, 2026-10-21):**
  - The picture is the payload: a spectacle, a proof, a gift or a sourced data story. SaaS UI-motion explainers sat at
    the bottom (~0.5×).
  - A number in the first line ~3.8×.
  - The top three were all 4:5.
  - More movement went slightly with more engagement (the opposite of talking heads).
  - Checklist items H1-H5; the formats are in explainer-video `references/animated-formats.md`.

## Ranking signals
- OFFICIAL, 12 Mar 2026: feed ranking moves to LLM-augmented recommenders that understand what a post is about; uses
  declared signals (industry, skills, geography) plus engagement over time; "not a popularity contest". LinkedIn is
  reducing repetitive low-substance posts and engagement bait, names "comment to agree" prompts and videos that don't
  match their text as bait, works to make pods ineffective and curbs comment automation.
  https://news.linkedin.com/2026/ImprovingTheFeed
- OFFICIAL, 2020: dwell time is a ranking input, measured on the feed (from half the post visible) and after the click;
  a skip model treats very short views as negatives. https://www.linkedin.com/blog/engineering/feed/understanding-feed-dwell-time
- OFFICIAL, 2022: posts that expressly ask for likes/reactions are not amplified; polls from strangers shown less.
  https://www.linkedin.com/blog/member/product/keeping-your-feed-relevant-and-productive
- OFFICIAL: spam policy lists reaction polls, chain-letter asks, feature misrepresentation ("double-tap"), repetitive
  comments. https://www.linkedin.com/help/linkedin/answer/137372
- OFFICIAL: comments +32% YoY, video watch time +36% (Q3 FY25 earnings).
- OBSERVED: Algorithm Insights 2025 (1.8M posts): reach −50% YoY, engagement −25%; 2026 edition: company pages +33%
  reach, 34% of top posts under 600 characters, no hashtags +5-10% (second-hand, UNCONFIRMED). "Golden hour" = first
  30-60 min (creator studies). Comments ≈ 2× likes in testing: UNCONFIRMED.
- Our own measurement, one post (n = 1, 2026-10-10): 27,172 impressions, 456 comments, 196 reactions, 11 reposts from a
  305-impression account median (the account's previous 9 posts, read 2026-10-16; at 6 days: 28,152 impressions, 210 reactions,
  470 comments, 11 reposts, ~92× the median); the comment-gated CTA drove it, and most comments are the keyword, not
  discussion. One result is a hypothesis; keep measuring.
- Reading a post logged-out: reactions/comments sometimes show, the date often not. The activity id in the URL shifted
  right by 22 bits is the post's epoch milliseconds (observed convention; note it in the row). Followers are on the profile.

## Formats
| Format | Evidence |
|---|---|
| Document (PDF carousel) | ~1.39× baseline reach, ~6.6% engagement (van der Blom 2026, second-hand, UNCONFIRMED); best for lists, checklists, "the skill in 8 slides" |
| Short native video 30-90 s, vertical 9:16 | ~0.86× reach but ~5.6% engagement (same, UNCONFIRMED); the full-screen vertical feed is official. Our 88-post study (2026-10-20): vertical was not better than 16:9 once the account size was accounted for; choose the format the content needs |
| Static infographic / comparison image (4:5) | Nikki Siapno "MCP vs API vs Skills": 1,574 reactions, 228 reposts (2026-10-16): reference content earns reposts |
| Text-only, under 600 characters | rising share of top posts (UNCONFIRMED) |
| Polls | throttled for strangers (OFFICIAL 2022) |
No official ideal video length exists.

## Hooks (real posts)
1. Solved-problem confession: "I finally figured out a reliable way to get Claude to call skills." (Teresa Torres, 314 reactions)
   https://www.linkedin.com/posts/teresatorres_i-finally-figured-out-a-reliable-way-to-get-activity-7407902908844896256-awwo
2. Public struggle: "I'm really struggling to get Claude to use skills." (54 comments on 42 reactions)
   https://www.linkedin.com/feed/update/urn:li:activity:7394836361645707265
3. Superlative curation: "This Claude Code cheatsheet is the BEST I've seen in 2026. 12 sections." (1,312 reactions)
   https://www.linkedin.com/posts/chorouk-malmoum_this-claude-code-cheatsheet-is-the-best-ive-activity-7441190917740339200-kC0r
4. Ours: contrarian + number: "I stopped brainstorming SaaS ideas. Now 57 AI agents argue about them." (27k impressions)
5-8 (from a 400-post study, no URLs, UNCONFIRMED): odd-precision number ("$4,217.38"); "R.I.P. <old way>"; contrarian
   with receipts; permission slip ("you're allowed to ship ugly").
Counter-example: a thoughtful open-source post with an external link got 7 reactions: the pattern alone carries nothing.

## Length and pacing
- First ~210 characters show before "see more" (tooling convention, not a LinkedIn rule): the hook must stop the scroll there.
- Post: short for reach (under 600 chars) or long when the top-5% quality is there; video 30-90 s, 9:16.
- Be present in the first 30-60 min to answer comments (OBSERVED).

## Captions and CTAs (comment-gating)
- "Comment X and I'll send it" is not named in any official text; "comment to agree" is. Treat the gate as working
  today and at risk tomorrow: the post must carry value on its own, the ask goes low, and the thing promised must be
  real and sent (the `linkedin-comment-replies` skill does the sending). Alternative that LinkedIn favours: the asset
  inline as a document post, plus a real question that produces substantive comments.
- Never ask for likes/reactions or run reaction polls (OFFICIAL).
- Links: no official penalty; observed studies disagree (−18% to −60%, UNCONFIRMED). Default: link in the first comment.

## Cadence and timing (OBSERVED, studies disagree)
Buffer (4.8M posts, Sep 2026): weekdays 3-8 pm, 2-5 posts/week where results start; Sprout/Hootsuite: Tue-Thu mornings.
Weekends weakest everywhere. Use the audience's timezone (for example a US state; Morocco buyers in Europe/US).

## Viral triggers
Real problems stated plainly (comments > reactions); curated save-worthy resources with the source credited; a decision
shown with real numbers (ours); document carousels (highest reach multiple observed).

## What not to do
Engagement asks and reaction polls (OFFICIAL); pods and comment automation (OFFICIAL 2026); video that doesn't match
the text (OFFICIAL 2026); recycled verbatim content (OFFICIAL 2026); more than 3 hashtags (observed); links in the
body on reach-critical posts (observed).

## Search queries
On LinkedIn: type the string → Content filter **Posts** → Date **Past month** → Sort **Top** (viral) or **Latest**.
Direct URL for videos: `linkedin.com/search/results/content/?keywords=<q>&datePosted="past-month"&contentType="videos"&sortBy="relevance"`.
Reading numbers in the 2026 layout: the counts sit inside the Reaction, Comment and Repost buttons; post URLs are not
in the page; followers show in the hover card on the author's name (a real mouse hover). Move the mouse away before
any click: a hover card left open catches the click and opens a profile, which counts as a profile view.
| Niche | Queries |
|---|---|
| brand (AI builder) | `"Claude Code" skills`; `CLAUDE.md OR subagents`; `"AI agent" "building in public"`; `"MCP server" "I built"`; `"Claude Code" workflow` |
| clinic (psychiatric telehealth) | `PMHNP telehealth <state>`; `telepsychiatry "private practice"`; `"medication management" <city>`; `ADHD telehealth DEA`; `psychiatry referral "primary care" <state>` |
| riads / tours | `riad Marrakech`; `DMC Morocco incentive`; `"tour operator" Morocco`; `Marrakech tourism 2030`; `Agafay OR "Atlas Mountains"`; `travel agency` (Videos filter) |
| hiring (job seekers) | `job search` (Videos); `"my portfolio"`; `"looking for" "full-time" designer OR developer`; `"I built" portfolio`; `"open to work" video` |
Google: prefix with `site:linkedin.com/posts`.

## Real examples logged
See the log (`node scripts/log.mjs top --platform linkedin`). Public search found posts only in the AI niche; the
clinic and riad rows come from the logged-in browser pass.
