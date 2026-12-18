# LinkedIn video post checklist (strict: every item gets ok / FIX / n.a. with its evidence)

## Contents
- What it rests on
- The checklist (A substance, B first 1.5 s, C the film, D caption, E who posts, F the ask, G after posting,
  H animated films)
- How to audit a draft
- The blind reviewer prompt (as validated)
- Niche notes: brand, job seekers, travel and riads, clinic
- Examples (input → audit → fix)

## What it rests on
Study of 102 LinkedIn video posts, 20-21 Oct 2026, 88 usable. Data and method are in the vault:
your research notes. All numbers are adjusted for account size
(an account of the same size is the comparison):
- **What went with more engagement:**
  - A first line in the first person: ~4.5×.
  - A real moment in the text: ~4.7×.
  - Posted by a person rather than a company page: ~5.5×.
  - No link in the body: ~1.7×.
  - Few hashtags.
- **What did not matter:** editing pace, frozen stretches, length, and vertical vs landscape.
- **The scorer test:** on 53 posts never used to write the rules, a blind reviewer ranked them at 0.47 against real
  engagement; the automated score plus the reviewer ranked them at 0.51. The top third got ~12× the engagement of the
  bottom third.
- **Our own two posts:**
  - The automated score gave both ~80/100: Idea Council (27,172 impressions) and a third-party product (212). The A items below are
    what separate them.
- **LinkedIn's own statements** (playbooks/linkedin.md):
  - Dwell time ranks.
  - Engagement bait, "comment to agree" and videos that don't match their text are demoted.
  - Pods and comment automation are fought.
- **Observed on 20 Oct:** the LinkedIn web player loads feed videos muted.

## The checklist
### A. Substance (judged; this decides most of the result)
- **A1 Whose win.** The post is the poster's own result, work, moment or stake. An announcement, a definition or
  someone else's product told as their win fails. Paid or commissioned: lead with your own before/after and your own
  numbers, and make it a story you lived. The disclosure stays visible in the first 2-3 lines, before "see more" (a
  disclosure must be clear and conspicuous, not hidden at the end); turn on the brand-partnership label when the
  composer offers it.
