#!/usr/bin/env node
// Google Gemini text-to-speech for a timeline (same contract as eleven_tts.mjs: fills lines[].audio, caches by content).
// Reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment; never prints it. Key: aistudio.google.com/apikey.
//   node google_tts.mjs --voices [--all]                         the 30 built-in voices (--all: also the account's extended library)
//   node google_tts.mjs --sample Charon,Orus,Alnilam ["text"] [--style "..."]   one sample per voice to ./voiceover/samples/
//   node google_tts.mjs <timeline.json> [--only v1,v8] [--extra-style "a little faster"] [--force]
//   node google_tts.mjs <timeline.json> --transcribe [--only v1]  word check: transcribes each line's audio, compares to the script
// timeline.voice = { "provider": "gemini", "voice": "Charon", "model": "gemini-3.8-flash-tts",
//                    "style": "calm, confident narrator; warm; clear; brisk pace" }   (lines may add their own "style")
// Pace has no numeric control: steer it with style words ("a little faster"), then measure with vo_mix --check.
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const API = "https://generativelanguage.googleapis.com/v1beta";
const DEFAULT_MODEL = "gemini-3.8-flash-tts";            // free tier on 2026-10-08; paid: about $0.02 per minute of audio
const TRANSCRIBE_MODEL = "gemini-flash-latest";
const VOICES = { Zephyr: "Bright", Puck: "Upbeat", Charon: "Informative", Kore: "Firm", Fenrir: "Excitable", Leda: "Youthful", Orus: "Firm",
  Aoede: "Breezy", Callirrhoe: "Easy-going", Autonoe: "Bright", Enceladus: "Breathy", Iapetus: "Clear", Umbriel: "Easy-going", Algieba: "Smooth",
  Despina: "Smooth", Erinome: "Clear", Algenib: "Gravelly", Rasalgethi: "Informative", Laomedeia: "Upbeat", Achernar: "Soft", Alnilam: "Firm",
  Schedar: "Even", Gacrux: "Mature", Pulcherrima: "Forward", Achird: "Friendly", Zubenelgenubi: "Casual", Vindemiatrix: "Gentle",
  Sadachbia: "Lively", Sadaltager: "Knowledgeable", Sulafat: "Warm" };
const args = process.argv.slice(2);
const flag = (n) => { const i = args.indexOf(n); return i > -1 ? args[i + 1] : undefined; };
const has = (n) => args.includes(n);
const VALUE_FLAGS = ["--only", "--extra-style", "--model", "--sample", "--style"];
const positional = () => args.find((a, i) => !a.startsWith("--") && !VALUE_FLAGS.includes(args[i - 1]));

if (has("--voices") && !has("--all")) { listVoices(); process.exit(0); }
const KEY = process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY;
if (!KEY) die("GEMINI_API_KEY is not set in this shell. Create a key at aistudio.google.com/apikey and set it as a user environment variable yourself (Windows: System Properties > Environment Variables; it is never printed), then open a new terminal.");

if (has("--voices")) await listVoices(true);
else if (has("--sample")) await samples();
else if (has("--transcribe")) await transcribe();
else await timeline();

async function listVoices(all = false) {
  console.table(Object.entries(VOICES).map(([name, tone]) => ({ name, tone })));
  if (all) { const j = await call("GET", "/voices"); console.log(JSON.stringify(j, null, 2).slice(0, 4000)); }
  console.log("Narrator picks: Charon (informative), Orus / Alnilam / Kore (firm), Sadaltager (knowledgeable), Sulafat (warm), Achird (friendly).");
}

async function samples() {
  const names = (flag("--sample") || "").split(",").filter(Boolean);
  if (!names.length) die(`Usage: --sample Charon,Orus ["text"]. Voices: ${Object.keys(VOICES).join(", ")}`);
  const text = args.find((a, i) => i > args.indexOf("--sample") + 1 && !a.startsWith("--") && !VALUE_FLAGS.includes(args[i - 1]))
    || "Tell it your goal in one message. Hermes builds you a team of five helpers.";
  for (const voice of names) {
    const out = path.resolve("voiceover/samples", `gemini-${voice}.wav`);
    await tts({ text, voice, model: flag("--model") || DEFAULT_MODEL, style: flag("--style") || "calm, confident narrator; warm and clear" }, out);
    console.log(`Sample: ${out}`);
  }
}

