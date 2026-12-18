#!/usr/bin/env node
// Self-test for guard.mjs: node scripts/test-guard.mjs (one line per case, exit 1 on any failure).
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const guard = join(dirname(fileURLToPath(import.meta.url)), "guard.mjs");
const cases = [
  ["card typed", "mcp__claude-in-chrome__computer", { action: "type", text: "4111 1111 1111 1111" }, 2],
  ["phone typed", "mcp__Claude_Browser__computer", { action: "type", text: "+212 661 00 00 00" }, 0],
  ["live key in form", "mcp__claude-in-chrome__form_input", { ref: "r1", value: "sk_live_51Habcdefghijk" }, 2],
  ["password via JS", "mcp__Claude_Browser__javascript_tool", { text: "__k.setValue(document.querySelector('input[type=password]'), 'x')" }, 2],
  ["read password field type only", "mcp__Claude_Browser__javascript_tool", { text: "document.querySelectorAll('input[type=password]').length" }, 0],
  ["normal kit call", "mcp__claude-in-chrome__javascript_tool", { text: "__k.setValue('#name','the user')" }, 0],
  ["stealth install", "Bash", { command: "npm i puppeteer-extra-plugin-stealth" }, 2],
  ["captcha solver", "PowerShell", { command: "pip install 2captcha-python" }, 2],
  ["debug port on default profile", "Bash", { command: "chrome.exe --remote-debugging-port=9222" }, 2],
  ["debug port with temp profile", "Bash", { command: "chrome.exe --remote-debugging-port=9222 --user-data-dir=C:/tmp/p" }, 0],
  ["playwright run", "Bash", { command: "python scripts/pw_read.py urls.txt out.json --extract ex.js" }, 0],
  ["batch with card", "mcp__Claude_Browser__browser_batch", { actions: [{ name: "computer", input: { action: "type", text: "5555555555554444" } }] }, 2],
];
let failed = 0;
for (const [name, tool_name, tool_input, want] of cases) {
  const r = spawnSync(process.execPath, [guard], { input: JSON.stringify({ tool_name, tool_input }), encoding: "utf8" });
  const ok = r.status === want; if (!ok) failed++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}: exit ${r.status}, wanted ${want}${!ok && r.stderr ? `  (${r.stderr.trim()})` : ""}`);
}
console.log(failed ? `${failed} case(s) failed` : "all cases pass");
process.exit(failed ? 1 : 0);
