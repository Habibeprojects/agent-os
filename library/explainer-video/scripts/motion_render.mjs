#!/usr/bin/env node
// Frame-accurate capture of a motion-graphics page (GSAP or any code) into an MP4.
// The page must expose:  window.__MOTION__ = { duration: <seconds>, width, height, ready: Promise, seek(t): void|Promise,
//   timingPath (printed, so a wrong timing is caught), cues (sound list, optional), clips ([{id,t0,t1}] Flow clip windows, optional) }
// seek(t) must put every element in its state at time t (GSAP: tl.seek(t, false)); no real-time animation (CSS
// transitions/animations, setTimeout) may affect the picture, or frames will differ between renders.
//   node motion_render.mjs --url http://127.0.0.1:5173 --out out/film.mp4 [--fps 30] [--from 0] [--to 12.5] [--crf 16]
//   node motion_render.mjs --url ... --stills 0.5,4.8,12 --out out/stills        (PNG stills + one contact sheet)
//   node motion_render.mjs --url ... --cues ../timeline.json [--sfx-dir dir]      (writes the page's window.__MOTION__.cues
//        into the timeline's "sfx" list as <sfx-dir>/<name>.mp3; default dir: this skill's assets/sfx; combinable with --out)
// Run from the project root (Playwright resolves from its node_modules); use with_dev_server.mjs for the server.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const args = process.argv.slice(2);
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const url = opt("--url") || die("--url is required (the running page).");
const cuesTo = opt("--cues");
const out = opt("--out") ? path.resolve(opt("--out")) : cuesTo ? null : die("--out is required (or --cues alone).");
const fps = +opt("--fps", 30), crf = opt("--crf", "16");
const stills = opt("--stills");
let chromium;
try { ({ chromium } = createRequire(path.join(process.cwd(), "package.json"))("playwright")); }
catch { die(`Playwright not found from ${process.cwd()}. Run from the project root after: npm i -D playwright && npx playwright install chromium`); }

const browser = await chromium.launch();
const page0 = await browser.newPage({ viewport: { width: 1200, height: 1200 }, deviceScaleFactor: 1 });
const errors = [];
page0.on("pageerror", (e) => errors.push(e.message));
page0.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
await page0.goto(url, { waitUntil: "load" }).catch((e) => die(`Cannot open ${url}: ${e.message}`));
await page0.waitForFunction(() => window.__MOTION__ && typeof window.__MOTION__.seek === "function", undefined, { timeout: 20000 })
  .catch(() => die(`The page never exposed window.__MOTION__ with seek(). Page errors: ${errors.join(" | ") || "none"}`));
const meta = await page0.evaluate(async () => { await window.__MOTION__.ready; await document.fonts.ready; const m = window.__MOTION__; return { d: m.duration, w: m.width || 1080, h: m.height || 1080, cues: m.cues || null, timing: m.timingPath || null, clips: Array.isArray(m.clips) ? m.clips.map((c) => ({ id: c.id, t0: c.t0, t1: c.t1 })) : null }; });
if (meta.clips?.length) console.log(`Clip windows (put stills just inside each edge): ${meta.clips.map((c) => `${c.id} ${c.t0.toFixed(2)}-${c.t1.toFixed(2)} s`).join(", ")}`);
if (!meta.timing) console.log("WARNING: the page does not report its timing (window.__MOTION__.timingPath): cannot confirm it uses voiceover/timing.json.");
if (meta.timing) console.log(/\/src\/timing\.json$/.test(meta.timing)
  ? `WARNING: using the starter's EXAMPLE timing (${meta.timing}). Run vo_mix.mjs on the timeline first so <project>/voiceover/timing.json exists.`
  : `Timing: ${meta.timing} (${meta.d.toFixed(2)} s)`);
if (cuesTo) {
  if (!Array.isArray(meta.cues)) die("The page has no window.__MOTION__.cues array (the motion-starter engine provides one).");
  const tlFile = path.resolve(cuesTo);
  if (!fs.existsSync(tlFile)) die(`Timeline not found: ${tlFile}`);
  const sfxDir = path.resolve(opt("--sfx-dir", path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "assets", "sfx")));
  const have = fs.existsSync(sfxDir) ? fs.readdirSync(sfxDir).filter((f) => f.endsWith(".mp3")).map((f) => f.slice(0, -4)) : [];
  const missing = [...new Set(meta.cues.map((c) => c.name))].filter((n) => !have.includes(n));
  if (missing.length) die(`Cue sounds missing in ${sfxDir}: ${missing.join(", ")} (it has: ${have.join(", ") || "nothing"}).`);
  const T = JSON.parse(fs.readFileSync(tlFile, "utf8"));
  const r = path.relative(path.dirname(tlFile), sfxDir);   // relative when near the project, absolute otherwise (survives moves)
  const relDir = (r.startsWith(`..${path.sep}..${path.sep}..`) || path.isAbsolute(r) ? sfxDir : r).split(path.sep).join("/");
  T.sfx = meta.cues.filter((c) => c.at >= 0 && c.at < meta.d).map((c) => ({ file: `${relDir}/${c.name}.mp3`, at: c.at, volume: c.volume }));
  fs.writeFileSync(tlFile, JSON.stringify(T, null, 2));
  console.log(`Cues: ${T.sfx.length} sound effects written to ${tlFile}`);
  if (!opt("--sfx-dir")) console.log("Note: the bundled effects were made on an ElevenLabs free plan (non-commercial). For a business post pass --sfx-dir with licensed sounds of the same names, or remove \"sfx\" from the timeline.");
  if (!out) { await browser.close(); process.exit(0); }
}
await page0.setViewportSize({ width: meta.w, height: meta.h });
const page = page0;
// only a real Promise from seek() is awaited: a page that returns its GSAP timeline (a thenable that settles only when
// the timeline completes, never while paused) hung the render forever (22 Oct 2026)
const shot = async (t, type = "jpeg") => { await page.evaluate((x) => { const r = window.__MOTION__.seek(x); return r instanceof Promise ? r : undefined; }, t); await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))); return page.screenshot({ type, quality: type === "jpeg" ? 95 : undefined, clip: { x: 0, y: 0, width: meta.w, height: meta.h } }); };

