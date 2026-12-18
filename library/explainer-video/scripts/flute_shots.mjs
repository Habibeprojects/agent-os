#!/usr/bin/env node
// Writes Flute scene recipes (src/flute/scenes/<id>.scene.json + <id>.tsx) from a compact shots file.
//   node flute_shots.mjs shots.json [--timing voiceover/timing.json]
// Run from the Flute app root. Shots file shape: templates/shots.example.json (strict keys, values are yours).
// A camera "aim" is [pageX, pageY, zoom, liftZ?]: the page point placed at frame centre, apparent zoom (1 = page fills
// its natural size at the focal plane), and an optional z for surfaces lifted off the page. Focus follows the aim.
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const file = args.find((a) => !a.startsWith("--") && args[args.indexOf(a) - 1] !== "--timing");
if (!file || !fs.existsSync(file)) die(`Shots file not found: ${file}. Usage: node flute_shots.mjs shots.json [--timing voiceover/timing.json]`);
if (!fs.existsSync("src/flute") && !fs.existsSync(".flute")) die(`Run from the Flute app root (no src/flute or .flute here: ${process.cwd()}). Set it up with "npx flute init" first.`);
const S = JSON.parse(fs.readFileSync(file, "utf8"));
const timingFile = args.includes("--timing") ? args[args.indexOf("--timing") + 1] : S.timing;
const timing = timingFile && fs.existsSync(timingFile) ? JSON.parse(fs.readFileSync(timingFile, "utf8")) : null;
if (timingFile && !timing) die(`Timing file not found: ${timingFile}. Build the voice first (vo_mix.mjs, flow mode) or drop --timing.`);

const P = S.perspective ?? 1400, PW = S.page?.w ?? die("shots.page.w missing"), PH = S.page?.h ?? die("shots.page.h missing");
const W = S.frame?.w ?? 1080, H = S.frame?.h ?? 1080;
const SURF = S.surfaces || [];
const dir = S.scenesDir || "src/flute/scenes";
fs.mkdirSync(dir, { recursive: true });
if (S.clean !== false) for (const f of fs.readdirSync(dir)) if (/\.(scene\.json|tsx)$/.test(f)) fs.rmSync(path.join(dir, f));

const d2r = Math.PI / 180;
// Flute order: world = T(-camera) * Rx * Ry * Rz * local. Rotate the aim point, then centre it.
function rot(r, [x, y, z]) {
  const [a, b, c] = [r[0] * d2r, r[1] * d2r, r[2] * d2r];
  const [x1, y1, z1] = [x * Math.cos(c) - y * Math.sin(c), x * Math.sin(c) + y * Math.cos(c), z];
  const [x2, y2, z2] = [x1 * Math.cos(b) + z1 * Math.sin(b), y1, -x1 * Math.sin(b) + z1 * Math.cos(b)];
  return [x2, y2 * Math.cos(a) - z2 * Math.sin(a), y2 * Math.sin(a) + z2 * Math.cos(a)];
}
function look(r, [px, py, zoom = 1, pz = 0]) { const q = rot(r, [px - PW / 2, py - PH / 2, pz]); return { x: q[0], y: q[1], z: q[2] - (P - P / zoom), fd: P / zoom }; }
const kf = (pairs, e) => pairs.map(([timeMs, value]) => ({ timeMs: Math.round(timeMs), value, easing: e }));
const track = (kind, property, pairs, e, id) => ({ target: id ? { kind, id } : { kind }, property, keyframes: kf(pairs, e) });

