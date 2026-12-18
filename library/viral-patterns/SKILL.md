---
name: viral-patterns
description: Finds high-performing niche posts and videos (LinkedIn, Instagram, Facebook, TikTok, YouTube Shorts, X), logs real metrics in CSV, extracts reusable 12-lens Pattern Cards, generates original scripts/hooks/CTAs with originality checks, and scores drafts before publishing. Read-only browser, never publishes autonomously. Use when finding viral patterns, reverse-engineering posts, drafting pattern-backed content, or auditing LinkedIn drafts.
---

# Viral patterns

The method: find what already works in the niche → measure it → extract the pattern, not the content → make
something original with our own proof → measure ours → fold the lesson back in. Attention is not the goal; leads and
bookings are, so every post names the KPI it is for.

## Rules that always hold
- **Real numbers only.** Every logged post carries the metric as shown on the page and the date seen; every claim
  about a platform is labelled OFFICIAL / OBSERVED / UNCONFIRMED (see each playbook). No invented stats, no "experts
  say". Our own facts come from the client with a source, or they are written as `[needs: …]` and QA blocks publishing.
- **Pattern, never the content.** `scripts/originality.mjs` must PASS on every script and caption against the source
  post(s); mascots, wording, jokes, brand and shot lists of the source are never reused. Formats and structures are.
- **Browser is read-only and the user's own.** Public pages, the user's logged-in Edge (Claude in Chrome), no likes,
  follows, comments, DMs or downloads by an agent; never type into a password field; one agent on the browser at a
  time; a login wall or CAPTCHA stops the task (the user solves it). Platform ToS: no scraping tools against
  Instagram/Facebook/TikTok/LinkedIn; agent-reach only where its doctor says a channel is on.
- **Nothing is published by an agent.** Publishing is the user's click (or `postiz` after the user approves the text).
  Replies to comments go through `linkedin-comment-replies` with the promised asset finished first.
- **Client constraints are hard gates** (QA agent): the clinic never shows or implies a patient, gives no treatment
  advice in comments, carries "educational, not medical advice" and a crisis line (988 in the US) on clinical content,
  and runs no paid promotion where policy bars or restricts it (TikTok bars telehealth and mental-health services from
  branded content; Meta restricts prescription-drug and telehealth ads to certified advertisers: verify the current
  policy text before any paid campaign; organic education is fine); no third-party trademarks or logos; no trending label music on business accounts; nothing
  that names the AI tools in client-facing deliverables.
- **The log is append-only** (`log.mjs` never overwrites; duplicates by URL are refused). Pattern Cards are never
  overwritten either.

## Needs
- Node.js 18+ (scripts use built-in modules only). ffmpeg + ffprobe for `score_post.mjs --video` and the production
  skills: `winget install Gyan.FFmpeg` (Windows), `brew install ffmpeg` (macOS).
- Browser: Claude in Chrome on the user's Edge (loaded with ToolSearch `select:mcp__claude-in-chrome__...`) or the
  built-in browser pane for logged-out pages. `yt-dlp` for YouTube searches with counts (`pip install yt-dlp`).
- The log lives in the vault: `$OBSIDIAN_VAULT/40 Research/Viral Patterns/viral-log.csv` (default
  `~/Documents/Obsidian Vault`); override with `--log` or `VIRAL_LOG`.
- Smoke test (offline): `node $HOME/.claude/skills/viral-patterns/evals/test_scripts.mjs`

