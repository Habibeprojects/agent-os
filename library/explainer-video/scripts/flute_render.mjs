#!/usr/bin/env node
// Exports Flute scenes and assembles the silent film: slates, scenes with captions, clips, end card, CTA pill.
//   node flute_render.mjs film.json [--url http://127.0.0.1:5173] [--only s1,s2] [--reexport] [--draft]
// Run from the Flute app root with the dev server running. Job file shape: templates/film.example.json.
// Durations: a scene lasts as exported; a card lasts "ms", or its entry in voiceover/timing.json when "timing" is set.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { openCardRenderer } from "./cards.mjs";

const args = process.argv.slice(2);
const jobPath = args.find((a, i) => !a.startsWith("--") && !["--only", "--url"].includes(args[i - 1]));
if (!jobPath || !fs.existsSync(jobPath)) die(`Job file not found: ${jobPath}. Usage: node flute_render.mjs film.json [--only ids] [--reexport] [--draft]`);
const J = JSON.parse(fs.readFileSync(jobPath, "utf8"));
if (args.includes("--url")) J.url = args[args.indexOf("--url") + 1];
const only = args.includes("--only") ? args[args.indexOf("--only") + 1].split(",") : null;
const draft = args.includes("--draft");
const [W, H] = J.size || [1080, 1080], FPS = J.fps || 30;
const out = path.resolve(J.outDir || "out/film");
const final = path.resolve(J.output || "out/film.mp4");
const timing = J.timing && fs.existsSync(J.timing) ? Object.fromEntries(JSON.parse(fs.readFileSync(J.timing, "utf8")).scenes.map((s) => [s.id, s.durationMs])) : {};
const fade = (J.fadeMs ?? 250) / 1000;
const ENC = ["-c:v", "libx264", "-preset", draft ? "veryfast" : "slow", "-crf", draft ? "23" : "16", "-pix_fmt", "yuv420p", "-r", String(FPS), "-an"];
for (const b of ["ffmpeg", "ffprobe"]) if (spawnSync(b, ["-version"]).error) die(`${b} not found on PATH. Install: winget install Gyan.FFmpeg | brew install ffmpeg | sudo apt install ffmpeg`);
fs.mkdirSync(out, { recursive: true });

// 1. export scenes
const seq = J.sequence || die("film.sequence is empty.");
seq.forEach((s, i) => { if (!s.id) s.id = s.scene || `seg${i + 1}`; });
for (const s of seq.filter((s) => s.scene && (!only || only.includes(s.id)))) {
  const f = path.join(out, `${s.scene}.mp4`);
  if (fs.existsSync(f) && !args.includes("--reexport")) { console.log(`export ${s.scene}: reused (--reexport to redo)`); continue; }
  if (fs.existsSync(f)) fs.rmSync(f); // our own render output; Flute refuses to overwrite
  const url = `${(J.url || die("film.url missing (the running dev server, e.g. http://127.0.0.1:5173)")).replace(/\/$/, "")}/?flute-preview=1&flute-scene=${s.scene}`;
  console.log(`export ${s.scene} ...`);
  const relOut = path.relative(process.cwd(), f).split(path.sep).join("/");
  if (relOut.startsWith("..")) die(`outDir must be inside the app folder (Flute only writes project-relative paths): ${out}`);
  const r = spawnSync(`npx flute export --url "${url}" --output "${relOut}" --fps ${FPS} --width ${W} --height ${H} --json`, { shell: true, encoding: "utf8", maxBuffer: 1 << 26 });
  if (r.status !== 0 || !fs.existsSync(f)) die(`flute export failed for ${s.scene}: ${(r.stderr || r.stdout || "").trim().split("\n").slice(-5).join(" | ")}\nIs the dev server running at ${J.url}? Does src/flute/scenes/${s.scene}.scene.json exist (npx flute scenes --json)?`);
}

// 2. cards
const cards = await openCardRenderer(J.cardsTemplate && path.resolve(J.cardsTemplate));
const png = async (card, name) => cards.render(card, J.theme || {}, W, H, path.join(out, "cards", `${name}.png`));
const cta = J.cta?.text ? await png({ kind: "cta", text: J.cta.text }, "_cta") : null;

