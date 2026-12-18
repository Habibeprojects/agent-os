// Screenshot a cover page (written by make_cover.py) to a 1080x1920 PNG. A browser draws the letters, so any
// installed font works, connected scripts (Arabic) included.
//   node cover_shot.mjs <page.html> <out.png>
// Needs: Node 18+ and Playwright (PLAYWRIGHT_MODULE set to its index.mjs, or `npm i playwright` next to this file).
// A sandboxed agent shell usually cannot start Chromium: run it in a normal terminal.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [html, out] = process.argv.slice(2);
if (!html || !out) { console.error('usage: node cover_shot.mjs <page.html> <out.png>'); process.exit(1); }
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
// an older Playwright may ask for a Chromium build that is gone: fall back to the newest headless shell on a Mac
const cache = path.join(process.env.HOME || '', 'Library/Caches/ms-playwright');
const dir = fs.existsSync(cache) ? fs.readdirSync(cache).filter(d => d.startsWith('chromium_headless_shell')).sort().pop() : null;
const shell = dir && path.join(cache, dir, 'chrome-headless-shell-mac-arm64/chrome-headless-shell');
const browser = await chromium.launch(shell && fs.existsSync(shell) ? { executablePath: shell } : {});
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(path.resolve(html)).href, { waitUntil: 'load' });
await page.evaluate(() => document.fonts.ready);
const info = await page.evaluate(() => window.fit());
await page.screenshot({ path: out });
await browser.close();
console.log(JSON.stringify(info));
