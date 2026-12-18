#!/usr/bin/env node
// PreToolUse hook (Bash): blocks an ffmpeg command whose output file is also one of its inputs,
// which would destroy the source video. Exit 2 = block, with the reason on stderr.
import path from "node:path";

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let cmd = "";
  try { cmd = JSON.parse(raw)?.tool_input?.command || ""; } catch { process.exit(0); }
  for (const seg of cmd.split(/&&|\|\||;|\n/)) {
    const toks = tokenize(seg);
    const at = toks.findIndex((t) => /(^|[\\/])ffmpeg(\.exe)?$/i.test(t));
    if (at < 0) continue;
    const a = toks.slice(at + 1);
    const inputs = a.filter((_, i) => a[i - 1] === "-i").map(norm);
    const out = a.at(-1);
    if (out && !out.startsWith("-") && inputs.includes(norm(out))) {
      console.error(`Blocked by explainer-video: ffmpeg would write its output over its own input (${out}). Write to a new file name, e.g. "<name> - voiced.mp4".`);
      process.exit(2);
    }
  }
  process.exit(0);
});

function norm(p) { return path.resolve(p.replace(/^["']|["']$/g, "")).replace(/\\/g, "/").toLowerCase(); }
function tokenize(s) { return [...s.matchAll(/"([^"]*)"|'([^']*)'|(\S+)/g)].map((m) => m[1] ?? m[2] ?? m[3]); }
