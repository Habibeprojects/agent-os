#!/usr/bin/env node
// ElevenLabs text-to-speech for a timeline. Reads ELEVENLABS_API_KEY from the environment; never prints it.
//   node eleven_tts.mjs --list [--search "calm narrator"] [--all]       voices on the account (--all: include library search)
//   node eleven_tts.mjs --sample <voice_id> ["text"] [--model eleven_v4]  one sample to voiceover/samples/
//   node eleven_tts.mjs <timeline.json> [--only l1,l8] [--speed 1.1] [--force]
//       generates every line (or --only) with timeline.voice settings, caches by content, writes lines[].audio back.
// Spends credits: lines already generated with identical text+voice+settings are reused, never regenerated without --force.
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const API = "https://api.elevenlabs.io";
const args = process.argv.slice(2);
const flag = (n) => { const i = args.indexOf(n); return i > -1 ? args[i + 1] : undefined; };
const has = (n) => args.includes(n);
const KEY = process.env.ELEVENLABS_API_KEY;
if (!KEY) die("ELEVENLABS_API_KEY is not set in this shell. Set it as a user environment variable (it is never printed), or use the ElevenLabs connector route in references/voice.md.");

if (has("--list")) await listVoices();
else if (has("--sample")) await sample();
else await timeline();

async function listVoices() {
  const q = new URLSearchParams({ page_size: "100" });
  if (flag("--search")) q.set("search", flag("--search"));
  if (!has("--all")) q.set("voice_type", "non-community");
  const j = await api(`/v2/voices?${q}`);
  const rows = j.voices.map((v) => ({ name: v.name.slice(0, 40), voice_id: v.voice_id, category: v.category, gender: v.labels?.gender, age: v.labels?.age, accent: v.labels?.accent, use: v.labels?.use_case || v.labels?.descriptive }));
  console.table(rows);
  console.log(`${rows.length} voices${j.has_more ? " (more exist: add --search)" : ""}. Preview URLs: run --sample <voice_id> to hear one in this script's voice settings.`);
}

async function sample() {
  const id = args[args.indexOf("--sample") + 1];
  if (!id || id.startsWith("--")) die("Usage: --sample <voice_id> [\"text\"]");
  const text = args.find((a, i) => i > args.indexOf("--sample") + 1 && !a.startsWith("--") && args[i - 1] !== "--model") || "This is how a premium product sounds when it explains itself, calmly and clearly.";
  const out = path.resolve("voiceover/samples", `${id}.mp3`);
  await tts({ text, voice_id: id, model_id: flag("--model") || "eleven_v4", settings: {} }, out);
  console.log(`Sample: ${out}`);
}

async function timeline() {
  const tlPath = args.find((a, i) => !a.startsWith("--") && !["--only", "--speed"].includes(args[i - 1]));
  if (!tlPath || !fs.existsSync(tlPath)) die(`Timeline not found: ${tlPath}. Usage: node eleven_tts.mjs <timeline.json>`);
  const dir = path.dirname(path.resolve(tlPath));
  const T = JSON.parse(fs.readFileSync(tlPath, "utf8"));
  const V = T.voice || {};
  if (!V.voice_id) die(`timeline.voice.voice_id is missing. Pick one with --list, then set "voice": { "voice_id": "...", "model_id": "eleven_v4" }.`);
  const only = flag("--only")?.split(",");
  const speedOverride = flag("--speed") ? +flag("--speed") : undefined;
  if (speedOverride != null && (speedOverride < 0.7 || speedOverride > 1.2)) die("--speed must be between 0.7 and 1.2 (ElevenLabs limit).");
  const takes = path.resolve(dir, T.takesDir || "voiceover/takes");
  fs.mkdirSync(takes, { recursive: true });
  let made = 0, reused = 0, chars = 0;
  for (const [i, l] of (T.lines || []).entries()) {
    if ((only && !only.includes(l.id)) || !l.text) continue; // silent placeholders have no text
    const settings = { stability: 0.5, similarity_boost: 0.75, style: 0, use_speaker_boost: true, ...(V.settings || {}), ...(l.speed || speedOverride ? { speed: l.speed ?? speedOverride } : {}) };
    const job = { text: applyPronounce(l.text, T.pronounce), voice_id: V.voice_id, model_id: V.model_id || "eleven_v4", settings, seed: V.seed,
      previous_text: V.context ? T.lines[i - 1]?.text : undefined, next_text: V.context ? T.lines[i + 1]?.text : undefined };
    const hash = crypto.createHash("sha1").update(JSON.stringify(job)).digest("hex").slice(0, 10);
    const out = path.join(takes, `${l.id}__${hash}.mp3`);
    if (fs.existsSync(out) && !has("--force")) { reused++; }
    else { await tts(job, out); made++; chars += job.text.length; }
    l.audio = path.relative(dir, out).replace(/\\/g, "/");
  }
  fs.writeFileSync(tlPath, JSON.stringify(T, null, 2));
  console.log(`Generated ${made} line(s) (${chars} characters billed), reused ${reused} from cache. Updated lines[].audio in ${tlPath}.`);
  console.log("Next: node vo_mix.mjs " + tlPath + " --check");
}

function applyPronounce(text, dict = {}) { let t = text; for (const [w, say] of Object.entries(dict)) t = t.replace(new RegExp(`\\b${w}\\b`, "g"), say); return t; }

async function tts(job, out) {
  const body = { text: job.text, model_id: job.model_id, voice_settings: job.settings, ...(job.seed != null ? { seed: job.seed } : {}),
    ...(job.previous_text ? { previous_text: job.previous_text } : {}), ...(job.next_text ? { next_text: job.next_text } : {}) };
  const res = await fetch(`${API}/v1/text-to-speech/${job.voice_id}?output_format=mp3_44100_128`, { method: "POST", headers: { "xi-api-key": KEY, "Content-Type": "application/json", Accept: "audio/mpeg" }, body: JSON.stringify(body) });
  if (!res.ok) fail(res.status, await res.text(), job);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, Buffer.from(await res.arrayBuffer()));
}

async function api(p) {
  const res = await fetch(API + p, { headers: { "xi-api-key": KEY } });
  if (!res.ok) fail(res.status, await res.text());
  return res.json();
}

function fail(status, text, job) {
  let msg = text; try { const j = JSON.parse(text); msg = j.detail?.message || j.detail?.[0]?.msg || JSON.stringify(j.detail || j); } catch {}
  const hint = status === 401 ? "The key is set but was rejected: check it in ElevenLabs > API keys (and that it has text-to-speech permission)."
    : status === 402 || /quota|credits/i.test(msg) ? "Out of credits or over quota on this plan."
    : status === 422 ? `Request rejected (model ${job?.model_id}). If it mentions a voice setting, that model may not support it: drop the setting or use eleven_multilingual_v2.`
    : status === 404 ? `Voice ${job?.voice_id} not found on this account: run --list.` : "";
  die(`ElevenLabs HTTP ${status}: ${msg}${hint ? "\n" + hint : ""}`);
}
function die(m) { console.error("eleven_tts: " + m); process.exit(1); }
