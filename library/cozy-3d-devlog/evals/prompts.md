# Test prompts & benchmark record (`cozy-3d-devlog`)

## Test prompts
1. "Reverse-engineer this 41s Roblox cooking devlog TikTok (`@pedicabofficial` / `7716537689201331477`) in 3D without
   Google Flow" -> downloads/watches reference -> builds 13 choreographed POV scenes in local Three.js + HyperFrames ->
   world-space gripping hands (`aimArm`), hollow pots, procedural textures, wispy steam sprites, outlined Roblox HUD ->
   `hyperframes check --json` PASS (`ok: true`, 0 errors) -> runs `side_by_side_audit.py` -> fixes every visual defect ->
   renders 1080×1920 30fps MP4 locally at **0 Flow credits** -> watched & listened end-to-end.
2. "Make Day 1 of building a Moroccan street-food 3D game in Darija (tagine & mint tea stall), ~40s, no AI video
   credits" -> Step 1 confirms Moroccan Darija (`--rtl`), warm Marrakech stall, 10–14 micro-tasks -> scaffolds with
   `scaffold.py --rtl` -> builds original 3D stall + charcoal brazier + clay tagine + teapot high-pour + smiling NPCs ->
   synthesizes acoustic + sizzling/pouring Foley -> `check` PASS + snapshot audit + render + watch.
3. "Audit v1 against the original video and fix everything wrong" -> runs `side_by_side_audit.py` on 14 matched
   timestamps -> lists every concrete visual mismatch (floating hands, dark HUD boxes, neon food blocks, `+Z` crossed
   arms, table clipping, tight camera framing) -> fixes all of them -> re-snapshots -> renders `v2` (never overwriting
   `v1`) -> watches `v2` end-to-end.

## Benchmark run (16 Dec 2026 — `pedicab-3d-reverse`, 0 Flow credits)
- **Reference:** `https://www.tiktok.com/@pedicabofficial/video/7716537689201331477` (`41.5 s`, `2.2M` views, `299.5K`
  likes).
- **v1 baseline (caught by 14-pair side-by-side audit):** camera-attached stub hands floated disconnected in bottom
  corners; dark rectangle boxes sat behind `Cook Rice` and dialogue; trays beside Kare-Kare looked like neon red/green
  plastic; Scene 1 zoomed too tight into the window; Scene 7 veggie basket clipped the table front lip; Scene 13 was
  too zoomed into NPC torsos.
- **v2 after audit fixes:**
  - World-space shoulder-to-grip articulated arms (`aimArm` with 4 curled fingers + thumb) + `+Z` left/right mirror fix
    on Scenes 11 & 12C (eliminating crossed `X` arms).
  - Hollow open-ended pots/cookers (`DoubleSide`), folded cloth burlap sack, warm oak cutting board, cream-flesh
    sliced eggplant, 5 textured Filipino karinderya dishes, wispy radial `THREE.Sprite` steam, clean dark-outlined
    floating HUD, wide golden-hour finale.
  - `hyperframes check --json`: **PASS (`ok: true`, 0 errors)** across lint, runtime, layout, contrast, craft, audio.
  - Render speed: `15.6 s` locally on hardware GPU (`1,245` frames, `1080×1920`, 30 fps, `23.8 MB`, `-14.1 LUFS`,
    `-1.2 dBFS`, **0 Flow credits**).
  - Watched & listened end-to-end (`out/pedicab_3d_v2_720p.mp4`, `4.9 MB`).
