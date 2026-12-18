// app-demo-video engine: records a narrated, cursor-visible walkthrough of a web app.
//
// A project describes its video in a "demo spec" (see templates/demo.spec.mjs) and runs:
//   node ~/.claude/skills/app-demo-video/scripts/run.mjs path/to/demo.spec.mjs [--dry] [--draft] [--lang fr|all] [--only a,b]
//
// Pipeline: voice-over for every scene in parallel (edge-tts / Windows SAPI / your own audio /
//   none; cached across runs) -> off-camera setup -> Playwright recording, each scene held for
//   at least its narration -> off-camera cleanup (always runs) -> ffmpeg mix (voice, loudness
//   normalisation, optional ducked music with fades, subtitles, chapters) -> extras (thumbnail,
//   GIF, YouTube chapter list) -> QA files (contact sheet, loudness) -> summary.json.
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

// ---------------------------------------------------------------- presets
export const VIEWPORTS = {
  desktop: { width: 1280, height: 720 },
  hd: { width: 1920, height: 1080 },
  laptop: { width: 1440, height: 900 },
  mobile: { width: 390, height: 844, isMobile: true, hasTouch: false, deviceScaleFactor: 2 },
  vertical: { width: 540, height: 960, isMobile: true, hasTouch: false, deviceScaleFactor: 2 },
  square: { width: 720, height: 720 },
};

// draft = fast preview encode; final = small, sharp file for sharing.
const QUALITY = {
  final: { preset: "slow", crf: 20 },
  draft: { preset: "veryfast", crf: 26 },
};

const DEFAULTS = {
  output: "demo-video-out",
  fileName: "walkthrough.mp4",
  viewport: "desktop",
  browser: {},
  voice: { engine: "edge", name: "en-US-AndrewMultilingualNeural", rate: "+0%", pitch: "+0Hz", volume: "+0%" },
  subtitles: "soft", // soft (toggleable track + .srt) | burn (drawn into the picture) | none
  subtitleLanguage: "eng",
  music: null, // { file, volume: 0.12, duck: true, fadeIn: 1.5, fadeOut: 2.5 }
  cursor: { color: "#111827", ripple: "rgba(99,91,255,.35)", rippleBorder: "rgba(99,91,255,.85)", show: true },
  pronounce: {}, // { "TaskPair": "Task Pair" }: spoken form only; subtitles keep the spelling
  loudness: -16, // integrated LUFS target for the final mix (web/YouTube standard); null = off
  quality: "final", // final | draft
  encoder: "x264", // x264 | videotoolbox (macOS hardware) | nvenc (NVIDIA) | qsv (Intel)
  thumbnail: true, // true | false | { scene: "id", offset: 1.5 }
  gif: false, // true | { scene: "id", offset: 0, seconds: 8, width: 640, fps: 12 }
  typingDelayMs: 38,
  gapMs: 450, // silence after each scene's narration
  tailMs: 1200,
  ttsConcurrency: 6,
  cache: true, // reuse identical narration across runs
  python: null, // auto: python, then python3
};

const CACHE_DIR = path.join(os.homedir(), ".cache", "app-demo-video", "tts");