if (stills) {
  fs.mkdirSync(out, { recursive: true });
  const files = [];
  // readability floor (a house rule): visible text under --min-text px (default 34) is listed per still
  const minText = +opt("--min-text", 34), small = [];
  for (const s of stills.split(",")) {
    const t = Math.min(+s, meta.d - 1 / fps); const f = path.join(out, `still-${t.toFixed(2)}.png`); fs.writeFileSync(f, await shot(t, "png")); files.push(f);
    const tiny = await page.evaluate((min) => {
      const res = [];
      for (const el of document.querySelectorAll("body *")) {
        const own = [...el.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).map((n) => n.textContent.trim()).join(" ");
        if (!own) continue;
        const cs = getComputedStyle(el), r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1 || cs.visibility === "hidden") continue;
        let o = 1; for (let e = el; e; e = e.parentElement) o *= +getComputedStyle(e).opacity;
        const sc = r.height / (el.offsetHeight || r.height);   // transforms (scale) shrink text too
        const px = parseFloat(cs.fontSize) * (isFinite(sc) && sc > 0 ? sc : 1);
        // 0.5 px slack: offsetHeight is rounded, so a 2-line 34 px block can measure 33.8
        if (o > 0.5 && px < min - 0.5) res.push(`${Math.round(px)}px "${own.slice(0, 40)}"`);
      }
      return res;
    }, minText);
    if (tiny.length) small.push(`  ${t.toFixed(2)} s: ${tiny.slice(0, 8).join(" · ")}${tiny.length > 8 ? ` (+${tiny.length - 8})` : ""}`);
  }
  if (small.length) console.log(`TEXT UNDER ${minText}px (unreadable on a phone; fix or pass --min-text on purpose):\n${small.join("\n")}`);
  else console.log(`Text floor: every visible text in these stills is at least ${minText}px.`);
  const cols = Math.min(files.length, 4), tile = 360, tileH = Math.round(tile * meta.h / meta.w);   // tall (9:16) stills get tall rows
  const sheet = path.join(out, "stills-sheet.png");
  if (files.length === 1) fs.copyFileSync(files[0], sheet);
  else spawnSync("ffmpeg", ["-v", "error", "-y", ...files.flatMap((f) => ["-i", f]), "-filter_complex",
    `${files.map((_, i) => `[${i}]scale=${tile}:-1[a${i}]`).join(";")};${files.map((_, i) => `[a${i}]`).join("")}xstack=inputs=${files.length}:layout=${files.map((_, i) => `${(i % cols) * tile}_${Math.floor(i / cols) * tileH}`).join("|")}:fill=black`, sheet]);
  await browser.close();
  console.log(`Stills: ${files.length} PNGs + ${sheet}${errors.length ? `\nPage errors: ${errors.slice(0, 5).join(" | ")}` : ""}`);
  process.exit(0);
}

const from = +opt("--from", 0), to = Math.min(+opt("--to", meta.d), meta.d);
const n = Math.round((to - from) * fps);
if (n <= 0) die(`Nothing to render: from ${from} to ${to} (duration ${meta.d}).`);
fs.mkdirSync(path.dirname(out), { recursive: true });
const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "mjpeg", "-i", "-",
  // JPEG frames are full range; without the scale they stay yuvj420p/pc, which LinkedIn's re-encode shifts (21 Oct)
  "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709", "-c:v", "libx264", "-preset", "slow", "-crf", crf,
  "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
  "-r", String(fps), "-movflags", "+faststart", "-an", out], { stdio: ["pipe", "inherit", "inherit"] });
const t0 = Date.now();
for (let i = 0; i < n; i++) {
  const buf = await shot(from + i / fps);
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
  if (i % (fps * 5) === 0) process.stdout.write(`\r${(from + i / fps).toFixed(1)} / ${to.toFixed(1)} s`);
}
ff.stdin.end();
await new Promise((r) => ff.on("close", r));
await browser.close();
console.log(`\rRendered ${n} frames (${(to - from).toFixed(2)} s at ${fps} fps) in ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${out}${errors.length ? `\nPage errors: ${errors.slice(0, 5).join(" | ")}` : ""}`);
function die(m) { console.error("motion_render: " + m); process.exit(1); }
