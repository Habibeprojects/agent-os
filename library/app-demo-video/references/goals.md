# Video goals: structure, tone, length

Pick the goal first; it decides the story, the voice, and what to leave out. Put it in the spec as
`goal` (informational) and write the scenes to match. Speaking pace at `rate: "+0%"` is about
150 words a minute, so 1 minute ≈ 150 words of narration in total.

| Goal | Who watches | Length | Voice & pace | Format |
|---|---|---|---|---|
| **onboarding** (how to use it) | New users, your partner or team | 2–4 min | Warm, calm, `+0%` to `+5%` | desktop 16:9, soft subtitles |
| **sales** (why buy it) | Prospects | 60–90 s | Confident, energetic, `+5%` to `+10%` | desktop or hd, burned subtitles, music |
| **investor** (why it matters) | Investors, partners | 90–120 s | Measured, authoritative, `+0%` | hd 16:9, title cards |
| **release** (what's new) | Existing users | 30–90 s | Upbeat, `+5%` | desktop, burned subtitles |
| **social** (hook, teaser, one-page preview) | Social feeds, landing pages | 15–45 s | Punchy, `+10%` | vertical 9:16, burned subtitles, music |
| **support** (how to fix X) | A user with one problem | 30–90 s | Patient, `-5%` to `+0%` | whatever the user sees (mobile if it's a phone problem) |
| **internal** (handoff, QA, bug report) | Teammates, devs | any | Neutral, `+10%` | desktop, soft subtitles, no music |

## onboarding: "how do I use this?"
1. **Hook (1 scene):** what the product is and who it's for, in one sentence.
2. **Access:** how to sign in and why it's safe (only if relevant).
3. **Home screen:** what you see first and what it's for.
4. **Core loop (3–6 scenes):** the main job done end to end (create, edit, finish), with real clicks.
5. **Supporting pages:** one short scene each; say what it's *for*, not every button.
6. **Collaboration or roles:** switch account if the product is multi-user.
7. **Outro:** one-line recap and where to start.
Narrate the *why* ("so nothing sneaks up on you"), not the obvious ("now I click the button").

## sales: "why should I care?"
1. **Pain (title card or first screen):** the problem in the viewer's words.
2. **Promise:** what changes with the product, in one line.
3. **Three proof moments:** the three most impressive actions, fast. No settings pages.
4. **Differentiator:** the one thing competitors don't do.
5. **Call to action:** title card with URL, price or "start free".
Cut logins (start already signed in: do it in `start`), cut empty states, seed rich data.

## investor: "why will this win?"
Problem → product in action (2–3 strongest flows) → what's unique (AI, data, network) →
traction or next milestone on a title card → ask/contact. Calm voice, fewer clicks, more pauses.

## release: "what's new?"
Title card "New in <version>" → one scene per feature (before/after if it's an improvement) →
"available now" outro. Name each feature exactly as the UI does.

## social: "stop scrolling"
First 2 seconds must show the payoff (the finished result, a surprising number). Vertical
viewport, burned subtitles (most feeds autoplay muted), music with ducking, 15–45 s, one idea.

## support: "fix my problem"
State the problem in the user's words → the exact path with clicks and `highlight` on each
control → confirm what success looks like → where to get help. Slow down; no music.

## internal: handoff, QA, bug reproduction
Say the build/URL/date in the first scene. For a bug: steps to reproduce, the wrong result
(highlight it), what was expected. Faster voice, no title cards, soft subtitles for skimming.

## Extras per goal
| Goal | Turn on |
|---|---|
| onboarding | `chapter` on each scene (YouTube chapters), `thumbnail`, soft subtitles; `languages` if the users speak several |
| sales | `burn` subtitles, `music`, `d.zoom` on the payoff, `d.callout` on the differentiator, title cards with `logo` |
| investor | `hd`, title cards with `logo`, `d.zoom` on key numbers, no music or quiet music |
| release | `gif` of the new feature for the changelog/README, `d.callout` naming it, `burn` subtitles |
| social | `vertical`, `burn`, `music`, `d.zoom`, `d.callout`, `gif` for platforms that take GIFs, `rate: "+10%"` |
| support | `d.highlight` + `d.callout` on every control, `d.press` for shortcuts, slower voice |
| internal | `--draft`, soft subtitles, no extras |

For multilingual audiences (for example Darija, French and English), write each scene's `say` as
`{ ar: "…", fr: "…", en: "…" }` and record with `--lang all`: one spec, one video per language.

## Writing the narration
- One scene = one idea = 1–3 sentences (5–20 s). If actions need longer, add words, not silence.
  The runner warns `← long silence` when actions outlast narration by 4 s or more.
- Say numbers and symbols the way you want them spoken ("acme dot com", "twenty percent").
- Match UI labels exactly ("click **New task**"), so viewers can find them.
- Never read out real credentials, emails, or private data; test accounts only.
- Localize by writing the scenes in the target language and picking a voice from that locale
  (see voices.md); keep the same actions.

## Narration examples (style guide: adapt the wording, keep the pattern)
| Scene (goal) | Weak | Better |
|---|---|---|
| Dashboard (onboarding) | "Now I click on the dashboard button and this is the dashboard." | "This is your dashboard. Everything due today sits at the top, so nothing sneaks up on you." |
| Create a task (support) | "Fill in the form and submit it." | "Click **New task**, give it a title, and press **Save**. It appears in your list straight away." |
| Outro (sales) | "Visit acme.com/signup for 20% off." | "Start free at acme dot com, and get twenty percent off your first month." |
Pattern: say what the screen is *for*, name the exact UI label, and spell numbers and URLs the way they should sound.