## Files
Paths relative to `$HOME/.claude/skills/viral-patterns/`.
- [scripts/log.mjs](scripts/log.mjs): `fields`, `add <rows.json>` (saves `source_text` to `sources/`), `top [--platform --niche --days --n]`, `card <id>`, `update <id> field=value`, `check`, `stats` (the counts a headline may use).
- [scripts/originality.mjs](scripts/originality.mjs): draft vs source posts; fails on copied sentences (8+ words), >8% copied words, >2 shared runs, or a source figure in the draft.
- [scripts/score_post.mjs](scripts/score_post.mjs): pre-publish score of a LinkedIn caption (+ `--video` via ffmpeg); prints each rule with its fix and the items still to judge; `--validate study.json` re-tests the rules on researched posts.
- [references/linkedin-video-checklist.md](references/linkedin-video-checklist.md): the audit (substance, first 1.5 s, film, caption, who posts, ask, after posting), the validated blind-reviewer prompt, niche notes, examples.
- [templates/pattern-card.md](templates/pattern-card.md) (strict shape; the Transfer section is written by hand),
  [templates/idea-sheet.md](templates/idea-sheet.md) (strict: 10 rows, ≥4 of 7 columns changed),
  [templates/script-storyboard.md](templates/script-storyboard.md) (strict beats table),
  [templates/hooks-captions-ctas.md](templates/hooks-captions-ctas.md) (defaults: adapt wording, keep the mechanism).
- Playbooks, one per platform: [linkedin](playbooks/linkedin.md), [instagram](playbooks/instagram.md),
  [facebook](playbooks/facebook.md), [tiktok](playbooks/tiktok.md), [youtube-shorts](playbooks/youtube-shorts.md), [x](playbooks/x.md).
- [references/evidence.md](references/evidence.md): the research behind the 12 lenses and hook types, copyright and music
  rules (Morocco, EU, US), free trend signals, what each platform shows logged-out.
- [references/agents.md](references/agents.md): the ten-agent board (mission, inputs, browser tasks, output file, handoff).
- [references/use-cases.md](references/use-cases.md): brand, clinic, riads, local business: patterns, ideas, platform priority.
- [references/roadmap.md](references/roadmap.md): days 1-7, days 8-30, KPIs and the "working / retire" rule.
- [workflows/viral.js](workflows/viral.js): the orchestrated run (Workflow tool; only when the user asks for it).
- [evals/evals.md](evals/evals.md), [evals/test_scripts.mjs](evals/test_scripts.mjs).

## Pick the job
- **"What's going viral in X?" / fill the log** → Research (R1-R4).
- **"Why did this go viral?" / a URL** → log it (R3, with its full text) then Reverse-engineer (E1-E3) straight away:
  one card from one post is a hypothesis; it counts as a pattern once the log holds 2+ posts with the same mechanism.
