#!/usr/bin/env node
// PreToolUse guard for the browser-operator skill. Reads the hook JSON on stdin and exits 2 (blocking the
// call, reason on stderr) when a call would:
//   1. type or set a payment card number, or a live Stripe key / private token, into a page,
//   2. set a password field from JavaScript (the user signs in themselves),
//   3. install or run CAPTCHA solvers, stealth / anti-detection plugins or proxy rotators,
//   4. open a remote-debugging port without a separate --user-data-dir (that would expose the user's own
//      browser profile, logins included).
// Everything else exits 0. Zero dependencies; Node 18+.

let raw = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let ev = {};
  try { ev = JSON.parse(raw || "{}"); } catch { process.exit(0); }
  const reason = check(String(ev.tool_name || ""), ev.tool_input || {});
  if (reason) { process.stderr.write(`browser-operator guard blocked ${ev.tool_name}: ${reason}\n`); process.exit(2); }
  process.exit(0);
});

function texts(input) {
  const out = [];
  const push = (v) => typeof v === "string" && v && out.push(v);
  push(input.command); push(input.text); push(typeof input.value === "string" ? input.value : undefined);
  if (Array.isArray(input.actions)) for (const a of input.actions) { const i = (a && a.input) || {}; push(i.text); push(typeof i.value === "string" ? i.value : undefined); }
  return out;
}

function luhn(d) {
  let s = 0, dbl = false;
  for (let i = d.length - 1; i >= 0; i--) { let n = d.charCodeAt(i) - 48; if (dbl) { n *= 2; if (n > 9) n -= 9; } s += n; dbl = !dbl; }
  return s % 10 === 0;
}
function hasCard(s) {
  const re = /(?<!\d)([3-6](?:[ -]?\d){14,15})(?!\d)/g; let m;
  while ((m = re.exec(s))) { const d = m[1].replace(/[ -]/g, ""); if ((d.length === 15 || d.length === 16) && luhn(d)) return true; }
  return false;
}

const EVASION = /\b(puppeteer-extra-plugin-stealth|playwright-stealth|playwright-extra|undetected[-_]chromedriver|selenium-stealth|2captcha|anti-?captcha|capsolver|capmonster|nopecha|deathbycaptcha|hcaptcha-solver|recaptcha-solver|botasaurus|camoufox|rotating[-_ ]prox)/i;

function check(tool, input) {
  const shell = /^(Bash|PowerShell)$/.test(tool);
  for (const s of texts(input)) {
    if (!shell && hasCard(s)) return "this looks like a payment card number. Payment details are entered by the user (or the account owner), never by Claude.";
    if (/\b(sk|rk)_live_[A-Za-z0-9]{8,}|\bpit-[0-9a-f]{8}-[0-9a-f]{4}-|\bghp_[A-Za-z0-9]{30,}|\bxox[bp]-[A-Za-z0-9-]{20,}/.test(s)) return "this contains a live secret key or token. Secrets go into environment variables by the user, never into pages, page scripts or command lines.";
    if (!shell && /type\s*=\s*["']?password|input\[type=["']?password|\.type\s*===?\s*["']password/i.test(s) && /(value|setValue|__setInput|\.set\.call|dispatchEvent|insertText)/.test(s)) return "this sets a password field from a script. The user signs in themselves; Claude never handles passwords.";
    if (EVASION.test(s)) return "this installs or uses a CAPTCHA solver, stealth or anti-detection tool. Bot checks are never bypassed: stop and tell the user what was blocked.";
    if (shell && /--remote-debugging-port/.test(s) && !/--user-data-dir/.test(s)) return "this opens a debugging port on the default browser profile (the user's logins). Add a throw-away --user-data-dir, as scripts/test-kit.mjs does.";
  }
  return null;
}
