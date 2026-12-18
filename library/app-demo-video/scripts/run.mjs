#!/usr/bin/env node
// Usage: node run.mjs <demo.spec.mjs> [options]
//   --dry         voice-over only: prints each scene's length and the minimum video length (fast, no browser)
//   --draft       fast preview encode (x264 veryfast); omit for the final, sharper, smaller file
//   --lang <code> record one language from spec.languages; "all" or "en,fr" records several
//   --only a,b    record only these scene ids (to fix one scene; the output is a partial video)
//   --no-cache    regenerate every voice clip instead of reusing identical ones
//   --headed      show the browser while recording
// Run it from the project root so Playwright resolves from the project's node_modules.
import path from "node:path";
import { pathToFileURL } from "node:url";
import { recordDemo } from "./engine.mjs";

const args = process.argv.slice(2);
const valueOf = (flag) => { const i = args.indexOf(flag); return i > -1 ? args[i + 1] : null; };
const takesValue = new Set(["--only", "--lang"]);
const specPath = args.find((a, i) => !a.startsWith("--") && !takesValue.has(args[i - 1]));
if (!specPath) {
  console.error("usage: node run.mjs <demo.spec.mjs> [--dry] [--draft] [--lang code|all] [--only a,b] [--no-cache] [--headed]");
  process.exit(2);
}

const mod = await import(pathToFileURL(path.resolve(specPath)).href);
const spec = typeof mod.default === "function" ? await mod.default() : mod.default;
if (args.includes("--headed")) spec.headed = true;

const available = Object.keys(spec.languages ?? {});
const langArg = valueOf("--lang");
let langs = [null];
if (available.length) {
  langs = !langArg ? [available[0]] : langArg === "all" ? available : langArg.split(",");
} else if (langArg) {
  console.error(`--lang given, but the spec has no "languages" block.`);
  process.exit(2);
}

const opts = {
  dry: args.includes("--dry"),
  draft: args.includes("--draft"),
  noCache: args.includes("--no-cache"),
  only: valueOf("--only")?.split(",") ?? null,
};

let failed = false;
for (const lang of langs) {
  try {
    await recordDemo(spec, { ...opts, lang });
  } catch (e) {
    failed = true;
    console.error(`\nFAILED${lang ? ` [${lang}]` : ""}:`, e.message);
  }
}
process.exit(failed ? 1 : 0);
