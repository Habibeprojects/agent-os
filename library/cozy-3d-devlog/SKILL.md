---
name: cozy-3d-devlog
description: Builds 0-credit cozy first-person 3D indie-game devlog Shorts, TikToks and Reels (9:16 vertical with a 1:1 Three.js WebGL POV viewport inside black caption bars) rendered deterministically via HyperFrames. Includes articulated world-space gripping blocky hands, warm golden-hour procedural kitchens/shops/jobs, interactive Roblox-style HUD prompts, floating fan comment-reply stickers, smiling blocky NPCs, and synthesized acoustic guitar + frame-synced Foley SFX in any language or Arabic dialect (English, Moroccan Darija, Egyptian, Iraqi, Gulf, Levantine, French, Spanish). Use when the user wants a Roblox/indie 3D cooking or job-sim devlog reel, wants to reverse-engineer a cozy first-person 3D gameplay short without Google Flow or AI video credits, or wants a multi-day "Day X of building a [cultural] 3D game" TikTok series.
---

# Cozy 3D devlog

- **Zero AI video credits — ask before anything external.** Everything builds and renders 100% locally in Three.js +
  HyperFrames (`HYPERFRAMES_NO_TELEMETRY=1`). Never post, publish, commit, or call paid services without user OK.
- **Ask Language & Cultural Job World first (step 1).** Never assume English or Filipino: ask which language/dialect
  (English, Moroccan Darija, Egyptian, Iraqi, Gulf, Levantine, French, Spanish, etc.) and which cozy job/world to
  build (or whether reversing a reference 1-to-1).
- **Our own original art when posting.** When given a reference video, keep its structure, pacing, camera angles, and
  HUD mechanics; swap in original cultural setting, dishes, captions, and royalty-free synthesized audio before posting
  (only rebuild 1-to-1 as a private benchmark when explicitly asked).
- **World-space physical hand contact is mandatory.** Never float disconnected stub hands in camera corners: anchor
  articulated Roblox-style arms in world space (`aimArm(arm, gripWorld, shoulderWorld)`) so fingers physically hold
  every cup, pot rim, knife handle, ladle, and plate ([references/threejs-rig-and-scenes.md](references/threejs-rig-and-scenes.md)).
- **Deterministic frames only.** Drive Three.js purely from `hf-seek` time `t` with a seeded generator (`mulberry32`), bundled
  local `lib/three.module.min.js`, zero `Math.random()`, zero `requestAnimationFrame`, zero network fetches.
- **Snapshot audit + full MP4 watch before delivery.** Run `hyperframes check --json` (`ok: true`, 0 errors), inspect a
  12–14 frame contact sheet (and side-by-side audit if reversing a reference), fix any clipping/crossed arms/HUD boxes,
  render locally, and watch + listen to the rendered `_720p.mp4` end-to-end ([references/audit-and-qa.md](references/audit-and-qa.md)).

## Needs
- Node 18+ and HyperFrames CLI (`HYPERFRAMES_NO_TELEMETRY=1`), run via the installed `hyperframes` skill launcher:
  `node <skills_dir>/hyperframes/scripts/plugin-cli.mjs <cmd>`.
- Three.js bundled locally per project (`npm install --no-save three@0.170.0` → copied into `lib/three.module.min.js`).
- `python3` 3.9+ with `numpy` and `scipy` (`pip install numpy scipy`) + `ffmpeg` / `ffprobe` (`brew install ffmpeg`)
  for `build_audio_template.py` and `side_by_side_audit.py`.

## Files
- [references/format-and-hooks.md](references/format-and-hooks.md): intake menu (language, cultural job presets), viral
  "Day X devlog" 11-caption pacing, comment-reply sticker loop, and Day 1–5 series hooks.
- [references/threejs-rig-and-scenes.md](references/threejs-rig-and-scenes.md): deterministic Three.js + `hf-seek`
  architecture, world-space `aimArm` hand IK, `+Z` left/right mirror guard, open-ended hollow pots, procedural textures,
  wispy steam sprites, non-clipping trajectories, and golden-hour sunset lighting.
- [references/hud-and-audio.md](references/hud-and-audio.md): clean dark-outlined Roblox HUD (zero ugly boxes), top
  viewport vignette, key-hint pills, `[E]` NPC prompts, dialogue lines, and cozy acoustic guitar + Foley SFX rules.
- [references/audit-and-qa.md](references/audit-and-qa.md): 10-point side-by-side visual audit checklist (learned from
  real v1 → v2 rebuilds), `hyperframes check` rules, and final watch gate.
