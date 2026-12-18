# Prompt patterns (images and clips)

## Contents
- Rules for every prompt
- Directing an image: a few decisive anchors
- Asset sheets (images)
- Clips (video)
- Failure → fix pairs (measured)

**Default templates:** adapt the subject, keep the structure. Examples are from the Idea Council film (2026-10-09/10).

## Rules for every prompt
- One style for the whole film: generate the **character sheet first**, then every other sheet "in exactly the same
  style as the character sheet", with the sheet attached as a reference.
- Plain solid background in a colour the film page also uses (e.g. off-white `#F4F3FA`), "no text, no logos, no
  watermark, generous margin around each item". Real platforms get generic icons (no trademarks).
- Clips: say the camera ("slightly high 3/4, locked off, no camera move"), keep "all action inside the central square
  of the frame" when the film is 1:1 or 9:16 from a 16:9 clip, and "no readable text" (video models garble text;
  numbers and names are drawn by the film page on top).
- Name who acts and where they sit. Describe the body ("round teal jelly-bean shape, big eyes") not only the role.
- Ask for the shortest length the beat needs: Flow offered 4 s as its shortest (7 credits) and 6 s (10 credits);
  6 s when six characters must arrive. Check the downloaded length: the model decides the final cut.
- Call characters by colour and shape ("the navy character with small golden wings"), not by role words that are
  also objects ("the chair" can come back as furniture).
- An actor using a prop it does not own in the sheet: say where it comes from ("picks up a small green stamp lying on
  the table") and that the prop's usual owner keeps still; otherwise the user tends to act (measured: actor swaps).

## Directing an image: a few decisive anchors
Adapted from the hypit skill's image direction (read 20 Nov 2026). A model fills every gap with its usual habits, so
spend words only where they change the picture and let it complete the rest.
- **Pick the 2-4 choices that carry this image** and state them firmly: for a mascot, body shape, colour and one
  telling prop; for a pose, the gesture and the emotion ("both arms on cheeks, surprised, sweat drop"); for a
  person, a casting noun and the camera encounter; for a place, two or three telling objects. A long list of small
  details weakens the anchors.
- **One responsibility per paragraph** when the image is complex: Style (the tested sheet wording), Subject (who or
  what, and the few traits that make them particular), Shot (what they do, how the camera meets them), Setting
  (background colour and the few visible details). Simple sheets need only Style + Subject + background.
- **Frame for what the image will become**: a pose that sits in a 322 px circle needs the full body centred with
  margin; a sheet that will be cut needs items not touching; a clip's first frame needs the action inside the
  central square.
- **Let a reference image supply the facts it owns.** With the character sheet attached, say "the same teal robot
  from the attached sheet" instead of describing it again; describe only what changes (pose, prop, expression).
- **Background = the page colour** (give the hex, e.g. `#EEE6DB`) when the art will sit on a page: it blends with a
  soft mask and avoids keying (who-pays GIF, 19 Nov 2026: better than a magenta key).

## Asset sheets (images)
**Pose sheet (2 × 2), 1:1, ×2 variations, existing mascot attached** (pattern from the who-pays GIF brief, 0 credits;
written from its pose list, not the exact words sent that day):
> Toy robots character sheet, 2x2 grid, the same white-and-orange robot from the attached image and its teal twin.
> Top left: the teal robot holding up a blank card toward the viewer, friendly. Top right: the teal robot giving a
> thumbs up, calm smile. Bottom left: the orange robot slamming a big round button with one arm, confident. Bottom
> right: the orange robot surprised, both hands on its cheeks, one sweat drop. Full body, centred in each cell,
> generous margin. Plain flat background #EEE6DB, no text, no logos.

**Character sheet (3 × 2), 1:1, ×2 variations:**
> A character sheet of six cute 2.5D vector mascots in a 3x2 grid, same rounded jelly-bean body style, soft gradients
> and soft shadows: row 1: a teal scout holding navy binoculars; an orange miner with a hard hat and headlamp holding a
> magnifying glass and paper tags; a pink ideator with a glowing light bulb above its head. Row 2: a red skeptic with a
> frown holding a red rubber stamp; a blue builder holding a wrench and a small laptop; a navy character with small golden
> wings holding a wooden gavel. Plain solid off-white background (#F4F3FA), no text, no logos, generous margin.

**Icon / prop sheet (3 × 3), character sheet attached:**
> A 3x3 icon sheet in exactly the same flat 2.5D vector style as the attached character sheet (soft gradients, soft
> shadows): Row 1: a white paper idea card with a small yellow light bulb; a glowing golden winner card with a violet
> ribbon rosette; a brief document card with a profile silhouette and a checklist. Row 2: ... Row 3: ...
> Plain solid off-white background (#F4F3FA), no text, no logos, generous margin.

**One scene object (1:1):** "A round wooden table seen from a slightly high 3/4 angle with six stools in the six role
colours (teal, orange, pink, red, blue, navy), same style as the attached sheet, plain background, no characters."

Then download 2K and cut: `python scripts/cut_sheets.py sheet.jpg 3 3 name1,...,name9 parts/ [--tol 6]`.

## Clips (video)
**Clip 1, from the sheet + scene image (16:9, 6 s):**
> Use the two attached images as the exact style and characters: the six bean characters from the character sheet and
> the round wooden table with six coloured stools. Scene 'the council takes its seats'. Slightly high 3/4 camera,
> locked off, no camera move. The empty table sits in the centre on a plain soft lavender-white background. The six
> characters hop in from the edges one after another (...) and each sits on the stool of its own colour. Last beat:
> the navy character with golden wings taps its gavel once on the table and everyone looks to the centre. Keep all action inside the
> central square of the frame (it will be cropped to 1:1). No text, no logos, no extra characters, smooth cute motion.

**Every later clip, from clip 1's saved last frame (4 s):**
> Use the attached saved frame as the FIRST FRAME (same characters, table, camera, lighting; locked-off camera, no
> camera move). Seats in the frame: pink ideator back-left, teal scout back-centre, orange miner back-right, RED
> SKEPTIC front-left, blue builder front-centre, navy winged character front-right. Action 'the skeptic rejects weak ideas':
> three small white paper idea cards, each with a tiny glowing light bulb, pop up on the table. ONLY the RED character
> at front-left acts: it stands up on its stool, turns its frowning face toward the table, grabs its red rubber stamp
> and thumps it down on each card in turn, leaving a big red cross on each; the crossed cards fold up and fade away.
> The orange miner does NOT hold anything new and stays seated. Keep all action inside the central square of the
> frame. No readable text, no logos, no new characters, smooth cute motion.

## Failure → fix pairs (measured)
| What was asked | What came back | Fix that worked |
|---|---|---|
| "six identical teal scouts ... run out through six doorways" (sheet attached, no frame) | soldier-like minions with caps, nobody ran | one on-model scout, clip 1's saved frame as first frame, body described |
| "the red skeptic slams its stamp" (no seat positions) | the orange miner did the stamping | list every seat; "ONLY the RED character at front-left acts"; say who must not act |
| "skeptic kills weak ideas ... slams" | generation failed (refunded) | calmer verbs ("presses", "rejects", "thumps") |
| golden card rises (16:9 crop to 1:1) | card rose into the title area | draw the clip 70 px lower in the film page, or put the title in a band (vertical) |