// ---------------------------------------------------------------- small utils
const merge = (a, b) => ({ ...a, ...(b ?? {}) });
const fmtClock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { encoding: "utf-8", maxBuffer: 64 * 1024 * 1024, ...opts });
  if (r.error) throw new Error(`${cmd} could not start: ${r.error.message}`);
  return r;
}
function runAsync(cmd, args) {
  return new Promise((resolve) => {
    const p = spawn(cmd, args, { windowsHide: true });
    let stdout = "", stderr = "";
    p.stdout.on("data", (d) => (stdout += d));
    p.stderr.on("data", (d) => (stderr += d));
    p.on("error", (e) => resolve({ status: -1, stdout, stderr: e.message }));
    p.on("close", (status) => resolve({ status, stdout, stderr }));
  });
}
async function pool(items, limit, worker) {
  const results = new Array(items.length);
  let next = 0;
  const lanes = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (next < items.length) {
      const i = next++;
      results[i] = await worker(items[i], i);
    }
  });
  await Promise.all(lanes);
  return results;
}
function need(cmd, hint) {
  const r = spawnSync(cmd, ["-version"], { encoding: "utf-8" });
  if (r.error) throw new Error(`${cmd} not found on PATH. ${hint}`);
}
function probeSeconds(file) {
  const r = run("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file]);
  const s = parseFloat(r.stdout.trim());
  if (!Number.isFinite(s)) throw new Error(`could not read the duration of ${file}`);
  return s;
}
function findPython(preferred) {
  for (const c of preferred ? [preferred] : ["python", "python3", "py"]) {
    const r = spawnSync(c, ["-c", "import edge_tts"], { encoding: "utf-8" });
    if (!r.error && r.status === 0) return c;
  }
  return null;
}
function hasEncoder(name) {
  return run("ffmpeg", ["-hide_banner", "-encoders"]).stdout.includes(name);
}
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Reads KEY=VALUE lines from a .env-style file into process.env (never overrides). */
export function loadEnvFile(file) {
  if (!fs.existsSync(file)) return false;
  for (const line of fs.readFileSync(file, "utf-8").split(/\r?\n/)) {
    const t = line.trim();
    if (!t || t.startsWith("#") || !t.includes("=")) continue;
    const i = t.indexOf("=");
    const k = t.slice(0, i).trim();
    const v = t.slice(i + 1).trim().replace(/^["']|["']$/g, "");
    if (process.env[k] === undefined) process.env[k] = v;
  }
  return true;
}
/** process.env[name], or a clear error. Use it for test-account credentials. */
export function env(name) {
  const v = process.env[name];
  if (!v) throw new Error(`Missing ${name}. Put it in the env file the spec loads (never hardcode credentials).`);
  return v;
}

function loadPlaywright() {
  const req = createRequire(path.join(process.cwd(), "package.json"));
  for (const name of ["playwright", "@playwright/test", "playwright-core"]) {
    try {
      return req(name);
    } catch {}
  }
  throw new Error("Playwright is not installed in this project. Run: npm i -D playwright && npx playwright install chromium");
}

// ---------------------------------------------------------------- subtitles
const toSrtTime = (s) => {
  const ms = Math.max(0, Math.round(s * 1000));
  const h = Math.floor(ms / 3600000), m = Math.floor((ms % 3600000) / 60000), sec = Math.floor((ms % 60000) / 1000);
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")},${String(ms % 1000).padStart(3, "0")}`;
};
const fromSrtTime = (t) => {
  const [hms, ms] = t.trim().split(",");
  const [h, m, s] = hms.split(":").map(Number);
  return h * 3600 + m * 60 + s + Number(ms) / 1000;
};
function parseSrt(text) {
  return text
    .split(/\r?\n\r?\n/)
    .map((b) => b.trim().split(/\r?\n/))
    .filter((l) => l.length >= 3 && l[1].includes("-->"))
    .map((l) => {
      const [a, b] = l[1].split("-->");
      return { start: fromSrtTime(a), end: fromSrtTime(b), text: l.slice(2).join(" ") };
    });
}
/** Even-paced cues for engines without timing data: split into phrases, time by length. */
function estimateCues(text, seconds) {
  // a phrase ends at punctuation followed by a space or the end, so "example.com" or "3.5" stays whole
  const parts = text.match(/.*?[.!?;:؟]+(?=\s|$)\s*|.+$/g)?.map((p) => p.trim()).filter(Boolean) ?? [text];
  const chunks = [];
  for (const p of parts) {
    if (p.length <= 90) chunks.push(p);
    else {
      let cur = "";
      for (const w of p.split(/\s+/)) {
        if ((cur + " " + w).trim().length > 80) { chunks.push(cur.trim()); cur = w; } else cur += " " + w;
      }
      if (cur.trim()) chunks.push(cur.trim());
    }
  }
  const total = chunks.reduce((a, c) => a + c.length, 0) || 1;
  let t = 0;
  return chunks.map((c) => {
    const d = (c.length / total) * seconds;
    const cue = { start: t, end: t + d, text: c };
    t += d;
    return cue;
  });
}

// ---------------------------------------------------------------- pronunciation
/**
 * Darija spelling as Moroccans write it: one-letter particles join the next word
 * ("ف الحين" -> "فالحين", "و الذكاء" -> "والذكاء", "ل الشريك" -> "للشريك" is left to the author).
 * Enabled per language with `darija: true`; applies to the voice and the subtitles.
 */
export function darijaNormalize(text) {
  return text.replace(/(^|[\s،؛:(«"])([فلبوك])\s+(?=[ء-يٱ-ۓ])/gu, "$1$2");
}

function applyPronounce(text, dict) {
  let out = text;
  for (const [written, spoken] of Object.entries(dict ?? {})) {
    out = out.replace(new RegExp(`(?<![\\p{L}\\p{N}])${escapeRe(written)}(?![\\p{L}\\p{N}])`, "gu"), spoken);
  }
  return out;
}
function undoPronounce(text, dict) {
  let out = text;
  for (const [written, spoken] of Object.entries(dict ?? {})) out = out.split(spoken).join(written);
  return out;
}

// ---------------------------------------------------------------- voice-over (parallel + cached)
function ttsKey(voice, spoken) {
  return createHash("sha1").update(JSON.stringify([voice.engine, voice.name, voice.rate, voice.pitch, voice.volume, voice.sapiName, voice.sapiRate, voice.model, voice.style, spoken])).digest("hex").slice(0, 16);
}
function fromCache(key, file, pronounce) {
  const base = path.join(CACHE_DIR, key);
  if (!fs.existsSync(base + ".json")) return null;
  const meta = JSON.parse(fs.readFileSync(base + ".json", "utf-8"));
  const ext = path.extname(meta.media);
  if (!fs.existsSync(base + ext)) return null;
  const dest = file.replace(/\.[^.]+$/, ext);
  fs.copyFileSync(base + ext, dest);
  return { file: dest, seconds: meta.seconds, cues: meta.cues.map((c) => ({ ...c, text: undoPronounce(c.text, pronounce) })), cached: true };
}
function toCache(key, media, seconds, cues, spoken) {
  fs.mkdirSync(CACHE_DIR, { recursive: true });
  const ext = path.extname(media);
  fs.copyFileSync(media, path.join(CACHE_DIR, key + ext));
  fs.writeFileSync(path.join(CACHE_DIR, key + ".json"), JSON.stringify({ media: path.basename(media), seconds, cues, text: spoken }));
}

/** All edge-tts clips in one Python process, concurrently (see tts_batch.py). */
async function edgeBatch(jobs, py, concurrency) {
  if (!py) throw new Error("edge-tts is not installed. Run: python -m pip install edge-tts (or set voice.engine to 'sapi').");
  const list = jobs.map((j) => ({ text: j.spoken, voice: j.voice.name, rate: j.voice.rate, pitch: j.voice.pitch, volume: j.voice.volume, media: j.file, srt: j.file.replace(/\.[^.]+$/, ".srt") }));
  const jobFile = path.join(path.dirname(jobs[0].file), "_tts_jobs.json");
  fs.writeFileSync(jobFile, JSON.stringify(list), "utf-8");
  const r = await runAsync(py, [path.join(path.dirname(fileURLToPath(import.meta.url)), "tts_batch.py"), jobFile, String(concurrency)]);
  fs.rmSync(jobFile, { force: true });
  const status = new Map();
  for (const line of r.stdout.split(/\r?\n/)) {
    try { const o = JSON.parse(line); status.set(o.i, o); } catch {}
  }
  return jobs.map((j, i) => {
    const st = status.get(i);
    if (!st?.ok) throw new Error(`edge-tts failed on scene "${j.id}" (voice ${j.voice.name}): ${st?.error ?? r.stderr.slice(-600) ?? "no output"}`);
    const seconds = probeSeconds(j.file);
    const srt = list[i].srt;
    let cues = fs.existsSync(srt) ? parseSrt(fs.readFileSync(srt, "utf-8")) : [];
    if (!cues.length) cues = estimateCues(j.spoken, seconds);
    return { media: j.file, seconds, cues };
  });
}

// ---------------------------------------------------------------- Gemini TTS (Gemini API)
// Needs GEMINI_API_KEY. voice: { engine: "gemini", model: "gemini-3.8-flash-tts", name: "Charon" | "voice_…" | "voicekey_…",
// style: "warm, relaxed, Casablanca Darija, conversational pace" }. Accents come from the voice (designed or
// replicated, see voices.mjs --gemini-design); `style` steers delivery (pace, mood), not accent.
const GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta";
function geminiKey() {
  const k = process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY;
  if (!k) throw new Error("voice.engine 'gemini' needs GEMINI_API_KEY (create one in Google AI Studio and set it as an environment variable).");
  return k;
}
function pcmToWav(pcm, rate = 24000) {
  const h = Buffer.alloc(44);
  h.write("RIFF", 0); h.writeUInt32LE(36 + pcm.length, 4); h.write("WAVE", 8); h.write("fmt ", 12);
  h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(rate, 24);
  h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34); h.write("data", 36); h.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([h, pcm]);
}
/** Finds the first base64 audio payload in a response, whatever the exact response shape. */
function findAudio(obj) {
  let found = null;
  const walk = (o, mime) => {
    if (found || !o || typeof o !== "object") return;
    const m = o.mimeType || o.mime_type || mime;
    if (typeof o.data === "string" && o.data.length > 200 && (!m || /audio|l16|pcm|wav/i.test(m))) { found = { data: o.data, mime: m ?? "" }; return; }
    for (const v of Object.values(o)) walk(v, m);
  };
  walk(obj);
  return found;
}
export async function geminiSpeak({ text, voice }) {
  const key = geminiKey();
  const model = voice.model ?? "gemini-3.8-flash-tts";
  const headers = { "content-type": "application/json", "x-goog-api-key": key };
  // 1) Interactions API (Gemini 3.8 TTS: verbatim transcript + turn-level style)
  const content = { type: "text", text };
  if (voice.style) content.annotations = [{ type: "speech_metadata", style: voice.style }];
  let res = await fetch(`${GEMINI_BASE}/interactions`, {
    method: "POST",
    headers,
    body: JSON.stringify({ model, input: [{ type: "user_input", content: [content] }], response_format: { type: "audio" }, generation_config: { speech_config: [{ voice: voice.name ?? "Charon" }] } }),
  });
  let body = await res.json().catch(() => ({}));
  let audio = res.ok ? findAudio(body) : null;
  // 2) Fallback: generateContent with AUDIO modality (earlier Gemini TTS models)
  if (!audio) {
    const firstError = body?.error?.message ?? `HTTP ${res.status}`;
    const prompt = voice.style ? `${voice.style}:\n${text}` : text;
    res = await fetch(`${GEMINI_BASE}/models/${model}:generateContent`, {
      method: "POST",
      headers,
      body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { responseModalities: ["AUDIO"], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: voice.name ?? "Charon" } } } } }),
    });
    body = await res.json().catch(() => ({}));
    audio = res.ok ? findAudio(body) : null;
    if (!audio) throw new Error(`Gemini TTS failed (${model}, voice ${voice.name ?? "Charon"}): ${firstError} / ${body?.error?.message ?? `HTTP ${res.status}`}`);
  }
  const buf = Buffer.from(audio.data, "base64");
  const isWav = buf.subarray(0, 4).toString() === "RIFF";
  const rate = Number(/rate=(\d+)/.exec(audio.mime)?.[1] ?? 24000);
  return isWav ? buf : pcmToWav(buf, rate);
}
async function geminiClip({ id, spoken, voice, file }) {
  const wav = file.replace(/\.[^.]+$/, ".wav");
  try {
    fs.writeFileSync(wav, await geminiSpeak({ text: spoken, voice }));
  } catch (e) {
    throw new Error(`scene "${id}": ${e.message}`);
  }
  const seconds = probeSeconds(wav);
  return { media: wav, seconds, cues: estimateCues(spoken, seconds) };
}

async function sapiClip({ id, spoken, voice, file }) {
  if (process.platform !== "win32") throw new Error("voice.engine 'sapi' only works on Windows.");
  const wav = file.replace(/\.[^.]+$/, ".wav");
  const txt = file.replace(/\.[^.]+$/, ".txt");
  fs.writeFileSync(txt, spoken, "utf-8");
  const rate = Number.isFinite(voice.sapiRate) ? voice.sapiRate : 0; // -10..10
  // an edge voice name (…Neural) means "no preference" for SAPI
  const sapiName = voice.sapiName ?? (voice.name && !/Neural$/.test(voice.name) ? voice.name : null);
  const ps = `Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; ${sapiName ? `$s.SelectVoice('${sapiName.replace(/'/g, "''")}');` : ""} $s.Rate = ${rate}; $s.SetOutputToWaveFile('${wav.replace(/'/g, "''")}'); $s.Speak([IO.File]::ReadAllText('${txt.replace(/'/g, "''")}')); $s.Dispose()`;
  const r = await runAsync("powershell", ["-NoProfile", "-Command", ps]);
  if (r.status !== 0) throw new Error(`SAPI voice failed on scene "${id}": ${r.stderr.slice(-600)}`);
  const seconds = probeSeconds(wav);
  return { media: wav, seconds, cues: estimateCues(spoken, seconds) };
}

/** Voice-over for every scene: cache first, then one edge batch and/or parallel SAPI. */
async function voiceOver(scenes, cfg, out, py) {
  const results = new Array(scenes.length);
  const edgeJobs = [], sapiJobs = [], geminiJobs = [];
  scenes.forEach((s, i) => {
    const voice = merge(cfg.voice, s.voice);
    const file = path.join(out, "audio", `${String(i).padStart(2, "0")}-${s.id}.mp3`);
    if (s.audio) {
      const seconds = probeSeconds(s.audio);
      // an .srt beside the audio file (same name) carries measured cue times, e.g. word-aligned from a transcript;
      // without it the cues are spread over the whole file, silent lead-in included (a long tour: 1.3-1.8 s early)
      const srt = s.audio.replace(/\.[^.]+$/, ".srt");
      const timed = fs.existsSync(srt) ? parseSrt(fs.readFileSync(srt, "utf-8")) : [];
      results[i] = { file: path.resolve(s.audio), seconds, cues: timed.length ? timed : s.say ? estimateCues(s.say, seconds) : [], cached: false };
      return;
    }
    if (!s.say || voice.engine === "none") { results[i] = { file: null, seconds: (s.minMs ?? 0) / 1000, cues: [], cached: false }; return; }
    if (!["edge", "sapi", "gemini"].includes(voice.engine)) throw new Error(`Unknown voice.engine "${voice.engine}" (use edge, gemini, sapi or none; or give the scene an audio file).`);
    const spoken = applyPronounce(s.say.trim(), cfg.pronounce);
    const key = ttsKey(voice, spoken);
    const hit = cfg.cache ? fromCache(key, file, cfg.pronounce) : null;
    if (hit) { results[i] = hit; return; }
    ({ edge: edgeJobs, sapi: sapiJobs, gemini: geminiJobs })[voice.engine].push({ i, id: s.id, spoken, voice, file, key });
  });
  const finish = (job, r) => {
    if (cfg.cache) toCache(job.key, r.media, r.seconds, r.cues, job.spoken);
    results[job.i] = { file: r.media, seconds: r.seconds, cues: r.cues.map((c) => ({ ...c, text: undoPronounce(c.text, cfg.pronounce) })), cached: false };
  };
  const work = [];
  if (edgeJobs.length) work.push(edgeBatch(edgeJobs, py, cfg.ttsConcurrency).then((rs) => rs.forEach((r, k) => finish(edgeJobs[k], r))));
  if (sapiJobs.length) work.push(pool(sapiJobs, 3, async (j) => finish(j, await sapiClip(j))));
  if (geminiJobs.length) work.push(pool(geminiJobs, 4, async (j) => finish(j, await geminiClip(j))));
  await Promise.all(work);
  return results;
}

// ---------------------------------------------------------------- in-page cursor
function cursorInit(opts) {
  const install = () => {
    if (!opts.show || document.getElementById("__demo_cursor")) return;
    const c = document.createElement("div");
    c.id = "__demo_cursor";
    c.innerHTML = `<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2.5l6.8 18.2 2.6-7.4 7.4-2.6z" fill="${opts.color}" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>`;
    Object.assign(c.style, { position: "fixed", zIndex: "2147483647", pointerEvents: "none", transform: "translate(-4px,-3px)" });
    let pos = { x: -40, y: -40 };
    try { pos = JSON.parse(sessionStorage.getItem("__demo_cpos") || "null") || pos; } catch {}
    c.style.left = pos.x + "px";
    c.style.top = pos.y + "px";
    document.documentElement.appendChild(c);
    document.addEventListener("mousemove", (e) => {
      c.style.left = e.clientX + "px";
      c.style.top = e.clientY + "px";
      try { sessionStorage.setItem("__demo_cpos", JSON.stringify({ x: e.clientX, y: e.clientY })); } catch {}
    }, true);
    document.addEventListener("mousedown", (e) => {
      const r = document.createElement("div");
      Object.assign(r.style, { position: "fixed", left: e.clientX - 20 + "px", top: e.clientY - 20 + "px", width: "40px", height: "40px", borderRadius: "50%", background: opts.ripple, border: `2px solid ${opts.rippleBorder}`, zIndex: "2147483646", pointerEvents: "none", transition: "transform .45s ease-out, opacity .45s ease-out" });
      document.documentElement.appendChild(r);
      requestAnimationFrame(() => { r.style.transform = "scale(1.7)"; r.style.opacity = "0"; });
      setTimeout(() => r.remove(), 500);
    }, true);
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", install);
  else install();
}

// ---------------------------------------------------------------- demo helpers (the "d" object)
function makeHelpers(page, cfg, lang) {
  const mouse = { x: -40, y: -40 };
  const L = (x) => (typeof x === "string" ? page.locator(x).first() : x);
  const pause = (ms) => page.waitForTimeout(ms);
  const ensureMouse = async () => {
    if (mouse.x < 0) { mouse.x = cfg.vp.width / 2; mouse.y = cfg.vp.height / 2; await page.mouse.move(mouse.x, mouse.y); }
  };
  const box = async (target) => {
    const loc = L(target);
    await loc.scrollIntoViewIfNeeded();
    let b = await loc.boundingBox();
    if (!b) throw new Error(`not visible: ${target}`);
    // "In view" can still mean under a sticky header or a phone's bottom nav: centre it instead.
    if (b.y < cfg.vp.height * 0.1 || b.y + b.height > cfg.vp.height * 0.82) {
      await loc.evaluate((el) => el.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }));
      await pause(250);
      b = (await loc.boundingBox()) ?? b;
    }
    return b;
  };

  const d = {
    page,
    lang,
    pause,
    /** Glide the visible cursor to the element's centre. */
    async moveTo(target, { settle = 250 } = {}) {
      const b = await box(target);
      const x = b.x + b.width / 2, y = b.y + b.height / 2;
      await ensureMouse();
      const dist = Math.hypot(x - mouse.x, y - mouse.y);
      // cursorStep: pixels per mouse-move event (default 18; larger = quicker glide, e.g. 40 for a tightly timed tour)
      await page.mouse.move(x, y, { steps: Math.max(10, Math.round(dist / (cfg.cursorStep ?? 18))) });
      mouse.x = x; mouse.y = y;
      await pause(settle);
    },
    /** Move there and click (a ripple shows the click). */
    async click(target) {
      await d.moveTo(target);
      await page.mouse.down();
      await page.mouse.up();
      await pause(350);
    },
    /** Click a field and type visibly. Use d.fill for inputs that don't take typing (date, color). */
    async type(target, text, { delay = cfg.typingDelayMs, clear = false } = {}) {
      await d.click(target);
      if (clear) await L(target).fill("");
      await page.keyboard.type(text, { delay });
      await pause(250);
    },
    async fill(target, value) {
      await d.moveTo(target);
      await L(target).fill(value);
      await pause(400);
    },
    /** Native <select>: move to it and pick the option whose text matches. */
    async choose(target, optionText) {
      await d.moveTo(target);
      const sel = L(target);
      const value = await sel.locator("option", { hasText: optionText }).first().getAttribute("value");
      await sel.selectOption(value ?? "");
      await pause(400);
    },
    /** Smooth wheel scroll by dy pixels (negative = up). */
    async scroll(dy, steps = 6) {
      await ensureMouse();
      for (let i = 0; i < steps; i++) { await page.mouse.wheel(0, dy / steps); await pause(90); }
      await pause(300);
    },
    /** Click a link/button and wait for the URL to match (string glob, RegExp, or path). */
    async navClick(target, url) {
      await d.click(target);
      if (url) await page.waitForURL(typeof url === "string" && url.startsWith("/") ? (u) => u.pathname === url : url);
      await page.waitForLoadState("networkidle").catch(() => {});
      await pause(300);
    },
    async goto(url) {
      await page.goto(url.startsWith("http") || url.startsWith("about:") ? url : cfg.baseUrl.replace(/\/$/, "") + url);
      await page.waitForLoadState("networkidle").catch(() => {});
    },
    /** Press a key combo and show it as on-screen keycaps, e.g. d.press("Control+K"). */
    async press(keys, { ms = 1400 } = {}) {
      const label = keys.split("+").map((k) => ({ Control: "Ctrl", Meta: process.platform === "darwin" ? "⌘" : "Win", Alt: "Alt", Shift: "Shift", Enter: "Enter", Escape: "Esc" })[k] ?? k.toUpperCase());
      await page.evaluate(({ label, ms }) => {
        const w = document.createElement("div");
        Object.assign(w.style, { position: "fixed", left: "50%", bottom: "8%", transform: "translateX(-50%)", display: "flex", gap: "8px", zIndex: "2147483646", pointerEvents: "none", transition: "opacity .3s", fontFamily: "Segoe UI, Inter, system-ui, sans-serif" });
        for (const k of label) {
          const cap = document.createElement("span");
          cap.textContent = k;
          Object.assign(cap.style, { background: "rgba(17,24,39,.88)", color: "#fff", padding: "8px 14px", borderRadius: "10px", fontSize: "20px", fontWeight: "600", boxShadow: "0 4px 14px rgba(0,0,0,.25), inset 0 -3px 0 rgba(255,255,255,.12)" });
          w.appendChild(cap);
        }
        document.documentElement.appendChild(w);
        setTimeout(() => { w.style.opacity = "0"; setTimeout(() => w.remove(), 350); }, ms);
      }, { label, ms });
      await pause(350);
      await page.keyboard.press(keys);
      await pause(500);
    },
    /** Draw a glowing outline around an element for ms (pointing without clicking). */
    async highlight(target, ms = 1600, color = "rgba(99,91,255,.9)") {
      const b = await box(target);
      await page.evaluate(({ b, ms, color }) => {
        const h = document.createElement("div");
        Object.assign(h.style, { position: "fixed", left: b.x - 6 + "px", top: b.y - 6 + "px", width: b.width + 12 + "px", height: b.height + 12 + "px", border: `3px solid ${color}`, borderRadius: "12px", boxShadow: `0 0 0 6px ${color.replace(/[\d.]+\)$/, ".18)")}`, zIndex: "2147483645", pointerEvents: "none", transition: "opacity .3s" });
        document.documentElement.appendChild(h);
        setTimeout(() => { h.style.opacity = "0"; setTimeout(() => h.remove(), 350); }, ms);
      }, { b, ms, color });
      await pause(Math.min(ms, 600));
    },
    /** A speech-bubble note pointing at an element (readable with the sound off). Non-blocking. */
    async callout(target, text, { ms = 2800, bg = "#111827", fg = "#fff", position = "auto" } = {}) {
      const b = await box(target);
      await page.evaluate(({ b, text, ms, bg, fg, position }) => {
        const vw = innerWidth, vh = innerHeight;
        const below = position === "below" || (position !== "above" && b.y + b.height + 90 < vh);
        const el = document.createElement("div");
        el.textContent = text;
        Object.assign(el.style, { position: "fixed", maxWidth: Math.min(340, vw - 24) + "px", background: bg, color: fg, padding: "10px 14px", borderRadius: "12px", font: "600 15px/1.35 Segoe UI, Inter, system-ui, sans-serif", boxShadow: "0 10px 30px rgba(0,0,0,.25)", zIndex: "2147483646", pointerEvents: "none", opacity: "0", transition: "opacity .25s, transform .25s", transform: `translateY(${below ? "-6px" : "6px"})` });
        document.documentElement.appendChild(el);
        const r = el.getBoundingClientRect();
        const left = Math.max(12, Math.min(vw - r.width - 12, b.x + b.width / 2 - r.width / 2));
        el.style.left = left + "px";
        el.style.top = (below ? b.y + b.height + 14 : b.y - r.height - 14) + "px";
        const arrow = document.createElement("div");
        Object.assign(arrow.style, { position: "absolute", width: "12px", height: "12px", background: bg, transform: "rotate(45deg)", left: Math.max(10, Math.min(r.width - 22, b.x + b.width / 2 - left - 6)) + "px", [below ? "top" : "bottom"]: "-6px" });
        el.appendChild(arrow);
        requestAnimationFrame(() => { el.style.opacity = "1"; el.style.transform = "none"; });
        setTimeout(() => { el.style.opacity = "0"; setTimeout(() => el.remove(), 300); }, ms);
      }, { b, text, ms, bg, fg, position });
      await pause(400);
    },
    /** Smoothly zoom the view into an element, hold, and zoom back out. Don't click while zoomed. */
    async zoom(target, { scale = 1.6, ms = 2200, duration = 700, parkCursor = true } = {}) {
      const b = await box(target);
      if (parkCursor) {
        // move the cursor just off the element so it doesn't cover what we zoom into
        await ensureMouse();
        const x = Math.min(cfg.vp.width - 10, b.x + b.width + 24), y = Math.min(cfg.vp.height - 10, b.y + b.height + 24);
        await page.mouse.move(x, y, { steps: 12 });
        mouse.x = x; mouse.y = y;
      }
      await page.evaluate(({ b, scale, duration }) => {
        const root = document.documentElement;
        root.dataset.demoZoomPrev = root.style.transform || "";
        root.style.transformOrigin = `${b.x + b.width / 2 + scrollX}px ${b.y + b.height / 2 + scrollY}px`;
        root.style.transition = `transform ${duration}ms cubic-bezier(.2,.7,.2,1)`;
        root.style.transform = `scale(${scale})`;
      }, { b, scale, duration });
      await pause(duration + ms);
      await page.evaluate(({ duration }) => {
        const root = document.documentElement;
        root.style.transform = root.dataset.demoZoomPrev || "";
        setTimeout(() => { root.style.transition = ""; root.style.transformOrigin = ""; }, duration + 50);
      }, { duration });
      await pause(duration + 100);
    },
    /** True when the element exists (for optional steps that depend on live data). */
    async exists(target) {
      return (await L(target).count()) > 0;
    },
    /** Full-screen title card on a blank page (logo image optional). Use d.goto afterwards. */
    async titleCard({ title, subtitle = "", ms = 800, bg = "linear-gradient(135deg,#1e1b4b,#4f46e5)", fg = "#fff", logo = null }) {
      const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
      let logoTag = "";
      if (logo) {
        const ext = path.extname(logo).slice(1).toLowerCase().replace("jpg", "jpeg").replace("svg", "svg+xml");
        logoTag = `<img src="data:image/${ext};base64,${fs.readFileSync(logo).toString("base64")}" style="height:${Math.round(Math.min(cfg.vp.width, cfg.vp.height) / 6)}px;margin-bottom:24px">`;
      }
      const unit = Math.min(cfg.vp.width, cfg.vp.height);
      // One navigation to a self-contained page: drawing over the live app leaves its scripts (and
      // CSP) running, and passing through about:blank flashes white on camera.
      const html = `<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;height:100vh;display:grid;place-items:center;background:${bg};color:${fg};font-family:Segoe UI,Inter,system-ui,sans-serif;text-align:center;padding:0 6vw;box-sizing:border-box"><div>${logoTag}<div style="font-size:${Math.round(unit / 9)}px;font-weight:800;letter-spacing:-.02em;line-height:1.1">${esc(title)}</div><div style="margin-top:${Math.round(unit / 40)}px;font-size:${Math.round(unit / 26)}px;opacity:.85">${esc(subtitle)}</div></div></body></html>`;
      await page.goto("data:text/html;charset=utf-8," + encodeURIComponent(html));
      await pause(ms);
    },
  };
  return d;
}

