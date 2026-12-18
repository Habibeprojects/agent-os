# Three.js Rig, World-Space Hand IK & Cozy 3D Scene Craft

## Contents
- Deterministic HyperFrames + Three.js Architecture
- World-Space Articulated Hands (`aimArm`) & the `+Z` Mirror Guard
- Cozy Golden-Hour Lighting & Procedural Textures
- Hollow Containers, Textured Food & Wispy Steam Sprites
- Non-Clipping Object Paths & Shot Composition Rules

---

## Deterministic HyperFrames + Three.js Architecture
1. **Local bundled Three.js (zero network fetches):** Always import `../lib/three.module.min.js` (copied from
   `three@0.170.0` by `scripts/scaffold.py`).
2. **Pure function of time `renderAt(t)`:** Never use `requestAnimationFrame`, `Date.now()`, `setTimeout`, or
   `Math.random()`. Use `mulberry32(seed)` for every grain, stew chunk, texture noise dot, and steam wisp.
3. **Seek hook & readiness:**
   - Register `window.__hf.buildReady["world3d"] = readyPromise` so HyperFrames waits for WebGL + procedural canvas
     textures before Frame 0.
   - Register a paused root `gsap.timeline({ paused: true })` on `window.__timelines["main"]` spanning `[0, duration]`.
   - Call `engine.renderAt(e.detail.time)` inside `window.addEventListener("hf-seek", ...)`.
4. **WebGL renderer flags:** Always pass `{ canvas, antialias: true, powerPreference: "high-performance",
   preserveDrawingBuffer: true }`, `setSize(1080, 1080, false)`, `setPixelRatio(1)`, `ACESFilmicToneMapping`,
   `toneMappingExposure = 1.15`, `SRGBColorSpace`, and `PCFSoftShadowMap` (`2048×2048`).

---

## World-Space Articulated Hands (`aimArm`) & the `+Z` Mirror Guard
**Biggest mistake in v1:** Mounting stubby hands on the camera in bottom corners leaves them floating disconnected while
cups, knives, ladles, and pots move by themselves!

**Proven v2 solution — True World-Space Shoulder-to-Grip Arms:**
1. Build each arm (`makeArticulatedArm(skinMat, sleeveMat, side)`) with:
   - Palm centered right behind origin `(0, 0, +0.032)`
   - **4 distinct chunky curled finger segments** wrapping around origin `(0, 0, -0.026..-0.048)`
   - Opposing chunky thumb on the inner side (`-0.052 * side`)
   - Tapered cylindrical wrist + blocky forearm + cuff extending along **`+Z`** (`z = +0.095..+0.62`).
2. Add both `armL` and `armR` directly to `scene` (NOT `camera`!).
3. On every frame, compute world-space shoulders relative to the camera:
   ```js
   camera.updateMatrixWorld();
   shL.set(-0.34, -0.30, 0.06).applyMatrix4(camera.matrixWorld);
   shR.set( 0.34, -0.30, 0.06).applyMatrix4(camera.matrixWorld);
   ```
4. Aim each arm directly from the **exact 3D grip point on the prop** back to the shoulder:
   ```js
   function aimArm(arm, gripWorldPos, shoulderWorldPos, roll = 0) {
     arm.visible = true;
     arm.position.copy(gripWorldPos);
     arm.lookAt(shoulderWorldPos); // Three.js Object3D.lookAt points +Z (the forearm!) straight at the shoulder!
     if (roll) arm.rotateZ(roll);
   }
   ```

> **CRITICAL `+Z` CAMERA MIRROR GUARD (caught in v2 audit!):**
> When the camera looks toward **`-Z`** (back kitchen counter), screen-left is **`-X`** and screen-right is **`+X`**.
> When the camera flips around to face **`+Z`** (front serving counter / NPCs), **screen-left becomes `+X` and
> screen-right becomes `-X`!**
> If you pass `x - 0.18` to `armL` while facing `+Z`, the left and right arms cross in an ugly **`X`**!
> Always verify `gPosL` is on the camera's left (`cameraRight.dot(gripL - center) < 0`) whenever a scene faces `+Z`!

