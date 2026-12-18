# In-Game HUD Styling & Cozy Acoustic + Foley Audio

## Clean Roblox-Style In-Game HUD (Zero Ugly Dark Boxes!)
Learned from our v1 → v2 side-by-side audit:
- **Top Black Bar (`y: 0–420 px`):** Centered bold white rounded typography (`Outfit` / `Nunito`, `56 px`, weight `700`,
  `line-height: 1.22`, `white-space: pre-line`). Add `data-layout-allow-caption-zone data-layout-allow-safe-zone` so
  HyperFrames recognizes intentional TikTok framing.
- **In-Game Objective Title & Sub-Step (`#obj-hud`):**
  - **NEVER put a solid dark rectangle behind `Cook Rice` / `Cook Kare-Kare` or NPC dialogue!** It breaks the authentic
    in-game look immediately.
  - Instead, add a soft natural top-edge linear darken inside `#vignette` (`linear-gradient(to bottom, rgba(16,10,6,0.48)
    0%, rgba(16,10,6,0.16) 24%, transparent 42%)`) AND give `#obj-title` (`36 px`, 800), `#obj-sub` (`28 px`, 700), and
    `#npc-dialogue` (`30 px`, 800) crisp multi-directional dark text-shadows (`0 2px 10px rgba(0,0,0,0.95), 0 0 3px #000,
    1px 1px 0 rgba(0,0,0,0.9), -1px -1px 0 rgba(0,0,0,0.9)`).
  - Mark decorative in-game HUD overlays (`#obj-hud`, `#npc-prompt`, `#npc-dialogue`, `#key-hints`, `#game-cursor`) with
    `data-layout-ignore` so HyperFrames' WCAG box-background checker doesn't force dark cards onto floating game UI.
- **Bottom Key-Hint Pills (`#key-hints`):** Translucent charcoal pills (`rgba(18,15,12,0.72)`) with bold inner badges
  (`[HOLD] Dig In`, `[MOVE] Swirl to wash`, `[CLICK] Cut`, `[DRAG] Stir`, `[Q] Done`).
- **Floating Comment Reply Sticker (`#comment-card`, `3.5–9.6 s`):** Crisp `#ffffff` rounded card (`22 px` radius, soft
  drop shadow) straddling the bottom border of the `1:1` viewport (`top: 1358 px`) with avatar circle, gray username,
  bold dark comment text, `"1d   Reply"`, and `"♡ 125"`.
- **In-World Proximity Prompt (`#npc-prompt`):** Rounded dark card with `[E]` square badge + NPC name + action verb
  (e.g., `Aling Cora / Iabot` or `Sidi Ahmed / Serve`).
- **Soft Cut Dissolve Pulse (`#scene-fade`):** A subtle `0.13 s` warm dark pulse (`opacity <= 0.40`) centered on every
  camera cut timestamp mimics the dreamy Roblox edit crossfades cleanly in one single Three.js canvas.

## Cozy Original Acoustic Soundtrack + Synced Foley (`scripts/build_audio_template.py`)
Never rip copyrighted TikTok songs for public posts! Synthesize a **100% royalty-free nostalgic soundtrack + synced
cooking/craft Foley SFX** mastered to `-14.5 LUFS` / `-1.0 dBFS`:
- **Music Bed (Warm & Nostalgic, ~72–76 BPM):**
  - Physical-modeled **Karplus-Strong nylon acoustic guitar** fingerpicking warm major-7th / minor-7th sunset chords
    (`Gmaj7 → Bm7 → Em7 → Cmaj7 → Am7 → D7sus`), with a gentle high plucked singing melody note on beats 2.5 & 4.
  - Soft warm electric-piano (Rhodes) chord swells underneath + subtle multi-tap stereo room reverb.
  - For Arabic/North African settings, switch chord voicings or scale intervals to warm acoustic Hijaz/minor fingerpicking
    while keeping the same cozy mellow tone.
- **Frame-Synced Tactile Foley Cues (the secret sauce for ASMR retention!):**
  Pass an exact timestamp list of tactile sounds matched to your 3D beats (`0.05 s` precision):
  - `wood_creak` (window / cabinet doors)
  - `grain_scoop` / `grain_pour` (bandpass `2.4–9 kHz` dry grain cascade)
  - `water_pour` / `water_swirl` / `water_drain` (bandpass `450–4400 Hz` liquid slosh)
  - `metal_thud` (seating a pot) + crisp mechanical `button_click` (rice cooker / stove igniter)
  - `knife_chop` (rapid wooden-board thud + crisp blade transient on every single slice!)
  - `flame_whoosh` + `stew_simmer` (warm bubbling noise under stirring)
  - `plate_clink` (high ceramic ping `2450 + 3820 Hz`) + warm two-note `coin_chime` (`G6 + D7`) on customer payment!
