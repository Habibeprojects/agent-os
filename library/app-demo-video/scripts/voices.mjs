#!/usr/bin/env node
// Lists voices, renders samples, and makes Gemini custom voices.
//   node voices.mjs                        all edge-tts voices
//   node voices.mjs fr-FR                  filter by locale / name / gender text
//   node voices.mjs --sapi                 Windows built-in voices
//   node voices.mjs --sample <edge-voice> ["text"] [--rate=+5%] [--out sample.mp3]
//
// Gemini (needs GEMINI_API_KEY; model gemini-3.8-flash-tts unless --model):
//   node voices.mjs --gemini-sample <Charon|voice_…> "text" [--style "warm, relaxed"] [--out s.wav]
//   node voices.mjs --gemini-design "A Moroccan man in his 30s from Casablanca, speaks everyday Darija…" [--name casa-male]
//        -> creates a persistent custom voice from a description; prints its voice_… id and saves a preview
//   node voices.mjs --gemini-clone recording.wav [--name owner-voice]
//        -> recreates a voice from ~30 s of clean speech. Only with the speaker's explicit consent.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const a = process.argv.slice(2);
const opt = (k, d = null) => { const i = a.indexOf(k); return i > -1 ? a[i + 1] : d; };
const GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta";

if (a.includes("--gemini-sample") || a.includes("--gemini-design") || a.includes("--gemini-clone")) {
  const { geminiSpeak } = await import("./engine.mjs");
  const key = process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY;
  if (!key) { console.error("Set GEMINI_API_KEY first (create a key in Google AI Studio)."); process.exit(1); }
  const model = opt("--model", "gemini-3.8-flash-tts");

  if (a.includes("--gemini-sample")) {
    const name = opt("--gemini-sample");
    const text = a[a.indexOf("--gemini-sample") + 2] ?? "مرحبا، هادا صوت ديال التجربة.";
    const out = opt("--out", `gemini-sample-${name}.wav`);
    fs.writeFileSync(out, await geminiSpeak({ text, voice: { name, model, style: opt("--style") ?? undefined } }));
    console.log(`wrote ${out}`);
    process.exit(0);
  }

  const headers = { "content-type": "application/json", "x-goog-api-key": key };
  let body;
  if (a.includes("--gemini-design")) {
    body = { type: "prompted", display_name: opt("--name", "designed-voice"), description: opt("--gemini-design") };
  } else {
    const file = opt("--gemini-clone");
    body = { type: "replicated", display_name: opt("--name", path.parse(file).name), reference_audio: fs.readFileSync(file).toString("base64"), store: true };
  }
  const res = await fetch(`${GEMINI_BASE}/voices`, { method: "POST", headers, body: JSON.stringify(body) });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) { console.error(`Gemini voices API failed (HTTP ${res.status}):`, json?.error?.message ?? JSON.stringify(json).slice(0, 600)); process.exit(1); }
  const id = json.name?.split("/").pop() ?? json.id ?? json.voice ?? JSON.stringify(json).match(/voice(key)?_[\w-]+/)?.[0];
  console.log(`voice id: ${id}\nuse it as: voice: { engine: "gemini", name: "${id}" }`);
  const sample = json.sample_audio ?? json.sampleAudio;
  if (sample) {
    const out = `${body.display_name}-preview.wav`;
    fs.writeFileSync(out, Buffer.from(typeof sample === "string" ? sample : sample.data, "base64"));
    console.log(`preview: ${out}`);
  }
  process.exit(0);
}

const py = ["python", "python3", "py"].find((c) => spawnSync(c, ["-c", "import edge_tts"]).status === 0);

if (a.includes("--sapi")) {
  const r = spawnSync("powershell", ["-NoProfile", "-Command", "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | % { $_.VoiceInfo.Name + '  ' + $_.VoiceInfo.Culture + '  ' + $_.VoiceInfo.Gender }"], { encoding: "utf-8" });
  console.log(r.stdout || r.stderr);
  process.exit(0);
}
if (!py) {
  console.error("edge-tts not installed: python -m pip install edge-tts");
  process.exit(1);
}
const si = a.indexOf("--sample");
if (si > -1) {
  const voice = a[si + 1];
  const text = a[si + 2] && !a[si + 2].startsWith("--") ? a[si + 2] : "Hi! This is how I sound narrating your product demo.";
  const rate = a.find((x) => x.startsWith("--rate=")) ?? "--rate=+0%";
  const outFile = opt("--out", `voice-sample-${voice}.mp3`);
  const r = spawnSync(py, ["-m", "edge_tts", "--voice", voice, rate, "--text", text, "--write-media", outFile], { encoding: "utf-8" });
  console.log(r.status === 0 ? `wrote ${outFile}` : r.stderr);
  process.exit(r.status ?? 1);
}
const r = spawnSync(py, ["-m", "edge_tts", "--list-voices"], { encoding: "utf-8" });
const filter = a[0]?.toLowerCase();
const lines = r.stdout.split(/\r?\n/).filter((l) => l.trim());
console.log(filter ? [lines[0], lines[1], ...lines.slice(2).filter((l) => l.toLowerCase().includes(filter))].join("\n") : lines.join("\n"));