- [evals/prompts.md](evals/prompts.md): test prompts and real v1 → v2 benchmark evidence.
- `scripts/`:
  - [scripts/scaffold.py](scripts/scaffold.py): creates a ready-to-render HyperFrames + local Three.js project folder.
  - [scripts/build_audio_template.py](scripts/build_audio_template.py): synthesizes a cozy Karplus-Strong acoustic
    guitar + Rhodes soundtrack with custom Foley SFX cues (`-14.5 LUFS`).
  - [scripts/side_by_side_audit.py](scripts/side_by_side_audit.py): pairs reference vs rendered frames into audit sheets.

## Workflow
Copy and tick:
```
- [ ] 1. Intake: ask Language/Dialect + Cultural Job World + Day # + Target Duration (~40 s) (format-and-hooks.md)
         -> reference video given: download/watch first, list exact shots & caption cuts
- [ ] 2. Plan 10-14 first-person tactile task beats + 11 devlog captions + comment-reply hook -> user approves plan
- [ ] 3. Scaffold project: python3 scripts/scaffold.py <project_dir> --duration 41.5 (bundles local Three.js)
- [ ] 4. Build 3D world (scripts/world3d.mjs) + HTML HUD (index.html) using world-space aimArm hands, hollow pots,
         procedural textured foods, clean outlined HUD, and golden-hour lighting (threejs-rig-and-scenes.md)
- [ ] 5. Synthesize cozy acoustic soundtrack + exact timestamped Foley SFX (scripts/build_audio.py -> assets/soundtrack.wav)
- [ ] 6. QA Snapshots & Lint: hyperframes check --json = ok:true (0 errors) + snapshot 12-14 key timestamps
         (plus side_by_side_audit.py if reversing a ref) -> any floating hand, crossed +Z arm, clipping, neon slab,
         or ugly HUD box: fix in step 4 and re-snapshot
- [ ] 7. Local Render: hyperframes render --fps 30 -o out/<name>_v1.mp4 + 720p copy (bump v2/v3, never overwrite!)
- [ ] 8. Watch & Deliver: watch & listen to rendered _720p.mp4 end-to-end; write REVIEW.md; deliver 1080p + 720p +
         honest soft spots + Day N+1 hook
```
Finish only when `hyperframes check --json` passes with 0 errors, every key timestamp snapshot is inspected, and the
rendered `_720p.mp4` is watched and listened to end-to-end.

## Forks
- **Reverse-engineering a reference video:** inspect the reference with `ffmpeg` 1-fps sheets + multimodal watch first,
  then run `scripts/side_by_side_audit.py` at Step 6 to audit reference vs rendered frames side-by-side before final render.
- **RTL Arabic captions (Darija / Iraqi / Egyptian / Gulf / Levantine):** set `dir="rtl"` on `#top-caption`, `#obj-hud`,
  and `#npc-dialogue`, and bundle/load an Arabic font (`Noto Sans Arabic` or `Cairo`) via `@font-face` in `assets/fonts/`.
- **Next episode ("Day 5 of building..."):** copy the existing 3D room, textures, and `aimArm` rig; add one new station
  requested in a viewer comment sticker (`"I suggest add a..."`) and keep the same cozy sunset vibe.
- **Not this skill:** talking-character dialogue dramas with AI video clips → `story-serial`; 2D data/motion explainers →
  `motion-film` or `hyperframes` directly.

## Examples
Input: "Make Day 1 of building a Moroccan street-food 3D game in Darija (mint tea & tagine stall), 40s" -> Step 1
confirms Moroccan Darija (`dir="rtl"`), warm Marrakech evening stall, 12 cooking/pouring steps -> Step 3 scaffolds
project -> builds Three.js charcoal brazier, clay tagine, silver teapot high-pour stream, mint sprigs, smiling blocky
customers -> cozy oud-style acoustic + sizzling/pouring Foley -> `check` PASS + 12 snapshots -> renders 1080×1920 MP4
at 0 Flow credits.

Input: "Reverse-engineer this 41s Roblox cooking devlog TikTok without Google Flow" -> downloads/watches reference ->
builds 13 tactile POV scenes in Three.js + HyperFrames -> runs `side_by_side_audit.py` -> catches & fixes floating
hands, HUD boxes, neon trays, and `+Z` crossed arms -> renders `v2` (`ok: true`, watched end-to-end).

Input: "Add Day 5: a fan asked for a bakery oven station" -> copies Day 4 Three.js project, pops the fan's comment
sticker at `3.5 s`, adds brick oven + dough kneading + warm bread tray station, re-renders at 0 credits.