function load() {
  const tlPath = positional();
  if (!tlPath || !fs.existsSync(tlPath)) die(`Timeline not found: ${tlPath}. Usage: node google_tts.mjs <timeline.json>`);
  return { tlPath, dir: path.dirname(path.resolve(tlPath)), T: JSON.parse(fs.readFileSync(tlPath, "utf8")) };
}

async function timeline() {
  const { tlPath, dir, T } = load();
  const V = T.voice || {};
  if (!V.voice) die(`timeline.voice.voice is missing. Set "voice": { "provider": "gemini", "voice": "Charon", "style": "..." } (list: --voices).`);
  if (!VOICES[V.voice] && !has("--force")) console.warn(`google_tts: "${V.voice}" is not a built-in voice name; trying it anyway (extended-library voices are fine).`);
  const only = flag("--only")?.split(",");
  const extra = flag("--extra-style");
  const takes = path.resolve(dir, T.takesDir || "voiceover/takes");
  fs.mkdirSync(takes, { recursive: true });
  let made = 0, reused = 0, chars = 0;
  for (const l of T.lines || []) {
    if ((only && !only.includes(l.id)) || !l.text) continue; // silent placeholders have no text
    const style = [V.style, l.style, only ? extra : undefined].filter(Boolean).join("; ");
    const job = { text: applyPronounce(l.text, T.pronounce), voice: V.voice, model: V.model || DEFAULT_MODEL, style };
    const hash = crypto.createHash("sha1").update(JSON.stringify(job)).digest("hex").slice(0, 10);
    const out = path.join(takes, `${l.id}__g_${hash}.wav`);
    if (fs.existsSync(out) && !has("--force")) reused++;
    else { await tts(job, out); made++; chars += job.text.length; }
    l.audio = path.relative(dir, out).replace(/\\/g, "/");
  }
  fs.writeFileSync(tlPath, JSON.stringify(T, null, 2));
  console.log(`Generated ${made} line(s) (${chars} characters), reused ${reused} from cache. Updated lines[].audio in ${tlPath}.`);
  console.log(`Next: node google_tts.mjs ${tlPath} --transcribe   then   node vo_mix.mjs ${tlPath} --check`);
}

async function transcribe() {
  const { dir, T } = load();
  const only = flag("--only")?.split(",");
  const norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, " ").split(/\s+/).filter(Boolean);
  let bad = 0;
  for (const l of T.lines || []) {
    if ((only && !only.includes(l.id)) || !l.text) continue;
    if (!l.audio) { console.log(`${l.id}: no audio yet`); bad++; continue; }
    const file = path.resolve(dir, l.audio);
    if (!fs.existsSync(file)) die(`${l.id}: audio file not found: ${file}`);
    const mime = file.endsWith(".mp3") ? "audio/mpeg" : "audio/wav";
    const j = await call("POST", `/models/${flag("--model") || TRANSCRIBE_MODEL}:generateContent`, {
      contents: [{ parts: [{ text: "Transcribe this speech exactly, word for word. Output only the transcript." },
        { inline_data: { mime_type: mime, data: fs.readFileSync(file).toString("base64") } }] }] });
    const heard = (j.candidates?.[0]?.content?.parts || []).map((p) => p.text || "").join(" ").trim();
    const a = norm(l.text), b = norm(heard);
    const missing = a.filter((w) => !b.includes(w)), extra = b.filter((w) => !a.includes(w));
    const ok = !missing.length && !extra.length;
    if (!ok) bad++;
    console.log(`${ok ? "OK  " : "DIFF"} ${l.id}: "${heard}"${ok ? "" : `   missing: ${missing.join(" ") || "-"}  extra: ${extra.join(" ") || "-"}`}`);
  }
  console.log(bad ? `${bad} line(s) differ: a changed brand name means a misreading (add a "pronounce" entry, retake with --only). Numbers may differ only in form ("5" vs "five").` : "All lines match the script.");
  process.exitCode = bad ? 2 : 0;   // not process.exit(): on Windows it can abort while fetch sockets close (libuv assertion)
}