// ---------------------------------------------------------------- spec resolution
function resolveForLang(spec, lang) {
  const L = spec.languages?.[lang] ?? {};
  const pick = (v, what, id) => {
    if (v == null || typeof v === "string") return v;
    if (lang && v[lang] != null) return v[lang];
    if (!lang && Object.keys(v).length === 1) return Object.values(v)[0];
    throw new Error(`scene "${id}" has no ${what} for language "${lang ?? "(none)"}". Add it, or run with --lang <code>.`);
  };
  const baseName = spec.fileName ?? DEFAULTS.fileName;
  return {
    ...DEFAULTS,
    ...spec,
    ...L,
    voice: merge(merge(DEFAULTS.voice, spec.voice), L.voice),
    cursor: merge(DEFAULTS.cursor, spec.cursor),
    pronounce: merge(spec.pronounce, L.pronounce),
    output: lang && spec.languages ? path.join(spec.output ?? DEFAULTS.output, lang) : spec.output ?? DEFAULTS.output,
    fileName: L.fileName ?? (lang && spec.languages ? baseName.replace(/(\.[^.]+)$/, `-${lang}$1`) : baseName),
    scenes: spec.scenes.map((s) => {
      let say = pick(s.say, "narration (say)", s.id);
      if (say && (L.darija ?? spec.darija)) say = darijaNormalize(say);
      return { ...s, say, chapter: pick(s.chapter, "chapter", s.id) };
    }),
  };
}

