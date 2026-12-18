#!/usr/bin/env node
// Voice-over timeline tool: estimate -> check -> build -> verify.
//   node vo_mix.mjs <timeline.json> --estimate   text-only length estimate (before spending TTS credits)
//   node vo_mix.mjs <timeline.json> --check      measure generated takes, print the timing table, no render
//   node vo_mix.mjs <timeline.json>              build line WAVs, mix, loudnorm, mux, verify
// Timeline format: see templates/timeline.example.json (strict shape, documented in references/assembly.md).
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const tlPath = args.find((a) => !a.startsWith("--"));
const MODE = args.includes("--estimate") ? "estimate" : args.includes("--check") ? "check" : "build";
if (!tlPath) die("Usage: node vo_mix.mjs <timeline.json> [--estimate|--check]");
if (!fs.existsSync(tlPath)) die(`Timeline not found: ${tlPath}`);
const tlDir = path.dirname(path.resolve(tlPath));
const T = JSON.parse(fs.readFileSync(tlPath, "utf8"));
const rel = (p) => (p ? path.resolve(tlDir, p) : p);

const cfg = {
  mode: T.mode || "fit",            // "fit": fixed start times (picture exists). "flow": starts follow the voice.
  lead: T.lead ?? 0.4,              // flow: first line start
  gap: T.gap ?? 0.45,               // flow: pause between lines (per line override: pauseBefore)
  outro: T.outro ?? 1.2,            // flow: hold after the last line
  minGap: T.minGap ?? 0.08,         // fit: minimum silence before the next line
  tail: T.tail ?? 0.05,             // decay kept after detected end of speech
  leadDb: T.leadDb ?? -42,          // leading-silence threshold: TTS lines cut from a paragraph keep room tone above -50 dB, so -50 missed up to 0.54 s (2026-10-22)
  fade: T.fade ?? 0.02,
  lufs: T.lufs ?? -16,
  truePeak: T.truePeak ?? -1.5,
  maxSilence: T.maxSilence ?? 1.8,  // flow: longest allowed gap between two spoken lines (effects do not fill it); the user calls longer gaps dead air
  syllablesPerSec: T.syllablesPerSec ?? 4.0, // calm narration; ElevenLabs Brian on eleven_v4 measured 3.3-5.0 (mean 4.1). --check prints the real rate.
  outDir: rel(T.outDir || "voiceover"),
  captions: T.captions || "sidecar", // "sidecar" (.srt only) | "soft" (subtitle track) | "burn" (drawn in; re-encodes video) | "none"
};
const lines = T.lines || [];
if (!lines.length) die("Timeline has no lines. Add lines: [{ id, text, start?, audio? }].");
// A line with "silentMs" and no text is a placeholder (e.g. a title card without narration): it takes time, makes no sound.
lines.forEach((l, i) => { if (!l.id) die(`Line ${i + 1} has no id.`); if (!l.text && l.silentMs == null) die(`Line ${l.id} has no text (use "silentMs" for a silent placeholder).`); l.silent = l.silentMs != null && !l.text; if (l.silent) l.text = ""; });

const video = rel(T.video);
const output = rel(T.output);
// Flow mode makes the picture after the voice: the video may not exist yet while estimating, checking or building timing.
const videoPending = cfg.mode === "flow" && video && !fs.existsSync(video);
if (video && !videoPending && !fs.existsSync(video)) die(`Video not found: ${video}. Existing files in its folder: ${ls(path.dirname(video))}`);
if (video && output && same(video, output)) die(`Refusing to overwrite the source video (${video}). Set "output" to a new file name.`);

if (MODE !== "estimate") { need("ffmpeg"); need("ffprobe"); }
const videoDur = video && !videoPending ? +probe(video, "format=duration") : null;
const endLimit = T.endLimit ?? (videoDur ? +(videoDur - 0.2).toFixed(3) : null);