---

## Cozy Golden-Hour Lighting & Procedural Textures
What makes low-poly blocky 3D feel **warm, nostalgic, and expensive** instead of flat plastic:
- **Warm Golden-Hour Lighting Trio:**
  - `HemisphereLight(0xffe9ca, 0x6f513a, 1.05)` — warm cream sky bounce + earthy brown floor bounce.
  - `DirectionalLight(0xffcb88, 2.6)` with `2048×2048` `PCFSoftShadowMap` streaming from the sunset window (`bias: -0.0008`).
  - Two localized warm `PointLight(0xffc278, 1.8, 9, 1.4)` kitchen/counter Edison bulbs + soft `FogExp2(0x987252, 0.032)`.
- **Procedural Canvas Textures (every single surface has grain — ZERO flat untextured colors!):**
  - Plaster walls (`#9b8468` stucco grain + corner vertical ambient gradient)
  - Teak & dark wood planks (`#8a532b` horizontal grain + plank seam lines)
  - Warm oak cutting board (`#9e7348` wood grain + subtle knife scratch marks — bright enough that dark veggies pop!)
  - Concrete counter & tiled floor (`#a3917b` / `#82705c` grout grid + fine speckle)
  - Woven burlap cloth sack (`#d4bc96` crosshatch weave) + grainy white rice (`#ebe2ce` ellipses)
  - Checkered dish towel + printed bottle labels (`PATIS`, `TOYO`, `HARISSA`, `ATAY`, etc.)
  - **Realistic multi-fleck food dish textures** (NEVER flat neon red/green/yellow blocks!)
  - **Friendly smiling NPC face canvas texture** (glossy eyes with tiny white specular highlights, soft rosy cheeks, warm
    curved smile arc — never a harsh flat `-` dash mouth!).

---

## Hollow Containers, Textured Food & Wispy Steam Sprites
Three subtle 3D traps we hit in v1 and solved cleanly:
1. **Hollow Open-Ended Pots & Cookers:** Never nest an inner solid dark cylinder inside a pot or rice cooker — it
   swallows the food/rice! Build pots and cooker shells with `CylinderGeometry(..., openEnded = true)` + `side:
   THREE.DoubleSide` + a crisp `TorusGeometry` top rim + recessed bottom disc (`radius - 0.007` to prevent bottom-edge
   z-fighting!).
2. **Sliceable Food with Inner Flesh Contrast:** For dark-skinned vegetables (eggplant, zucchini, bread loaves), pass a
   3-material array `[skinMat, creamFleshMat, creamFleshMat]` to `CylinderGeometry` so slicing immediately reveals bright
   inner cut faces!
3. **Wispy Radial Steam Sprites (NEVER spheres!):** Solid translucent spheres look like opaque polka-dot bubbles. Draw a
   soft radial alpha gradient onto a `128×128` canvas (`rgba(255,248,236,0.46)` → `0.0`) and render `THREE.Sprite` wisps
   with `depthWrite: false` and `opacity = Math.sin(p * Math.PI) * 0.34`.

---

## Non-Clipping Object Paths & Shot Composition Rules
- **Cabinet / Shelf Pull-Out Rule:** Never interpolate a basket or tray straight diagonally from inside a cabinet to the
  countertop — it will clip right through the front table edge! Always choreograph 3 phases:
  1. `pullOut` (`+Z` clear of the table lip)
  2. `liftUp` (`+Y` clear above the counter)
  3. `placeIn` (`-Z` smoothly onto the counter)
- **Scene 1 Establishing Shot (`FOV 60°`):** Frame the whole cozy kitchen corner (stove + pot left, bottles foreground,
  pleated curtains + opening sunset window center, upper cabinet top-right, main appliance bottom-right) — never zoom
  into a blank window!
- **Wide Golden-Hour Finale Shot:** Pull back cleanly to show the entire serving counter, all food trays, smiling NPC
  customers bathed in sunset light from an open side/back window, and the steaming plated meal clearly unclipped on the
  front serving ledge.
