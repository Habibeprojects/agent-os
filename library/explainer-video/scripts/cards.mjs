// Renders cards (slate, chapter, caption, cta, endcard) to transparent PNGs with Playwright.
// Used by flute_render.mjs and stitch.mjs. Template: ../templates/cards.html (or "cardsTemplate" in the job file).
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));

export async function openCardRenderer(templatePath) {
  let chromium;
  try { ({ chromium } = createRequire(path.join(process.cwd(), "package.json"))("playwright")); }
  catch { throw new Error(`Playwright not found from ${process.cwd()}. Run from the project root after: npm i -D playwright && npx playwright install chromium`); }
  const tpl = fs.readFileSync(templatePath || path.join(here, "../templates/cards.html"), "utf8");
  const browser = await chromium.launch();
  return {
    async render(card, theme, w, h, out) {
      const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      const data = JSON.stringify({ ...card, theme, w, h }).replace(/</g, "\\u003c");
      await page.setContent(tpl.replace("<head>", `<head><script>window.CARD=${data};</script>`), { waitUntil: "load" });
      await page.waitForSelector("body[data-ready]", { timeout: 15000 }).catch(() => {
        throw new Error(`Card "${card.kind}" never became ready. ${errors.length ? "Page errors: " + errors.join(" | ") : "Fonts may have failed to load: check theme.fontsCss."}`);
      });
      fs.mkdirSync(path.dirname(out), { recursive: true });
      await page.screenshot({ path: out, omitBackground: true });
      await page.close();
      return out;
    },
    close: () => browser.close(),
  };
}
