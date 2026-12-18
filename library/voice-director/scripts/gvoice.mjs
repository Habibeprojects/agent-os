#!/usr/bin/env node
// Google Gemini voices: find, design, list, delete, and generate takes. Reads GEMINI_API_KEY; never prints it.
//   node gvoice.mjs find [language_code=en-US] [gender=male] [pitch=low] [--grep "narrator|voiceover"] [--limit 40]
//   node gvoice.mjs design <name> <male|female|neutral> <lang> "<1-2 sentence description>" [--out dir]   (stored 1 year)
//   node gvoice.mjs mine                                   your designed/replicated voices
//   node gvoice.mjs delete <voice_id>
//   node gvoice.mjs takes <jobs.json> <outDir> [--n 3] [--only id1,id2] [--more]
//        jobs: [{ id, voice, text, style?, model? }] -> <id>_t1.wav ...; existing takes are kept, --more adds n new ones
//   node gvoice.mjs say <voice> "<text>" <out.wav> [--style "..."]
import fs from "node:fs";
import path from "node:path";

const API = "https://generativelanguage.googleapis.com/v1beta";
const MODEL = "gemini-3.8-flash-tts";
const KEY = process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY;
const [cmd, ...rest] = process.argv.slice(2);
const flag = (n, d) => { const i = rest.indexOf(n); return i > -1 ? rest[i + 1] : d; };
const pos = rest.filter((a, i) => !a.startsWith("--") && !(i > 0 && rest[i - 1].startsWith("--")));
if (!cmd) die("Usage: gvoice.mjs find|design|mine|delete|takes|say ... (see the header of this file)");
if (!KEY) die("GEMINI_API_KEY is not set in this process. The user sets it once as a user environment variable (never in chat); an app started before that needs a restart.");

const CMDS = { find, design, mine, delete: del, takes, say };
if (!CMDS[cmd]) die(`Unknown command "${cmd}". Use find, design, mine, delete, takes or say.`);
try { await CMDS[cmd](); } catch (e) { die(e.message); }

async function listVoices(params) {
  let all = [], token = "";
  do {
    const q = new URLSearchParams({ page_size: "1000", ...params }); if (token) q.set("page_token", token);
    const j = await call("GET", `/voices?${q}`);
    all = all.concat(j.voices || []); token = j.next_page_token || "";
  } while (token && all.length < 5000);
  return all;
}

async function find() {
  const params = Object.fromEntries(pos.filter((a) => a.includes("=")).map((a) => a.split("=")));
  const grep = flag("--grep") ? new RegExp(flag("--grep"), "i") : null;
  const rows = (await listVoices(params)).filter((v) => !grep || grep.test(`${v.persona} ${v.description} ${v.context} ${v.accent}`));
  console.log(`${rows.length} voices`);
  for (const v of rows.slice(0, +flag("--limit", 40))) console.log([v.id, v.language_code, v.accent, v.gender, v.pitch, v.persona, (v.description || "").slice(0, 120)].join(" | "));
}

async function design() {
  const [name, gender, lang, ...desc] = pos;
  const input = desc.join(" ");
  if (!name || !gender || !lang || input.split(/\s+/).length < 6) die('Usage: design <name> <male|female|neutral> <lang e.g. en-US> "<1-2 sentence description: age, timbre, accent, baseline delivery>"');
  const j = await call("POST", "/voices", { store: true, voice: { model: MODEL, type: "prompted", display_name: name, gender, language_code: lang, prompted: { input } } });
  const out = path.resolve(flag("--out", "voiceover/samples"), `design_${name}.wav`);
  if (j.sample_audio?.data) { fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, Buffer.from(j.sample_audio.data, "base64")); }
  console.log(`Designed ${name}: ${j.id} (expires ${j.expire_time || "?"} unless used)${j.sample_audio?.data ? `\nPreview: ${out}` : ""}`);
}

async function mine() {
  const rows = (await listVoices({})).filter((v) => v.type && v.type !== "prebuilt");
  if (!rows.length) return console.log("No designed or replicated voices in this project.");
  for (const v of rows) console.log([v.id, v.type, v.display_name, v.language_code, v.gender, v.expire_time, (v.prompted?.input || "").slice(0, 100)].join(" | "));
}

async function del() {
  const id = pos[0];
  if (!/^voice_/.test(id || "")) die("Usage: delete <voice_id> (only voice_... ids you created; built-in voices cannot be deleted).");
  await call("DELETE", `/voices/${id}`);
  console.log(`Deleted ${id}`);
}

async function synth({ voice, text, style, model }, out) {
  const content = { type: "text", text, ...(style ? { annotations: [{ type: "speech_metadata", style }] } : {}) };
  const j = await call("POST", "/interactions", { model: model || MODEL, input: [{ type: "user_input", content: [content] }],
    response_format: { type: "audio", mime_type: "audio/wav" }, generation_config: { speech_config: [{ voice }] } });
  let b64 = null;
  (function walk(x) { if (!x || typeof x !== "object") return; if (x.type === "audio" && typeof x.data === "string") b64 = x.data;
    const inl = x.inlineData || x.inline_data; if (inl?.data) b64 = inl.data; for (const v of Object.values(x)) walk(v); })(j);
  if (!b64) throw new Error(`No audio in the response (keys: ${Object.keys(j).join(", ")}). The API shape may have changed: ai.google.dev/gemini-api/docs/speech-generation`);
  let buf = Buffer.from(b64, "base64");
  if (buf.subarray(0, 4).toString() !== "RIFF") buf = wav(buf, 24000);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, buf);
}

