#!/usr/bin/env node
// Joins voiced segments (Flute films voiced with vo_mix, app-demo-video recordings, any MP4) and chapter cards into
// one long video: same size/fps, captions merged, chapters embedded + YouTube list, one loudness pass, optional
// music bed and persistent CTA pill.
//   node stitch.mjs stitch.json [--draft]
// Job file shape: templates/stitch.example.json.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { openCardRenderer } from "./cards.mjs";

const args = process.argv.slice(2);
const jobPath = args.find((a) => !a.startsWith("--"));
if (!jobPath || !fs.existsSync(jobPath)) die(`Job file not found: ${jobPath}. Usage: node stitch.mjs stitch.json [--draft]`);
const J = JSON.parse(fs.readFileSync(jobPath, "utf8"));
const base = path.dirname(path.resolve(jobPath)), rel = (p) => path.resolve(base, p);
const [W, H] = J.size || [1920, 1080], FPS = J.fps || 30, draft = args.includes("--draft");
const out = rel(J.outDir || "out/stitch"), final = rel(J.output || "out/final.mp4");
const caps = J.captions || "soft"; // soft | burn | sidecar | none
const ENC = ["-c:v", "libx264", "-preset", draft ? "veryfast" : "slow", "-crf", draft ? "23" : "17", "-pix_fmt", "yuv420p", "-r", String(FPS)];
const AENC = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"];
for (const b of ["ffmpeg", "ffprobe"]) if (spawnSync(b, ["-version"]).error) die(`${b} not found on PATH. Install: winget install Gyan.FFmpeg | brew install ffmpeg | sudo apt install ffmpeg`);
for (const s of J.segments || die("stitch.segments is empty.")) if (s.video && same(rel(s.video), final)) die(`Output ${final} is also an input. Use a new output name.`);
fs.mkdirSync(out, { recursive: true });

const needCards = J.segments.some((s) => s.card) || J.cta?.text;
const cards = needCards ? await openCardRenderer(J.cardsTemplate && rel(J.cardsTemplate)) : null;
const cta = J.cta?.text ? await cards.render({ kind: "cta", text: J.cta.text }, J.theme || {}, W, H, path.join(out, "cards", "_cta.png")) : null;

const parts = []; let t = 0;
for (const [i, s] of J.segments.entries()) {
  const id = s.id || `seg${i + 1}`, seg = path.join(out, `${String(i).padStart(2, "0")}-${id}.mkv`);
  let d, srtText = "";
  if (s.card) {
    d = (s.ms ?? die(`Card ${id} needs "ms".`)) / 1000;
    const img = await cards.render(s.card, J.theme || {}, W, H, path.join(out, "cards", `${id}.png`));
    const audio = s.audio ? ["-i", rel(s.audio)] : ["-f", "lavfi", "-t", d.toFixed(3), "-i", "anullsrc=r=48000:cl=stereo"];
    const ctaIn = cta && !J.cta.skipCards ? ["-loop", "1", "-t", d.toFixed(3), "-i", cta] : [];
    const fo = Math.max(0, d - 0.35).toFixed(3);
    const v = `[0]fps=${FPS},scale=${W}:${H},format=rgba${ctaIn.length ? "[b];[b][2]overlay=0:0," : ","}format=yuv420p,fade=t=in:st=0:d=0.35,fade=t=out:st=${fo}:d=0.35[v]`;
    ff(["-loop", "1", "-t", d.toFixed(3), "-i", img, ...audio, ...ctaIn, "-filter_complex", `${v};[1:a]apad,atrim=0:${d.toFixed(3)},aresample=48000[a]`, "-map", "[v]", "-map", "[a]", ...ENC, ...AENC, seg]);
  } else if (s.video) {
    const src = rel(s.video);
    if (!fs.existsSync(src)) die(`Segment ${id}: ${src} not found.`);
    d = +probe(src, "format=duration");
    const hasA = probe(src, "stream=index", "a").trim() !== "";
    const srt = s.srt ? rel(s.srt) : null;
    if (srt && !fs.existsSync(srt)) die(`Segment ${id}: captions ${srt} not found.`);
    srtText = srt ? fs.readFileSync(srt, "utf8") : "";
    let v = `[0:v]fps=${FPS},scale=${W}:${H}:force_original_aspect_ratio=decrease,pad=${W}:${H}:(ow-iw)/2:(oh-ih)/2:color=${J.padColor || "black"},setsar=1`;
    if (caps === "burn" && srt) v += `,subtitles='${srt.replace(/\\/g, "/").replace(/:/g, "\\:").replace(/'/g, "\\'")}':force_style='${J.captionStyle || "FontName=DM Sans,FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,Outline=6,Shadow=0,MarginV=60"}'`;
    const ctaIn = cta ? ["-loop", "1", "-t", d.toFixed(3), "-i", cta] : [];
    const ai = hasA ? "[0:a]" : null;
    const filters = `${v}${cta ? `[b];[b][${hasA ? 1 : 2}]overlay=0:0:shortest=1,` : ","}format=yuv420p[v];${ai ? `${ai}aresample=48000,apad,atrim=0:${d.toFixed(3)}[a]` : `[1:a]atrim=0:${d.toFixed(3)}[a]`}`;
    const inputs = ["-i", src, ...(hasA ? [] : ["-f", "lavfi", "-t", d.toFixed(3), "-i", "anullsrc=r=48000:cl=stereo"]), ...ctaIn];
    ff([...inputs, "-filter_complex", filters, "-map", "[v]", "-map", "[a]", ...ENC, ...AENC, seg]);
  } else die(`Segment ${id} needs "video" or "card".`);
  const real = +probe(seg, "format=duration");
  // A segment's own embedded chapters (app-demo-video writes them) are kept, offset to the segment's start.
  let inner = [];
  if (s.video && s.keepChapters !== false && J.keepChapters !== false) {
    const cj = JSON.parse(spawnSync("ffprobe", ["-v", "error", "-show_chapters", "-of", "json", rel(s.video)], { encoding: "utf8" }).stdout || "{}");
    inner = (cj.chapters || []).map((c) => ({ start: t + +c.start_time, chapter: c.tags?.title })).filter((c) => c.chapter && !(s.chapter && c.start - t < 1));
  }
  parts.push({ id, seg, start: t, dur: real, chapter: s.chapter, srtText, inner });
  t += real;
}
if (cards) await cards.close();

