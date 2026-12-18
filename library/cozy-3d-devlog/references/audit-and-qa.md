# Side-by-Side Visual Audit & QA Checklist

Every single check below comes from real flaws caught between `v1` and `v2` of `pedicab-3d-reverse`. Run this checklist
on your Step 6 snapshots BEFORE spending time on the full MP4 render!

## 1. Automated Gate (`hyperframes check --json`)
Run with `HYPERFRAMES_NO_TELEMETRY=1`:
```bash
node <SKILLS>/hyperframes/scripts/plugin-cli.mjs check --json
```
- **Must pass:** `ok: true` with `0` errors across `lint`, `runtime`, `layout`, `contrast`, `craft`, and `audio`.
- Acceptable warnings when using a single synchronized Three.js canvas + TikTok black bars:
  - `nested_structure_needs_subcomposition` (3 warnings on `#top-bar`, `#viewport`, `#comment-card`).
  - `outside_safe_zone` (only on intentional TikTok black-bar captions marked `data-layout-allow-safe-zone`).

## 2. The 10-Point Visual Snapshot Audit (Inspect 12–14 Timestamps!)
Capture snapshots at the middle of every scene:
```bash
node <SKILLS>/hyperframes/scripts/plugin-cli.mjs snapshot --at 0.8,3.2,6.4,... --out out/snap_check
```
When reversing a reference video, pair every frame side-by-side (`ORIG` left vs `OURS` right):
```bash
python3 scripts/side_by_side_audit.py <ref.mp4> out/snap_check out/audit_sheets --times 0.8,3.2,6.4,...
```

Inspect EVERY frame against these 10 failure modes:

| # | Defect to Hunt | Fix |
|---|---|---|
| 1 | **Floating / disconnected hands** sitting in bottom corners while props move alone | Anchor both arms in world space with `aimArm(arm, gripWorldPos, shoulderWorldPos)` so fingers physically wrap every prop |
| 2 | **Crossed `X`-shaped arms** when camera faces `+Z` | When camera looks toward `+Z`, screen-left is `+X` and screen-right is `-X`! Swap `gPosL`/`gPosR` X offsets |
| 3 | **Giant foreground forearm blocking the lens** | Keep camera shoulders wide/low (`±0.34, -0.30, +0.06` in camera space) and pull camera back `0.10–0.20 m` |
| 4 | **Pitch-black pot or cooker interior** swallowing food/rice | Use `CylinderGeometry(..., openEnded = true)` + `DoubleSide` + recessed bottom disc (`r - 0.007` to stop z-fighting) |
| 5 | **Polka-dot opaque steam spheres** | Replace `SphereGeometry` with soft radial-alpha canvas `THREE.Sprite` wisps (`depthWrite: false`) |
| 6 | **Flat neon plastic food trays** | Paint multi-fleck procedural dish canvas textures (Adobo, Pancit, Tagine, Kare-Kare, etc.) |
| 7 | **Dark ugly rectangles behind in-game HUD or subtitles** | Remove background boxes; use dark-outlined white typography + soft natural top-edge viewport vignette |
| 8 | **Props clipping through tables, walls, or plates** | Choreograph `pullOut (+Z) -> liftUp (+Y) -> placeIn (-Z)` on cabinet pulls; check plate vs ladle clearance |
| 9 | **Cramped opening or cramped finale shot** | Frame the whole cozy kitchen corner at `0.8 s` (`FOV 60°`) and pull back to a wide sunlit shopfront for the serving finale |
| 10 | **Caption / cut drift** | Verify every caption switch lands within `±0.2 s` of the visual beat and stays readable on phone width |

## 3. Mandatory Full MP4 Watch & Listen (Step 8)
Never ship from snapshots alone! After rendering `out/<name>_vN.mp4` (`1080×1920`, 30 fps) and a `720p` copy:
1. Check `ffprobe` (`1080×1920`, `30/1 fps`, exact duration) and `ebur128` loudness (`~ -14 LUFS`, peak `<= -1.0 dBFS`).
2. **Watch & listen to the entire `_720p.mp4` from `00:00` to the final frame**:
   - Confirm smooth motion (no stutters, no sudden pop/teleport between beats, no stray edge props poking into cuts).
   - Confirm Foley SFX land right on visual contact (rice pour, switch click, knife chops, burner whoosh, payment chime).
3. Write `REVIEW.md` with honest remaining soft spots and deliver both `1080p` and `720p` MP4s. Never overwrite an older
   version (`v1`, `v2`, `v3`...).
