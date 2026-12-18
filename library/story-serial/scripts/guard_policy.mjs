#!/usr/bin/env node
// PreToolUse hook (Bash, PowerShell, Write, Edit) for the story-serial skill. The skill's rule: pictures and clips
// come from Google Flow (flow.google.com) on the user's own plan, never from an image or video model called through
// an API key. Blocks commands or code that call Gemini API image or video models. Exit 2 = block, reason on stderr.
// Voice (TTS) models and everything else pass. Reads the hook's JSON on stdin; needs Node 18+, no packages.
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
  if (m && API.test(text)) {
    console.error(`story-serial guard: blocked. Pictures and clips for a story serial come from Google Flow in the ` +
      `browser, not from an image or video model called with an API key (found model "${m[0]}"). ` +
      `See SKILL.md, top rules.`);
    process.exit(2);
  }
  process.exit(0);
});
