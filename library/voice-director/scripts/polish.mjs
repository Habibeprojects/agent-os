#!/usr/bin/env node
// Finishing chain for voice files: 48 kHz, rumble cut, gentle de-ess and compression, two-pass loudness to a platform target.
//   node polish.mjs <in.wav|dir> <outDir> [--target linkedin|youtube|podcast|-16] [--chain light|none] [--room]
//                   [--join final.wav [--gap 0.45]]   (joins the polished files in name order: name them 01_..., 02_...)
// Targets (integrated LUFS / true peak): linkedin -14/-1 (no published spec), youtube -14/-1, podcast -16/-1.
// --room adds a very low room-tone bed (-62 dBFS brown noise) so silences don't sound digitally dead.
// Never overwrites inputs: outputs go to outDir with the same names. For a video mix, the explainer-video skill's
// vo_mix.mjs does its own loudness: use --chain light with --target -16 only if the voice goes there afterwards.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const flag = (n, d) => { const i = args.indexOf(n); return i > -1 ? args[i + 1] : d; };
const [input, outDir] = args.filter((a, i) => !a.startsWith("--") && !["--target", "--chain", "--join", "--gap"].includes(args[i - 1]));
if (!input || !outDir) die("Usage: polish.mjs <in.wav|dir> <outDir> [--target linkedin|youtube|podcast|-16] [--chain light|none] [--room]");
const T = { linkedin: [-14, -1], youtube: [-14, -1], podcast: [-16, -1] };
const tgt = flag("--target", "linkedin");
const [I, TP] = T[tgt] || (isFinite(+tgt) ? [+tgt, -1] : die(`Unknown target "${tgt}" (linkedin, youtube, podcast or a LUFS number like -16).`));
const CHAIN = {
  light: "highpass=f=70,deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=0.125:ratio=2.5:attack=15:release=180:makeup=1,alimiter=limit=0.89",
  none: "anull",
}[flag("--chain", "light")] || die('--chain must be "light" or "none".');
if (spawnSync("ffmpeg", ["-version"]).status !== 0) die("ffmpeg not found on PATH (winget install Gyan.FFmpeg).");

const files = fs.statSync(input).isDirectory() ? fs.readdirSync(input).filter((f) => /\.(wav|mp3|flac)$/i.test(f)).map((f) => path.join(input, f)) : [input];
fs.mkdirSync(outDir, { recursive: true });
const done = [];
for (const f of files) {
  const out = path.join(outDir, path.basename(f).replace(/\.(mp3|flac)$/i, ".wav"));
  if (path.resolve(out) === path.resolve(f)) die(`Refusing to overwrite the input ${f}: choose another outDir.`);
  const pre = `aresample=48000,${CHAIN}`;
  // pass 1: measure
  const m = spawnSync("ffmpeg", ["-hide_banner", "-i", f, "-af", `${pre},loudnorm=I=${I}:TP=${TP}:LRA=11:print_format=json`, "-f", "null", "-"], { encoding: "utf8" });
  const j = JSON.parse((m.stderr.match(/\{[\s\S]*?\}/g) || []).pop() || "{}");
  if (!j.input_i) die(`Could not measure ${f}: ${m.stderr.slice(-300)}`);
  const ln = `loudnorm=I=${I}:TP=${TP}:LRA=11:measured_I=${j.input_i}:measured_TP=${j.input_tp}:measured_LRA=${j.input_lra}:measured_thresh=${j.input_thresh}:offset=${j.target_offset}:linear=true`;
  const room = args.includes("--room");
  const fc = room
    ? ["-filter_complex", `[0:a]${pre},${ln}[v];anoisesrc=color=brown:amplitude=0.0008:sample_rate=48000[n];[v][n]amix=inputs=2:duration=first:normalize=0,aresample=48000[o]`, "-map", "[o]"]
    : ["-af", `${pre},${ln},aresample=48000`];
  const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-i", f, ...fc, "-ac", "1", "-c:a", "pcm_s24le", out], { encoding: "utf8" });
  if (r.status !== 0) die(`ffmpeg failed on ${f}: ${r.stderr.slice(-300)}`);
  console.log(`${path.basename(out)}: ${j.input_i} LUFS -> ${I} LUFS (${tgt}${room ? ", room tone" : ""})`);
  done.push(out);
}
// --join out.wav [--gap 0.45]: the polished files in name order (name them 01_, 02_ ...) with a pause between, re-levelled
const joinTo = flag("--join");
if (joinTo) {
  const gap = +flag("--gap", 0.45);
  const list = done.sort();
  const inputs = list.flatMap((f) => ["-i", f]);
  const fc = list.map((_, i) => `[${i}:a]apad=pad_dur=${i < list.length - 1 ? gap : 0}[p${i}]`).join(";") + ";" + list.map((_, i) => `[p${i}]`).join("") + `concat=n=${list.length}:v=0:a=1[c]`;
  const tmp = path.resolve(joinTo).replace(/\.wav$/i, "") + ".tmp.wav";
  let r = spawnSync("ffmpeg", ["-v", "error", "-y", ...inputs, "-filter_complex", fc, "-map", "[c]", "-c:a", "pcm_s24le", tmp], { encoding: "utf8" });
  if (r.status !== 0) die(`join failed: ${r.stderr.slice(-300)}`);
  const m2 = spawnSync("ffmpeg", ["-hide_banner", "-i", tmp, "-af", `loudnorm=I=${I}:TP=${TP}:LRA=11:print_format=json`, "-f", "null", "-"], { encoding: "utf8" });
  const k = JSON.parse((m2.stderr.match(/\{[\s\S]*?\}/g) || []).pop() || "{}");
  r = spawnSync("ffmpeg", ["-v", "error", "-y", "-i", tmp, "-af", `loudnorm=I=${I}:TP=${TP}:LRA=11:measured_I=${k.input_i}:measured_TP=${k.input_tp}:measured_LRA=${k.input_lra}:measured_thresh=${k.input_thresh}:offset=${k.target_offset}:linear=true,aresample=48000`, "-c:a", "pcm_s24le", path.resolve(joinTo)], { encoding: "utf8" });
  fs.rmSync(tmp, { force: true });
  if (r.status !== 0) die(`join levelling failed: ${r.stderr.slice(-300)}`);
  console.log(`Joined ${list.length} files with ${gap} s gaps -> ${path.resolve(joinTo)}`);
}
function die(m) { console.error("polish: " + m); process.exit(1); }