// 3. segments
const parts = [];
for (const [i, s] of seq.entries()) {
  const seg = path.join(out, `seg${String(i).padStart(2, "0")}-${s.id}.mp4`);
  const last = i === seq.length - 1;
  const withCta = cta && !(J.cta.skipCards && s.card) ? cta : null;
  if (s.card) {
    const ms = timing[s.id] ?? s.ms ?? die(`Card ${s.id} needs "ms" (or a timing entry).`);
    const d = ms / 1000, img = await png(s.card, s.id);
    const fo = Math.max(0, d - (last ? 0.6 : 0.3));
    const inputs = ["-loop", "1", "-t", d.toFixed(3), "-i", img, ...(withCta ? ["-loop", "1", "-t", d.toFixed(3), "-i", withCta] : [])];
    const base = `[0]fps=${FPS},format=rgba,scale=${W}:${H}`;
    const fc = withCta ? `${base}[b];[b][1]overlay=0:0,format=yuv420p,fade=t=in:st=0:d=0.4,fade=t=out:st=${fo}:d=${last ? 0.6 : 0.3}` : `${base},format=yuv420p,fade=t=in:st=0:d=0.4,fade=t=out:st=${fo}:d=${last ? 0.6 : 0.3}`;
    ff([...inputs, "-filter_complex", fc, ...ENC, seg]);
  } else if (s.scene || s.clip) {
    const src = s.scene ? path.join(out, `${s.scene}.mp4`) : path.resolve(s.clip);
    if (!fs.existsSync(src)) die(`Missing ${src} for ${s.id}.`);
    const d = +probe(src);
    const cap = s.caption ? await png({ kind: "caption", ...s.caption, withCta: !!withCta }, s.id) : null;
    const ins = ["-i", src, ...(cap ? ["-loop", "1", "-t", d.toFixed(3), "-i", cap] : []), ...(withCta ? ["-loop", "1", "-t", d.toFixed(3), "-i", withCta] : [])];
    let fc = `[0:v]fps=${FPS},scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2:color=${J.padColor || "black"},format=rgba[v0]`, cur = "v0", k = 1;
    if (cap) { fc += `;[${k}]format=rgba,fade=t=in:st=${fade}:d=0.5:alpha=1${last ? `,fade=t=out:st=${Math.max(0, d - 1)}:d=0.6:alpha=1` : ""}[c];[${cur}][c]overlay=0:0:shortest=1[v1]`; cur = "v1"; k++; }
    if (withCta) { fc += `;[${cur}][${k}]overlay=0:0:shortest=1[v2]`; cur = "v2"; }
    fc += `;[${cur}]format=yuv420p,fade=t=in:st=0:d=0.2${last ? `,fade=t=out:st=${Math.max(0, d - 0.6)}:d=0.6` : ""}[o]`;
    ff([...ins, "-filter_complex", fc, "-map", "[o]", ...ENC, seg]);
  } else die(`Sequence item ${s.id} needs one of: card, scene, clip.`);
  parts.push({ id: s.id, file: seg, dur: +probe(seg) });
}
await cards.close();

// 4. concat (identical encoding params, so stream copy)
const list = path.join(out, "concat.txt");
fs.writeFileSync(list, parts.map((p) => `file '${p.file.replace(/\\/g, "/").replace(/'/g, "'\\''")}'`).join("\n"));
if (path.resolve(final) === path.resolve(J.sourceVideo || "")) die("Refusing to overwrite the source video.");
ff(["-f", "concat", "-safe", "0", "-i", list, "-c", "copy", "-movflags", "+faststart", final]);
let t = 0; const rows = parts.map((p) => { const r = { id: p.id, start: t.toFixed(3), length: p.dur.toFixed(3) }; t += p.dur; return r; });
console.table(rows);
fs.writeFileSync(path.join(out, "film-timing.json"), JSON.stringify({ total: +t.toFixed(3), segments: rows.map((r) => ({ id: r.id, start: +r.start, length: +r.length })) }, null, 2));
console.log(`Silent film: ${final} (${t.toFixed(2)} s, ${W}x${H} @ ${FPS} fps${draft ? ", DRAFT quality" : ""}). Segment starts: ${path.join(out, "film-timing.json")}`);

function ff(a) { const r = spawnSync("ffmpeg", ["-v", "error", "-y", ...a], { encoding: "utf8", maxBuffer: 1 << 26 }); if (r.status !== 0) die(`ffmpeg failed: ${(r.stderr || "").trim().split("\n").slice(-4).join(" | ")}`); }
function probe(f) { return spawnSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], { encoding: "utf8" }).stdout.trim(); }
function die(m) { console.error("flute_render: " + m); process.exit(1); }
