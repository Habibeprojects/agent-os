#!/usr/bin/env node
// Scaffolds a motion-graphics film page (path D) from templates/motion-starter.
//   node motion_new.mjs <project>/motion [--install]
// Put it next to the project's timeline.json, so <project>/voiceover/timing.json is picked up automatically.
// Then: edit src/story.js, run with_dev_server.mjs + motion_render.mjs (see references/motion-graphics.md).
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const src = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../templates/motion-starter");
const target = process.argv[2];
if (!target || target.startsWith("--")) die("Usage: node motion_new.mjs <project>/motion [--install]");
const dst = path.resolve(target);
if (fs.existsSync(dst) && fs.readdirSync(dst).length) die(`${dst} exists and is not empty; pick a new folder (nothing was overwritten).`);
fs.cpSync(src, dst, { recursive: true, filter: (p) => !/[\\/](node_modules|out)([\\/]|$)/.test(p.slice(src.length)) });
console.log(`Created ${dst}`);
const voiced = path.resolve(dst, "../voiceover/timing.json");
console.log(fs.existsSync(voiced) ? `Timing: ${voiced}` : `Timing: none at ${voiced} yet; the example timing is used until vo_mix writes it.`);
if (process.argv.includes("--install")) {
  for (const cmd of ["npm install", "npx playwright install chromium"]) {   // fixed strings: safe through a shell
    const r = spawnSync(cmd, { cwd: dst, stdio: "inherit", shell: true });
    if (r.status !== 0) die(`"${cmd}" failed in ${dst} (exit ${r.status}).`);
  }
}
console.log("Next: edit src/story.js, then render stills (references/motion-graphics.md).");
function die(m) { console.error("motion_new: " + m); process.exit(1); }