// ---------------------------------------------------------------- main
export async function recordDemo(spec, { dry = false, only = null, lang = null, draft = false, noCache = false } = {}) {
  if (!spec.baseUrl) throw new Error("spec.baseUrl is required");
  if (!Array.isArray(spec.scenes) || !spec.scenes.length) throw new Error("spec.scenes must be a non-empty array");
  const ids = new Set();
  for (const s of spec.scenes) {
    if (!s.id || ids.has(s.id)) throw new Error(`every scene needs a unique id (problem: ${s.id})`);
    ids.add(s.id);
  }
  if (lang && spec.languages && !spec.languages[lang]) throw new Error(`language "${lang}" is not in spec.languages (${Object.keys(spec.languages).join(", ")})`);
  const cfg = resolveForLang(spec, lang);
  if (draft) cfg.quality = "draft";
  if (noCache) cfg.cache = false;
  const scenes = only ? cfg.scenes.filter((s) => only.includes(s.id)) : cfg.scenes;
  const vp = typeof cfg.viewport === "string" ? VIEWPORTS[cfg.viewport] : cfg.viewport;
  if (!vp) throw new Error(`unknown viewport "${cfg.viewport}" (${Object.keys(VIEWPORTS).join(", ")}, or {width,height})`);
  cfg.vp = vp;
  const q = QUALITY[cfg.quality] ?? QUALITY.final;
  const T = { start: Date.now() };
  const lap = (k) => { T[k] = (Date.now() - T.last) / 1000; T.last = Date.now(); };
  T.last = T.start;

  const out = path.resolve(cfg.output);
  fs.rmSync(out, { recursive: true, force: true });
  fs.mkdirSync(path.join(out, "audio"), { recursive: true });
  need("ffmpeg", "Install ffmpeg (Windows: choco install ffmpeg / winget install Gyan.FFmpeg; macOS: brew install ffmpeg).");
  const py = findPython(cfg.python);

  // 1. voice-over, in parallel, cached
  console.log(`${lang ? `[${lang}] ` : ""}voice-over (${cfg.voice.engine}${cfg.voice.engine === "edge" ? " " + cfg.voice.name : ""}${dry ? "" : `, ${cfg.quality}`})…`);
  const audio = await voiceOver(scenes, cfg, out, py);
  lap("voice");
  const voiceTotal = audio.reduce((a, b) => a + b.seconds, 0);
  const cachedCount = audio.filter((a) => a.cached).length;
  const minRecord = scenes.reduce((a, s, i) => a + Math.max(audio[i].seconds + (s.gapMs ?? cfg.gapMs) / 1000, (s.minMs ?? 0) / 1000), 0) + cfg.tailMs / 1000;
  console.log(`  ${scenes.length} scenes, ${voiceTotal.toFixed(1)}s of narration, ${cachedCount} from cache, ${T.voice.toFixed(1)}s`);
  if (dry) {
    scenes.forEach((s, i) => console.log(`  ${s.id.padEnd(18)} ${audio[i].seconds.toFixed(1).padStart(5)}s${audio[i].cached ? " (cached)" : ""}${s.chapter ? `  [chapter: ${s.chapter}]` : ""}`));
    console.log(`  video will be at least ${fmtClock(minRecord)} long; recording takes that long in real time, plus setup, cleanup and encoding.`);
    return { dry: true, out, audio, minRecordSeconds: minRecord };
  }

  // 2. record
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch(cfg.headed ? { headless: false } : {});
  const contextOptions = { viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: vp.deviceScaleFactor ?? 1, isMobile: !!vp.isMobile, hasTouch: !!vp.hasTouch, ...cfg.browser };
  const offCamera = async () => browser.newContext(contextOptions);
  const hookArgs = { browser, newContext: offCamera, env, baseUrl: cfg.baseUrl, lang };
  const starts = [];
  const timeline = [];
  const rawVideo = path.join(out, "raw.webm");
  try {
    if (cfg.setup) { console.log("setup (off camera)…"); await cfg.setup(hookArgs); }
    lap("setup");
    const ctx = await browser.newContext({ ...contextOptions, recordVideo: { dir: path.join(out, "raw"), size: { width: vp.width, height: vp.height } } });
    await ctx.addInitScript(cursorInit, cfg.cursor);
    const page = await ctx.newPage();
    const t0 = Date.now();
    const d = makeHelpers(page, cfg, lang);
    if (cfg.start) await cfg.start(d);
    else await d.goto("/");
    for (const [i, s] of scenes.entries()) {
      const begin = Date.now();
      starts.push((begin - t0) / 1000);
      process.stdout.write(`  scene ${s.id}… `);
      try {
        if (s.run) await s.run(d);
      } catch (e) {
        await page.screenshot({ path: path.join(out, `FAILED-${s.id}.png`) }).catch(() => {});
        throw new Error(`scene "${s.id}" failed: ${e.message.split("\n")[0]} (screenshot: FAILED-${s.id}.png)`);
      }
      const hold = Math.max(audio[i].seconds * 1000 + (s.gapMs ?? cfg.gapMs), s.minMs ?? 0) - (Date.now() - begin);
      if (hold > 0) await page.waitForTimeout(hold);
      const took = (Date.now() - begin) / 1000;
      timeline.push({ id: s.id, start: +starts[i].toFixed(2), seconds: +took.toFixed(2), narration: +audio[i].seconds.toFixed(2) });
      console.log(`${took.toFixed(1)}s (voice ${audio[i].seconds.toFixed(1)}s)${took > audio[i].seconds + 4 ? "  ← long silence: shorten actions or add narration" : ""}`);
    }
    await page.waitForTimeout(cfg.tailMs);
    const video = page.video();
    await ctx.close();
    fs.renameSync(await video.path(), rawVideo);
    lap("record");
  } finally {
    if (cfg.cleanup) {
      try { console.log("cleanup (off camera)…"); await cfg.cleanup(hookArgs); }
      catch (e) { console.error("CLEANUP FAILED — remove the demo data by hand:", e.message); }
    }
    lap("cleanup");
    await browser.close();
  }
  const rawSeconds = probeSeconds(rawVideo);

  // 3. subtitles and chapters
  const cues = [];
  audio.forEach((a, i) => a.cues.forEach((c) => cues.push({ start: c.start + starts[i], end: c.end + starts[i], text: c.text })));
  const stem = cfg.fileName.replace(/\.[^.]+$/, "");
  const srtFile = path.join(out, `${stem}.srt`);
  fs.writeFileSync(srtFile, cues.map((c, i) => `${i + 1}\n${toSrtTime(c.start)} --> ${toSrtTime(c.end)}\n${c.text}\n`).join("\n"), "utf-8");

  const chapters = [];
  // consecutive scenes with the same chapter title make one chapter (the list repeated "Hand-offs" twice)
  scenes.forEach((s, i) => { if (s.chapter && s.chapter !== chapters.at(-1)?.title) chapters.push({ title: s.chapter, start: chapters.length ? starts[i] : 0 }); });
  chapters.forEach((c, i) => (c.end = i + 1 < chapters.length ? chapters[i + 1].start : rawSeconds));
  // YouTube ignores the whole chapter list when any chapter is shorter than 10 s
  for (const c of chapters) if (c.end - c.start < 10) console.log(`  warning: chapter "${c.title}" is ${(c.end - c.start).toFixed(1)} s; YouTube needs 10 s or more for every chapter`);
  let chapterFile = null;
  if (chapters.length) {
    chapterFile = path.join(out, "chapters.ffmeta");
    const esc = (t) => t.replace(/([=;#\\\n])/g, "\\$1");
    fs.writeFileSync(chapterFile, ";FFMETADATA1\n" + chapters.map((c) => `[CHAPTER]\nTIMEBASE=1/1000\nSTART=${Math.round(c.start * 1000)}\nEND=${Math.round(c.end * 1000)}\ntitle=${esc(c.title)}\n`).join(""), "utf-8");
    fs.writeFileSync(path.join(out, `${stem}.chapters.txt`), chapters.map((c) => `${fmtClock(c.start)} ${c.title}`).join("\n") + "\n", "utf-8");
  }

  // 4. mix
  const final = path.join(out, cfg.fileName);
  const inputs = [];
  const addInput = (...a) => { inputs.push(...a); return inputs.filter((x) => x === "-i").length - 1; };
  addInput("-i", rawVideo);
  const parts = [];
  const voiced = audio.map((a, i) => ({ ...a, i })).filter((a) => a.file);
  voiced.forEach((a, k) => {
    const idx = addInput("-i", a.file);
    const ms = Math.round(starts[a.i] * 1000);
    parts.push(`[${idx}:a]adelay=${ms}|${ms},aformat=sample_rates=48000:channel_layouts=stereo[v${k}]`);
  });
  let audioOut = null;
  if (voiced.length) {
    parts.push(`${voiced.map((_, k) => `[v${k}]`).join("")}amix=inputs=${voiced.length}:normalize=0,apad[voice]`);
    audioOut = "[voice]";
  }
  if (cfg.music?.file) {
    const mi = addInput("-stream_loop", "-1", "-i", path.resolve(cfg.music.file));
    const fin = cfg.music.fadeIn ?? 1.5, fout = cfg.music.fadeOut ?? 2.5;
    parts.push(`[${mi}:a]volume=${cfg.music.volume ?? 0.12},aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:${rawSeconds.toFixed(2)},afade=t=in:d=${fin},afade=t=out:st=${Math.max(0, rawSeconds - fout).toFixed(2)}:d=${fout}[m]`);
    if (audioOut && cfg.music.duck !== false) {
      parts.push(`[voice]asplit=2[vx][vs]`, `[m][vs]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[md]`, `[vx][md]amix=inputs=2:normalize=0:duration=first[mix]`);
      audioOut = "[mix]";
    } else if (audioOut) {
      parts.push(`[voice][m]amix=inputs=2:normalize=0:duration=first[mix]`);
      audioOut = "[mix]";
    } else {
      parts.push(`[m]apad[mix]`);
      audioOut = "[mix]";
    }
  }
  if (audioOut && cfg.loudness != null) {
    parts.push(`${audioOut}loudnorm=I=${cfg.loudness}:TP=-1.5:LRA=11,aresample=48000[norm]`);
    audioOut = "[norm]";
  }
  const softSubs = cfg.subtitles === "soft" && cues.length > 0;
  const subIndex = softSubs ? addInput("-i", path.basename(srtFile)) : -1;
  const chapIndex = chapterFile ? addInput("-i", path.basename(chapterFile)) : -1;
  const vf = ["scale=trunc(iw/2)*2:trunc(ih/2)*2"];
  let burnFile = null;
  if (cfg.subtitles === "burn" && cues.length) {
    // Burned captions: short single lines (two-line boxes overlap, and social captions read best
    // as one line), timed across each cue by length. The .srt deliverable keeps full sentences.
    const portrait = vp.height > vp.width;
    const maxChars = cfg.subtitleMaxChars ?? (portrait ? 30 : 60);
    const burnCues = [];
    for (const c of cues) {
      const words = c.text.split(/\s+/).filter(Boolean);
      const lines = [];
      let cur = "";
      for (const w of words) {
        if (cur && (cur + " " + w).length > maxChars) { lines.push(cur); cur = w; } else cur = cur ? cur + " " + w : w;
      }
      if (cur) lines.push(cur);
      const total = lines.reduce((a, l) => a + l.length, 0) || 1;
      let t = c.start;
      for (const l of lines) {
        const dur = ((c.end - c.start) * l.length) / total;
        burnCues.push({ start: t, end: t + dur, text: l });
        t += dur;
      }
    }
    burnFile = path.join(out, `${stem}.burn.srt`);
    fs.writeFileSync(burnFile, burnCues.map((c, i) => `${i + 1}\n${toSrtTime(c.start)} --> ${toSrtTime(c.end)}\n${c.text}\n`).join("\n"), "utf-8");
    // libass sizes are on a 288-line canvas, not pixels: ~14 reads well at 16:9, ~9 on a phone.
    // On portrait video, captions sit higher: feeds (TikTok, Reels, Shorts) put their own buttons at the bottom.
    const size = cfg.subtitleSize ?? (portrait ? 9 : 14);
    const margin = cfg.subtitleMargin ?? (portrait ? 58 : 18);
    // subtitleBox: the box colour as ASS &HAABBGGRR (default half-transparent black; "&H00161211" = solid dark, which
    // also hides the faint seam marks a see-through box shows along its top edge on busy screens)
    const box = cfg.subtitleBox ?? "&H70000000";
    // BorderStyle=4 (libass): one box behind the whole line. BorderStyle=3 drew a box per glyph, whose uneven tops
    // showed as faint marks above the caption (a long-tour review).
    vf.push(`subtitles=${path.basename(burnFile)}:force_style='FontName=Arial,FontSize=${size},PrimaryColour=&H00FFFFFF,BackColour=${box},OutlineColour=${box},BorderStyle=4,Outline=3,Shadow=0,MarginV=${margin},MarginL=12,MarginR=12'`);
  }
  let videoCodec = ["-c:v", "libx264", "-preset", q.preset, "-crf", String(cfg.crf ?? q.crf)];
  const hw = { videotoolbox: "h264_videotoolbox", nvenc: "h264_nvenc", qsv: "h264_qsv" }[cfg.encoder];
  if (hw) {
    if (hasEncoder(hw)) {
      const bitrate = Math.round((vp.width * vp.height * 30 * (cfg.quality === "draft" ? 0.07 : 0.12)) / 1000);
      videoCodec = ["-c:v", hw, "-b:v", `${bitrate}k`];
    } else console.warn(`  encoder "${cfg.encoder}" (${hw}) isn't available in this ffmpeg; using x264.`);
  }
  const buildArgs = (codec) => {
    const args = ["-y", ...inputs];
    if (parts.length) args.push("-filter_complex", parts.join(";"));
    args.push("-map", "0:v");
    if (audioOut) args.push("-map", audioOut);
    if (softSubs) args.push("-map", `${subIndex}:s`, "-c:s", "mov_text", "-metadata:s:s:0", `language=${cfg.subtitleLanguage}`);
    if (chapterFile) args.push("-map_metadata", String(chapIndex), "-map_chapters", String(chapIndex));
    args.push("-vf", vf.join(","), ...codec, "-pix_fmt", "yuv420p", "-r", "30");
    if (audioOut) args.push("-c:a", "aac", "-b:a", "160k", "-metadata:s:a:0", `language=${cfg.subtitleLanguage}`);
    args.push("-movflags", "+faststart", "-t", rawSeconds.toFixed(2), path.basename(final));
    return args;
  };
  let ff = run("ffmpeg", buildArgs(videoCodec), { cwd: out });
  if (ff.status !== 0 && videoCodec[1] !== "libx264") {
    // listed hardware encoders can still fail at runtime (no GPU or driver): fall back to software
    console.warn(`  ${videoCodec[1]} failed at runtime; re-encoding with x264.`);
    videoCodec = ["-c:v", "libx264", "-preset", q.preset, "-crf", String(cfg.crf ?? q.crf)];
    ff = run("ffmpeg", buildArgs(videoCodec), { cwd: out });
  }
  if (ff.status !== 0) throw new Error("ffmpeg mix failed:\n" + ff.stderr.slice(-2500));
  lap("encode");

  // 5. extras: thumbnail, GIF
  const duration = probeSeconds(final);
  const sceneTime = (sel, fallback) => {
    const i = sel?.scene ? scenes.findIndex((s) => s.id === sel.scene) : -1;
    return Math.min(duration - 0.1, (i > -1 ? starts[i] : fallback) + (sel?.offset ?? 0));
  };
  let thumb = null;
  if (cfg.thumbnail) {
    thumb = path.join(out, `${stem}.thumbnail.jpg`);
    const at = sceneTime(typeof cfg.thumbnail === "object" ? cfg.thumbnail : null, scenes.length > 1 ? starts[1] + 1.5 : duration / 2);
    run("ffmpeg", ["-v", "error", "-y", "-ss", at.toFixed(2), "-i", path.basename(final), "-frames:v", "1", "-q:v", "2", path.basename(thumb)], { cwd: out });
  }
  let gif = null;
  if (cfg.gif) {
    const g = typeof cfg.gif === "object" ? cfg.gif : {};
    const at = sceneTime(g, scenes.length > 1 ? starts[1] : 0);
    gif = path.join(out, `${stem}.preview.gif`);
    const w = g.width ?? Math.min(640, vp.width), fps = g.fps ?? 12, secs = g.seconds ?? 8;
    run("ffmpeg", ["-v", "error", "-y", "-ss", at.toFixed(2), "-t", String(secs), "-i", path.basename(final), "-vf", `fps=${fps},scale=${w}:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4`, path.basename(gif)], { cwd: out });
  }
  lap("extras");

  // 6. QA material
  const every = Math.max(0.25, duration / 24);
  run("ffmpeg", ["-v", "error", "-y", "-i", path.basename(final), "-vf", `fps=1/${every.toFixed(2)},scale=426:-1,tile=4x6`, "-frames:v", "1", "contact-sheet.png"], { cwd: out });
  const vol = run("ffmpeg", ["-i", path.basename(final), "-af", "volumedetect", "-vn", "-f", "null", "-"], { cwd: out }).stderr;
  const mean = vol.match(/mean_volume: ([-\d.]+) dB/)?.[1];
  const max = vol.match(/max_volume: ([-\d.]+) dB/)?.[1];
  const total = (Date.now() - T.start) / 1000;
  const summary = {
    video: final,
    language: lang,
    subtitles: srtFile,
    chapters: chapters.length ? chapters.map((c) => ({ title: c.title, start: +c.start.toFixed(2) })) : null,
    thumbnail: thumb,
    gif,
    contactSheet: path.join(out, "contact-sheet.png"),
    seconds: +duration.toFixed(1),
    sizeMB: +(fs.statSync(final).size / 1048576).toFixed(1),
    viewport: vp,
    voice: cfg.voice,
    quality: cfg.quality,
    encoder: videoCodec[1],
    audio: mean ? { meanDb: +mean, maxDb: +max } : "no audio track",
    generation: { totalSeconds: +total.toFixed(1), voice: T.voice, setup: T.setup, record: T.record, cleanup: T.cleanup, encode: T.encode, extras: T.extras, voiceFromCache: cachedCount },
    timeline,
  };
  fs.writeFileSync(path.join(out, "summary.json"), JSON.stringify(summary, null, 2));
  fs.rmSync(path.join(out, "raw"), { recursive: true, force: true });
  if (chapterFile) fs.rmSync(chapterFile, { force: true });
  if (burnFile) fs.rmSync(burnFile, { force: true });
  console.log(`\ndone: ${final}`);
  console.log(`  ${fmtClock(summary.seconds)} video, ${summary.sizeMB} MB, ${cfg.quality} (${videoCodec[1]}), audio mean ${mean ?? "-"} dB / max ${max ?? "-"} dB`);
  console.log(`  took ${fmtClock(total)}: voice ${T.voice.toFixed(0)}s, setup ${T.setup.toFixed(0)}s, recording ${T.record.toFixed(0)}s, cleanup ${T.cleanup.toFixed(0)}s, encoding ${T.encode.toFixed(0)}s, extras ${T.extras.toFixed(0)}s`);
  console.log(`  contact sheet: ${summary.contactSheet}${thumb ? `\n  thumbnail: ${thumb}` : ""}${gif ? `\n  gif: ${gif}` : ""}${chapters.length ? `\n  chapters: ${path.join(out, `${stem}.chapters.txt`)}` : ""}`);
  // A CPU-starved recorder drops frames without filling the time, so the picture drifts ahead of the voice (a long tour:
  // take 5: 12 s short by the end). A good take is a little longer than its timeline, never shorter.
  const lastScene = summary.timeline?.at(-1);
  if (lastScene && summary.seconds < lastScene.start + lastScene.seconds) {
    console.log(`  RECORDING FAILED: video ${summary.seconds.toFixed(1)} s for a ${(lastScene.start + lastScene.seconds).toFixed(1)} s timeline: frames were dropped (another heavy job running?). Record again with the machine idle.`);
  }
  return summary;
}

/** Records every language in spec.languages one after another. */
export async function recordAllLanguages(spec, opts = {}) {
  const langs = Object.keys(spec.languages ?? {});
  if (!langs.length) return [await recordDemo(spec, opts)];
  const results = [];
  for (const lang of langs) results.push(await recordDemo(spec, { ...opts, lang }));
  return results;
}

export const _internal = { estimateCues, parseSrt, toSrtTime, applyPronounce, undoPronounce, resolveForLang, darijaNormalize };