// ---------- estimate ----------
if (MODE === "estimate") {
  let t = cfg.mode === "flow" ? cfg.lead : 0, worst = 0;
  const rows = lines.map((l, i) => {
    const est = l.silent ? l.silentMs / 1000 : estimate(l.text);
    const start = cfg.mode === "flow" ? t : l.start;
    const next = cfg.mode === "flow" ? null : lines[i + 1]?.start ?? endLimit;
    const room = next != null && start != null ? next - start - cfg.minGap : null;
    if (cfg.mode === "flow") t = start + est + (lines[i + 1]?.pauseBefore ?? cfg.gap);
    const over = room != null ? est - room : 0;
    worst = Math.max(worst, over);
    return { id: l.id, start: fx(start), estimate: fx(est), room: room == null ? "-" : fx(room), status: over > 0 ? `OVER by ~${over.toFixed(2)} s` : "ok" };
  });
  console.table(rows);
  if (cfg.mode === "flow") {
    const total = t - cfg.gap + cfg.outro, pauses = lines.slice(1).reduce((a, l) => a + (l.pauseBefore ?? cfg.gap), 0), long = lines.filter((l, i) => i && (l.pauseBefore ?? cfg.gap) > cfg.maxSilence).map((l) => l.id);
    console.log(`Estimated total: ${fx(total)} s. Pauses between lines: ${fx(pauses)} s (${Math.round((100 * pauses) / total)}% of the film; ~25% is the most that still feels tight)${long.length ? `. Over ${cfg.maxSilence} s (dead air, the build will fail): ${long.join(", ")}` : ""}`);
  }
  console.log(worst > 0
    ? "Estimate says some lines will not fit. Shorten them (ask the user before changing wording) or move start times, then estimate again."
    : "All lines fit the estimate. Generate the voice, then run --check.");
  process.exit(0);
}

// ---------- measure ----------
const missing = lines.filter((l) => !l.silent && (!l.audio || !fs.existsSync(rel(l.audio))));
if (missing.length) die(`No audio for: ${missing.map((l) => `${l.id} (${l.audio || "no audio field"})`).join(", ")}. Generate takes first (google_tts.mjs, eleven_tts.mjs or the ElevenLabs connector + fetch_takes.mjs) and set each line's "audio".`);
const M = lines.map((l) => {
  if (l.silent) return { ...l, src: null, dur: l.silentMs / 1000, cutIn: 0, cutOut: l.silentMs / 1000, len: l.silentMs / 1000, lenFinal: l.silentMs / 1000, tempo: 1 };
  const src = rel(l.audio);
  const dur = +probe(src, "format=duration");
  const lead = leadingSilence(src);
  const end = speechEnd(src, dur);
  const tempo = l.tempo ?? 1;
  if (tempo < 1 || tempo > 1.1) die(`Line ${l.id}: tempo ${tempo} is outside 1.0-1.1. Bigger speed-ups sound rushed; regenerate or reword instead.`);
  const cutIn = Math.max(0, lead - 0.05);
  const cutOut = Math.min(dur, end + cfg.tail);
  return { ...l, src, dur, cutIn, cutOut, len: (cutOut - cutIn) / tempo, tempo };
});