async function takes() {
  const [file, outDir] = pos;
  if (!file || !outDir || !fs.existsSync(file)) die("Usage: takes <jobs.json> <outDir> [--n 3]");
  const jobs = JSON.parse(fs.readFileSync(file, "utf8").replace(/^﻿/, ""));
  const n = +flag("--n", 2), more = rest.includes("--more"), failed = [];
  const only = flag("--only")?.split(",");
  for (const j of jobs) {
    if (!j.id || !j.voice || !j.text) die(`Job needs id, voice and text: ${JSON.stringify(j).slice(0, 120)}`);
    if (only && !only.includes(j.id)) continue;
    if (/^\s*(say|read|speak)\b[^:]{0,60}:/i.test(j.text)) die(`${j.id}: the text starts with a "Say ...:" instruction, which gemini-3.8 may read aloud. Move it to "style".`);
    // existing takes are kept; --more adds n NEW takes after the highest existing number (after a script fix, use a new id or a new outDir instead)
    const have = fs.existsSync(outDir) ? fs.readdirSync(outDir).map((f) => f.match(new RegExp(`^${j.id.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}_t(\\d+)\\.wav$`))).filter(Boolean).map((m) => +m[1]) : [];
    const start = more ? Math.max(0, ...have) + 1 : 1, end = more ? start + n - 1 : n;
    for (let t = start; t <= end; t++) {
      const out = path.join(outDir, `${j.id}_t${t}.wav`);
      if (fs.existsSync(out)) { console.log(`exists ${path.basename(out)} (kept; use --more for new takes)`); continue; }
      const t0 = Date.now();
      try { await synth(j, out); console.log(`ok ${path.basename(out)} (${((Date.now() - t0) / 1000).toFixed(1)} s)`); }
      catch (e) { failed.push(`${path.basename(out)}: ${e.message.split("\n")[0]}`); console.error(`FAILED ${path.basename(out)}: ${e.message.split("\n")[0]}`); }
    }
  }
  if (failed.length) { console.error(`\n${failed.length} take(s) failed (rerun the same command later; existing takes are kept):\n  ${failed.join("\n  ")}`); process.exitCode = 1; }
  console.log(`Next: python "$HOME/.claude/skills/voice-director/scripts/ear.py" "${outDir}" --texts "${file}" --copy-best <bestDir>`);
}

async function say() {
  const [voice, text, out] = pos;
  if (!voice || !text || !out) die('Usage: say <voice> "<text>" <out.wav> [--style "..."]');
  await synth({ voice, text, style: flag("--style") }, path.resolve(out));
  console.log(`Wrote ${path.resolve(out)}`);
}

function wav(pcm, rate) {
  const h = Buffer.alloc(44);
  h.write("RIFF", 0); h.writeUInt32LE(36 + pcm.length, 4); h.write("WAVE", 8); h.write("fmt ", 12); h.writeUInt32LE(16, 16);
  h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(rate, 24); h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32);
  h.writeUInt16LE(16, 34); h.write("data", 36); h.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([h, pcm]);
}

async function call(method, p, body, attempt = 1) {
  let res;
  try {
    res = await fetch(API + p, { method, headers: { "x-goog-api-key": KEY, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  } catch (e) {   // network drop / DNS / reset: retry like a 5xx
    if (attempt <= 3) { console.warn(`gvoice: network error (${e.cause?.code || e.message}), retrying in ${10 * attempt} s (${attempt}/3)`); await new Promise((r) => setTimeout(r, 10000 * attempt)); return call(method, p, body, attempt + 1); }
    throw new Error(`network error after 3 retries: ${e.cause?.code || e.message}`);
  }
  if (res.ok) { const t = await res.text(); return t ? JSON.parse(t) : {}; }
  const text = await res.text();
  if ((res.status === 429 || res.status >= 500) && attempt <= 3) {
    const wait = Math.min(60, +(res.headers.get("retry-after") || 0) || 15 * attempt);
    console.warn(`gvoice: HTTP ${res.status}, retrying in ${wait} s (${attempt}/3)`);
    await new Promise((r) => setTimeout(r, wait * 1000));
    return call(method, p, body, attempt + 1);
  }
  let msg = text; try { msg = JSON.parse(text).error?.message || text; } catch {}
  const hint = res.status === 403 ? "Permission denied: key restricted, API not enabled, or free tier unavailable in this region."
    : res.status === 404 ? "Not found: check the voice id (find / mine) or the model id." : res.status === 429 ? "Rate-limited after 3 retries: see aistudio.google.com/rate-limit." : "";
  throw new Error(`Gemini HTTP ${res.status}: ${msg.slice(0, 400)}${hint ? "\n" + hint : ""}`);
}
function die(m) { console.error("gvoice: " + m); process.exit(1); }
