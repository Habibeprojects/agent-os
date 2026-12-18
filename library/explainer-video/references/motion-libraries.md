# Motion libraries: which engine for which shot

## Contents
- The rule every library must pass
- Pick by the shot (table)
- Seek adapters (strict: copy these)
- Where they live and how to test
- Already covered elsewhere
- Not adopted, and why

All are installed in the studio at `tools/motion-libs/` (browser builds under `node_modules/`), each with a working
demo in `tools/motion-libs/demos/` that passes the test below (28-29 Nov 2026). Pages load them by relative path; no
bundler. Licences: MIT for all eight npm packages.

## The rule every library must pass
Our films are rendered frame by frame from an HTML page with `window.seek(t)` (motion-film, illustrated-true-story,
animated-infographic-gif). A library is usable only if the frame at `t` is identical whether you jump to `t` directly
or come back to it from later in the timeline. `node tools/motion-libs/test.mjs` checks exactly that for every demo
(PASS = exact and moving). A new library or a new demo is not used in a film until it passes.

## Pick by the shot

| The shot needs | Use | Why this one |
|---|---|---|
| Text, cards, numbers, SVG lines drawing in, a staged sequence | **anime.js 4** (`createTimeline`, `svg.createDrawable`) | One paused timeline, `tl.seek(ms)`; counters and line drawing built in |
| Bouncy, physical entrances (springs) | **Motion** (`animate`, `type: 'spring'`) | Springs that scrub: pause the controls, set `controls.time` |
| A real 3D object, a product, a globe, depth and light | **three.js** | Scene is a function of `t`; `renderer.render` once per seek |
| A ready-made animated icon or an After Effects animation | **Lottie** (`lottie-web`) | `goToAndStop(frame, true)` is frame-exact; check each file's licence |
| A chart or diagram with many objects on canvas | **Konva** | Scene graph; `layer.draw()` is synchronous |
| Generative vector patterns (rings, orbits, grids) | **two.js** | SVG or canvas output; `two.update()` once per seek |
| Particles (sparks, confetti, dust, a burst) | **Proton** | Seed `Math.random`, rebuild, step a fixed `dt` from 0 to `t` |
| A GIF straight from a canvas page | **gifenc** | 24 frames at 540 px in about 0.4 s, in the page; ffmpeg palette stays the default for DOM pages |
| Math, graphs, equations, geometry proofs | **Manim** 0.22.1 (Python, studio venv) | Renders its own MP4 (not a seek page); drop the clip into the film as a video layer. No LaTeX: use `Text`, never `MathTex`/`DecimalNumber` |

If two fit, use the one already in the page. Never mix two timeline engines in one film page.

## Seek adapters (strict: copy these)

```js
// anime.js 4
const tl = anime.createTimeline({ autoplay: false }); /* .add(...) */
window.seek = async (t) => { tl.seek(t * 1000); };

// Motion
const a = Motion.animate(el, { y: [400, 0] }, { type: 'spring', stiffness: 180, damping: 12 }); a.pause();
window.seek = async (t) => { a.time = t; await new Promise(r => requestAnimationFrame(r)); };

// three.js (renderer with preserveDrawingBuffer: true)
window.seek = async (t) => { mesh.rotation.y = t * 1.1; renderer.render(scene, camera); };

// Lottie
const anim = lottie.loadAnimation({ container, renderer: 'svg', autoplay: false, animationData });
window.seek = async (t) => { anim.goToAndStop(t * anim.frameRate, true); };

// Konva / two.js: set every node from t, then draw once
window.seek = async (t) => { bar.height(-h(t)); layer.draw(); };      // Konva
window.seek = async (t) => { c.scale = s(t); two.update(); };         // two.js (autostart: false)

// Proton: deterministic replay
window.seek = async (t) => { proton?.destroy(); build(); for (let i = 0; i < Math.round(t * 60); i++) proton.update(1 / 60); };
```

Traps found while testing:
- three.js needs a real HTTP server (ES module import map); `file://` blocks it. The test serves its own folder.
  Headless Chromium renders WebGL through SwiftShader (`--use-angle=swiftshader`), slower but identical frames.
- Motion springs settle on their own clock: give a spring enough room in `__D` or the last frames freeze mid-bounce.
- Proton: any `Math.random` not seeded makes two renders differ; seed before `build()`, every seek.
- Lottie files from LottieFiles carry their own licence: note it in the project's BRIEF before use.

## Where they live and how to test
- Libraries: `tools/motion-libs/package.json` (pinned versions). Reinstall from the terminal panel:
  `cd tools/motion-libs && npm install` (npm's certificates fail inside Claude's Mac sandbox).
- Demos: `tools/motion-libs/demos/<lib>.html` (start a new page from the closest demo).
- Test: `source tools/env.sh && node tools/motion-libs/test.mjs` from the terminal panel; stills and two GIFs land in
  `tools/motion-libs/out/`.
- Manim: `tools/motion-libs/manim/test_scene.py`; render command and the LaTeX trap in `tools/motion-libs/README.md`.
  Works inside Claude's sandbox (6 s at 720p in about 2 s). Exact by construction: the same scene file renders the same
  frames. In a seek page, play its MP4 the way the goat film plays Flow clips (`video.currentTime` set per seek).

## Already covered elsewhere
- **Remotion** (React video): the `remotion-*` skills (13) and `remotion-license` for the licence question.
- **Motion Canvas**: an experiment in `labs/video-lab/motion-canvas`; use it when a scene is easier written as code
  with its own editor.
- **GSAP**: `gsap-plugins` skill.

## Not adopted, and why (29 Nov 2026)
- shifty (jeremyckahn), ola (franciscop), Tween.js, CreateJS TweenJS: tweening engines that anime.js and Motion
  replace; CreateJS TweenJS is a stale 2.0 beta.
- Lume: 0.3 alpha.
- Babylon.js: 74 MB and overlaps three.js; reconsider for heavy PBR or WebGPU scenes.
- Godot: a game engine, not a film tool.
- Blender: a large desktop app; worth it only for modelled 3D scenes. Install on request.