// ---------- place ----------
let t = M[0].silent ? 0 : cfg.lead;
M.forEach((m, i) => {
  if (cfg.mode === "flow") { if (i > 0) t += m.pauseBefore ?? cfg.gap; m.start = +t.toFixed(3); t += m.len; }
  else if (m.start == null) die(`Line ${m.id} has no "start" (required in fit mode).`);
  m.end = m.start + m.len;
});
const total = cfg.mode === "flow" ? +(M.at(-1).end + (M.at(-1).silent ? 0 : cfg.outro)).toFixed(3) : (videoDur ?? +(M.at(-1).end + 0.5).toFixed(3));
const problems = [];
M.forEach((m, i) => {
  const limit = i < M.length - 1 ? M[i + 1].start - cfg.minGap : (cfg.mode === "fit" ? endLimit ?? total : total);
  m.limit = limit; m.gapAfter = (i < M.length - 1 ? M[i + 1].start : limit) - m.end;
  if (m.end > limit + 1e-6) {
    const over = m.end - limit, need = (m.len * m.tempo) / (m.len * m.tempo - over * m.tempo);
    problems.push(`Line ${m.id} ends at ${fx(m.end)} s, limit ${fx(limit)} s (over by ${over.toFixed(3)} s; needs ~${need.toFixed(3)}x).`);
  }
});
printTable(M);
if (cfg.mode === "flow" && videoDur && total > videoDur + 0.05) problems.push(`Voice needs ${fx(total)} s but the video is ${fx(videoDur)} s. Lengthen the scenes using voiceover/timing.json.`);
if (problems.length) {
  console.log("\nDOES NOT FIT:\n- " + problems.join("\n- "));
  console.log("\nFix ladder (stop at the first that works): 1) another take, same settings  2) regenerate with speed up to 1.2 (API)  3) tempo up to 1.08 in the timeline, with the user's OK  4) shorter wording or moved start, with the user's OK. Then run --check again.");
  process.exit(MODE === "check" ? 1 : 2);
}
if (MODE === "check") { console.log("\nAll lines fit. Run without --check to build."); process.exit(0); }

