# Animated formats that won on LinkedIn (default: use judgment, adapt per film)

From a study of 42 animated LinkedIn videos (motion graphics, 3D, 2D, kinetic type, CG, animated data) posted in the
3 days before 21 Oct 2026, ranked by engagement adjusted for account size. Talking heads were excluded. Data, method
and the 12-frame audits are in your research notes.
The numbers below are hints from small groups (5-12 posts), not laws.

## Contents
- The rule that decides most of it
- Pick the format
- The eight formats (what, why, how to build, visual kit)
- Devices worth stealing (a vocabulary)
- What lost
- Defaults: format, length, caption

## The rule that decides most of it
The picture is the payload. Each top film was one of four things:
- **a spectacle:** tactile 3D, gorgeous 2D;
- **a proof:** receipts side by side, the real system running;
- **a gift:** a catalogue of things you can take;
- **a sharp data story:** an editorial film with sources.

Polished SaaS explainers sat at the bottom (UI cards sliding on gradients, logo reveals, "highlights from my recent
work"): category median about 0.5× the rest. Polish was everywhere in the sample, so it doesn't separate posts. What
the picture *is* separates them.

Other hints from the study:
- A number in the caption's first line: about 3.8×.
- The top 3 were all 4:5.
- More movement went slightly with more engagement (share of moving moments, rho +0.21), the opposite of talking heads.

## Pick the format
| The goal | Format | Study example |
|---|---|---|
| Explain a number or a study, build authority | 1. Editorial data film (a series) | +1.83: 253 followers, 111 reactions / 38 comments / 28 reposts |
| Something happened to you (stolen, before/after, then vs now) | 2. Receipts side by side | +1.72 |
| Explain a trending system or setup | 3. The system itself, running | +1.69: 155 comments |
| Show craft, a product, a place | 4. Macro to whole, tactile | +1.68: 1,485 reactions |
| Grow the list, get comments | 5. Catalogue gift film | +1.65: 1,310 comments |
| Show a tool you built or love | 6. Tool showcase in a frame | +0.74 on a 187k account |
| Make dry data delightful | 7. The data object as a toy | +1.22 |
| Teach by comparison | 8. Curation grid (2×2) | +1.11; use only your own footage |

## The eight formats
### 1. Editorial data film (series)
- **What:** 45-65 s, 4:5. A dark navy field.
  - Headlines in a serif with one phrase in an accent italic.
  - A small-caps kicker label above each card.
  - A source line at the bottom of every card.
  - A segmented progress bar.
- **The world stays:** one persistent scene that changes with the numbers. In the study it was a person at a desk with
  glowing agent orbs that multiply as the number goes 3× → 6×.
- **Metaphors per number:**
  - a pictogram grid for shares (27% → 9%);
  - a particle hourglass for "effort vs judgement";
  - a counter that lands.
- **Ending:** the skeptical fine print ("A company studying itself, and it sells the tool", plus a stamp). It invites
  comments, and it builds trust.
- **Series name:** "EP 03" makes people come back and follow.
- **Build:** path D (`motion-graphics.md`), with a GSAP page per card over one persistent scene layer. Flow art for the
  scene if it is figurative.

### 2. Receipts side by side
- **What:** two clips play in sync, each under a dated label ("posted by X, May 11" / "posted by Y, Aug 21"). Frame 0
  already tells the story. 10-15 s, 4:5, looping.
- **Why:** a real moment with stakes, plus proof the viewer can check.
- **Caption:** the moment ("something your team spent months on") and a question ("Have you had it happen too?").
- **Build:** ffmpeg hstack/vstack of the two real clips plus a label page. Never fake the "before".

### 3. The system itself, running
- **What:** one near-static, hypnotic shot of the real thing working: a mission-control view, particles for items, a
  log scrolling, small live bars. 15 s, 4:5, almost no cuts.
- **Caption:** the mechanism as a 3-5 step loop. Best on a trend ("how the viral X actually works") within 48 hours.
- **Build:** render the real run's data (counts, timestamps) in a canvas/WebGL page under path D. The numbers must come
  from the run's logs.

### 4. Macro to whole, tactile
- **The sequence:**
  - an extreme macro of a material (wood grain, zellige, stitching);
  - the parts assembling;
  - a soft surface;
  - named variants on paper swatch cards;
  - the finished object in a room at dusk as a lamp switches on.
- **Timing and ask:** 15-20 s, no CTA needed.
- **Build:** Google Flow clips from the client's own photos (image-to-video, one action per clip), with cross-dissolves.
  Swatch cards and names as a GSAP layer.

### 5. Catalogue gift film
- **What:** the library itself, one page per category.
  - Each page is a grid of 8 animated tiles, in its own colour.
  - One tile opens up to show its code or settings (proof it's usable).
  - A persistent footer from frame 0: "Comment WORD and I'll send you the library".
  - 13 s, 4:5.
- **Gate:** the asset must exist and be sent (viral-patterns F1), and the post must still give real value without it.
- **Build:** a GSAP grid page that loads the real tiles, with page flips on the beat.

### 6. Tool showcase in a frame
- **What:** a screen recording of the tool inside a colour-gradient frame, with a creator badge in the corner.
  - Zoom into the best output.
  - End on the landing page and the install line.
- **Hook:** the wow ("WOAH… you can now turn any idea into…"). It works best from a person, and better still when the
  tool is your own.
- **Build:** the `app-demo-video` capture, placed in a framed GSAP stage with eased zooms.

### 7. The data object as a toy
- **What:** one interaction drives the whole screen. In the study, clicking a colour recoloured the car and filtered
  every chart. A dashboard becomes something to play with.
- **Caption:** "I wanted my dashboard to do more than sit there, so I…" plus how it was built.
- **Build:** a real interactive page recorded with `app-demo-video`, or a GSAP recreation.
  - Use fictional practice data, marked as such, unless the client approves real numbers.
  - Never patient data.

### 8. Curation grid (2×2)
- **What:** four films play at once in quadrants under one striking stat. The comparison is the lesson.
- **Rule:** use only your own renders (four styles of one script, four of your client films). Other people's footage
  breaks the originality and copyright rules.
- **Ask:** "Which one would you post?" gets real answers.

## Devices worth stealing
A vocabulary to pick from, so each element means something:
- **Labels:**
  - a kicker label in small caps above the headline (where and when: "AT ONE COMPANY · BY AUGUST 2026");
  - a source line on every data card, not only on the end card;
  - a segmented progress bar at the bottom, so people know how long is left;
  - a series badge ("EP 01") in a corner;
  - a creator badge in the corner of framed recordings.
- **Type:** a serif headline with one italic accent colour. One accent colour per film.
- **Scenes:** one persistent scene that evolves as the numbers change (orbs multiply, light grows).
- **Data metaphors:**
  - a pictogram grid for percentages;
  - a particle flow or hourglass for change over time;
  - a counter that lands and holds.
- **Proof:** dated labels on side-by-side clips; a code or settings peek as proof that a gift is real.
- **The ask:** a persistent CTA footer from frame 0 (comment-gate films only).
- **Endings:** the skeptical fine-print stamp; a lamp or light switching on as the "finished" beat.

## What lost
Avoid these as the main idea of a film:
- UI cards sliding on gradients;
- a logo reveal with a slogan;
- "highlights from my recent work" with no story;
- a feature walkthrough that opens on the product name;
- an ALL-CAPS slogan montage.

Each of these can appear inside a stronger format, but none carries a post alone.

## Defaults: format, length, caption
- **Format:** 4:5 for feed films (it takes more screen than 1:1 and won the top three slots). 1:1 is fine; 16:9 only
  when the film is desktop-first.
- **Length:** spectacles, proofs and catalogues run 10-20 s and loop. Editorial data films run 45-65 s, with a beat
  every 5-8 s.
- **Caption:**
  - Carries the payload: the stats list, the loop, the recipe ("what I used").
  - First line: a number or the moment.
  - Ending: a real question ("What would you improve first?") or one gift. Links go in the first comment.
- **Before posting:** run the viral-patterns audit, including its "Animated films" items.
