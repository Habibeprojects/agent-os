# Script and storyboard: {{title}}

Client: {{client}} · Platform: {{platform}} · Format: {{format}} · Target length: {{length}} s · Pattern Card: {{pattern_card}}
Facts used (each with its source; nothing invented): {{facts}}
Originality check: `node scripts/originality.mjs script.md <source post text>` → PASS required before voicing.

## One line
What the viewer should say to a friend after watching: "{{one_line}}"

## Beats (strict shape; one row per 2-4 s for video, one row per slide for carousels, one row per post for threads)
| # | t (s) | Spoken line (4-14 words) | On screen (what moves and what it means) | Text overlay | Sound | Emotion |
|---|---|---|---|---|---|---|
| 1 | 0 | HOOK: | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| … | | | | | | |
| n | | PAYOFF: | | | | |
| CTA | | | | | | |

Rules: hook in the first 3 s (TikTok/Shorts) or first line (LinkedIn/X); no "and then" between beats (use "but" or
"therefore"); every number on screen has a source in the facts list; every movement means something (the user's
rule); pauses between lines 0.5-1.5 s (vo_mix fails longer gaps); no trending label music on business accounts.

## Caption (platform-native; see the playbook)
Hook line (same promise as the video, not a summary):
Body (2-5 lines, one idea each):
Reason to send/share (Instagram/Facebook) or question for replies (LinkedIn/X):
CTA (one; real deliverable only):
Hashtags (0-3 LinkedIn, 3-5 TikTok/IG, ≤5 FB, none needed on X):
Required lines (clinic and any health content): "Educational content, not medical advice." + crisis line (US: "In crisis? Call or text 988."):
Link placement (first comment on LinkedIn/Facebook, bio on Instagram, pinned reply on X, pinned comment on Shorts):

## Production handoff
Voice: `voice-director` (brief: voice, mood, pace). Picture: `explainer-video` path D (meaning table = the beats
table above) with art and clips from `google-flow`; screen recordings via `app-demo-video`. Vertical 9:16 for
TikTok/Reels/Shorts, 1:1 or 9:16 for LinkedIn, 16:9 for X long video.
