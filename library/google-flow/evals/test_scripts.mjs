// Offline smoke test for google-flow scripts: no network, no browser, no credits. Run: node evals/test_scripts.mjs
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "scripts");
let fails = 0;
const ok = (name, cond, info = "") => { console.log(`${cond ? "PASS" : "FAIL"}  ${name}${cond ? "" : "  " + info}`); if (!cond) fails++; };
const node = (args) => spawnSync("node", args, { encoding: "utf8" });

for (const f of ["clip_tools.mjs", "guard_policy.mjs"]) { const r = node(["--check", path.join(dir, f)]); ok(`syntax ${f}`, r.status === 0, r.stderr); }
{ // python3 on macOS/Linux, python on Windows; ast.parse checks syntax without writing __pycache__
  const code = "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())";
  let r = spawnSync("python3", ["-c", code, path.join(dir, "cut_sheets.py")], { encoding: "utf8" });
  if (r.error) r = spawnSync("python", ["-c", code, path.join(dir, "cut_sheets.py")], { encoding: "utf8" });
  ok("syntax cut_sheets.py", r.status === 0, r.stderr); }
ok("no API route left (the user's rule: Gemini API for voice only)", !fs.existsSync(path.join(dir, "flow_api.mjs")));

// policy hook: Gemini API image/video calls blocked; voice and everything else allowed
const guard = (input) => spawnSync("node", [path.join(dir, "guard_policy.mjs")], { input: JSON.stringify({ tool_input: input }), encoding: "utf8" }).status;
ok("blocks a curl to Omni on the Gemini API", guard({ command: "curl https://generativelanguage.googleapis.com/v1beta/interactions -d '{\"model\":\"gemini-omni-1.1-flash\"}'" }) === 2);
ok("blocks writing a script that calls Nano Banana", guard({ content: 'fetch("https://generativelanguage.googleapis.com/v1beta/interactions", { body: JSON.stringify({ model: "gemini-nano-banana-2.1" }) })' }) === 2);
ok("blocks a Veo call that uses the key", guard({ command: "node gen.mjs --model veo-3.1-fast-generate-preview  # reads GEMINI_API_KEY" }) === 2);
ok("blocks the old flow_api.mjs", guard({ command: "node flow_api.mjs video --prompt x" }) === 2);
ok("allows Gemini voice (TTS)", guard({ command: "node google_tts.mjs timeline.json  # gemini-3.8-flash-tts with GEMINI_API_KEY" }) === 0);
ok("allows ffmpeg and plain Flow notes", guard({ command: "ffmpeg -i c1.mp4 x.png" }) === 0 && guard({ content: "Flow settings: Omni 1.1 Flash, Nano Banana 2.1" }) === 0);

// clip tools on a synthetic clip (needs ffmpeg)
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "flow-"));
const clip = path.join(tmp, "c.mp4");
const mk = spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1920x1080:rate=24:duration=2", "-pix_fmt", "yuv420p", clip]);
if (mk.status !== 0) ok("clip tests need ffmpeg on PATH", false);
else {
  const ct = (a) => node([path.join(dir, "clip_tools.mjs"), ...a]);
  const p = JSON.parse(ct(["probe", clip]).stdout || "{}");
  ok("probe reads size, fps, duration", p.width === 1920 && p.fps === 24 && p.duration === 2);
  const s = ct(["sheet", clip, "--fps", "6", "--aspect", "1:1", "--out", path.join(tmp, "s.png")]);
  ok("sheet prints the time legend", s.status === 0 && /Tile k shows t = k \/ 6 s/.test(s.stdout), s.stderr);
  fs.writeFileSync(path.join(tmp, "w.json"), JSON.stringify({ l1: [{ w: "Hello", s: 0.0, e: 0.4 }, { w: "world", s: 0.5, e: 0.9 }] }));
  const sw = ct(["sheet", clip, "--fps", "2", "--out", path.join(tmp, "sw.png"), "--words", path.join(tmp, "w.json")]);
  const leg = fs.existsSync(path.join(tmp, "sw_words.md")) ? fs.readFileSync(path.join(tmp, "sw_words.md"), "utf8") : "";
  ok("sheet --words writes the word legend", sw.status === 0 && /\| 0 \| 0\.00 \| Hello \|/.test(leg) && /\| 1 \| 0\.50 \| world \|/.test(leg), sw.stderr + leg);
  const fr = ct(["frames", clip, path.join(tmp, "f"), "--size", "540"]);
  const man = JSON.parse(fs.readFileSync(path.join(tmp, "f", "manifest.json"), "utf8"));
  ok("frames: square crop + manifest", fr.status === 0 && man.n === 48 && man.width === 540 && man.height === 540, fr.stderr);
  ok("frames never overwrite an existing sequence", ct(["frames", clip, path.join(tmp, "f")]).status === 1);
  const lf = ct(["lastframe", clip, path.join(tmp, "last.png")]);
  ok("lastframe writes the final frame", lf.status === 0 && fs.existsSync(path.join(tmp, "last.png")), lf.stderr);
  ok("unknown command names the commands", /probe, sheet, frames, lastframe/.test(ct(["bogus"]).stderr));
}
fs.rmSync(tmp, { recursive: true, force: true });
console.log(fails ? `${fails} failed` : "all passed");
process.exitCode = fails ? 1 : 0;
