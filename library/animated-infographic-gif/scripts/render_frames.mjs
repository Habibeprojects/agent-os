#!/usr/bin/env node
// Captures a seekable HTML page frame by frame with Playwright.
// Page contract: window.__D = loop length in seconds, window.seek(t) draws time t;
// optional window.__W / window.__H (default 1080 x 1350). Opened with "?render" so it does not auto-play.
//
//   node render_frames.mjs <page.html> stills 0,2.5,4.6 [--out <dir>]   -> <dir>/stills/t-<s>.png
//   node render_frames.mjs <page.html> frames 12 [--out <dir>]          -> <dir>/frames/f-00000.png ...
//   --query v   adds "&v" to the page URL (pages can offer a vertical layout behind a query flag)
//
// Playwright: PLAYWRIGHT_MODULE=/path/to/node_modules/playwright/index.mjs, or a node_modules next to the page
// or in the current folder. Browser: CHROME_PATH, else the newest cached chromium_headless_shell.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
function flag(name) {
  const i = args.indexOf(name);
  if (i < 0) return undefined;
  const v = args[i + 1];
  args.splice(i, 2);
  return v;
}
const outArg = flag("--out");
const extraQuery = flag("--query"); // e.g. --query v  -> page.html?render&v (a vertical layout of the same page)
const [pageArg, mode = "stills", spec] = args;
if (!pageArg || !["stills", "frames"].includes(mode)) {
  console.error("usage: node render_frames.mjs <page.html> stills <t1,t2,...> | frames <fps> [--out <dir>]");
  process.exit(2);
}
const page = path.resolve(pageArg);
if (!fs.existsSync(page)) { console.error(`page not found: ${page}`); process.exit(2); }
const outDir = path.resolve(outArg || path.join(path.dirname(page), "out"));

async function loadPlaywright() {
  const tries = [
    process.env.PLAYWRIGHT_MODULE,
    path.join(path.dirname(page), "node_modules/playwright/index.mjs"),
    path.join(process.cwd(), "node_modules/playwright/index.mjs"),
  ].filter(Boolean);
  for (const t of tries) if (fs.existsSync(t)) return import(pathToFileURL(t).href);
  try { return await import("playwright"); } catch { /* fall through */ }
  console.error("Playwright not found. Set PLAYWRIGHT_MODULE to .../node_modules/playwright/index.mjs, or run: npm i -D playwright");
  process.exit(2);
}

function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const home = os.homedir();
  const cache = process.env.PLAYWRIGHT_BROWSERS_PATH || (
    process.platform === "darwin" ? path.join(home, "Library/Caches/ms-playwright")
    : process.platform === "win32" ? path.join(home, "AppData/Local/ms-playwright")
    : path.join(home, ".cache/ms-playwright"));
  if (!fs.existsSync(cache)) return undefined;
  const dirs = fs.readdirSync(cache)
    .filter((d) => d.startsWith("chromium_headless_shell-"))
    .sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1]));
  for (const d of dirs) {
    for (const sub of fs.readdirSync(path.join(cache, d))) {
      for (const exe of ["chrome-headless-shell", "chrome-headless-shell.exe", "headless_shell", "headless_shell.exe"]) {
        const p = path.join(cache, d, sub, exe);
        if (fs.existsSync(p)) return p;
      }
    }
  }
  return undefined;
}

const { chromium } = await loadPlaywright();
const executablePath = findChrome();
const browser = await chromium.launch(executablePath ? { executablePath } : {});
const tab = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
const errors = [];
tab.on("pageerror", (e) => errors.push(e.message));
await tab.goto(pathToFileURL(page).href + "?render" + (extraQuery ? "&" + extraQuery : ""));
await tab.evaluate(() => document.fonts.ready);
await tab.waitForFunction(() => [...document.images].every((i) => i.complete));
const { D, W, H, hasSeek } = await tab.evaluate(() => ({
  D: window.__D, W: window.__W || 1080, H: window.__H || 1350, hasSeek: typeof window.seek === "function",
}));
if (!hasSeek || !(D > 0)) {
  console.error("page must define window.seek(t) and window.__D (seconds)");
  await browser.close();
  process.exit(1);
}
await tab.setViewportSize({ width: W, height: H });
const shot = async (t, file) => {
  await tab.evaluate((x) => window.seek(x), t);
  await tab.screenshot({ path: file });
};

if (mode === "stills") {
  const dir = path.join(outDir, "stills");
  fs.mkdirSync(dir, { recursive: true });
  const times = (spec || "0").split(",").map(Number).filter((x) => Number.isFinite(x));
  for (const t of times) await shot(t, path.join(dir, `t-${t.toFixed(2)}.png`));
  console.log(`${times.length} stills -> ${dir}`);
} else {
  const fps = Number(spec || 12);
  const dir = path.join(outDir, "frames");
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const n = Math.round(D * fps);
  for (let i = 0; i < n; i++) await shot(i / fps, path.join(dir, `f-${String(i).padStart(5, "0")}.png`));
  console.log(`${n} frames at ${fps} fps (${D} s, ${W}x${H}) -> ${dir}`);
}
await browser.close();
if (errors.length) {
  console.error("PAGE ERRORS: " + errors.join(" | "));
  process.exit(1);
}
