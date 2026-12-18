#!/usr/bin/env node
// Contact sheet of a Flute scene at chosen moments, for visual QA before exporting.
//   node flute_sheet.mjs <scene-id> [0%,25%,50%,75%,100%] [--url http://127.0.0.1:5173] [--out out/sheets]
// Times are ms or percentages. Run from the Flute app root with the dev server running.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const args = process.argv.slice(2);
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const [scene, times = "0%,25%,50%,75%,100%"] = args.filter((a, i) => !a.startsWith("--") && !["--url", "--out"].includes(args[i - 1]));
if (!scene) die("Usage: node flute_sheet.mjs <scene-id> [times] [--url http://127.0.0.1:5173] [--out out/sheets]");
const url = opt("--url", "http://127.0.0.1:5173").replace(/\/$/, ""), outDir = path.resolve(opt("--out", "out/sheets"));
let chromium;
try { ({ chromium } = createRequire(path.join(process.cwd(), "package.json"))("playwright")); }
catch { die(`Playwright not found from ${process.cwd()}. Run from the app root after: npm i -D playwright && npx playwright install chromium`); }

fs.mkdirSync(outDir, { recursive: true });
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1600, height: 1600 }, deviceScaleFactor: 1 });
const errors = [];
p.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
await p.goto(`${url}/?flute-preview=1&flute-scene=${scene}`, { waitUntil: "load" }).catch((e) => die(`Cannot open ${url}: ${e.message}. Is the dev server running?`));
await p.addStyleTag({ content: "[data-flute-preview-chrome],nextjs-portal{visibility:hidden!important}" });
await p.waitForFunction(() => typeof window.__FLUTE_CAPTURE__?.seek === "function", undefined, { timeout: 10000 })
  .catch(() => die(`Scene "${scene}" did not load (no capture hook). List scenes with: npx flute scenes --json`));
await p.evaluate(() => document.fonts.ready);
const m = await p.evaluate(() => ({ d: window.__FLUTE_CAPTURE__.durationMs, s: window.__FLUTE_CAPTURE__.selector }));
const loc = p.locator(m.s), files = [];
for (const t of times.split(",")) {
  const ms = t.endsWith("%") ? (m.d * parseFloat(t)) / 100 : +t;
  await p.evaluate((e) => window.__FLUTE_CAPTURE__.seek(e), ms);
  await p.waitForTimeout(150);
  const f = path.join(outDir, `${scene}-${files.length}.png`);
  await p.screenshot({ path: f, clip: await loc.boundingBox(), animations: "disabled" });
  files.push(f);
}
await b.close();
const n = files.length, cols = Math.min(n, 3), tile = 520;
const sheet = path.join(outDir, `${scene}.png`);
if (n === 1) fs.copyFileSync(files[0], sheet); else execFileSync("ffmpeg", ["-v", "error", "-y", ...files.flatMap((f) => ["-i", f]), "-filter_complex",
  `${files.map((_, i) => `[${i}]scale=${tile}:-1[a${i}]`).join(";")};${files.map((_, i) => `[a${i}]`).join("")}xstack=inputs=${n}:layout=${files.map((_, i) => `${(i % cols) * tile}_${Math.floor(i / cols) * tile}`).join("|")}:fill=black`, sheet]);
console.log(`Sheet: ${sheet} (${n} frames of ${Math.round(m.d)} ms motion time)${errors.length ? `\nConsole errors:\n- ${errors.slice(0, 5).join("\n- ")}` : ""}`);
function die(msg) { console.error("flute_sheet: " + msg); process.exit(1); }
