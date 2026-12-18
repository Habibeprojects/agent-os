#!/usr/bin/env node
// PreToolUse hook for the meta-ads-morocco skill. Two money rules it can see:
//   1. Images and video come from Google Flow, never from a paid API. Blocks the parked scripts
//      (gen_image.py, gen_video.py), Gemini / Vertex image and video models, and Higgsfield.
//   2. Paid generation needs a logged yes. Blocks Flow video tools (mcp__flow__flow_generate with a
//      video scene, flow_continue, flow_retry, flow_edit, flow_presenter) and `gen_voice.py --approved`
//      unless the client workspace has a G3 line in approvals.jsonl from the last 24 hours
//      (written by: python3 scripts/workspace.py approve --gate G3 --what "..." --words "...").
// It cannot see a click in a browser (Publish in Ads Manager, Approve in Flow): those gates stay in words.
// Exit 2 = block, reason on stderr. Self-test: node guard_money.mjs --test
// Needs: Node 18+ (built-in modules only).
import fs from "node:fs";
import path from "node:path";

const MEDIA_MODEL = /\b(gemini-[\w.-]*(image|omni)[\w.-]*|nano-banana[\w.-]*|imagen-[\w.-]+|veo-[\d.]+[\w.-]*)\b/i;
const GOOGLE_API = /generativelanguage\.googleapis\.com|aiplatform\.googleapis\.com|@google\/genai|google\.genai|google-genai|GEMINI_API_KEY|GOOGLE_API_KEY/i;
const PARKED = /\bgen_(image|video)\.py\b/;
const HIGGSFIELD = /higgsfield[-_]client|\bHF_KEY\b|platform\.higgsfield\.ai/i;
const FLOW_SPEND = /^mcp__flow__flow_(generate|continue|retry|edit|presenter)$/;
const MAX_AGE_MS = 24 * 3600 * 1000;

function findWorkspace(cwd, text) {
  const m = /--workspace[= ]+"?([^"\n]+?)"?(\s|$)/.exec(text || "");
  const cands = [m && m[1], process.env.META_ADS_WORKSPACE].filter(Boolean);
  let d = cwd || process.cwd();
  for (let i = 0; i < 12; i++) {
    cands.push(d, path.join(d, "meta-ads"));
    const up = path.dirname(d);
    if (up === d) break;
    d = up;
  }
  return cands.find((c) => fs.existsSync(path.join(c, "brand.json"))) || null;
}

function hasFreshG3(ws, now = Date.now()) {
  if (!ws) return false;
  let lines = [];
  try { lines = fs.readFileSync(path.join(ws, "approvals.jsonl"), "utf8").split("\n"); } catch { return false; }
  return lines.some((l) => {
    try {
      const e = JSON.parse(l);
      return e.gate === "G3" && now - Date.parse(e.ts) < MAX_AGE_MS && now - Date.parse(e.ts) >= 0;
    } catch { return false; }
  });
}

export function decide(input, now = Date.now()) {
  const tool = input.tool_name || "";
  const ti = input.tool_input || {};
  const text = [ti.command, ti.content, ti.new_string].filter((x) => typeof x === "string").join("\n");
  const isShell = /^(Bash|PowerShell)$/.test(tool);

  if (isShell && PARKED.test(text) && /\bpython[\d.]*\b|\buv run\b/.test(text))
    return "the paid-API scripts gen_image.py and gen_video.py are parked. Images and video come from Google Flow (references/05_production_pipeline.md).";
  const m = MEDIA_MODEL.exec(text);
  if (m && GOOGLE_API.test(text))
    return `the Gemini API is for voice only; images and video come from Google Flow (found model "${m[0]}").`;
  if (isShell && HIGGSFIELD.test(text))
    return "Higgsfield is not an approved source. Images and video come from Google Flow.";

  const needsG3 =
    (FLOW_SPEND.test(tool) && !(tool.endsWith("flow_generate") && Array.isArray(ti.scenes) && ti.scenes.length &&
      ti.scenes.every((s) => s && s.type === "image"))) ||
    (isShell && /\bgen_voice\.py\b/.test(text) && /--approved\b/.test(text));
  if (needsG3 && !hasFreshG3(findWorkspace(input.cwd, text), now))
    return "paid generation needs the owner's yes first (Gate 3). Show the count and the credits, get the yes in chat, then log it: " +
      'python3 scripts/workspace.py approve --gate G3 --what "<what, with credits>" --words "<his words>". Run from the client workspace.';
  return null;
}

function selfTest() {
  const tmp = fs.mkdtempSync(path.join(process.env.TMPDIR || "/tmp", "guard-"));
  const ws = path.join(tmp, "meta-ads");
  fs.mkdirSync(ws);
  fs.writeFileSync(path.join(ws, "brand.json"), "{}");
  const video = { tool_name: "mcp__flow__flow_generate", cwd: tmp, tool_input: { project: "x", scenes: [{ prompt: "p", type: "video" }] } };
  const cases = [
    ["parked script blocked", { tool_name: "Bash", tool_input: { command: "python3 scripts/parked/gen_image.py --prompt x --approved" } }, true],
    ["Gemini image model blocked", { tool_name: "Write", tool_input: { content: 'client = google.genai.Client(); model="imagen-4.0-generate"' } }, true],
    ["Higgsfield blocked", { tool_name: "Bash", tool_input: { command: "pip install higgsfield-client" } }, true],
    ["free script passes", { tool_name: "Bash", tool_input: { command: "python3 scripts/unit_economics.py cod --price 249" } }, false],
    ["reading a parked file passes", { tool_name: "Bash", tool_input: { command: "grep -n model scripts/parked/gen_video.py" } }, false],
    ["Flow image-only call passes", { tool_name: "mcp__flow__flow_generate", cwd: tmp, tool_input: { scenes: [{ prompt: "p", type: "image" }] } }, false],
    ["Flow video without approval blocked", video, true],
    ["voice with --approved, no approval, blocked", { tool_name: "Bash", cwd: tmp, tool_input: { command: "python3 scripts/gen_voice.py --text hi --approved" } }, true],
    ["voice dry run passes", { tool_name: "Bash", cwd: tmp, tool_input: { command: "python3 scripts/gen_voice.py --text hi" } }, false],
  ];
  let bad = 0;
  const run = (name, input, wantBlock, now) => {
    const got = decide(input, now) !== null;
    console.log(`${got === wantBlock ? "PASS" : "FAIL"} ${name}`);
    if (got !== wantBlock) bad++;
  };
  for (const [name, input, want] of cases) run(name, input, want);
  fs.writeFileSync(path.join(ws, "approvals.jsonl"), JSON.stringify({ ts: new Date().toISOString(), gate: "G3", what: "2 clips", owner_words: "yes" }) + "\n");
  run("Flow video after a logged G3 passes", video, false);
  run("a G3 older than 24 h no longer counts", video, true, Date.now() + 25 * 3600 * 1000);
  fs.rmSync(tmp, { recursive: true, force: true });
  process.exit(bad ? 1 : 0);
}

if (process.argv.includes("--test")) {
  selfTest();
} else {
  let raw = "";
  process.stdin.on("data", (c) => (raw += c));
  process.stdin.on("end", () => {
    let input = {};
    try { input = JSON.parse(raw); } catch { process.exit(0); }
    const why = decide(input);
    if (why) {
      console.error(`meta-ads-morocco guard: blocked. ${why}`);
      process.exit(2);
    }
    process.exit(0);
  });
}
