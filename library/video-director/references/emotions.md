# Emotion profiles

Pick one primary emotion per piece (a second one only for a planned turn, e.g. worry then relief). Each profile turns
the feeling into concrete choices for every layer, so voice, music, motion, colour and captions agree.
**Default profiles:** adapt them to the brief and say what you changed. The LinkedIn evidence lines come from our own
studies (explainer-video kit `references/animated-formats.md`, `retention-and-premium.md`); the rest is craft default.

## Contents
- Table 1: Trust (calm, credible) · Hype (energy, launch) · Funny (light, playful) · Urgent (warning, risk)
- Table 2: Inspiring (aspiration, win) · Warm (human, care) · Curious (mystery, reveal) · Proof (sober, data)
- Evidence from our studies
- Motion personality per emotion (durations, easing, overshoot, cut rhythm, text split) + short-form retention
- Turns between two emotions

| Layer | Trust | Hype | Funny | Urgent |
|---|---|---|---|---|
| Use for | services, clinics, B2B offers, advice | launches, results, product drops | trends, mascots, relatable pain | risks, rule changes, mistakes |
| Hook (first 1.5 s) | the outcome stated plainly | the biggest number or payoff, moving | the joke's setup already on screen | the risk in one line, red accent |
| Pace | 1 idea / 3-4 s; pauses 0.8-1.2 s | 1 idea / 1.5-2 s; pauses 0.3-0.6 s | beats land on the punchline; a 0.5 s hold after it | 1 idea / 2-3 s; short pauses |
| Voice (Gemini style text) | "calm, warm, confident, unhurried" | "energetic, upbeat, smiling, fast" | "playful, light, a little cheeky" | "serious, clear, slightly faster, no drama" |
| Music | soft piano/ambient, low, ~70-90 BPM | driving beat ~120-130 BPM, cut on beats | quirky plucks, stops for the punchline | low pulse, tension, drops out on the key line |
| Motion (GSAP) | `power2.out`, 0.6-0.9 s, few moves | `back.out(1.7)`, `expo.out`, 0.25-0.4 s, cuts on beats | squash and stretch, `elastic.out` on the gag only | sharp `power4.out`, short shakes on the risk |
| Colour | deep blue/teal, off-white, one accent | saturated brand colour, dark background, glow | bright, warm, high contrast | red/orange accent on neutral; red only on the risk |
| Captions | sentence case, 2-4 words, no bounce | uppercase, 1-3 words, pop on each word | uppercase, emoji allowed sparingly | uppercase key words, red highlight on risk words |
| Flow prompt words | "soft daylight, calm, tidy, trustworthy" | "dynamic angle, motion blur, vivid" | "cartoon, expressive face, exaggerated pose" | "dramatic side light, tense, close-up" |
| End | clear next step, low pressure | CTA with the number again | callback to the joke | what to do now, source line |

| Layer | Inspiring | Warm | Curious | Proof |
|---|---|---|---|---|
| Use for | client wins, journeys, before/after | founder story, family business, thanks | "how did they do it", reveals, myths | studies, audits, comparisons |
| Hook | the "after" first, then rewind | a face or a small human detail | a question or an odd image | the headline number with its source |
| Pace | builds: slow start, faster middle, held finish | slow, 1 idea / 4 s | withholds the answer to 60-70% of the piece | steady, 1 number / 3 s |
| Voice | "warm, rising energy, sincere" | "soft, close, gentle, smiling" | "intrigued, conversational, lower volume" | "neutral, precise, confident" |
| Music | swelling strings or build, peak at the win | acoustic guitar/piano | sparse plucks, ticking | minimal or none; room tone |
| Motion | camera pushes in, slow `sine.inOut`, a release at the peak | gentle float, no snaps | masks and reveals, `power3.inOut` | counters, bars growing, `power2.out`; no decoration |
| Colour | warm golds, sunrise tones | warm neutrals, soft shadows | dark with one spotlight colour | white/neutral, one data colour per series |
| Captions | sentence case, key word in accent | sentence case, small | the question stays on screen | numbers big, labels small; sources visible |
| Flow prompt words | "golden hour, uplifting, wide shot" | "cozy, soft window light, candid" | "mysterious, silhouette, spotlight" | (no generated art on data beats) |
| End | the result held 3-5 s | thanks or invitation | the answer, then the CTA | the source and "what it means for you" |

Evidence from our LinkedIn studies: proof and a real win of ours outperformed polished hype about someone else's
product (Idea Council 27,172 impressions vs looot 212); for feed posts Proof, Inspiring and Curious are the safest
defaults, Hype only with our own numbers.

## Motion personality per emotion
Adapted from iart-ai `motion-design-skills` (MIT, read 20 Nov 2026). Pick one personality for the whole piece and do
not mix its numbers with another's; a turn changes all of them at once.

| Personality | Used by | Duration per move | Easing | Overshoot | Cut rhythm | Kinetic text split |
|---|---|---|---|---|---|---|
| Premium | Trust, Inspiring, Proof | 350-600 ms | `cubic-bezier(.4,0,.2,1)` (`power2.inOut`) | 0% | every 8-16 beats, long holds | by line |
| Corporate | Proof (dense data), app tours | 200-400 ms | `cubic-bezier(.2,0,0,1)` (`power3.out`) | 0-3% | every 8 beats, steady | by line or word |
| Playful | Funny, Warm, Curious | 150-300 ms | `back.out(1.7)` | 10-20% | every 4 beats, uneven | by word or character (20-40 ms stagger) |
| Energetic | Hype, Urgent | 100-250 ms | `expo.out` | 15-30% (Urgent: 0-5%) | every 1-2 beats at the climax | by word |

Short-form retention (all emotions, from iart-ai `tiktok-video-skills`): the hook text is on screen at frame 1; a
visual change every 2-4 s at uneven intervals; a loop ends on a frame that matches frame 1; keep text inside a
900x1400 box on 1080x1920 (clear: bottom 320 px, top 120 px, right 120 px).

## Turns between two emotions
Plan the turn on one line in TREATMENT.md (e.g. "Urgent → Trust at 0:09, on 'here is what to do'"). Change music,
colour and pace at that word together; changing only one layer reads as a mistake.