// concat, then one audio pass (music + loudness) with video copied
const list = path.join(out, "concat.txt");
fs.writeFileSync(list, parts.map((p) => `file '${p.seg.replace(/\\/g, "/").replace(/'/g, "'\\''")}'`).join("\n"));
const joined = path.join(out, "_joined.mkv");
ff(["-f", "concat", "-safe", "0", "-i", list, "-c", "copy", joined]);
let audioIn = joined, aMap = "0:a:0";
if (J.music?.file) {
  const mf = rel(J.music.file), vol = J.music.volume ?? 0.08, total = t;
  if (!fs.existsSync(mf)) die(`Music file not found: ${mf}`);
  const mixed = path.join(out, "_music.wav");
  ff(["-i", joined, "-stream_loop", "-1", "-i", mf, "-filter_complex", `[1:a]atrim=0:${total},asetpts=N/SR/TB,aresample=48000,volume=${vol},afade=t=in:st=0:d=2,afade=t=out:st=${Math.max(0, total - 3)}:d=3[m];[0:a]asplit=2[v][k];[m][k]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[d];[v][d]amix=inputs=2:normalize=0:duration=first[o]`, "-map", "[o]", "-c:a", "pcm_s16le", mixed]);
  audioIn = mixed; aMap = "0:a:0";
}
const lufs = J.lufs ?? -16;
const e = spawnSync("ffmpeg", ["-hide_banner", "-i", audioIn, "-map", aMap, "-af", `loudnorm=I=${lufs}:TP=-1.5:LRA=11:print_format=json`, "-f", "null", "-"], { encoding: "utf8" }).stderr;
const st = JSON.parse(e.slice(e.lastIndexOf("{"), e.lastIndexOf("}") + 1));
const ln = `loudnorm=I=${lufs}:TP=-1.5:LRA=11:measured_I=${st.input_i}:measured_TP=${st.input_tp}:measured_LRA=${st.input_lra}:measured_thresh=${st.input_thresh}:offset=${st.target_offset}:linear=true,aresample=48000`;

