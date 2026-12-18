#!/usr/bin/env node
// Downloads connector takes and points the timeline at them.
//   node fetch_takes.mjs <timeline.json> <urls.txt>
// urls.txt: one "<line-id> <content_url>" per line (from creative_get_flow_run_status). Signed links expire after
// ~2 hours, so run this right after generation. Existing takes are kept: a new take for a line gets the next number.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const [tlPath, listPath] = process.argv.slice(2);
if (!tlPath || !listPath) die("Usage: node fetch_takes.mjs <timeline.json> <urls.txt>");
for (const f of [tlPath, listPath]) if (!fs.existsSync(f)) die(`Not found: ${f}`);
const T = JSON.parse(fs.readFileSync(tlPath, "utf8"));
const dir = path.dirname(path.resolve(tlPath));
const takes = path.resolve(dir, T.takesDir || "voiceover/takes");
fs.mkdirSync(takes, { recursive: true });
const ids = new Set((T.lines || []).map((l) => l.id));
let ok = 0;
for (const row of fs.readFileSync(listPath, "utf8").split(/\r?\n/).map((s) => s.trim()).filter(Boolean)) {
  const [id, url] = row.split(/\s+/);
  if (!ids.has(id)) die(`Line "${id}" is not in ${tlPath} (ids: ${[...ids].join(", ")}).`);
  let n = 1; while (fs.existsSync(path.join(takes, `${id}_take${n}.mp3`))) n++;
  const out = path.join(takes, `${id}_take${n}.mp3`);
  const res = await fetch(url);
  if (!res.ok) die(`${id}: HTTP ${res.status} downloading the take (signed links expire after ~2 h: get fresh ones with creative_get_flow_run_status).`);
  fs.writeFileSync(out, Buffer.from(await res.arrayBuffer()));
  const dur = spawnSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], { encoding: "utf8" }).stdout.trim();
  T.lines.find((l) => l.id === id).audio = path.relative(dir, out).split(path.sep).join("/");
  console.log(`${id.padEnd(6)} ${path.basename(out)}  ${dur} s`);
  ok++;
}
fs.writeFileSync(tlPath, JSON.stringify(T, null, 2));
console.log(`Downloaded ${ok} take(s); lines[].audio updated. Next: node vo_mix.mjs ${tlPath} --check`);
function die(m) { console.error("fetch_takes: " + m); process.exit(1); }