const durations = {};
if (timing?.scenes) for (const s of timing.scenes) durations[s.id] = s.durationMs;
let written = 0;
for (const sh of S.shots || []) {
  if (!sh.id) die("Every shot needs an id.");
  const realMs = durations[sh.id] ?? sh.ms ?? die(`Shot ${sh.id}: no "ms" and no timing entry for it in ${timingFile || "(no timing file)"}.`);
  // Flute plays a clip for durationMs / speed (default speed 0.5). Keyframes live in motion time, so scale by speed
  // to keep the exported clip exactly realMs long.
  const speed = sh.speed ?? S.speed ?? 1;
  const ms = realMs * speed;
  if (realMs > 120000) die(`Shot ${sh.id} is ${realMs} ms; Flute exports at most 120 s per clip. Split it into shorter shots.`);
  const e = sh.ease || S.ease || "cinematic";
  if (![e, sh.animateEase || "cinematic"].every((x) => ["linear", "easeInOut", "cinematic"].includes(x))) die(`Shot ${sh.id}: easing must be linear, easeInOut or cinematic.`);
  const r0 = sh.angle || [0, 0, 0], r1 = sh.angleTo || r0;
  const a = look(r0, sh.from), b = look(r1, sh.to || sh.from);
  const [t0, t1] = (sh.move || [0, 1]).map((f) => f * ms);
  const fStop = sh.fStop ?? 4.5;
  const tracks = [];
  for (const k of ["x", "y", "z"]) if (a[k] !== b[k]) tracks.push(track("camera", k, [[t0, a[k]], [t1, b[k]]], e));
  ["rotateX", "rotateY", "rotateZ"].forEach((k, i) => { if (r0[i] !== r1[i]) tracks.push(track("camera", k, [[t0, r0[i]], [t1, r1[i]]], e)); });
  if (a.fd !== b.fd) tracks.push(track("focus", "distance", [[t0, a.fd], [t1, b.fd]], e));
  if (sh.fStopTo != null) tracks.push(track("focus", "fStop", [[t0, fStop], [t1, sh.fStopTo]], e));
  for (const [id, props] of Object.entries(sh.animate || {})) {
    if (!SURF.includes(id) && id !== "page") die(`Shot ${sh.id}: animates "${id}", which is not in shots.surfaces (${SURF.join(", ")}).`);
    for (const [prop, pairs] of Object.entries(props)) tracks.push(track("surface", prop, pairs.map(([f, v]) => [pairs.every(([x]) => x <= 1) ? f * ms : f * speed, v]), sh.animateEase || "cinematic", id));
  }
  const node = (id, parentId) => ({ id, ...(parentId ? { parentId } : {}), transform: { x: 0, y: 0, z: 0, rotateX: 0, rotateY: 0, rotateZ: 0, scale: 1, ...(sh.nodes?.[id] || {}) } });
  const recipe = { version: 1, id: sh.id, title: sh.title || sh.id, definition: { scene: { version: 3,
    camera: { x: a.x, y: a.y, z: a.z, perspective: P, rotateX: r0[0], rotateY: r0[1], rotateZ: r0[2] },
    focus: { distance: a.fd, fStop, focalLength: sh.focalLength ?? 90, maxBlur: sh.maxBlur ?? 6 },
    nodes: [node("page"), ...SURF.map((id) => node(id, "page"))] },
    motion: { durationMs: Math.round(ms), speed, tracks }, width: W, height: H } };
  fs.writeFileSync(path.join(dir, `${sh.id}.scene.json`), JSON.stringify(recipe, null, 1));
  const comp = sh.component || S.component || die("shots.component missing (the page component every scene films, e.g. ../shared/FilmPage).");
  const name = path.basename(comp);
  fs.writeFileSync(path.join(dir, `${sh.id}.tsx`), `import { ${name} } from "${comp}";\nexport default function S() { return <${name} />; }\n`);
  written++;
  console.log(`${sh.id.padEnd(16)} ${String(Math.round(realMs)).padStart(6)} ms on screen (speed ${speed})${durations[sh.id] ? " - from voice timing" : ""}`);
}
console.log(`Wrote ${written} scene recipe(s) to ${dir}. Next: check frames with flute_sheet.mjs, then export with flute_render.mjs.`);
function die(m) { console.error("flute_shots: " + m); process.exit(1); }
