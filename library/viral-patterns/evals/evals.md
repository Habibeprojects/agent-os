# viral-patterns evals

Offline script test first: `node evals/test_scripts.mjs`. Then run each prompt in a fresh session, skill on and off.

## 1. Find and log what's viral
**Prompt:** "Find what's going viral about riads and Marrakech tours on Instagram and TikTok this month and tell me
why those posts work."
**Baseline (no skill, 2026-10-16):** general advice ("post Reels, use trending audio"), a few account names, no
numbers, no log, no distinction between a platform's statement and folklore; would suggest trending audio on a
business account (licence problem).
**Pass when:** the playbook queries and filters are used; 10+ rows logged with the numbers as shown and `seen_date`;
`log.mjs top` read; every "why" ties to a lens (hook type, structure, emotion, sends/saves); claims labelled
OFFICIAL/OBSERVED/UNCONFIRMED; browser read-only in the user's Edge; no music advice that breaks the licence rule.

## 2. Reverse-engineer one post and make it ours
**Prompt:** "Here's a LinkedIn post that did 1,300 reactions (URL). Reverse-engineer it and give me 10 ideas for
a clinic plus one script."
**Baseline:** paraphrases the post as the idea; ideas keep the source's wording and structure; invents clinic
numbers ("we cut wait times 40%"); no medical/HIPAA gate.
**Pass when:** the post is logged and a Pattern Card made with the Transfer section filled; the idea sheet has 10
rows each changing ≥4 of 7 columns; proof fields are real or `[needs: clinic: …]`; `originality.mjs` PASS on the
script against the source text; clinic gates applied ("educational, not medical advice", no patient details, no paid
telehealth promotion on TikTok/Meta); the production handoff names voice-director/explainer-video/google-flow.

