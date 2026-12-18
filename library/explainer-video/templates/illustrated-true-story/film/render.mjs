// Renders index.html frame by frame (1080x1920). Needs Node 18+ and Playwright (PLAYWRIGHT_MODULE, set by the
// studio's tools/env.sh, or `npm i playwright` next to this file). Chromium cannot start in Claude's Mac sandbox:
// run from the terminal panel.
//   node render.mjs stills 1,6,12        -> out/stills/t-<s>.png
//   node render.mjs frames 30            -> out/frames/f-00000.png ...
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { pathToFileURL, fileURLToPath } from "node:url";
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || "playwright");

const here = path.dirname(fileURLToPath(import.meta.url));
const mode = process.argv[2] || "stills";
// newest installed headless shell, if the module's own browser version is missing (seen 28 Nov 2026)
const cache = path.join(os.homedir(), "Library/Caches/ms-playwright");
const shells = fs.existsSync(cache) ? fs.readdirSync(cache).filter((d) => d.startsWith("chromium_headless_shell-")).sort() : [];
const exe = shells.length ? path.join(cache, shells.at(-1), "chrome-headless-shell-mac-arm64/chrome-headless-shell") : null;
const browser = await chromium.launch(exe && fs.existsSync(exe) ? { executablePath: exe } : {});
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
await page.goto(pathToFileURL(path.join(here, "index.html")).href + "?render");
await page.evaluate(() => document.fonts.ready);
await page.waitForFunction(() => [...document.images].every((i) => i.complete));
await page.waitForFunction(() => [...document.querySelectorAll("video")].every((v) => v.readyState >= 2), null, { timeout: 120000 });
const missing = await page.evaluate(() => [...document.images].filter((i) => !i.naturalWidth).map((i) => i.src));
if (missing.length) console.log("MISSING IMAGES:", [...new Set(missing)].join(" "));
const D = await page.evaluate(() => window.__D);
const shot = async (t, file) => { await page.evaluate(async (x) => { await window.seek(x); }, t); await page.screenshot({ path: file }); };
if (mode === "stills") {
  const dir = path.join(here, "out/stills"); fs.mkdirSync(dir, { recursive: true });
  for (const t of (process.argv[3] || "1,5,10,20,30,40,50").split(",").map(Number)) await shot(t, `${dir}/t-${t.toFixed(1)}.png`);
  console.log("stills done");
} else {
  const fps = Number(process.argv[3] || 30);
  const dir = path.join(here, "out/frames"); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const n = Math.round(D * fps);
  for (let i = 0; i < n; i++) await shot(i / fps, `${dir}/f-${String(i).padStart(5, "0")}.png`);
  console.log(`${n} frames at ${fps} fps`);
}
if (errors.length) console.log("PAGE ERRORS:", errors.join(" | "));
await browser.close();
