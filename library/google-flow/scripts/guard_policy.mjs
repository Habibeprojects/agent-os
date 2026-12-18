#!/usr/bin/env node
// PreToolUse hook (Bash, PowerShell, Write, Edit): the user's rule (2026-10-10) is "the Gemini API is for the voice
// only; images and video always come from Google Flow (flow.google.com)". Blocks commands or code that call Gemini
// API image or video models. Exit 2 = block, reason on stderr. Voice (TTS) models and everything else pass.
let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let input = {};
  try { input = JSON.parse(raw).tool_input || {}; } catch { process.exit(0); }
  const text = [input.command, input.content, input.new_string].filter((x) => typeof x === "string").join("\n");
  if (!text) process.exit(0);
  const MEDIA_MODEL = /\b(gemini-[\w.-]*(image|omni)[\w.-]*|nano-banana[\w.-]*|imagen-[\w.-]+|veo-[\d.]+[\w.-]*)\b/i;
  const API = /generativelanguage\.googleapis\.com|aiplatform\.googleapis\.com|@google\/genai|google\.genai|google-genai|GEMINI_API_KEY|GOOGLE_API_KEY/i;
  const m = MEDIA_MODEL.exec(text);
  if ((m && API.test(text)) || /flow_api\.mjs/.test(text)) {
    console.error(`google-flow guard: blocked. The user's rule: the Gemini API is for the voice only; images and video ` +
      `come from Google Flow in the browser (see the google-flow skill, references/browser.md)${m ? ` (found model "${m[0]}")` : ""}.`);
    process.exit(2);
  }
  process.exit(0);
});
