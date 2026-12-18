# Cast archetypes: full control over character categories

The user always chooses the character category (or combines multiple categories into hybrids) before creating a new
series. Never impose a default character type. Set `series.cast_kind` in `episode.json` to match the user's choice.

Every cast obeys three consistency rules across all 5 episodes:
1. **Original silhouettes** — zero copyrighted film characters, look-alikes, real people, or real brand logos.
2. **Colour-coded visual identity** — every character has a permanent colour, outfit, or signature accessory so viewers
   recognize them in 0.2 s with the sound off.
3. **Locked Character Reference** — build a detailed Character Reference (`cast.<id>.look`, `short`, `video_short` +
   portrait `cast/<id>.jpeg`) before clip production begins and reuse it in every clip across all 5 episodes.

## Character categories (choose one or combine into hybrids)

| `cast_kind` | Character category | Examples | Key visual lock |
|---|---|---|---|
| `fruits`, `vegetables` *(or `produce` for a mix)* | Living fruits & vegetables | Mango, lemon, apple, avocado, potato, chili, garlic | Real peel/rind texture, big expressive eyes & mouth integrated cleanly (no human noses) |
| `people` *(or `humans`)* | Humans (realistic or stylized) | Everyday characters, families, workers, explorers | Realistic faces follow [human-cast.md](human-cast.md); stylized 3D humans keep locked outfits & hair |
| `animals` | Anthropomorphic or stylized 3D animals | Cats, foxes, owls, donkeys, street dogs, birds | Distinct species silhouettes & fixed outfits; mammals lip-sync cleanest |
| `objects` | Everyday objects & tools | Phone battery, rusty wrench, alarm clock, mug, coin, sneaker | Honest material (scratched brass, glass, fabric, ceramic); eyes & mouth built into casing |
| `vehicles` | Cars & vehicles | Vintage taxi, racing coupe, delivery van, scooter, train | Expressive windshield/headlight eyes + grille/bumper mouth; fixed paint coat, dents & stickers |
| `robots` | Robots & machines | Helper bot, rusted scrap droid, coffee drone, AI tablet | Distinct chassis geometry, LED/visor eye colour, matte metal/ceramic finish, antenna/badge |
| `fantasy` | Fantasy creatures & monsters | Mini dragon, friendly shadow imp, golem, star spirit, slime | Clear silhouette + tactile skin/scales/fur/stone texture; readable at vertical phone scale |
| `hybrid` | Hybrid characters combining multiple types | Half-robot mango, talking taxi + human driver, cat-wizard + living sword | Lock the exact blend ratio & recurring materials in `look` so models never drift between forms |
| `food` / `body` / `custom` | Dishes/drinks, body organs, or any other imaginative category | Tagine, mint tea glass, heart/stomach/brain, planets, chess pieces | Lock real surface texture, tabletop/world scale, and zero brand labels |

## Design rules for non-human & hybrid casts

1. **Faces integrated cleanly into the form.** Big expressive eyes and a clean expressive mouth sit directly on the
   fruit peel, vehicle hood/windshield, robot chassis, object casing, or creature body. Avoid realistic human noses or
   human ears on fruits, objects, robots, or organs (they look uncanny in image/video models).
2. **Simple, consistent limbs (or wheels/wings).** Lock limb style on Character 1 (stubby matching limbs, mechanical
   arms, wheels, or hovering hands) so every later portrait and clip matches.
3. **One permanent signature accessory per character.** Even if two characters belong to the same category (two cars,
   two robots, two fruits), give each an unmistakable permanent marker: a yellow roof light, a cracked visor, a tiny
   beanie, a scarf, a bandage patch, a wrench belt, or a brass badge.
4. **Honest material and consistent world scale.** Lock recurring materials (matte painted metal, dusty fruit skin,
   brushed steel, mossy stone) and world scale in `places` so props never shrink or grow between episodes.
5. **Relative sizing in every two-character still.** Always specify who is taller/smaller and left/right seating in
   `still` ("the tall blue delivery van parks beside the tiny yellow racing scooter on the right").
6. **Zero brand logos or labels.** Keep cars, cans, phones, signs, and tools completely blank or generically patterned.

## Prompt framing (`make_prompts.py` applies automatically)
- **Non-human / hybrid casts (`fruits`, `vegetables`, `produce`, `food`, `objects`, `vehicles`, `robots`, `body`, `fantasy`, `hybrid`, `custom`):**
  Portrait prompts open with *"Full-body 3D animated character portrait of a living anthropomorphic character..."* on a
  clean studio backdrop, and keyframes enforce consistent scale and *"faces large and clearly visible, expressive eyes,
  no text"*.
- **`animals`:** Upright clothed 3D animal portrait (`the-scale` proven style).
- **`people` / `humans`:** Realistic documentary photo route ([human-cast.md](human-cast.md)) when photoreal humans are
  requested, or stylized 3D character route when animated humans are requested.

## Example Character Consistency Reference (`hybrid` / `vehicles` + `robots`)
- `look`: *"a compact vintage turquoise hatchback car with a friendly rounded hood, two big expressive warm-amber
  headlight eyes, a neat dark chrome bumper smile, a small brass roof rack strapped with a folded striped blanket,
  light road dust along the lower fenders, and one tiny sticker-free dent on the left bumper, stylized 3D CGI."*
- `short`: *"the compact turquoise hatchback car with warm-amber headlight eyes and a brass roof rack"*
- `video_short`: *"the small turquoise car character with a brass roof rack"*