function applyPronounce(text, dict = {}) { let t = text; for (const [w, say] of Object.entries(dict)) t = t.replace(new RegExp(`\\b${w}\\b`, "g"), say); return t; }

async function tts(job, out) {
  const content = { type: "text", text: job.text, ...(job.style ? { annotations: [{ type: "speech_metadata", style: job.style }] } : {}) };
  const j = await call("POST", "/interactions", {
    model: job.model, input: [{ type: "user_input", content: [content] }],
    response_format: { type: "audio", mime_type: "audio/wav" },
    generation_config: { speech_config: [{ voice: job.voice }] },
  }, job);
  const b64 = findAudio(j);
  if (!b64) die(`No audio in the response for "${job.text.slice(0, 40)}…". Response keys: ${Object.keys(j).join(", ")}. The API shape may have changed: see ai.google.dev/gemini-api/docs/speech-generation.`);
  let buf = Buffer.from(b64, "base64");
  if (buf.subarray(0, 4).toString() !== "RIFF") buf = wav(buf, 24000);   // raw 16-bit PCM -> WAV
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, buf);
}

// Audio sits in steps[].content[] {type:"audio", data} (Interactions API) or parts[].inlineData.data (generateContent).
function findAudio(o) {
  let found = null;
  (function walk(x) {
    if (!x || typeof x !== "object") return;
    if (x.type === "audio" && typeof x.data === "string") found = x.data;
    const inl = x.inlineData || x.inline_data;
    if (inl && typeof inl.data === "string" && /audio/.test(inl.mimeType || inl.mime_type || "audio")) found = inl.data;
    for (const v of Object.values(x)) walk(v);
  })(o);
  return found;
}

function wav(pcm, rate) {
  const h = Buffer.alloc(44);
  h.write("RIFF", 0); h.writeUInt32LE(36 + pcm.length, 4); h.write("WAVE", 8); h.write("fmt ", 12); h.writeUInt32LE(16, 16);
  h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(rate, 24); h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32);
  h.writeUInt16LE(16, 34); h.write("data", 36); h.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([h, pcm]);
}

async function call(method, p, body, job, attempt = 1) {
  const res = await fetch(API + p, { method, headers: { "x-goog-api-key": KEY, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  if (res.ok) return res.json();
  const text = await res.text();
  if ((res.status === 429 || res.status >= 500) && attempt <= 3) {
    const wait = Math.min(60, +(res.headers.get("retry-after") || 0) || 15 * attempt);
    console.warn(`google_tts: HTTP ${res.status} (${res.status === 429 ? "rate limit" : "server error"}), retrying in ${wait} s (attempt ${attempt}/3)…`);
    await new Promise((r) => setTimeout(r, wait * 1000));
    return call(method, p, body, job, attempt + 1);
  }
  let msg = text; try { msg = JSON.parse(text).error?.message || text; } catch {}
  const hint = res.status === 400 && /API key/i.test(msg) ? "The key was rejected: check it at aistudio.google.com/apikey."
    : res.status === 403 ? "Permission denied: the key may be restricted, the API not enabled for its project, or the free tier unavailable in this region (EEA, UK and Switzerland need a paid key)."
    : res.status === 404 ? `Model or endpoint not found (model: ${job?.model || flag("--model") || TRANSCRIBE_MODEL}). Check current model ids at ai.google.dev/gemini-api/docs/speech-generation and pass --model.`
    : res.status === 429 ? "Still rate-limited after 3 retries: the free tier has per-minute and per-day caps (see aistudio.google.com/rate-limit). Wait, or use --only for the remaining lines." : "";
  die(`Gemini HTTP ${res.status}: ${msg.slice(0, 400)}${hint ? "\n" + hint : ""}`);
}
function die(m) { console.error("google_tts: " + m); process.exit(1); }