// ---------- build ----------
fs.mkdirSync(cfg.outDir, { recursive: true });
const inputs = [], delays = [];
const VOICED = M.filter((m) => !m.silent);
VOICED.forEach((m, i) => {
  const wav = path.join(cfg.outDir, `${m.id}.wav`);
  const fo = Math.max(0, m.len - cfg.fade).toFixed(3);
  ff(["-i", m.src, "-af", `atrim=${m.cutIn.toFixed(3)}:${m.cutOut.toFixed(3)},asetpts=N/SR/TB${m.tempo !== 1 ? `,atempo=${m.tempo}` : ""},aresample=48000,afade=t=in:st=0:d=${cfg.fade},afade=t=out:st=${fo}:d=${cfg.fade}`, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", wav]);
  m.wav = wav; m.lenFinal = +probe(wav, "format=duration");
  inputs.push("-i", wav); delays.push(`[${i}:a]adelay=${Math.round(m.start * 1000)}:all=1[d${i}]`);
});
const voiceRaw = path.join(cfg.outDir, "_voice_raw.wav");
ff([...inputs, "-filter_complex", `${delays.join(";")};${VOICED.map((_, i) => `[d${i}]`).join("")}amix=inputs=${VOICED.length}:normalize=0:duration=longest,apad=whole_dur=${total},atrim=0:${total}[v]`, "-map", "[v]", "-ar", "48000", "-c:a", "pcm_s16le", voiceRaw]);

let preNorm = voiceRaw;
// Room tone (the user's rule, 2026-10-17: no digital silence): soft brown noise under the whole film, made here, so no
// licence question. "roomTone": dB below full scale (default -50 in flow mode; false turns it off).
const roomDb = T.roomTone === false ? null : (T.roomTone ?? (cfg.mode === "flow" ? -50 : null));
if (roomDb !== null) {
  const withRoom = path.join(cfg.outDir, "_with_room.wav");
  ff(["-i", voiceRaw, "-f", "lavfi", "-t", String(total), "-i", "anoisesrc=color=brown:amplitude=1:sample_rate=48000,lowpass=f=900,highpass=f=60",
    "-filter_complex", `[1:a]volume=${roomDb}dB,afade=t=in:st=0:d=0.8,afade=t=out:st=${Math.max(0, total - 1.2)}:d=1.2[r];[0:a][r]amix=inputs=2:normalize=0:duration=first[o]`,
    "-map", "[o]", "-ar", "48000", "-c:a", "pcm_s16le", withRoom]);
  preNorm = withRoom;
}
if (T.music?.file) {
  const mf = rel(T.music.file);
  if (!fs.existsSync(mf)) die(`Music file not found: ${mf}`);
  const vol = T.music.volume ?? 0.12, fin = T.music.fadeIn ?? 1.5, fout = T.music.fadeOut ?? 2.5;
  const withMusic = path.join(cfg.outDir, "_with_music.wav");
  ff(["-i", preNorm, "-stream_loop", "-1", "-i", mf, "-filter_complex",
    `[1:a]atrim=0:${total},asetpts=N/SR/TB,aresample=48000,volume=${vol},afade=t=in:st=0:d=${fin},afade=t=out:st=${Math.max(0, total - fout)}:d=${fout}[m];` +
    `[0:a]asplit=2[v][key];[m][key]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[duck];` +
    `[v][duck]amix=inputs=2:normalize=0:duration=first[o]`, "-map", "[o]", "-ar", "48000", "-c:a", "pcm_s16le", withMusic]);
  preNorm = withMusic;
}
// Sound effects: "sfx": [{ "file": "sfx/pop.mp3", "at": 1.7, "volume": 0.5 }, ...], laid under the voice (and music).
if (Array.isArray(T.sfx) && T.sfx.length) {
  const fx = T.sfx.map((s, i) => { const f = rel(s.file); if (!fs.existsSync(f)) die(`SFX ${i + 1}: file not found: ${f}`); return { f, at: +s.at, vol: s.volume ?? 0.6 }; })
    .filter((s) => s.at >= 0 && s.at < total);
  const withFx = path.join(cfg.outDir, "_with_sfx.wav");
  const chains = fx.map((s, i) => `[${i + 1}:a]aresample=48000,aformat=channel_layouts=mono,volume=${s.vol},adelay=${Math.round(s.at * 1000)}:all=1[s${i}]`).join(";");
  ff(["-i", preNorm, ...fx.flatMap((s) => ["-i", s.f]), "-filter_complex",
    `${chains};[0:a]${fx.map((_, i) => `[s${i}]`).join("")}amix=inputs=${fx.length + 1}:normalize=0:duration=first[o]`, "-map", "[o]", "-ar", "48000", "-c:a", "pcm_s16le", withFx]);
  preNorm = withFx;
}
const mix = path.join(cfg.outDir, "voiceover_mix.wav");
const st = loudStats(preNorm);
ff(["-i", preNorm, "-af", `loudnorm=I=${cfg.lufs}:TP=${cfg.truePeak}:LRA=11:measured_I=${st.input_i}:measured_TP=${st.input_tp}:measured_LRA=${st.input_lra}:measured_thresh=${st.input_thresh}:offset=${st.target_offset}:linear=true,aresample=48000,atrim=0:${total}`, "-ar", "48000", "-c:a", "pcm_s16le", mix]);
for (const f of [voiceRaw, path.join(cfg.outDir, "_with_room.wav"), path.join(cfg.outDir, "_with_music.wav"), path.join(cfg.outDir, "_with_sfx.wav")]) if (fs.existsSync(f)) fs.rmSync(f);

const srt = path.join(cfg.outDir, "captions.srt");
if (cfg.captions !== "none") fs.writeFileSync(srt, toSrt(M));
fs.writeFileSync(path.join(cfg.outDir, "timing.json"), JSON.stringify({ mode: cfg.mode, total, lines: M.map((m) => ({ id: m.id, text: m.text, start: +m.start.toFixed(3), end: +(m.start + m.lenFinal).toFixed(3), length: +m.lenFinal.toFixed(3), tempo: m.tempo })), scenes: sceneDurations(M, total) }, null, 2));

// ---------- mux + verify ----------
const checks = [];
if (videoPending) console.log(`Video not rendered yet (${video}): voice timing written; render the film, then run this again to mux.`);
if (video && !videoPending && output) {
  const soft = cfg.captions === "soft", burn = cfg.captions === "burn";
  // burn: captions drawn into the picture (re-encodes the video; only when the user accepts that). Runs inside outDir
  // so the subtitles filter gets a plain relative path (Windows drive colons break filter arguments).
  const style = T.captionStyle || "FontName=DM Sans,FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,Outline=5,Shadow=0,MarginV=40";
  const vcodec = burn ? ["-vf", `subtitles=captions.srt:force_style='${style}'`, "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p"] : ["-c:v", "copy"];
  const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-i", video, "-i", mix, ...(soft ? ["-i", srt] : []), "-map", "0:v:0", "-map", "1:a:0", ...(soft ? ["-map", "2:s:0", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng"] : []),
    ...vcodec, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", path.resolve(output)], { cwd: cfg.outDir, encoding: "utf8", maxBuffer: 1 << 28 });
  if (r.status !== 0) die(`ffmpeg mux failed: ${(r.stderr || "").trim().split("\n").slice(-4).join(" | ")}`);
  const vIn = streamInfo(video, "v:0"), vOut = streamInfo(output, "v:0"), aOut = streamInfo(output, "a:0");
  const nA = probe(output, "stream=index", "a").split(/\s+/).filter(Boolean).length;
  checks.push(["video size", `${vOut.width}x${vOut.height}`, vIn.width === vOut.width && vIn.height === vOut.height]);
  checks.push(["video duration", `${vOut.duration} s (source ${vIn.duration})`, Math.abs(+vOut.duration - +vIn.duration) < 0.04]);
  if (burn) checks.push(["video re-encoded with burned captions (not a stream copy, by request)", "", true]);
  else checks.push(["video stream copied (md5 match)", "", md5v(video) === md5v(output)]);
  checks.push(["audio streams", String(nA), nA === 1]);
  checks.push(["audio", `${aOut.codec_name} ${aOut.sample_rate} Hz ${aOut.channels} ch`, aOut.codec_name === "aac" && aOut.sample_rate === "48000"]);
  checks.push(["faststart (moov before mdat)", "", moovFirst(output)]);
  const lu = integrated(output);
  checks.push(["loudness", `${lu} LUFS (target ${cfg.lufs})`, Math.abs(lu - cfg.lufs) <= 1]);
} else {
  const lu = integrated(mix);
  checks.push(["loudness (mix only, no video)", `${lu} LUFS`, Math.abs(lu - cfg.lufs) <= 1]);
}
if (cfg.mode === "flow") {   // dead air: the voice stops longer than maxSilence between two spoken lines (effects don't fill it)
  const spoken = M.filter((m) => !m.silent), gaps = [];
  for (let i = 1; i < spoken.length; i++) { const g = spoken[i].start - (spoken[i - 1].start + spoken[i - 1].lenFinal); if (g > cfg.maxSilence + 0.01) gaps.push(`${spoken[i].id} ${g.toFixed(1)} s`); }
  checks.push(["no dead air", gaps.length ? `voice gaps over ${cfg.maxSilence} s before ${gaps.join(", ")}: lower that line's pauseBefore, or start the move during the previous line` : `(every voice gap ≤ ${cfg.maxSilence} s)`, !gaps.length]);
}
console.log("\nChecks:"); checks.forEach(([k, v, ok]) => console.log(`  ${ok ? "PASS" : "FAIL"}  ${k} ${v}`));
fs.writeFileSync(path.join(cfg.outDir, "report.json"), JSON.stringify({ total, checks: checks.map(([k, v, ok]) => ({ check: k, value: v, pass: ok })) }, null, 2));
console.log(`\nWrote ${cfg.outDir}/ (line WAVs, voiceover_mix.wav, timing.json, report.json${cfg.captions !== "none" ? ", captions.srt" : ""})${output ? ` and ${output}` : ""}`);
if (checks.some((c) => !c[2])) { console.log("Some checks FAILED: fix the cause and run again."); process.exit(3); }

