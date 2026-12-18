# Adapting a vault prompt to Google Flow

## Contents
- What each source is
- Translation rules (source → Flow)
- Flow prompt template
- Anti-slop checks
- Worked examples

## What each source is
| Prefix | Source | Made for | How close to Flow |
|---|---|---|---|
| `nb-` | awesome-nanobanana-pro | Nano Banana (Pro / 2) images | Same model family as Flow images: usable almost as written after the subject swap |
| `gi-` | awesome-gpt-image | GPT Image 2 / 2.5 | Strong on layout and typography: keep the composition, drop the rendered text |
| `sd-` | awesome-seedance | Seedance 2.x video (from goodcase.ai) | Multi-shot timed scripts: split into one Flow clip per beat |

`stab` = GoodCase stability score (mean of a fixed judge panel scoring independent reruns on other models). 70+ means
the look survives a model change, so it is the best signal that the prompt, not luck, made the result. "reproduced" /
"degraded" in `show` is the latest rerun verdict. No score = not retested: judge by the example only.

## Translation rules (source → Flow)
- **Timed shots** ("0-4s: [Medium Wide] ...", "Shot 2:"): one Flow clip per shot, 4 s for one action, 6 s for a
  short sequence. Clip 2 onward starts from a saved frame of the previous clip (google-flow Workflow B).
- **Specs inside the prompt** (15 seconds, 24 fps, 1280x720, 8K, aspect ratio): delete; set length and aspect in
  Flow's settings.
- **Rendered text** (poster titles, labels, menus, captions, UI copy): replace with "no text, no letters, clear space
  at <where> for a title"; the words are drawn on top by the film page or design tool.
- **Named looks** (a studio, an artist, a brand "-style", a film): describe the visible traits in 5-10 words.
- **Real-photo edits** (nb "the uploaded photo", "keep the face"): attach the client's real photo as the Flow
  reference. This is the strongest anti-slop route: the subject is real, only light and staging change.
- **JSON prompts**: fine for Nano Banana in Flow; trim keys that describe a person you are not showing.
- **Templates with [BRACKETS]** (e.g. nb-017): fill every bracket with the client's real facts; never leave a
  generic filler such as "luxury brand".
- **Sound lines** (ASMR, music, dialogue): keep a short sound line for Veo clips with audio; skip for silent clips
  that get a voiceover later.

## Flow prompt template
Default (use judgment), one responsibility per paragraph, as in the google-flow skill:
```
Style: <2-4 anchors lifted from the reference: light source + time, lens/framing, texture/grain, palette>
Subject: <the client's real subject, or "the attached photo"; only what changes>
Shot: <one action, who does it, camera move or "locked off"; "all action inside the central square" for 9:16 crops>
Setting: <2-3 telling real details of the place; background colour as hex when it sits on a page>
Ending: no text, no logos, no watermark
```

## Anti-slop checks
Run on every prompt before spending credits; a fail goes back to Workflow A4.
1. The subject is the client's real one, or the art is clearly illustration, not a fake "real" place.
2. 2-4 strong anchors, not a pile of adjectives. No "stunning, breathtaking, masterpiece, 8k, ultra-detailed" filler.
3. The light has a source and a time ("low window light from the left, late afternoon"), not just "cinematic".
4. One honest imperfection the reference has (grain, handheld drift, steam, crumbs, worn tile) so it reads as
   photographed, not rendered.
5. Local truth: materials and objects that exist in that place (zellige, tadelakt, cedar, brass lanterns for Marrakech),
   checked with the client's own photos, not stock clichés (camels, random lanterns, perfect symmetry).
6. No person, brand, studio or artist copied; no readable text requested.
7. One action per clip, and the camera is named.

## Worked examples
**Clip, from a Seedance case.** sd-0993 (bao, stab 84): taken = slow-motion lift, steam against a dark background,
warm side light, glossy sauce, macro framing. Dropped = "15-second", "exact style of premium Asian street-food ASMR
films", the multi-shot sequence (only the lift is kept for a 6 s clip).
> Style: slow-motion macro, warm low window light from the left, dark background, glossy highlights, slight handheld drift.
> Subject: the attached tagine (client's photo), lamb and prunes inside.
> Shot: a hand in a linen sleeve lifts the conical clay lid; dense white steam rises; sauce bubbles at the rim; all
> action inside the central square.
> Setting: dark green zellige wall behind, worn wooden table. No text, no logos, no watermark.

**Image, from a Nano Banana template.** nb-017 (floating luxury product shot): taken = product floating on dark water,
flowers around it, reflections and ripples, shallow depth of field. Brackets filled with the client's real argan oil
bottle (attached photo), orange blossom in white and cream, "golden hour glow". Kept: "high-end commercial
photography, low angle". Removed: the brand line (the label comes from the real photo, not from generated text).

**Poster, from a GPT Image entry flagged TEXT.** Keep the grid, the palette and the product placement; prompt for
"clear empty band across the top third for a title"; the headline is set in the design tool.