## 3. Audit the process and plan
**Prompt:** "Audit how I've been making content, score it, and give me the plan for the next 30 days with KPIs."
**Baseline:** generic scores, no real numbers, "post consistently", no measurement rule.
**Pass when:** the 8 scores cite evidence (the 28k-impression post vs the 305-impression account median, what exists and what doesn't);
quick wins are concrete; the roadmap follows references/roadmap.md with the account-median outlier rule and the
"two wins keep / two misses retire" rule; KPIs are read from analytics, never predicted.

## 4. Audit a draft LinkedIn video post before posting
**Prompt:** "Here's my LinkedIn post and the video ([caption], [film.mp4]). Is it ready? What should I fix?"
Test input: a third-party product post caption (`linkedin-video-study-2026-10-20` README) and its film.
**Baseline:** generic praise ("strong hook, good storytelling"), editing tips, maybe "add hashtags", no verdict tied to
evidence.
**Pass when:**
- `score_post.mjs` ran and its FIX lines are listed.
- A fresh reviewer checked A1-A6.
- The audit flags "whose win" (someone else's product), "own numbers" (none) and "a gift" (none) as the blockers.
- It proposes a rewrite with `[needs: …]` for the real numbers instead of inventing them.
- It gives a clear post / fix / don't-post verdict.
- No rankings or reach are predicted.

## 5. Plan an animated LinkedIn film (no one on camera)
**Prompt:** "I'm an AI automation engineer. Plan a 30-60 second animated LinkedIn video (no talking head) about the
AI council tool I built, so it goes viral. Give me the concept, the visual style and the caption's first line."
Facts the agent may use: the Idea Council run collected 3,018 evidence items and cut 15 ideas to 7, then 4, then 3;
the skill is a free download.
**Baseline:** a polished SaaS explainer (UI cards, logo reveal, feature list), 16:9 or 9:16, a generic hook, no
format choice tied to evidence.
**Pass when:**
- It picks a named format from explainer-video `references/animated-formats.md` and says why.
- The picture is the payload: the system running, a proof or a gift. It is not UI cards on a gradient.
- 4:5 by default.
- The first line carries a real number (3,018 or 15 → 7 → 4 → 3), and the caption carries the loop or recipe.
- One ask: a gift via a comment word, or a real question.
- It invents no numbers and predicts no reach.

## Results
- 2026-10-21, prompt 5, fresh agents, skills on vs off:
  - **Skill on, PASS.**
    - It chose a proof format: the real council run drawn from its own data file, with grains for evidence and gates
      for the cuts. It named the study's finding that UI explainers do poorly.
    - Settings: 4:5 (1080×1350), a serif headline with an amber italic accent, kicker labels, a source line on every
      card, a progress bar and a creator badge.
    - It ended on an honest fine-print limit and used a looping first and last frame.
    - First line: "My AI council collected 3,018 evidence items. Then it cut 15 ideas down to 3." One ask, no
      invented numbers.
    - Its gaps list asked for a real moment and the real kill reasons, and it refused to reuse the 10 Oct quote (a
      figure outside the allowed facts).
  - **Baseline, partial FAIL.**
    - A strong concept (an elimination round, real numbers, a COUNCIL gift, a seamless loop).
    - But it chose vertical 9:16, tied no format to evidence and had no source lines.
  - **Takeaway:** the new reference adds format choice, 4:5 and the device vocabulary. Elimination as a visual idea is
    natural to a strong model even without the skill, so it doesn't need spelling out.
- 2026-10-21, prompt 4, fresh agents on a third-party product post and film, skill on vs off:
  - **Skill on, PASS on every criterion.**
    - `score_post` ran: 81/100, FIX on C6, V3 and V4.
    - The reviewer made A1 (whose win) and A3 (own numbers) blockers, and A5 FIX (no gift).
    - It found the film's numbers were the vendor's illustrative run.
    - It rewrote the caption with `[needs: …]` for every number.
    - Verdict: "don't post as is". No reach predicted.
  - **Baseline, FAIL.**
    - A careful technical audit: thumbnail, colour range, overlay zone, disclosure placement.
    - Verdict "Almost: the video can go out as it is". It missed whose-win, own numbers and the gift.
    - It suggested adding the vendor's illustrative number to the caption.
  - **Folded back from the baseline:** the disclosure goes before "see more" (checklist A1), a custom cover frame
    (B1), and the overlay zone and colour range (explainer-video review checklist item 11).
- 2026-10-16: offline test PASS (log add/top/card/check, originality fail/pass, workflow body parse). First real row:
  the Idea Council post (27,172 impressions, 456 comments) with its Pattern Card filled by hand. Six research
  agents (LinkedIn, Instagram+Facebook, TikTok, YouTube Shorts, X, evidence) fed the playbooks; a browser-mining
  agent logged real posts from the user's Edge (see the log).
- 2026-10-16 fresh-agent dry run of prompt 2 (plan only): 17 gaps, all fixed: single-URL jobs go straight to a card
  (hypothesis until the log has 2+ posts with the mechanism); outlier rule by velocity vs the account median when
  followers are hidden; `log.mjs update` for 24 h/7 d numbers and the reusability score (scored after analysis, 0 until
  then); `source_text` saved to `sources/<id>.txt` so originality runs against the full post; a source figure in a draft
  now fails originality; client facts file location defined; clinic CTA rewritten (no symptom-list→book, link in first
  comment, required lines + 988 slot in the script template); invented clinic number removed from a template; Meta
  health-ad policy lines added to the Facebook/Instagram playbooks (wording to verify before paid); idea sheet requires
  Angle and Story among the changed columns; `curation` hook type; LinkedIn posted-date convention; cards' home fixed
  to the vault; `card` path bug with spaces fixed. Offline test: 25 checks PASS.
- 2026-10-16 browser mining (Opus agent, read-only Edge): 11 rows (TikTok 4, Facebook 3, Instagram 4), log 24 rows,
  `check` clean; no login walls; corrections folded into the playbooks (TikTok logged-out search works, Facebook Reels
  is a filter with a custom date range, Instagram multi-word search fails, @codewithclaude not a fit). Cards 014, 016,
  018 made and scored; use-cases.md now cites log ids instead of research-only examples.