// ---------- helpers ----------
function die(msg) { console.error("vo_mix: " + msg); process.exit(1); }
function ls(d) { try { return fs.readdirSync(d).slice(0, 12).join(", ") || "(empty)"; } catch { return "(folder missing)"; } }
function same(a, b) { const n = (p) => path.resolve(p).replace(/\\/g, "/").toLowerCase(); return n(a) === n(b); }
function need(bin) { const r = spawnSync(bin, ["-version"], { encoding: "utf8" }); if (r.error) die(`${bin} not found on PATH. Install: winget install Gyan.FFmpeg (Windows) | brew install ffmpeg (macOS) | sudo apt install ffmpeg (Linux).`); }
function run(bin, a) { const r = spawnSync(bin, a, { encoding: "utf8", maxBuffer: 1 << 28 }); if (r.status !== 0) die(`${bin} failed: ${(r.stderr || "").trim().split("\n").slice(-4).join(" | ")}`); return r; }
function ff(a) { return run("ffmpeg", ["-v", "error", "-y", ...a]); }
function probe(f, entries, sel) { return run("ffprobe", ["-v", "error", ...(sel ? ["-select_streams", sel] : []), "-show_entries", entries, "-of", "csv=p=0", f]).stdout.trim(); }
function streamInfo(f, sel) { const o = JSON.parse(run("ffprobe", ["-v", "error", "-select_streams", sel, "-show_entries", "stream=codec_name,width,height,duration,sample_rate,channels", "-of", "json", f]).stdout); return o.streams[0] || {}; }
function silences(f, db = -50) { const e = spawnSync("ffmpeg", ["-hide_banner", "-i", f, "-af", `silencedetect=noise=${db}dB:d=0.05`, "-f", "null", "-"], { encoding: "utf8" }).stderr; return { starts: [...e.matchAll(/silence_start: ([\d.]+)/g)].map((x) => +x[1]), ends: [...e.matchAll(/silence_end: ([\d.]+)/g)].map((x) => +x[1]) }; }
// speech ends where a silence that runs to the end of the file begins; a short pause before a last soft word is not the
// end (it cut "...likely to quote [them]" on 2026-10-22)
function speechEnd(f, dur) { const s = silences(f); const a = s.starts.at(-1), b = s.ends.length < s.starts.length ? dur : s.ends.at(-1); return a != null && b >= dur - 0.02 && dur - a < 0.6 && a > 0.3 ? a : dur; }
function leadingSilence(f) { const s = silences(f, cfg.leadDb); return s.starts[0] === 0 && s.ends[0] != null && s.ends[0] < 0.8 ? s.ends[0] : 0; }
function loudStats(f) { const e = spawnSync("ffmpeg", ["-hide_banner", "-i", f, "-af", `loudnorm=I=${cfg.lufs}:TP=${cfg.truePeak}:LRA=11:print_format=json`, "-f", "null", "-"], { encoding: "utf8" }).stderr; const j = e.slice(e.lastIndexOf("{"), e.lastIndexOf("}") + 1); try { return JSON.parse(j); } catch { die("Could not read loudnorm statistics from ffmpeg."); } }
function integrated(f) { const e = spawnSync("ffmpeg", ["-hide_banner", "-i", f, "-map", "0:a", "-af", "ebur128", "-f", "null", "-"], { encoding: "utf8" }).stderr; const m = [...e.matchAll(/I:\s+(-?[\d.]+) LUFS/g)].at(-1); return m ? +m[1] : NaN; }
function md5v(f) { return run("ffmpeg", ["-v", "error", "-i", f, "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"]).stdout.trim(); }
function moovFirst(f) { const fd = fs.openSync(f, "r"), b = Buffer.alloc(16); let pos = 0; const seen = []; const size = fs.statSync(f).size; while (pos < size && seen.length < 12) { fs.readSync(fd, b, 0, 16, pos); let s = b.readUInt32BE(0); const typ = b.toString("latin1", 4, 8); if (s === 1) s = Number(b.readBigUInt64BE(8)); if (s < 8) break; seen.push(typ); pos += s; } fs.closeSync(fd); return seen.indexOf("moov") > -1 && (seen.indexOf("mdat") === -1 || seen.indexOf("moov") < seen.indexOf("mdat")); }
function syllables(text) {
  return text.replace(/\[[^\]]*\]/g, "").split(/\s+/).filter(Boolean).reduce((n, raw) => {
    const w = raw.toLowerCase().replace(/[^a-z0-9']/g, "");
    if (!w) return n;
    if (/^\d+$/.test(w)) return n + (/^(19|20)\d\d$/.test(w) ? 5 : Math.ceil(w.length * 1.5));
    let s = (w.replace(/'s$/, "").match(/[aeiouy]+/g) || []).length;
    if (/[^l]e$/.test(w) && s > 1) s--;
    return n + Math.max(1, s);
  }, 0);
}
function estimate(text) { const pauses = (text.match(/[,;:—–]/g) || []).length * 0.25 + Math.max(0, (text.match(/[.!?]/g) || []).length - 1) * 0.35; return syllables(text) / cfg.syllablesPerSec + pauses + 0.15; }
function fx(n) { return n == null ? "-" : (+n).toFixed(2); }
function printTable(M) {
  console.table(M.map((m) => ({ id: m.id, start: fx(m.start), length: m.len.toFixed(3), end: m.end.toFixed(3), "gap after": m.gapAfter.toFixed(3), tempo: m.tempo, "syl/s": m.silent ? "-" : (syllables(m.text) / (m.cutOut - m.cutIn)).toFixed(1), text: m.silent ? "(silent)" : m.text.slice(0, 40) })));
  const V = M.filter((m) => !m.silent);
  const rate = V.reduce((n, m) => n + syllables(m.text), 0) / V.reduce((n, m) => n + (m.cutOut - m.cutIn), 0);
  console.log(`Measured voice rate: ${rate.toFixed(2)} syllables/s (pauses included). Put "syllablesPerSec": ${rate.toFixed(1)} in the timeline for better estimates with this voice.`);
}
// One entry per scene (lines share a scene via "scene"; default: one scene per line). A cut lands just before the
// scene's first line (at most 0.25 s early) so the picture changes as the new thought starts.
function sceneDurations(M, total) {
  const groups = [];
  M.forEach((m, i) => { const id = m.scene || m.id; if (!groups.length || groups.at(-1).id !== id) groups.push({ id, from: i === 0 ? 0 : m.start - Math.min(0.25, (m.start - M[i - 1].end) / 2) }); });
  return groups.map((g, i) => { const to = i < groups.length - 1 ? groups[i + 1].from : total; return { id: g.id, from: +g.from.toFixed(3), to: +to.toFixed(3), durationMs: Math.round((to - g.from) * 1000) }; });
}
function srtTime(s) { const ms = Math.max(0, Math.round(s * 1000)); const p = (n, w = 2) => String(n).padStart(w, "0"); return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`; }
function toSrt(M) {
  const cues = [];
  for (const m of M) {
    if (m.silent) continue;
    const text = (m.caption || m.text).replace(/\[[^\]]*\]\s*/g, "").trim();
    const words = text.split(/\s+/), chunks = []; let cur = "";
    for (const w of words) { if ((cur + " " + w).trim().length > 42 && cur) { chunks.push(cur); cur = w; } else cur = (cur + " " + w).trim(); }
    if (cur) chunks.push(cur);
    const pairs = []; for (let i = 0; i < chunks.length; i += 2) pairs.push(chunks.slice(i, i + 2).join("\n"));
    const totalChars = pairs.reduce((n, p) => n + p.length, 0); let t0 = m.start;
    for (const p of pairs) { const d = (m.lenFinal * p.length) / totalChars; cues.push([t0, t0 + d, p]); t0 += d; }
  }
  return cues.map(([a, b, x], i) => `${i + 1}\n${srtTime(a)} --> ${srtTime(b)}\n${x}\n`).join("\n");
}
