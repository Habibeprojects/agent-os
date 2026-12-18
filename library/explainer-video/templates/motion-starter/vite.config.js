// Timing source, first found wins: $MOTION_TIMING, ../voiceover/timing.json (vo_mix flow mode output), src/timing.json (example).
// So a re-voiced line moves the picture on the next render with no copying.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const timing = [process.env.MOTION_TIMING, path.resolve(here, "../voiceover/timing.json"), path.resolve(here, "src/timing.json")]
  .find((p) => p && fs.existsSync(p));
console.log(`[motion] timing: ${timing}`);
// Word times (scripts/word_times.py -> ../voiceover/words.json): "@words" for src/words.js; {} until generated.
const words = [process.env.MOTION_WORDS, path.resolve(here, "../voiceover/words.json"), path.resolve(here, "src/words.example.json")]
  .find((p) => p && fs.existsSync(p));

export default {
  resolve: { alias: { "@timing": timing, "@words": words } },
  define: { __TIMING_PATH__: JSON.stringify(timing.split(path.sep).join("/")) },   // printed by motion_render.mjs
  server: { host: "127.0.0.1", fs: { allow: [path.resolve(here, "..")] } },   // IPv4: with_dev_server.mjs polls 127.0.0.1
};
