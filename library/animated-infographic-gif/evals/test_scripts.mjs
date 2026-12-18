// Offline smoke test: no browser, no network. Run: node evals/test_scripts.mjs
// The full render (Playwright + ffmpeg) is tested by running scripts/make_gif.sh on templates/page.html.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
let fails = 0;
const ok = (name, cond, info = "") => { console.log(`${cond ? "PASS" : "FAIL"}  ${name}${cond ? "" : "  " + info}`); if (!cond) fails++; };
const run = (bin, args) => spawnSync(bin, args, { encoding: "utf8" });

ok("syntax render_frames.mjs", run("node", ["--check", path.join(root, "scripts/render_frames.mjs")]).status === 0);
ok("syntax make_gif.sh", run("bash", ["-n", path.join(root, "scripts/make_gif.sh")]).status === 0);
const py = run("python3", ["--version"]).error ? "python" : "python3";
const page = fs.readFileSync(path.join(root, "templates/page.html"), "utf8");
ok("template keeps the seek contract", /window\.__D\s*=/.test(page) && /window\.seek\s*=/.test(page) && /has\('render'\)/.test(page));
ok("template draws frame 0 complete", /\['tag', 'title', 'sub', 'pL', 'pR'\]\.forEach/.test(page));

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "gif-"));
fs.writeFileSync(path.join(tmp, "a.png"), Buffer.from("89504e470d0a1a0a", "hex"));
fs.writeFileSync(path.join(tmp, "p.html"), '<img src="a.png"><img src="https://x.test/b.png"><img src="missing.jpg">');
const r = run(py, [path.join(root, "scripts/inline_images.py"), path.join(tmp, "p.html"), path.join(tmp, "o.html")]);
const out = fs.existsSync(path.join(tmp, "o.html")) ? fs.readFileSync(path.join(tmp, "o.html"), "utf8") : "";
ok("inline_images inlines local files", out.includes("data:image/png;base64,"));
ok("inline_images leaves remote URLs", out.includes('src="https://x.test/b.png"'));
ok("inline_images reports a missing file", r.status === 1 && /MISSING: missing\.jpg/.test(r.stdout));
const bad = run("node", [path.join(root, "scripts/render_frames.mjs")]);
ok("render_frames prints usage without args", bad.status === 2 && /usage/.test(bad.stderr));
fs.rmSync(tmp, { recursive: true, force: true });
console.log(fails ? `${fails} failed` : "all passed");
process.exit(fails ? 1 : 0);
