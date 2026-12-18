# Human casts: faces that are not the AI default

Use when the cast is people (photoreal or 3D animated) instead of animals. **Status, 13 Dec 2026:** one full
photoreal episode was made in Flow (Nano Banana 3 pictures, Omni 1.2 Flash clips): 12 of 14 clips kept, faces held
across 14 keyframes, men's, women's and the narrator's lines passed the word check. Flow refused the two clips whose
lines admit or plan a wrong. No person has judged the voices yet: say so at delivery.

## Contents
- Why faces come out the same
- Method A (default): write the face like a casting sheet
- Method B: a synthetic face as the reference
- Checks before a portrait is kept
- A full episode with people (episode.json fields, order of work, refusals, partial cut)

## Why faces come out the same
A short prompt ("a young Moroccan man in a green djellaba") lets the image model pick its average attractive face:
our baseline gave two near-identical men with model looks. The face is specific only when the prompt casts it.

## Method A (default): write the face like a casting sheet
Fill these seven fields for each character, in `cast.<id>.look`. Each field removes one default.
| Field | Example |
|---|---|
| Exact age and build | `a 46-year-old man, stocky build` |
| Face shape | `broad square face with heavy jowls` |
| Eyes and lids | `small deep-set dark eyes under heavy upper lids` |
| Brows and nose | `thick bushy black eyebrows that almost meet, a large fleshy nose` |
| One asymmetry | `the left eyebrow sits higher`, `a nose bent a little to the left`, `the left eye slightly smaller` |
| Skin as it is | `dark tan weathered skin`, `a few old acne scars on the cheeks`, `age spots on the temples` (never shine or glow) |
| One mark | `a mole beside the left nostril`, `a small scar through the right eyebrow`, `one lower tooth missing` |
Then hair or beard as worn, and one outfit.
- **Never write** beautiful, handsome, pretty, attractive, model, perfect, flawless, stunning: each pulls the
  default face back.
- **Make the cast differ on purpose:** spread ages (27, 46, 74), builds and face shapes; no two characters share a
  face shape. Put the portraits side by side before keeping them.
- No real person's name, no "looks like <actor>", no nationality-plus-celebrity shorthand.

Photo-look portrait prompt (3:4, two variants, 0 credits). This wording replaced a first one that the user
judged "plastic in the face" and oily (13 Dec 2026):
```
An ordinary unedited photograph of a fictional person who does not exist, waist-up, like a frame a documentary
photographer took in passing with a small hand-held camera. [NAME], a [age]-year-old [origin] [man/woman]: [the
seven fields]. [He/She] wears [the outfit]. Standing in the open shade of a doorway on an overcast day, facing the
camera, [tired / calm / guarded] neutral expression, mouth closed, a plain pale plaster wall behind. Light: soft
flat grey daylight from the open sky, even on the whole face. [His/Her] skin is matte and dry: uneven skin tone,
[two or three of: sun spots, deep forehead lines, a small blemish, dark circles or bags under the eyes, a little
redness around the nose, dry slightly chapped lips, a few stray hairs]. Natural muted colours, light grain,
slightly soft focus, exactly as it came out of the camera.
```
What makes a face look plastic, and the word that fixes it:
| Cause | Instead |
|---|---|
| a window or side light: it puts a bright streak on forehead, nose and cheeks | `soft flat grey daylight from the open sky`, `open shade`, `overcast day` |
| `photorealistic`, `portrait photograph`, `50mm`, `sharp`: the model renders a polished studio portrait | `an ordinary unedited photograph`, `taken in passing`, `slightly soft focus`, `light grain` |
| skin words that add gloss (`shiny forehead`, `glowing`, `dewy`, `visible pores` alone) | `matte and dry`, `uneven skin tone`, plus two or three named flaws |
| long lists of "no ..." (no oily, no plastic): naming the thing can bring it | say what the skin IS; keep "no" for text and watermarks |
| a relaxed half-smile on everyone | one plain mood per character: tired, calm, guarded |
A film wording (`a candid snapshot on 35mm colour negative film from a small compact camera ... visible film grain,
slightly underexposed, muted colours`) gives the same matte skin with a wider, more distant framing.
Judge skin on a close-up crop at full size, never on the small picture: shine and wax only show there.
3D animated humans: the same seven fields after `Waist-up portrait of an original character for a stylised 3D
animated feature film (soft CGI rendering, slightly enlarged eyes; clearly animation, not a photograph).`

## Method B: a synthetic face as the reference
For when a face must come from outside the image model's habits. A site such as thispersondoesnotexist.com serves
one random computer-generated face per request (address of the picture: `/random-person.jpeg`).
- **Fetching the pictures is a download: needs the user's yes.** Space the requests; keep them in their own folder.
- You cannot choose age, sex or origin: fetch several and pick. In our draw of 8, none looked Moroccan by default.
- **Reject** any face that looks under 18, has a second face or a warped background, or reminds you of a known
  person. The pictures carry a small watermark in the corner: the prompt says "no watermark".