- **"Give me ideas / a script / a post for <client>"** → needs a Pattern Card; then Create (C1-C5).
- **"Is this post / video ready?" / audit a draft before posting** → Audit (A1-A4).
- **"Audit my content / my process"** → the Auditor agent (references/agents.md #1), scores on the 8 dimensions, then Research.
- **"Our post is out; what now?"** → Measure (M1-M3).
- **Orchestrated end to end** → `workflows/viral.js` after the user asks for the workflow.

## Research (R)
Copy and tick:
```
- [ ] R1. Brief: client, niche value (brand|clinic|riads|local|other:<name>), 2 platforms (use-cases.md priority), KPI;
          client facts file (viral/<client>/facts.md in the client's project; your notes' Projects folder/ for the user's
          own brand): one fact per line with its source; anything missing is written as [needs: who]
- [ ] R2. Account median: the client's own last 10 posts' views/likes, written into the brief (the baseline every
          outlier is measured against; the only ranking that works where a platform hides follower counts)
- [ ] R3. Search with the playbook's query tables and filters (Top/This month); open posts; one row per post with
          "source_text" = the full caption plus spoken/on-screen words (saved to sources/<id>.txt for the QA step):
          node scripts/log.mjs add rows.json   (fields: node scripts/log.mjs fields)        -> rejected row: fix it
- [ ] R4. node scripts/log.mjs top --niche <client>: an outlier has viral_ratio >= 3, or, when followers are hidden
          (ratio 0), velocity_per_day >= 3x the account median from R2; 20+ rows before the cards of a research job
          (a single-URL job skips this)                                                        -> fewer: back to R3
```
Trend signals before they peak: references/evidence.md "Trend signals" (Creative Center, Google Trends "Rising",
Instagram Reels trends, Reddit rising). Velocity = views/day; outlier = 3-5× the account's median at the same age.

## Reverse-engineer (E)
```
- [ ] E1. node scripts/log.mjs card <id> for the top 3-5 rows (12 lenses filled from the row)
- [ ] E2. Write the Transfer section by hand: the mechanism in one paragraph, what must change, what not to copy
- [ ] E3. Check against references/evidence.md: which hook type and structure it is, how strong the evidence is;
          then score it: node scripts/log.mjs update <id> reusability_score=N
          -> a card whose "pattern" is really its content (a joke, a face, a place) gets 1 and no ideas
```
For a video or animated post that will become one of our films or GIFs, read it with the explainer-video kit's
`references/reference-reading.md` before the card: whole first, then each visual system tied to its words, with a
word-labelled sheet (`clip_tools.mjs sheet --words`).

## Create (C)
```
- [ ] C1. Idea sheet from the card (templates/idea-sheet.md): 10 rows, each changes >= 4 of angle/story/setting/
          characters/proof/format/value; proof = the client's real number or [needs: …]
- [ ] C2. Pick <= 3 with the client; fill every [needs: …]                                   -> unfilled: stop here
- [ ] C3. Script/storyboard (templates/script-storyboard.md): hook in 3 s or line 1, beats with meaning, length per playbook
- [ ] C4. Captions, hooks, CTAs per platform (templates/hooks-captions-ctas.md): one CTA, a real deliverable
- [ ] C4b. Counts and ratios: every count in a headline or film ("24 posts", "10 really viral", "5 platforms") comes
          from node scripts/log.mjs stats, and every × carries its base ("198× its followers"); one base per piece
- [ ] C5. QA: node scripts/originality.mjs script.md <log dir>/sources/<id>.txt (and the captions) -> PASS (a source
          figure in the draft fails; when the source is our own earlier post its figures are ours: rerun with
          --allow-numbers and cite the facts file); facts sourced; client gates incl. the required lines; platform don'ts
          -> any FAIL: back to C3/C4
```
Then production: `voice-director` → `explainer-video` path D (art and clips via `google-flow`) or `app-demo-video`;
square + 9:16 from the same page. Before the user posts, run Audit (A) on the finished film and caption. The user
posts in the playbook's window and replies in the first hour.

## Audit before posting (A)
Why: on LinkedIn, who speaks and what happened outweighed editing pace. Our two posts scored ~80/100 on caption rules
and still differed 128× in impressions; a blind reviewer reading the content ranked held-out posts best (rho 0.47).
Copy and tick (details and the reviewer prompt: references/linkedin-video-checklist.md):
```
- [ ] A1. node scripts/score_post.mjs --caption post.txt --video film.mp4 [--account company]   -> fix the FIX lines
- [ ] A2. Fresh reviewer agent with the checklist's prompt: A1-A6, B1-B3, C1-C4 (+ H1-H5 for animated films) as ok / FIX + one fix each
- [ ] A3. Truth and client gates: every number traced to the facts file; clinic lines; no tool names for clients
- [ ] A4. Verdict: a FIX on "whose win" or "own numbers" blocks posting   -> fix the draft, back to A1
```

## Measure (M)
```
- [ ] M1. Log our own post as a row (niche = client) at 24 h; at 7 d: node scripts/log.mjs update <id> views=N likes=N comments=N shares=N
- [ ] M2. Compare with the account median on the KPI the pattern targets; two wins in a row = keep, two misses = retire
- [ ] M3. Skill Builder: what worked/failed goes into the playbook or evidence.md and evals/evals.md (one line each);
          for LinkedIn video, one line under the checklist's niche notes, and re-run score_post --validate on new data
```

## Deliver
Plain words: the log rows added (ids), the Pattern Cards, the ideas picked and why, the script and captions, the QA
result, what the client still has to supply, and the platform/timing to post. State what was not verified (numbers
read logged-out, UNCONFIRMED platform claims). Never report reach as predicted; only measured.
