// flow_project_on_account.cjs: open a NEW Flow project on the Google account the user has switched the Flow
// window to, when that account is not the browser's default one. A Flow tool's "new project" call opens
// flow.google.com/, which is always the default account: a batch queued after it spends the wrong account's credits.
//
// Run (a normal terminal, with the user's yes to continue on that account):
//   node flow_project_on_account.cjs <slot> "<project name>"
// <slot> is the number in the Flow address after the user switched: flow.google.com/u/2/... -> 2.
// It refuses to run when the open Flow page is on another account. It presses "New project" on that account's
// home page, types the name, then PRINTS the buttons and dialogs it sees and stops. It accepts no dialog:
// a one-time "Rights to use this image" or terms dialog on a new account is the user's to click.
// After it: check with flow_look.cjs that the address has /u/<slot>/ before any paid generation.
//
// Needs: Node 18+, playwright-core (npm i playwright-core, or FLOW_MCP_DIR; default ~/flow-mcp), the Flow Chrome
// window with a remote debugging port (FLOW_CDP, default http://127.0.0.1:9333).
const path = require("path");
const os = require("os");

function playwright() {
  const tries = ["playwright-core", path.join(process.env.FLOW_MCP_DIR || path.join(os.homedir(), "flow-mcp"), "node_modules", "playwright-core"), "playwright"];
  for (const t of tries) { try { return require(t); } catch (_) { /* next */ } }
  console.error("playwright-core not found: npm i playwright-core, or set FLOW_MCP_DIR to the Flow tool's folder");
  process.exit(1);
}

(async () => {
  const slot = process.argv[2];
  const title = process.argv[3] || "";
  if (!/^\d+$/.test(slot || "") || !title) {
    console.error('usage: node flow_project_on_account.cjs <slot number> "<project name>"');
    process.exit(1);
  }
  const { chromium } = playwright();
  const browser = await chromium.connectOverCDP(process.env.FLOW_CDP || "http://127.0.0.1:9333");
  let page;
  for (const ctx of browser.contexts()) for (const p of ctx.pages()) if (p.url().includes("flow.google.com")) page = page || p;
  if (!page) throw new Error("no Flow page in that Chrome window");
  if (!new RegExp(`/u/${slot}/`).test(page.url())) {
    throw new Error(`the open Flow page is not on /u/${slot}/ (${page.url().slice(0, 80)}): ask the user to switch the account in the Flow window first`);
  }
  await page.goto(`https://flow.google.com/u/${slot}/?hl=en`, { waitUntil: "domcontentloaded" });
  const button = page.getByRole("button", { name: /new project/i }).first();
  await button.waitFor({ state: "visible", timeout: 30000 });
  await button.click();
  await page.waitForURL(/\/project\/[0-9a-f-]{36}/, { timeout: 30000 });
  const name = page.getByRole("textbox", { name: "Editable text" }).first();
  await name.waitFor({ state: "visible", timeout: 15000 }).catch(() => {});
  await name.fill(title).catch(() => {});
  await name.press("Enter").catch(() => {});
  await page.waitForTimeout(2500);
  console.log("project page:", page.url());
  const buttons = await page.getByRole("button").evaluateAll((els) => els.map((e) => (e.getAttribute("aria-label") || e.innerText || "").replace(/\s+/g, " ").trim()).filter(Boolean));
  // a button label can hold the account's name and address: leave those out
  console.log("buttons:", [...new Set(buttons)].filter((b) => !/@|Google Account/i.test(b)).slice(0, 40).join(" | "));
  const dialogs = await page.getByRole("dialog").allInnerTexts().catch(() => []);
  console.log("dialogs:", dialogs.length ? dialogs.map((d) => d.replace(/\s+/g, " ").slice(0, 200)).join(" || ") + "  <- the user clicks these, not the agent" : "none");
  console.log("a side panel with a \"Close\" button hides the composer: close it before generating");
  process.exit(0);
})().catch((e) => { console.error("FAILED:", e.message); process.exit(1); });
