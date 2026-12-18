#!/usr/bin/env node
// Tools for Google Flow video clips (downloaded from flow.google.com): look at them, time their actions, hand them to a film.
//   node clip_tools.mjs probe <clip.mp4>
//   node clip_tools.mjs sheet <clip.mp4> [--fps 6] [--aspect 1:1] [--size 240] [--cols 8] [--from 0 --to 4] [--out sheet.png] [--words words.json]
//        contact sheet + a legend "tile k = t s": read action times (landings, hits) off it for sound cues and timing;
//        --words also writes <sheet>_words.md: the words spoken while each tile is on screen (reference reading)
//   node clip_tools.mjs frames <clip.mp4> <outDir> [--aspect 1:1] [--size 1080] [--q 3]
//        cropped JPEG sequence 001.jpg... + manifest.json {fps, n, width, height} for a motion page's clip layer
//   node clip_tools.mjs lastframe <clip.mp4> <out.png>
//        the clip's final frame: use it as the FIRST FRAME of the next clip so characters stay the same
// --aspect crops the centre of the clip to that shape (1:1 from 16:9 keeps the middle); --x <px> moves the crop.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const [cmd, ...rest] = process.argv.slice(2);
const flags = {}, pos = [];
for (let i = 0; i < rest.length; i++) rest[i].startsWith("--") ? (flags[rest[i].slice(2)] = rest[i + 1], i++) : pos.push(rest[i]);
const die = (m) => { console.error("clip_tools: " + m); process.exit(1); };
const run = (bin, args) => { const r = spawnSync(bin, args, { encoding: "utf8", maxBuffer: 1 << 26 }); if (r.error) die(`${bin} not found on PATH (install ffmpeg: winget install Gyan.FFmpeg / brew install ffmpeg)`); if (r.status !== 0) die(`${bin} failed: ${(r.stderr || "").trim().split("\n").slice(-3).join(" | ")}`); return r.stdout; };
const need = (f) => { if (!f) die(`Usage: see the header of ${path.basename(process.argv[1])}`); if (!fs.existsSync(f)) die(`File not found: ${f}. In that folder: ${ls(path.dirname(path.resolve(f)))}`); return f; };
const ls = (d) => { try { return fs.readdirSync(d).slice(0, 12).join(", ") || "(empty)"; } catch { return "(folder missing)"; } };

function probe(f) {
  const j = JSON.parse(run("ffprobe", ["-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", f]));
  const v = j.streams.find((s) => s.codec_type === "video") || die(`${f} has no video stream`);
  const [a, b] = v.r_frame_rate.split("/").map(Number);
  return { width: v.width, height: v.height, fps: +(a / (b || 1)).toFixed(3), duration: +(+j.format.duration).toFixed(3), audio: j.streams.some((s) => s.codec_type === "audio") };
}
// centre crop to a target aspect ("1:1", "9:16", "16:9"); --x overrides the left edge in source pixels
function cropFilter(info, aspect, x) {
  if (!aspect) return null;
  const [aw, ah] = aspect.split(":").map(Number); if (!aw || !ah) die(`--aspect must look like 1:1, 9:16 or 16:9 (got ${aspect})`);
  const r = aw / ah; let w = info.width, h = info.height;
  if (w / h > r) w = Math.round(h * r); else h = Math.round(w / r);
  w -= w % 2; h -= h % 2;
  const left = x != null ? Math.max(0, Math.min(info.width - w, +x)) : Math.round((info.width - w) / 2);
  return `crop=${w}:${h}:${left}:${Math.round((info.height - h) / 2)}`;
}

// words from word_times.py ({line: [{w,s,e}]}), WhisperX-like JSON ({segments:[{words:[{word,start,end}]}]} or
// {words:[...]}) or a plain list; returns [{w, s, e}] sorted by start
function flattenWords(j) {
  const one = (x) => ({ w: String(x.w ?? x.word ?? x.text ?? "").trim(), s: +(x.s ?? x.start), e: +(x.e ?? x.end ?? x.s ?? x.start) });
  let list = [];
  if (Array.isArray(j)) list = j;
  else if (Array.isArray(j.segments)) list = j.segments.flatMap((s) => s.words || []);
  else if (Array.isArray(j.words)) list = j.words;
  else list = Object.values(j).filter(Array.isArray).flat();
  return list.map(one).filter((w) => w.w && Number.isFinite(w.s)).sort((a, b) => a.s - b.s);
}

