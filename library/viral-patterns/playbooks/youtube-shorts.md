# YouTube Shorts playbook

Researched 2026-10-16 (36 yt-dlp searches, no login; numbers copied from yt-dlp). OFFICIAL = YouTube Help/Blog; OBSERVED = studies or our data.

## Ranking signals
- OFFICIAL: Shorts are ranked on performance and personalisation: whether viewers watch, skip or mark "not interested",
  then whether they "stick around" (share who chose to view, average view duration, average percentage viewed); likes
  and surveys signal enjoyment. https://support.google.com/youtube/answer/11914225
- OFFICIAL: Studio metrics "Stayed to watch" (formerly "Viewed vs swiped away") and "Engaged views" (stayed past the
  first seconds, loops excluded). Since 31 Mar 2025 public views count every start or replay; monetisation uses engaged
  views. https://support.google.com/youtube/answer/12220281
- OFFICIAL: Shorts up to 3 minutes (square or taller) since 15 Oct 2024. https://blog.youtube/news-and-events/tall-updates-coming-to-shorts/
- OFFICIAL: Shorts performance does not hurt long-form recommendations; no minimum cadence; surfaces = Shorts feed,
  Home, Subscriptions (most recent), Search (metadata match + click-and-watch), sounds pages, Trends page, and search
  results including TVs. https://support.google.com/youtube/answer/10059070
- OBSERVED: videos are judged individually, not as a channel average (Rene Ritchie, second-hand). Google Search
  carousels: SEO-blog claims only.

## Formats (OBSERVED from the data)
Launch demo, screen recording + one voice, 80-150 s (Claude, OpenAI, Google: 43k-307k views/day); one-workflow
walkthrough (1-4k views/day on 600-1,300-subscriber channels); clinician-to-camera explainer of one condition, 60-120 s;
institutional animated explainers that still earn 90-190 views/day years later; property walkthrough with music (a
Marrakech riad, 215k views in a month); "before you go" travel tips; recurring characters and mini-series (YouTube's own
Jan 2026 post names them among the most requested content).

## Hooks (real videos, numbers as printed by yt-dlp on 2026-10-16)
1. Announcement: "Introducing Claude Dashboards and Claude Motion" (1.17M views in 8 days) https://www.youtube.com/watch?v=en0GuyhieQk
2. Outcome-first: "Build an App With Claude Design" (188k, 14 days) https://www.youtube.com/watch?v=COJAZQM1aeQ
3. Free/unlimited value: (40.5k, 14 days) https://www.youtube.com/watch?v=3FyBGgkkjSw
4. "Watch this before you go": "First Time at Marrakech Airport?" (8.5k) https://www.youtube.com/watch?v=9thLYLWO9E4
5. "What they don't tell you": "Ouvrir un Riad au Maroc : ce qu'on ne vous dit pas" (2.7k; later unavailable) https://www.youtube.com/shorts/QgSTHs-G9dc
6. Definition: "What is …?" (APA, 115k) https://www.youtube.com/watch?v=Kt1p2gLug60
7. Role-targeted: "… for executives" (10.7k in 8 days on 683 subs) https://www.youtube.com/watch?v=ErParrnyl1A
8. Side-effects / how to handle it (Child Mind Institute) https://www.youtube.com/watch?v=fig6_lKfuig
Counter-example: a "DAY 6 - can I build a $1M AI startup?" series got 0-4 views per episode: the diary format alone carries nothing.

## Length and pacing
Cap 3:00. The best views/day rows ran 41-148 s. Ranking reads "stayed past the first seconds", average duration and
percentage viewed: the first seconds and the share finished matter more than absolute length. "80% retained at 3 s"
type benchmarks are vendor rules of thumb (UNCONFIRMED).

## Titles, captions and CTAs
Title = what Search matches: plain outcome statements, 5-10 words, the keyword in it, no clickbait; "#Shorts" not
required. Links in Shorts descriptions and comments are not clickable; use the official **Related video** link
(Studio → Content → Short → Related video) and a pinned comment for the question. Audio Library sounds can surface on
sounds pages (OFFICIAL).

## Cadence and timing
OFFICIAL: no minimum cadence. OBSERVED (weak, conflicting): off-peak slots and Thu-Sat; test in your own analytics.

## Viral triggers
Launch news from a trusted brand; "free" access to a paid tool; evergreen definition explainers from credentialed
sources that Search feeds for years; trend templates ("Remix → Use this template"); recurring characters.

## What not to do (OFFICIAL)
Non-original Shorts (reuploads, unedited clips, compilations) earn no monetisable views
https://support.google.com/youtube/answer/12504220; misleading titles/thumbnails (spam policy); medical misinformation
policy: no individual diagnosis, no "stop your medication" framing, cite guidelines https://support.google.com/youtube/answer/13813322;
view-bait that gets swiped costs the engaged views that pay.

## Search queries
yt-dlp, no login: `yt-dlp "ytsearch25:<query>" --flat-playlist --print "%(view_count)s|%(duration)s|%(title)s|%(channel)s|https://www.youtube.com/watch?v=%(id)s"`;
filtered this month + under 4 min + by views: `yt-dlp "https://www.youtube.com/results?search_query=<q>&sp=CAMSBAgEGAE%3D" --flat-playlist --print ...`.
YouTube rate-limits per-video date fetches (HTTP 429): fetch dates for the top 10 only.
| Niche | Queries |
|---|---|
| brand | `claude code skills #shorts`; `claude code agents` (filtered); `build in public ai agent #shorts`; `ai agent demo shorts`; Google `"claude code" site:youtube.com/shorts` |
| clinic | `psychiatrist explains #shorts`; `psychiatric nurse practitioner shorts`; `adhd medication psychiatrist` (filtered); `anxiety explained doctor #shorts`; Google `telepsychiatry <state> site:youtube.com/shorts` |
| riads | `riad marrakech morocco` (filtered); `marrakech riad #shorts`; `merzouga desert tour` (filtered); `morocco travel agency shorts`; Google `marrakech tour site:youtube.com/shorts` |
Finding: psychiatry-clinician and Marrakech-agency creators are thin on Shorts this month (0-12 usable rows per query);
institutions and news fill the results. An under-served surface for both clients.

## Real examples logged
`node scripts/log.mjs top --platform youtube_shorts`. Views, likes, comments, dates and subscriber counts are public
logged-out; retention is creator-only.
