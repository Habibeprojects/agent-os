# Character DNA, Base Portrait & Character Bible (Phases 1–3)

## Contents
1. Phase 1: Forensic Character DNA (replaces ChatGPT + Tapebot)
2. Phase 2: Base Portrait Lock in Google Flow (replaces Higgsfield Soul)
3. Registering the Flow Character
4. Phase 3: 10–12 Image Character Bible (replaces Higgsfield Nano Banana / Seedream)
5. iPhone-Native Scenes & Two-Reference Product Placement
6. Identity QC & Troubleshooting

---

## 1. Phase 1: Forensic Character DNA (replaces ChatGPT + Tapebot)

Antigravity performs both roles natively: first the forensic casting-director interview, then the centered passport-style prompt formatter.

### 8-Category Forensic Interview (ask once, wait for user answers)
Collect concrete anatomical facts across **only** these 8 categories:
1. **Exact integer age & gender** (e.g., `24-year-old woman`, `29-year-old man` — never `mid-twenties`).
2. **Facial structure:** face shape (`oval`, `round`, `square`, `heart-shaped`), jawline definition, cheekbone height.
3. **Eyes:** shape (`almond`, `round`, `hooded`), exact color (`dark chocolate brown`, `blue-gray`, `hazel`), spacing, calm emotional gaze.
4. **Nose:** size, bridge definition, width relative to face.
5. **Lips:** fullness, size, natural bow/contour.
6. **Hair:** exact length, texture (`straight`, `wavy`, `curly`, subtle flyaways), color, and parting (`middle part`, `side part`).
7. **Skin:** tone (`light`, `medium`, `deep`), undertone (`warm`, `neutral`, `cool`), and human imperfections (`matte texture with faint visible pores`, light freckles, subtle smile lines, slight brow asymmetry).
8. **Neutral top:** `plain black crew-neck t-shirt` or `plain beige crew-neck t-shirt` (prevents image safety refusals while keeping clothing neutral).

**Hard exclusions in DNA:** No locations, no lighting words, no camera terms, no subjective glamour words (`gorgeous`, `stunning`, `cinematic`, `masterpiece`, `flawless`), no makeup, no jewelry, no props, no broad ethnic shortcuts (`Asian`, `European`)—describe real geometry instead.

### Output 1 — `BASE/Character_DNA_Plain.txt` (strict structure)
- **CHARACTER DNA:** ONE paragraph of 4–6 natural sentences (no bullets).
- **IDENTITY ANCHORS:** 6–8 terse repeatability items (face shape/jaw, cheekbones, eyes/brows, nose, lips, hair/parting, skin tone/undertone/pores).

Run the deterministic check before generating:
```bash
python3 "$HOME/.agents/skills/ai-influencer-ugc/scripts/ugc_studio.py" dna-check BASE/Character_DNA_Plain.txt
```
If it fails, fix the flagged trait and re-run.

