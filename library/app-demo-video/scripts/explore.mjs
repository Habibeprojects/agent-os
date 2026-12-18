#!/usr/bin/env node
// Maps an app before you write the demo spec: for each page, prints headings, buttons/links,
// form fields, data-testids and page height, and saves a screenshot.
//
// node explore.mjs --url https://app.example.com [--paths /,/tasks] [--login /login]
//                  [--email-env DEMO_EMAIL --password-env DEMO_PASSWORD] [--env-file .env.test.local]
//                  [--viewport 1280x720] [--out scripts/demo-video/out/explore]
// Without --paths it follows the same-origin links found in nav/aside/header after login.
// Run it from the project root (Playwright resolves from the project's node_modules).
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { loadEnvFile, env } from "./engine.mjs";

const arg = (k, d = null) => { const i = process.argv.indexOf(k); return i > -1 ? process.argv[i + 1] : d; };
const base = arg("--url");
if (!base) { console.error("--url is required"); process.exit(2); }
if (arg("--env-file")) loadEnvFile(arg("--env-file"));
const [w, h] = (arg("--viewport", "1280x720")).split("x").map(Number);
const out = path.resolve(arg("--out", "scripts/demo-video/out/explore"));
fs.mkdirSync(out, { recursive: true });

const req = createRequire(path.join(process.cwd(), "package.json"));
let pw;
for (const n of ["playwright", "@playwright/test", "playwright-core"]) { try { pw = req(n); break; } catch {} }
if (!pw) { console.error("Playwright not installed here: npm i -D playwright && npx playwright install chromium"); process.exit(1); }

const browser = await pw.chromium.launch();
const page = await browser.newPage({ viewport: { width: w, height: h } });
const abs = (p) => (p.startsWith("http") ? p : base.replace(/\/$/, "") + p);

if (arg("--email-env") && arg("--password-env")) {
  await page.goto(abs(arg("--login", "/login")));
  const email = page.locator('input[type="email"], input[name*="email" i], input[name*="user" i], input[autocomplete="username"]').first();
  const pass = page.locator('input[type="password"]').first();
  await email.fill(env(arg("--email-env")));
  await pass.fill(env(arg("--password-env")));
  await Promise.all([page.waitForLoadState("networkidle").catch(() => {}), pass.press("Enter")]);
  await page.waitForTimeout(1500);
  console.log("after login:", page.url());
}

let paths = arg("--paths")?.split(",");
if (!paths) {
  if (page.url() === "about:blank") await page.goto(base);
  paths = await page.evaluate((origin) => {
    const seen = new Set();
    for (const a of document.querySelectorAll("nav a[href], aside a[href], header a[href]")) {
      const u = new URL(a.getAttribute("href"), location.href);
      if (u.origin === origin && !u.hash) seen.add(u.pathname);
    }
    return [...seen];
  }, new URL(base).origin);
  if (!paths.length) paths = [new URL(page.url()).pathname];
}

for (const [i, p] of paths.entries()) {
  await page.goto(abs(p));
  await page.waitForLoadState("networkidle").catch(() => {});
  const info = await page.evaluate(() => {
    const txt = (el) => (el.getAttribute("aria-label") || el.innerText || el.getAttribute("placeholder") || el.getAttribute("name") || "").replace(/\s+/g, " ").trim();
    const root = document.querySelector("main") ?? document.body;
    const uniq = (xs) => [...new Set(xs.filter(Boolean))];
    return {
      title: document.title,
      headings: uniq([...root.querySelectorAll("h1,h2,h3")].map(txt)).slice(0, 20),
      actions: uniq([...root.querySelectorAll("button,a[href],[role=tab]")].map(txt)).slice(0, 40),
      fields: uniq([...root.querySelectorAll("input,select,textarea")].map((e) => `${e.tagName.toLowerCase()}[${e.type || ""}] ${e.labels?.[0]?.innerText?.trim() || txt(e)}`)).slice(0, 25),
      testids: uniq([...root.querySelectorAll("[data-testid]")].map((e) => e.getAttribute("data-testid"))).slice(0, 60),
      height: document.documentElement.scrollHeight,
    };
  });
  const shot = path.join(out, `${String(i).padStart(2, "0")}${p.replace(/[^\w]+/g, "_")}.png`);
  await page.screenshot({ path: shot });
  console.log(`\n=== ${p}  "${info.title}"  height ${info.height}px  → ${path.basename(shot)}`);
  console.log("headings:", info.headings.join(" | "));
  console.log("actions: ", info.actions.join(" | "));
  if (info.fields.length) console.log("fields:  ", info.fields.join(" | "));
  if (info.testids.length) console.log("testids: ", info.testids.join(", "));
}
await browser.close();
console.log(`\nscreenshots: ${out}`);
