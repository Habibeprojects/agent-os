// flow_look.cjs: READ-ONLY look at the Google Flow page the Flow tool drives. Use it before guessing why a
// generation failed: Flow writes its own reason on the failed tile ("usage limit", "might violate our policies"),
// and a tool often reports only a side effect of it ("no Download item", a timeout).
//
// Run (a normal terminal: a sandboxed agent shell cannot reach the browser's debugging port):
//   node flow_look.cjs [--tiles 8] [--shot <file.jpg>]
// Prints, for each Flow page: the address, the account slot (/u/N; the default account has none), the number of
// tiles, the text of the first tiles (empty = a finished picture or clip), and any limit, policy or failure
// sentence found on the page. --shot also saves a screenshot. It clicks nothing and types nothing.
// The account's name and address are never printed.
//
// Needs: Node 18+, a Chrome started with a remote debugging port and Flow open in it, and playwright-core:
//   npm i playwright-core     (or set FLOW_MCP_DIR to a folder whose node_modules has it; default ~/flow-mcp)
// The port is read from FLOW_CDP (default http://127.0.0.1:9333).
const path = require("path");
const os = require("os");

function playwright() {
  const tries = ["playwright-core", path.join(process.env.FLOW_MCP_DIR || path.join(os.homedir(), "flow-mcp"), "node_modules", "playwright-core"), "playwright"];
  for (const t of tries) { try { return require(t); } catch (_) { /* next */ } }
  console.error("playwright-core not found: npm i playwright-core, or set FLOW_MCP_DIR to the Flow tool's folder");
  process.exit(1);
}

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i > 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

(async () => {
  const { chromium } = playwright();
  const many = Number(arg("--tiles", 8));
  const shot = arg("--shot", "");
  const cdp = process.env.FLOW_CDP || "http://127.0.0.1:9333";
  const browser = await chromium.connectOverCDP(cdp).catch((e) => {
    console.error(`cannot reach the browser at ${cdp}: ${e.message.split("\n")[0]}`);
    console.error("run this in a normal terminal (not a sandboxed agent shell), with the Flow Chrome window open");
    process.exit(1);
  });
  let seen = 0;
  for (const ctx of browser.contexts()) {
    for (const page of ctx.pages()) {
      const url = page.url();
      if (!url.includes("flow.google.com")) continue;
      seen += 1;
      const slot = (url.match(/\/u\/(\d+)\//) || [])[1];
      console.log("PAGE   ", url.slice(0, 140));
      console.log("account", slot ? `slot /u/${slot}/` : "the default account (no /u/N in the address)");
      console.log("project", /\/project\//.test(url) ? "open" : "NOT open: this is not a project page");
      const tiles = page.locator("flow-grid-tile-container");
      const n = await tiles.count();
      console.log("tiles  ", n);
      for (let i = 0; i < Math.min(n, many); i++) {
        const t = tiles.nth(i);
        const kind = (await t.locator("video").count()) ? "video" : (await t.locator("img").count()) ? "image" : "no media";
        const text = ((await t.innerText().catch(() => "")) || "").replace(/\s+/g, " ").slice(0, 260);
        console.log(`  #${i + 1} ${kind}${text ? ": " + text : ""}`);
      }
      // Flow's own reasons, counted over every tile and the rest of the page
      const body = ((await page.locator("body").innerText().catch(() => "")) || "").replace(/\s+/g, " ");
      const reasons = [/You've reached your usage limit[^.]*\./gi, /This generation might violate our policies\./gi, /[^.]{0,60}third-party[^.]{0,80}\./gi, /Audio generation failed[^.]{0,80}\.?/gi, /Something went wrong[^.]{0,80}\.?/gi];
      const count = {};
      for (const re of reasons) for (const m of body.match(re) || []) count[m.trim()] = (count[m.trim()] || 0) + 1;
      const said = Object.entries(count).map(([s, k]) => `"${s}" x${k}`);
      console.log("says   ", said.length ? said.join(" || ") : "(no limit, policy or failure sentence on the page)");
      if (shot) {
        await page.screenshot({ path: shot, type: "jpeg", quality: 70 }).then(() => console.log("shot   ", shot), (e) => console.log("no screenshot:", e.message.split("\n")[0]));
      }
    }
  }
  if (!seen) console.log("no Flow page is open in that browser");
  process.exit(0);
})().catch((e) => { console.error("FAILED:", e.message); process.exit(1); });