if (cmd === "probe") { console.log(JSON.stringify(probe(need(pos[0])), null, 1)); }
else if (cmd === "sheet") {
  const f = need(pos[0]), info = probe(f), fps = +(flags.fps || 6), size = +(flags.size || 240), cols = +(flags.cols || 8);
  const from = +(flags.from || 0), to = Math.min(info.duration, +(flags.to || info.duration)), n = Math.ceil((to - from) * fps), rows = Math.ceil(n / cols);
  const out = flags.out || f.replace(/\.[^.]+$/, `_sheet_${fps}fps.png`);
  const vf = [`fps=${fps}`, cropFilter(info, flags.aspect, flags.x), `scale=${size}:-2`, `tile=${cols}x${rows}`].filter(Boolean).join(",");
  run("ffmpeg", ["-v", "error", "-y", "-ss", String(from), "-t", String(to - from), "-i", f, "-vf", vf, "-frames:v", "1", out]);
  console.log(`Sheet: ${out}  (${n} tiles, ${cols} per row, read left to right)`);
  console.log(`Tile k shows t = ${from ? from + " + " : ""}k / ${fps} s (k from 0). Rows start at: ` + Array.from({ length: rows }, (_, r) => `${(from + (r * cols) / fps).toFixed(2)} s`).join(", "));
  if (flags.words) {
    // word-labelled legend: which words are spoken while each tile is on screen (read pictures and words together)
    const words = flattenWords(JSON.parse(fs.readFileSync(need(flags.words), "utf8")));
    if (!words.length) die(`${flags.words}: no words found (expects word_times.py output, [{word,start,end}] or {segments:[{words}]})`);
    const rowsMd = ["| tile | t (s) | words spoken |", "|---|---|---|"];
    for (let k = 0; k < n; k++) {
      const a = from + k / fps, b = a + 1 / fps;
      const said = words.filter((w) => w.s < b && w.e > a).map((w) => w.w).join(" ");
      rowsMd.push(`| ${k} | ${a.toFixed(2)} | ${said} |`);
    }
    const legend = out.replace(/\.png$/i, "") + "_words.md";
    fs.writeFileSync(legend, rowsMd.join("\n") + "\n");
    console.log(`Words legend: ${legend} (${words.length} words)`);
  }
} else if (cmd === "frames") {
  const f = need(pos[0]), outDir = pos[1] || die("frames needs an output folder: frames <clip.mp4> <outDir>"), info = probe(f);
  fs.mkdirSync(outDir, { recursive: true });
  const old = fs.readdirSync(outDir).filter((x) => /^\d{3}\.jpg$/.test(x));
  if (old.length) die(`${outDir} already has ${old.length} frames: choose an empty folder (frames are never overwritten).`);
  // a clip already used by another film (same bytes) is a rerun for anyone who saw that film: say so, or pass --reuse
  const md5 = (p) => createHash("md5").update(fs.readFileSync(p)).digest("hex"), mine = md5(f);
  const projects = path.resolve(path.dirname(f), "..", "..", "..", "..");   // <films>/<project>/assets/flow/video/<clip>
  const twins = [];
  for (const proj of fs.existsSync(projects) ? fs.readdirSync(projects) : []) {
    const dir = path.join(projects, proj, "assets", "flow", "video");
    if (!fs.existsSync(dir) || path.resolve(dir) === path.resolve(path.dirname(f))) continue;
    for (const v of fs.readdirSync(dir).filter((x) => /\.mp4$/i.test(x))) { const p = path.join(dir, v); if (fs.statSync(p).size === fs.statSync(f).size && md5(p) === mine) twins.push(path.relative(projects, p)); }
  }
  if (twins.length && !flags.reuse) die(`${path.basename(f)} is the same file as ${twins.join(", ")}: a rerun of another film. Make a new clip, or pass --reuse true and say so in the delivery.`);
  const size = +(flags.size || 1080), crop = cropFilter(info, flags.aspect || "1:1", flags.x);
  run("ffmpeg", ["-v", "error", "-i", f, "-an", "-vf", [crop, `scale=${size}:-2`].join(","), "-q:v", String(flags.q || 3), path.join(outDir, "%03d.jpg")]);
  const n = fs.readdirSync(outDir).filter((x) => /^\d{3}\.jpg$/.test(x)).length;
  const first = probe(path.join(outDir, "001.jpg"));
  fs.writeFileSync(path.join(outDir, "manifest.json"), JSON.stringify({ src: path.basename(f), fps: info.fps, n, width: first.width, height: first.height, duration: info.duration }, null, 1));
  console.log(`Frames: ${n} x ${first.width}x${first.height} at ${info.fps} fps -> ${outDir} (manifest.json written)`);
} else if (cmd === "lastframe") {
  const f = need(pos[0]), out = pos[1] || die("lastframe needs an output image: lastframe <clip.mp4> <out.png>");
  run("ffmpeg", ["-v", "error", "-y", "-sseof", "-0.1", "-i", f, "-update", "1", "-frames:v", "1", out]);
  console.log(`Last frame: ${out} (use it as --first for the next clip)`);
} else die(`Unknown command "${cmd || ""}". Commands: probe, sheet, frames, lastframe.`);