// captions + chapters
const srtAll = mergeSrt(parts);
const srtFile = final.replace(/\.mp4$/i, "") + ".srt";
if (caps !== "none" && srtAll) fs.writeFileSync(srtFile, srtAll);
const chapters = parts.flatMap((p) => [...(p.chapter ? [{ start: p.start, chapter: p.chapter }] : []), ...p.inner]).sort((a, b) => a.start - b.start);
const meta = path.join(out, "chapters.ffmeta");
fs.writeFileSync(meta, ";FFMETADATA1\n" + chapters.map((c, i) => `[CHAPTER]\nTIMEBASE=1/1000\nSTART=${Math.round(c.start * 1000)}\nEND=${Math.round((chapters[i + 1]?.start ?? t) * 1000)}\ntitle=${c.chapter}\n`).join(""));
const soft = caps === "soft" && srtAll;
ff(["-i", joined, ...(audioIn !== joined ? ["-i", audioIn] : []), "-i", meta, ...(soft ? ["-i", srtFile] : []),
  "-map", "0:v:0", "-map", audioIn !== joined ? "1:a:0" : "0:a:0", ...(soft ? ["-map", `${audioIn !== joined ? 3 : 2}:s:0`, "-c:s", "mov_text"] : []),
  "-map_metadata", String(audioIn !== joined ? 2 : 1), "-map_chapters", String(audioIn !== joined ? 2 : 1),
  "-c:v", "copy", "-af", ln, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", final]);
for (const f of [joined, path.join(out, "_music.wav")]) if (fs.existsSync(f)) fs.rmSync(f);

const yt = chapters.map((c) => `${clock(c.start)} ${c.chapter}`).join("\n");
if (chapters.length) fs.writeFileSync(final.replace(/\.mp4$/i, "") + ".chapters.txt", yt + "\n");
console.table(parts.map((p) => ({ id: p.id, start: clock(p.start), length: p.dur.toFixed(2), chapter: p.chapter || "" })));
const lu = (() => { const r = spawnSync("ffmpeg", ["-hide_banner", "-i", final, "-map", "0:a", "-af", "ebur128", "-f", "null", "-"], { encoding: "utf8" }).stderr; return [...r.matchAll(/I:\s+(-?[\d.]+) LUFS/g)].at(-1)?.[1]; })();
console.log(`Final: ${final}  ${clock(t)}  ${W}x${H}@${FPS}  ${lu} LUFS${draft ? "  DRAFT" : ""}`);
if (chapters.length) {
  console.log(`YouTube chapters (${final.replace(/\.mp4$/i, "")}.chapters.txt):\n${yt}`);
  if (chapters[0].start > 0.01 || chapters.length < 3 || chapters.some((c, i) => ((chapters[i + 1]?.start ?? t) - c.start) < 10))
    console.log("Note: YouTube only shows chapters when the first starts at 0:00, there are 3 or more, and each is at least 10 s.");
}

function mergeSrt(ps) {
  const cues = []; const tm = (s) => { const [h, m, r] = s.split(":"); const [sec, ms] = r.split(","); return +h * 3600 + +m * 60 + +sec + +ms / 1000; };
  for (const p of ps) for (const b of p.srtText.replace(/\r/g, "").split(/\n\n+/)) {
    const m = b.match(/(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})\n([\s\S]+)/); if (m) cues.push([tm(m[1]) + p.start, tm(m[2]) + p.start, m[3].trim()]);
  }
  const f = (s) => { const ms = Math.round(s * 1000), q = (n, w = 2) => String(n).padStart(w, "0"); return `${q(Math.floor(ms / 3600000))}:${q(Math.floor(ms / 60000) % 60)}:${q(Math.floor(ms / 1000) % 60)},${q(ms % 1000, 3)}`; };
  return cues.map(([a, b, x], i) => `${i + 1}\n${f(a)} --> ${f(b)}\n${x}\n`).join("\n");
}
function clock(s) { s = Math.floor(s); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = String(s % 60).padStart(2, "0"); return h ? `${h}:${String(m).padStart(2, "0")}:${x}` : `${m}:${x}`; }
function same(a, b) { const n = (p) => path.resolve(p).replace(/\\/g, "/").toLowerCase(); return n(a) === n(b); }
function ff(a) { const r = spawnSync("ffmpeg", ["-v", "error", "-y", ...a], { encoding: "utf8", maxBuffer: 1 << 26 }); if (r.status !== 0) die(`ffmpeg failed: ${(r.stderr || "").trim().split("\n").slice(-4).join(" | ")}`); }
function probe(f, entries, sel) { return spawnSync("ffprobe", ["-v", "error", ...(sel ? ["-select_streams", sel] : []), "-show_entries", entries, "-of", "csv=p=0", f], { encoding: "utf8" }).stdout.trim(); }
function die(m) { console.error("stitch: " + m); process.exit(1); }
