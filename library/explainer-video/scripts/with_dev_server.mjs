#!/usr/bin/env node
// Starts the app's dev server on a free port, runs one command with {url} filled in, then always stops the server
// (process tree kill, also on Ctrl+C). Avoids stale background servers holding ports on Windows.
//   node with_dev_server.mjs [--dev "npm run dev -- --host 127.0.0.1 --port {port}"] [--timeout 600] -- <command with {url}>
// Example: node with_dev_server.mjs -- node $HOME/.claude/skills/explainer-video/scripts/flute_render.mjs film.json --url {url}
import { spawn, spawnSync } from "node:child_process";
import net from "node:net";

const args = process.argv.slice(2);
const sep = args.indexOf("--");
if (sep < 0 || sep === args.length - 1) die('Usage: node with_dev_server.mjs [--dev "<cmd with {port}>"] [--timeout s] -- <command with {url}>');
const pre = args.slice(0, sep), cmd = args.slice(sep + 1);
const opt = (n, d) => (pre.includes(n) ? pre[pre.indexOf(n) + 1] : d);
const devTpl = opt("--dev", "npm run dev -- --host 127.0.0.1 --port {port} --strictPort");
const timeout = +opt("--timeout", 900) * 1000;

const port = await freePort();
const url = `http://127.0.0.1:${port}`;
const dev = spawn(devTpl.replace(/\{port\}/g, port), { shell: true, stdio: ["ignore", "pipe", "pipe"] });
let log = "";
dev.stdout.on("data", (d) => (log += d)); dev.stderr.on("data", (d) => (log += d));
const stop = () => { if (dev.exitCode === null) { if (process.platform === "win32") spawnSync("taskkill", ["/pid", String(dev.pid), "/T", "/F"]); else try { process.kill(-dev.pid); } catch { dev.kill("SIGKILL"); } } };
process.on("SIGINT", () => { stop(); process.exit(130); });
process.on("exit", stop);

try {
  await ready(url, 60000);
  console.log(`dev server ready at ${url}`);
  const win = process.platform === "win32";
  // the Windows shell joins arguments with spaces: quote any with a space, or "--out C:/my projects/x" splits (2026-10-22)
  const q = (a) => (win && /[\s&()^|<>]/.test(a) && !/^".*"$/.test(a) ? `"${a}"` : a);
  const run = cmd.map((a) => q(a.replace(/\{url\}/g, url)));
  const r = spawnSync(run[0], run.slice(1), { stdio: "inherit", shell: win, timeout });
  if (r.error?.code === "ETIMEDOUT") die(`Command timed out after ${timeout / 1000} s.`);
  stop();
  process.exit(r.status ?? 1);
} catch (e) { stop(); die(`${e.message}\nLast dev-server output:\n${log.split("\n").slice(-12).join("\n")}`); }

async function ready(u, ms) { const end = Date.now() + ms; while (Date.now() < end) { if (dev.exitCode !== null) throw new Error(`Dev server exited (code ${dev.exitCode}).`); try { const r = await fetch(u); if (r.status < 500) return; } catch {} await new Promise((r) => setTimeout(r, 500)); } throw new Error(`Dev server not ready at ${u} after ${ms / 1000} s.`); }
function freePort() { return new Promise((res) => { const s = net.createServer(); s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); }); }); }
function die(m) { console.error("with_dev_server: " + m); process.exit(1); }