### Output 2 — `BASE/Character_DNA_Prompt.txt` (default passport template)
Wrap the plain DNA into this exact structure (replaces Tapebot):
> Centered passport-style photo of a [exact age]-year-old [gender] with [hair length, texture, color, parting]. [He/She] has [skin tone + undertone], [face shape, jawline, cheekbones], [eyebrows], [eye shape, color, spacing, calm direct gaze looking at camera], [nose], and [lips]. Expression is neutral, lips closed. [He/She] wears a plain [black/beige] crew-neck t-shirt. Background is plain light gray (#E5E7EB). Lighting is even, front-facing, and neutral with no harsh shadows. Skin shows natural matte texture with faint visible pores and minimal natural imperfections. Tight head-and-shoulders framing, sharp and realistic, no retouching or smoothing, professional document photo style, no artistic effects, no text, no logos.

---

## 2. Phase 2: Base Portrait Lock in Google Flow (0 credits on Pro)

Drive `flow.google.com` following `google-flow/references/browser.md`:
1. Open or create a dedicated Flow project named `<CharacterName>-UGC`.
2. Flow Image settings: **Nano Banana 2.1**, **1:1** aspect ratio, **×2 variations** (0 credits on Google AI Pro).
3. Run the `BASE/Character_DNA_Prompt.txt` prompt **2–4 times** to get **4–8 neutral candidates**.
4. **4-of-5 Consistency Gate:** Inspect candidates side-by-side. At least 4 of 5 must clearly depict the same human face (same eyes, jawline, nose, proportions). If faces diverge, tighten **ONE** drifting feature in DNA (`v2`), re-run `dna-check`, and test again.
5. **Select strictly for repeatability—never glamour** using the **7-Point Base QC Checklist**:
   - [ ] Jawline, cheekbones, and forehead height match DNA
   - [ ] Eye shape, color, and spacing are symmetrical and centered
   - [ ] Hairline and brows look natural and stable across candidates
   - [ ] Skin is matte with subtle pores/imperfections (never waxy or glossy)
   - [ ] Even front-facing illumination on plain light-gray backdrop
   - [ ] Calm, neutral expression with direct eye contact
   - [ ] Zero obstructions (no stray hair across face, hands, glasses, or jewelry)
6. Ask the user before downloading; download the winner at **2K** and lock it as `BASE/CharacterBase_Final.png` alongside `BASE/CharacterDNA_Final.txt`. Freeze both files—never casually tweak DNA after locking.

---

## 3. Registering the Flow Character

Immediately register the locked portrait inside Flow (measured workflow in `google-flow/references/browser.md`):
1. Top-bar **+** -> **Create character** -> **Add from project** -> select `CharacterBase_Final.png`.
2. Wait ~3 seconds before typing so Flow saves metadata reliably.
3. Name the character (`<CharacterName>`) and paste the 6–8 **Identity Anchors** into **Character info** -> **Done**.
4. In all later prompts, attach this Flow Character from the **Characters** tab of the asset picker (use arrow keys + preview, click **Add to prompt**).

---

## 4. Phase 3: 10–12 Image Character Bible (0 credits on Pro)

**Golden rule:** Once `CharacterBase_Final.png` (or the Flow Character) is attached as **Reference 1**, **stop re-describing the face in text**. Only prompt what changes (angle, micro-expression, outfit, scene, or product). Use Nano Banana 2.1, **1:1** or **9:16** (match your target video ratio for scenes/outfits), **×2 variations**.

### Required Minimum Bible Set (`BIBLE/`)
| File | Prompt (with Character / `CharacterBase_Final.png` attached as Reference 1) | QC Focus |
|---|---|---|
| `00_front_hero.png` | `Same character as reference, front-facing portrait, neutral expression, soft natural daylight, plain neutral background, realistic matte skin texture with visible pores, no text.` | Center reset; matches base 1:1 |
| `01_threequarter_left.png` | `Same character as reference, three-quarter view facing slightly left, calm expression, soft natural daylight, neutral background, realistic skin pores, no text.` | Primary UGC talking angle; ear/jaw geometry |
| `02_threequarter_right.png` | `Same character as reference, three-quarter view facing slightly right, calm expression, soft natural daylight, neutral background, realistic skin pores, no text.` | Mirror symmetry with left 3/4 |
| `03_profile_left.png` | `Same character as reference, left-side profile view, even daylight, neutral background, relaxed expression, realistic texture, no text.` | **Geometry stress test:** nose bridge, chin, brow ridge |
| `04_profile_right.png` | `Same character as reference, right-side profile view, even daylight, neutral background, relaxed expression, realistic texture, no text.` | If profiles mutate -> refine Phase 1 DNA & re-lock |
| `05_view_up.png` | `Same character as reference, camera positioned slightly below eye level angled slightly upward, chest-up framing, soft natural daylight, calm expression, realistic texture, no text.` | Desk/tripod angle; chin & eye scaling |
| `06_view_down.png` | `Same character as reference, camera angled slightly downward from above eye level, half-body framing, soft natural daylight, relaxed expression, realistic texture, no text.` | No forehead/nose distortion |
| `07_exp_soft_smile.png` | `Same character as reference, subtle soft smile with gentle eye contact, relaxed mouth corners, soft natural daylight, realistic skin texture, no text.` | Micro-expression only; no inflated cheeks |
| `08_exp_focused.png` | `Same character as reference, focused attentive expression, slightly furrowed brows, neutral closed mouth, soft natural daylight, realistic texture, no text.` | Brow shape matches baseline |
| `09_exp_subtle_excitement.png` | `Same character as reference, subtle authentic excitement, slightly raised eyebrows, bright eyes, natural relaxed smile, soft daylight, realistic texture, no text.` | Natural teeth/nasolabial folds |
| `outfits/outfit_casual.png`, `outfit_professional.png`, `outfit_athletic.png` | `Same character as reference, wearing [plain casual knit sweater / tailored blazer over plain tee / clean athletic zip-top], same soft daylight and neutral background, chest-up framing, realistic texture, no text.` | Wardrobe changes with zero face drift |

*Tip:* Flow's batch capability (measured in `google-flow/references/browser.md`) allows requesting multiple Bible angles in one message when the registered Flow Character is attached—still inspect every tile before downloading at 2K.

---

## 5. iPhone-Native Scenes & Two-Reference Product Placement

### 5 iPhone-Native UGC Aesthetic Rules (organic Reels/TikTok feel)
Social UGC must feel **caught, not studio-rendered**:
1. **Handheld feel:** subtle natural tilt or slightly off-center chest-up framing.
2. **Mobile optics:** wide-angle phone lens look, natural edge softness, gentle real depth blur.
3. **Real-world light:** window daylight, indoor lamp, or open outdoor shade—never glossy studio softboxes.
4. **Authentic texture:** matte skin grain, subtle smartphone compression noise, zero airbrushing.
5. **9:16 portrait safe area:** eyes in the upper third, open space in the bottom third for captions.

### Reusable Scene References (`SCENES/`, 9:16 in Flow Nano Banana 2.1)
Attach Flow Character (or `CharacterBase_Final.png`) as Reference 1:
- **Workspace (`scene_workspace_ref.png`):** `Same character as reference, seated at a modern wooden desk with a laptop partially visible, eye-level handheld iPhone photo aesthetic, natural window daylight, chest-up framing, authentic skin grain, no readable text or logos.`
- **Kitchen (`scene_kitchen_ref.png`):** `Same character as reference, standing in a bright modern kitchen, soft morning window light, candid iPhone framing, half-body shot, authentic skin texture, no text.`
- **Living Room (`scene_livingroom_ref.png`):** `Same character as reference, seated casually on a neutral sofa in a sunlit living room, relaxed posture, handheld phone camera aesthetic, natural daylight, no text.`
- **Outdoor / Hospitality (`scene_outdoor_ref.png`):** `Same character as reference, standing outdoors in soft open shade [e.g., sunlit Moroccan riad courtyard with zellige tile and citrus trees], candid iPhone photo aesthetic, natural daylight, no text.`

### Two-Reference Product Placement (`SCENES/products/`)
Upload the clean product photo into Flow (`Upload media` -> `google-flow/references/browser.md`). Attach **Reference 1 = Character or locked Scene Ref** and **Reference 2 = clean Product Photo**. Keep prompts concise (the model sees the product):
- **Hold:** `Same character in the same scene as the first reference, holding the product from the second reference in the right hand at chest height angled toward camera, label clearly visible, calm natural smile, handheld iPhone aesthetic, soft window daylight, no extra text.`
- **Apply / Wear:** `Same character in the same scene as the first reference, [applying / wearing] the product from the second reference ([clarify only subtle shade/material if needed]), natural authentic expression, soft window daylight, realistic hands and skin texture.`

---

## 6. Identity QC & Troubleshooting

| Symptom | Root Cause | Fix |
|---|---|---|
| Face changes between angles | Re-described face in text or skipped Base lock | Delete facial prose; attach Flow Character / `CharacterBase_Final.png` only |
| Nose/jaw shifts in profile view | Weak Character DNA geometry | Tighten nose/jawline in Phase 1 DNA (`v2`), re-lock Base portrait |
| Plastic/waxy skin | Missing texture anchor or stylized preset | Add `matte natural skin texture with faint visible pores, no retouching` |
| Distorted fingers or warped product label | Over-complex hand pose or tiny product in wide shot | Switch to chest-up close-up, specify `right hand holding firmly`, keep product large in frame |
| Flow page freezes past ~20 images | Heavy project DOM | Open fresh `/edit/<assetId>` tab for downloads (`google-flow/references/browser.md`) |