- **A2 One real moment.** A scene: when, who, what was said or what happened ("My daughter asked me…", "A blogger
  joined a job interview.").
- **A3 Own numbers.** At least one precise number from your own work, with its source (3,018 posts read; 15 → 7 → 4 → 3;
  $24/mo). No vendor figures passed off as yours.
- **A4 Something new.** One of these:
  - a method revealed step by step (recipe);
  - an unexpected artifact (a portfolio that is a pool);
  - an absurd true event;
  - a decision made with receipts;
  - a known meme reframed for the audience's work.
- **A5 A gift.** Worth something on its own: steps, a comparison, a checklist, the tool. Reference posts earn reposts
  (Nikki Siapno: 228 reposts). Recipes earn comments (Sol Godoy: 356).
- **A6 No ad smell.** No Title Case slogans, "Introducing…", ALL-CAPS alerts, hashtag piles, link dumps or brand
  questions ("Is this what it takes…? 👀").

### B. The first 1.5 seconds (muted autoplay)
- **B1** Frame 0 is a finished picture, not a logo, a fade or an empty card (a counter at "0" counts as empty). When
  posting from desktop, upload the strongest frame as the cover.
- **B2** By 1.5 s, one of these is on screen: the payoff, the most striking real number, or a person mid-sentence.
- **B3** The hook is on screen as words (kinetic type or burned captions) and says the same thing as the caption's
  first line.

### C. The film
- **C1** Every movement means something; no picture frozen over 2 s while the voice runs (explainer-video review
  checklist).
- **C2** Readable on a phone: at least 34 px at 1080 wide, 44 px or more for the key line.
- **C3** A person, their voice or their own artifact appears (founder, clinician, owner, the thing they built).
- **C4** The video matches the caption. LinkedIn names mismatched videos as bait.
- **C5** Premium craft (depth, one type pair, real data in the UI) is hygiene, not a ranking lever. It earns trust and
  "how did you make this?" comments.

### D. Caption (automated: `scripts/score_post.mjs`)
- **D1** First line: in the first person or a scene, 110 characters at most, not a question, a definition or a slogan.
- **D2** Short lines, one idea each.
- **D3** One specific number.
- **D4** 0-3 hashtags.
- **D5** No link in the body: put it in the first comment.
- **D6** Ends with one action: a question people answer from experience, or one ask.

### E. Who posts
- **E1** A person posts (founder, clinician, owner, candidate). The company page reshares.

### F. The ask
- **F1 One call to action.** A comment-gate only when the asset is finished and someone will send it
  (`linkedin-comment-replies`).
- **F2** Never ask for likes, never run reaction polls, never use pods. These are official LinkedIn rules.
- **F3** Reply to comments in the first hour.

### G. After posting
- **G1** Log the post at 24 h and 7 d (`log.mjs update`) and compare with the account median.
- **G2** Two misses in a row retire the pattern.
- **G3** Add one line to this file when a rule held or failed.

### H. Animated films (no one on camera)
From 42 animated posts from the last 3 days, read 21 Oct 2026 (vault:
your research notes). The groups are small (5-12 posts),
so treat these as hints. The formats and how to build them are in explainer-video `references/animated-formats.md`.
- **H1 The picture is the payload.** It is one of these:
  - a spectacle (tactile 3D, fine 2D);
  - a proof (receipts side by side, the real system running);
  - a gift (a catalogue of what you can take);
  - a sourced data story (an editorial film).

  A polished SaaS UI-motion explainer on its own is a FIX: that category's median was about 0.5× the rest.
- **H2** The first line holds a number (about 3.8×) or the moment. Unlike talking heads, a first-person first line did
  not separate the animated winners; the picture does that job. Keep A1 (whose win) anyway.
- **H3** 4:5 by default: the top three were 4:5, and non-16:9 posts did about 1.6× better. Use 16:9 only when the film
  is desktop-first.
- **H4** The caption carries the payload: the stats list, the loop, the recipe ("what I used"). It ends on a real
  question ("What would you improve first?") or one gift.
- **H5** Data films:
  - a source line on every card, not only at the end;
  - a skeptical fine print or limit stated on screen. The top post ended on one and drew 38 comments from 253
    followers.

## How to audit a draft
Copy and tick:
```
- [ ] 1. node scripts/score_post.mjs --caption post.txt --video film.mp4 [--account company]
         -> fix every FIX line that applies, rerun until the caption rules pass
- [ ] 2. Fresh reviewer agent (no access to this conversation): give it the caption, the video measures from step 1,
         the explainer-video contact sheet, and the prompt below adapted to one post; it returns A1-A6, B1-B3 and C1-C4
         (plus H1-H5 for an animated film with no one on camera) as ok / FIX with one concrete fix each, plus a 0-10
         relative score
- [ ] 3. Truth: every number traces to the facts file; client lines present (clinic: educational line, 988)
- [ ] 4. Verdict: post / fix and re-audit / don't post. A FIX on A1 or A3 is a blocker   -> fix, back to step 1
```

## The blind reviewer prompt (as validated, 21 Oct: rho 0.47 on 53 held-out posts)
Ran as written on a batch, with numbers and names removed. For a single draft, keep everything and add: "Also mark
A1-A6 of references/linkedin-video-checklist.md ok or FIX, one concrete fix each."
```text
For each post, predict how much engagement (reactions, comments, reposts) it earned RELATIVE TO WHAT A TYPICAL
ACCOUNT OF THE SAME KIND AND SIZE GETS, on a 0-10 scale (0 = far below normal for that account, 5 = typical,
10 = far above). Think like an experienced LinkedIn creator and a skeptical scroller. Things that usually matter: a
real person with a real moment or stake (something happened, someone said something, a result they made); novelty
or surprise; humor or a relatable situation; something useful enough to save or send; a clear, concrete first line;
versus generic brand promotion, slogans, announcements, job ads, recycled definitions, link-dumps and hashtag piles.
Video measurements are secondary context (a long video with long frozen stretches is weaker; very short punchy videos
can be strong). Use the full 0-10 range and make the scores discriminate.
```

## Niche notes (from the study; numbers as shown on 20-21 Oct)
- **Brand (you):**
  - Build in public with our own numbers, recipes and comment-gated tools that exist.
  - Endorsing another product only works when it is our before/after with our numbers.
  - Proven: Idea Council (A1-A5 all ok). Weak: a third-party product (A1, A3 and A5 FIX).
- **Job seekers:**
  - Show a memorable thing you built instead of a CV, then one plain ask: a designer's portfolio, 328 reactions from
    764 followers, "If your team is hiring designers who code, let me know".
  - Lived-experience advice also works: another creator, 196 reactions from 3,916 followers.
  - Generic job-search tips in ALL CAPS sank: 51 reactions from 2.5M followers.
- **Travel agencies and riads:**
  - Brand slogans and alerts got 0.
  - What worked:
    - a person recapping an event with names and the place (a consultancy event in Marrakech: 86 reactions from 3,126 followers);
    - a rooftop event "from planning to…" (27 from 1,613);
    - commentary with a real insight on a campaign (Visit Sweden's Introvert Travel Agency: 318 reactions on a 573k
      page, 67 on a 3,513 profile).
  - Post from your profile.
- **Clinic:**
  - What worked: a campaign with a real story shared on the day (Norwich City FC's World Mental Health Day film: 378
    reactions from 9,352 followers), and a personal milestone with a mission (a TED talk passing 2.1M views: 223 from
    8,822).
  - Government and brand awareness videos were weak.
  - The clinician posts as themselves, educational, with the 988 line and no patient.

## Examples (input → audit → fix)
1. **a third-party product post (19 Oct).**
   - Automated score: 81/100 (C6 FIX: no own number).
   - Reviewer: A1 FIX (someone else's product; the disclosure comes before any result of ours), A3 FIX (no number of
     ours), A5 FIX (nothing to take away).
   - Fix: "My agent made [needs: N] data calls last week through one key. Before: [needs: n] accounts, [needs: n]
     invoices, [needs: $]/mo.", plus the film, plus "Comment KEY and I'll send my setup".
   - Result as posted: 212 impressions at 1 day, below our 305 median.
2. **Idea Council post (10 Oct).**
   - Automated score: 80/100 (C5 half: long lines; V3 FIX: a 5.5 s still; V4 FIX: the picture changes in 50% of
     moments).
   - Reviewer: A1-A5 ok (our tool, 3,018 posts, the 15 → 7 → 4 → 3 elimination, the kill-line quote, COUNCIL gift).
   - Result: 27,172 impressions, 456 comments.
3. **A job-seeker draft:** "Excited to share that I'm open to new opportunities! #OpenToWork #hiring #jobs #career".
   - Automated: 66/100 (C2, C5, C6, C7 and C9 FIX; C1 passes on "I'm", which shows why the reviewer step exists).
   - Reviewer: A1-A5 FIX.
   - Fix (Kia Bai's pattern, our content): "I rebuilt a travel agency's booking page in [needs: days] days. Here is
     the before and after, and the [needs: n] calls it got in week one.", then a 30 s screen film, then "I'm looking
     for a full-stack role in Marrakech or remote; if your team needs one, let me know."
4. **"216 vs 34,536" study post (21 Oct, first cut).**
   - Automated: caption 100/100. Blind reviewer: 7/10, A2 FIX: a post that teaches "one real moment" had none of its
     own. A post that teaches a rule must pass that rule.
   - Fix: a dated beat with our numbers ("Day 1: 212. Day 2: 216. Flat."), "showed no edge" instead of "made no
     difference", and "the same review" instead of "a blind review" (that review knew the results).
   - Fresh-eye film review, high: the 4.5×/4.7×/5.5× bars had no visible base. Fix: a grey "1× without" lane under
     each bar, and the caption says "of posts that don't".