- Never use a photo of a real person as the reference, whatever the source.
- Prompt: attach the face as the reference image, then
```
Photorealistic candid documentary portrait photograph, waist-up. The [man/woman] has exactly the face of the
synthetic, computer-generated face in the reference image (a fictional person who does not exist): keep the bone
structure, eyes, eyebrows, nose, mouth and skin unchanged. Change only hair, clothes and setting: [hair, beard];
[he/she] is [NAME], a [age]-year-old [role] wearing [the outfit]. [the light, skin and camera lines of Method A].
No text, no watermark.
```
Result on 2 of 2 tries: the face was kept and dressed as the character. Method A gives a face cast for the role;
Method B gives a face nobody chose. Prefer A; use B when A's faces start to look alike across a series.

## Checks before a portrait is kept
1. Both variants of one prompt show the same kind of face (ours did): the description is specific enough.
2. It does not look like a known actor, politician or public figure. In doubt: change two fields, redraw (free).
3. Every character is clearly an adult unless the story needs otherwise and the user said so.
4. The cast side by side: five different people at a glance.
5. A close-up crop of each face at full size: matte skin, no bright streak on forehead or nose, flaws present.
The kept portrait is the reference image for that character's keyframes, as with any cast.

## A full episode with people
The stages of SKILL.md are unchanged. These are the differences, in stage order.

**Stage 5, episode.json.** Set these four fields; `make_prompts.py` then writes the photo-look portraits, ties each
name to its portrait in every keyframe and cover, and lists the risky clips. Without them it writes animal-cast
prompts.
```json
"series": {
  "style": "realistic live-action documentary-style",
  "cast_kind": "people",
  "image_model": "Nano Banana 3",
  "render": "Looks like an ordinary unedited photograph taken in passing: matte dry skin with uneven tone and small flaws, no shine on any face, natural muted colours, light grain, slightly soft focus."
},
"cast": { "qaddour": { "person": "man", "look": "A 46-year-old Moroccan man: stocky build, broad square face ...", "short": "the stocky 46-year-old Moroccan man with ..." } }
```
`look` holds the seven fields, two or three named skin flaws (the builder adds only "matte and dry, with uneven
tone" around it) and the outfit; `mood` is the portrait's one plain expression word; `short` is one clause that begins with "the" and names age, build,
two face features and the outfit (it follows "exactly that face:" in every keyframe).

**Stage 5, the lines.** Flow refused, 9 times out of 9, the two clips in which a person says he cheated someone and
plans to keep it hidden (beats `secret` and `plot`). Picture, framing, account and prompt wording changed nothing;
the same two lines passed with an animal cast, and the same character spoke in another clip. Flow gives no reason:
that the spoken line is what it blocks is our reading. So for each such line (lint lists them; mark others with
`"risk": true` on the clip):
- write a softer plan-B wording in the clip's `plan_b` (the character shows or hints instead of admitting: "look
  at this small piece of iron under the scale" for "I glued this iron under the scale"), or give the beat to the
  narrator;
- show both wordings to the user at the Stage 5 approval and record which one they allow. Rewording a spoken line later without
  that yes is not allowed. The plan-B wordings are NOT tested: say so.

**Stage 5, money.** Ask whether one Google account's Flow use is enough: 5 portraits, 14 keyframes and 2 covers at
two variants each, plus redraws, reached the picture usage limit of an account in one afternoon.

**Stages 2 and 7, pictures.** Draw every keyframe and both cover pictures before the paid batch (two variants each;
`compare_takes.py` puts them side by side). After the limit message no picture can be made on that account that
day. Portraits: the checks above. Keyframes: each face against its portrait, at full size.

**Stage 8, test clip.** As always. Then queue the risky clips before the others: a refusal is free, and you learn it
before paying for the rest.

**Stage 8, clips.** After `check_clip.py`, run `face_sheet.py episode.json <n>`: six large frames of the head zone.
Kept only when each face is still its portrait's face in the last frame, the skin is matte, and only the speaker's
mouth moves. A clip is refused (two refusals in all, then stop):
1. Run `flow_look.cjs` and read Flow's own sentence on the tile (no debugging port: read the tile in the Flow
   window, or ask the user to). "Usage limit": stop, it is the account, not the prompt. "Might violate our
   policies": go on to 2.
2. One free retry with the scene described neutrally (who stands where, what the hands do), the line unchanged.
3. Refused a second time: stop. Do not try a third picture or a fourth wording. Use the plan-B line the user allowed at
   Stage 5; without one, ask now with the line, the plan B and the cost.
4. Meanwhile make the other clips, then `build_edit.py episode.json out/epN_cut12_v1.mp4 --without 5,6`, assemble,
   `review_film.py ... --without 5,6`. Deliver it named as a partial cut, with the missing beats spelled out.

**The user switches the Flow window to another Google account:** the same episode and the same credit limit go on,
only the wallet changes; write their words in BRIEF.md. Portraits and keyframes are files in the project: they are
attached again from disk, nothing is redrawn. A Flow tool's new-project call opens the default account:
make the project with `flow_project_on_account.cjs <slot> "<name>"`, confirm the slot with `flow_look.cjs`, and
leave any first-use dialog (rights to use a picture, terms) for the user to click.

**Stage 9, delivery.**
- Photoreal people speaking scripted lines read as real footage: the platform's AI-generated label goes on, and the
  story stays plainly fiction (no real names, places of business, or events presented as fact).
- Say that no person has judged these voices, which clips are missing, and which wording was softened.
- Flow may also refuse a clip whose face looks like a real person ("possibly a prominent real person"), most likely
  with a Method B face: the fix is Method A or a 3D look.
