// Flow clip layer: plays AI video clips (Google Flow / Gemini API, made with the google-flow skill) inside a seekable
// motion page, frame-accurately, above the scene and below numbers, captions and the CTA pill.
// Frames come from `clip_tools.mjs frames <clip.mp4> public/flow/<id>` (001.jpg... + manifest.json).
//
//   import { createFlowLayer, flowCueFilter } from "./flow-layer.js";
//   const CLIPS = [{ id: "c1", t0: 0, t1: 4.6, n: 144 }, { id: "c2", t0: W("v5","scouts") - 0.4, t1: ..., n: 96 }];
//   const keepCue = flowCueFilter(CLIPS);      // drop scene sounds that would play over a clip
//   const flow = createFlowLayer({ parent: stage, clips: CLIPS });   // in frame(t): flow.draw(t); ready: flow.ready
//
// Each clip: id (folder under /flow), t0 = film time of its frame 0, t1 = cut back to the scene, n = frame count,
// optional c0 (start offset inside the clip, s), dy (draw lower by dy px; the gap is filled from the top row).
// Put timing on the voice (word times), never on fixed seconds: pauses change and the clips must move with them.

export const inClip = (clips, t) => clips.find((c) => t >= c.t0 && t < c.t1) || null;
export const frameIndex = (c, t, fps = 24) => Math.min(c.n - 1, Math.max(0, Math.floor((t - c.t0 + (c.c0 || 0)) * fps)));
const ramp = (x, d) => (d <= 0 ? 1 : Math.max(0, Math.min(1, x / d)));
// a clip at film start appears at once; others dissolve in over fadeIn; all dissolve out over fadeOut before t1
export const clipOpacity = (c, t, fadeIn = 0.2, fadeOut = 0.25) => (c.t0 === 0 ? 1 : ramp(t - c.t0, fadeIn)) * ramp(c.t1 - t, fadeOut);
export const flowCueFilter = (clips) => (at, keep = false) => keep || !inClip(clips, at);
// check a clip list before building: overlaps, too long for the clip, bad numbers
export function validateClips(clips, fps = 24) {
  const errs = [];
  clips.forEach((c, i) => {
    if (!c.id || !(c.n > 0)) errs.push(`clip ${i + 1}: needs id and n (frame count from manifest.json)`);
    if (!(c.t1 > c.t0)) errs.push(`clip ${c.id}: t1 (${c.t1}) must be after t0 (${c.t0})`);
    const len = (c.t1 - c.t0) + (c.c0 || 0);
    if (len > c.n / fps + 0.05) errs.push(`clip ${c.id}: window ${len.toFixed(2)} s is longer than the clip (${(c.n / fps).toFixed(2)} s); its last frame would freeze`);
    const o = clips.find((d, j) => j !== i && c.t0 < d.t1 && d.t0 < c.t1);
    if (o) errs.push(`clip ${c.id} overlaps clip ${o.id}`);
  });
  return errs;
}

export function createFlowLayer({ parent, clips, fps = 24, base = "/flow", size = 1080, zIndex = 5, fadeIn = 0.2, fadeOut = 0.25 }) {
  const errs = validateClips(clips, fps);
  if (errs.length) throw new Error("flow-layer: " + errs.join("; "));
  const cv = document.createElement("canvas");
  cv.width = size; cv.height = size;
  Object.assign(cv.style, { position: "absolute", left: "0", top: "0", width: size + "px", height: size + "px", zIndex: String(zIndex), pointerEvents: "none", opacity: "0" });
  cv.className = "flow-layer";
  parent.appendChild(cv);
  const ctx = cv.getContext("2d");
  const frames = Object.fromEntries(clips.map((c) => [c.id, Array.from({ length: c.n }, (_, i) => { const im = new Image(); im.src = `${base}/${c.id}/${String(i + 1).padStart(3, "0")}.jpg`; return im; })]));
  // ready = every frame loaded; only a 404 fails. (decode() can reject under load for hundreds of frames that did
  // load: drawImage decodes those on use, so a decode refusal is not an error.)
  const loaded = (im) => (im.complete && im.naturalWidth ? Promise.resolve() : new Promise((res, rej) => {
    im.addEventListener("load", () => res(), { once: true });
    im.addEventListener("error", () => rej(new Error(`flow-layer: frame missing ${im.src} (run clip_tools.mjs frames)`)), { once: true });
  }));
  const ready = Promise.all(Object.values(frames).flat().map((im) => loaded(im).then(() => im.decode().catch(() => {}))));
  function draw(t) {
    const c = inClip(clips, t);
    if (!c) { cv.style.opacity = "0"; return; }
    const im = frames[c.id][frameIndex(c, t, fps)], dy = c.dy || 0;
    if (dy) ctx.drawImage(im, 0, 0, im.naturalWidth, 2, 0, 0, size, dy);   // plain backdrop: stretch the top row into the gap
    ctx.drawImage(im, 0, dy, size, size);
    cv.style.opacity = String(clipOpacity(c, t, fadeIn, fadeOut));
  }
  return { canvas: cv, draw, ready, inClip: (t) => inClip(clips, t) };
}

// 9:16 from a square page: call before building the scene; returns the square stage to build into.
// After building, move the headline/number layers, captions and pill into `root` (they get positioned by CSS
// under .vert): see references/motion-graphics.md "Vertical". Open the page with ?vertical.
export function verticalStage(root, { top = 330, height = 1920 } = {}) {
  if (!new URLSearchParams(location.search).has("vertical")) return { vertical: false, stage: root, height: 1080 };
  document.documentElement.classList.add("vert");
  root.style.height = height + "px";
  const sq = document.createElement("div");
  sq.id = "sq"; Object.assign(sq.style, { position: "absolute", left: "0", top: top + "px", width: "1080px", height: "1080px" });
  root.appendChild(sq);
  return { vertical: true, stage: sq, height };
}
