# Flow prompts for the illustrated true story (default; adapt the subject, keep the structure)

All through the flow MCP (`flow_generate`), 9:16. Images (Nano Banana) cost 0 credits; clips (Omni 1.2 Flash, 720p)
cost 3 credits a second up to 10 s: ask the user with the clip list and total first.

## 1. Style test: the opening image in 3 styles, 2 variations each (0 credits)
Same subject sentence in all three, only the style sentence changes. End every image prompt with
"Pure illustration with nothing written anywhere."
- Field notebook (picked 28 Nov 2026): "Style: a 19th-century naturalist field-notebook plate, fine pen-and-ink
  linework with delicate hand-tinted watercolour washes on aged cream paper with soft foxing, muted palette of ochre,
  sage green and dusty terracotta, scientific yet warm. Even soft daylight."
- Editorial: "Style: contemporary editorial illustration, flat simplified shapes with confident ink outlines, fine
  risograph grain, limited palette of saffron yellow, deep indigo, argan green and warm sand, long late-afternoon shadows."
- Gouache: "Style: rich gouache painting with visible brush texture, grounded and natural like a classic picture-book
  illustration, warm golden-hour light, gentle atmospheric haze over distant hills."
Composition sentence for every frame: "Vertical composition: the subject fills the lower two thirds, a calm empty pale
sky/paper in the top third." (the film page writes the text there).

## 2. Keyframes, one per beat (0 credits)
`reference_images`: the picked style image. Prompt: "<subject and pose>. <composition sentence>. Exactly the same style
as the reference: <style sentence>. Pure illustration with nothing written anywhere."
Diagram beats worked as: a botanical specimen plate (whole fruit / cut half / bare nut), a side-profile anatomy sketch
with faint construction lines, a bird's-eye hillside "like an old hand-tinted field map", a cut-away soil section.

## 3. Clips (credits: ask first; one test clip before the rest)
`first_frame`: the beat's keyframe. One action with a beginning and an end; the camera named; the style restated:
"<one action>. Static locked-off camera with a very slow push-in. The whole shot remains a hand-drawn 19th-century
naturalist field-notebook illustration: fine pen-and-ink linework that stays crisp, delicate watercolour washes, aged
cream paper texture with soft foxing, exactly as in the first frame. The pale paper area at the top stays calm and
empty. <one sound line>."
Actions that rendered cleanly (28 Nov 2026): a goat stretches up and bites one fruit; a lying goat chews its cud; a
sprout grows and opens two leaves "like a gentle time-lapse"; a herd grazes, one goat bites a seedling; dusk light
deepens and one goat turns its head. Avoid: things thrown, spat or falling, objects appearing, crowds, text.
