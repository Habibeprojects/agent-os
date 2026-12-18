// Smoke tests for the skill's scripts (no network, no credits): node evals/test_scripts.mjs
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../scripts");
let fails = 0;
const ok = (name, cond, extra = "") => { console.log(`${cond ? "PASS" : "FAIL"}  ${name}${extra ? "  " + extra : ""}`); if (!cond) fails++; };

const guard = (command) => spawnSync("node", [path.join(dir, "guard_overwrite.mjs")], { input: JSON.stringify({ tool_input: { command } }), encoding: "utf8" });
ok("guard blocks output == input", guard('ffmpeg -y -i "a b.mp4" -c copy "a b.mp4"').status === 2);
ok("guard blocks same file, different case/slashes", guard('ffmpeg -i C:/v/Clip.mp4 -c copy c:\\v\\clip.mp4').status === 2);
ok("guard allows a new output", guard('ffmpeg -y -i "a b.mp4" -c copy "a b - voiced.mp4"').status === 0);
ok("guard ignores other commands", guard("ls -la").status === 0);
ok("guard checks each chained command", guard('echo hi && ffmpeg -i x.mp4 -vf scale=640:-1 x.mp4').status === 2);

const env = { ...process.env }; delete env.ELEVENLABS_API_KEY;
const t = spawnSync("node", [path.join(dir, "eleven_tts.mjs"), "--list"], { env, encoding: "utf8" });
ok("eleven_tts explains a missing key without printing secrets", t.status === 1 && /ELEVENLABS_API_KEY is not set/.test(t.stderr));

const genv = { ...process.env }; delete genv.GEMINI_API_KEY; delete genv.GOOGLE_API_KEY;
const g = spawnSync("node", [path.join(dir, "google_tts.mjs"), "x.json"], { env: genv, encoding: "utf8" });
ok("google_tts explains a missing key without printing secrets", g.status === 1 && /GEMINI_API_KEY is not set/.test(g.stderr));
const gv = spawnSync("node", [path.join(dir, "google_tts.mjs"), "--voices"], { env: genv, encoding: "utf8" });
ok("google_tts --voices works offline", gv.status === 0 && /Charon/.test(gv.stdout));

const m = spawnSync("node", [path.join(dir, "motion_new.mjs"), dir], { encoding: "utf8" });
ok("motion_new refuses a non-empty folder", m.status === 1 && /not empty/.test(m.stderr));
const starter = path.resolve(dir, "../templates/motion-starter");
for (const f of ["src/main.js", "src/story.js", "vite.config.js"]) {
  const r = spawnSync("node", ["--check", path.join(starter, f)], { encoding: "utf8" });
  ok(`syntax starter ${f}`, r.status === 0, r.stderr.trim().split("\n")[0] || "");
}

for (const f of ["vo_mix.mjs", "eleven_tts.mjs", "google_tts.mjs", "guard_overwrite.mjs", "flute_shots.mjs", "flute_sheet.mjs", "flute_render.mjs", "cards.mjs", "stitch.mjs", "with_dev_server.mjs", "fetch_takes.mjs", "motion_render.mjs", "motion_new.mjs"]) {
  const r = spawnSync("node", ["--check", path.join(dir, f)], { encoding: "utf8" });
  ok(`syntax ${f}`, r.status === 0, r.stderr.trim().split("\n")[0] || "");
}
{ // flow mode: --estimate works before the film is rendered (video set but missing)
  const fs = await import("node:fs"), os = await import("node:os");
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "vo-")), tl = path.join(tmp, "timeline.json");
  fs.writeFileSync(tl, JSON.stringify({ mode: "flow", video: "motion/out/film.mp4", output: "film voiced.mp4", lines: [{ id: "v1", text: "Tell it your goal in one message." }] }));
  const e = spawnSync("node", [path.join(dir, "vo_mix.mjs"), tl, "--estimate"], { encoding: "utf8" });
  ok("vo_mix --estimate in flow mode before the video exists", e.status === 0 && /Estimated total/.test(e.stdout), e.stderr.trim().split("\n")[0] || "");
  fs.rmSync(tmp, { recursive: true, force: true });
}
{ // flow-layer.js: clip windows, frame index, fades, cue filter, validation (pure functions, no browser)
  const { pathToFileURL } = await import("node:url");
  const F = await import(pathToFileURL(path.join(dir, "..", "templates", "motion-starter", "src", "flow-layer.js")).href);
  const C = [{ id: "c1", t0: 0, t1: 4.6, n: 144 }, { id: "c2", t0: 17.34, t1: 20.34, n: 96 }];
  ok("flow-layer finds the clip at a time", F.inClip(C, 18)?.id === "c2" && F.inClip(C, 10) === null);
  ok("flow-layer frame index at 24 fps", F.frameIndex(C[1], 17.34 + 1.0) === 24 && F.frameIndex(C[0], 99) === 143);
  ok("flow-layer: first clip shows at once, others dissolve", F.clipOpacity(C[0], 0) === 1 && F.clipOpacity(C[1], 17.34) === 0 && F.clipOpacity(C[1], 18) === 1);
  ok("flow-layer drops scene cues inside a clip unless kept", F.flowCueFilter(C)(18) === false && F.flowCueFilter(C)(18, true) === true && F.flowCueFilter(C)(10) === true);
  const bad = F.validateClips([{ id: "a", t0: 0, t1: 5, n: 96 }, { id: "b", t0: 4, t1: 6, n: 96 }]);
  ok("flow-layer validation names a too-long window and an overlap", bad.some((e) => /longer than the clip/.test(e)) && bad.some((e) => /overlaps/.test(e)), bad.join(" | "));
}
{ // words.js: word times on the film clock; a missing word throws with what was heard, { frac } only on purpose
  const { pathToFileURL } = await import("node:url");
  const { makeW } = await import(pathToFileURL(path.join(dir, "..", "templates", "motion-starter", "src", "words.js")).href);
  const W = makeW({ lines: [{ id: "v5", start: 17.5, end: 20.9 }] }, { v5: [{ w: "Scouts", s: 17.74 }, { w: "read", s: 18.0 }, { w: "3", s: 18.34 }, { w: "read", s: 19.9 }] });
  ok("words: finds a word (case-insensitive)", W("v5", "scouts") === 17.74);
  ok("words: { after } finds a repeated word", W("v5", "read", { after: 19 }) === 19.9);
  ok("words: { frac } falls back on purpose", Math.abs(W("v5", "missing", { frac: 0.5 }) - 19.2) < 1e-9);
  let msg = ""; try { W("v5", "three"); } catch (e) { msg = e.message; }
  ok("words: a missing word throws and lists what was heard", /not heard in v5.*Heard: Scouts read 3 read/.test(msg), msg);
}
{ // vo_mix dead-air check: a 2.5 s voice gap fails, a 0.8 s gap passes (synthetic 1 s tones, no voice provider)
  const fs = await import("node:fs"), os = await import("node:os");
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "air-"));
  const tone = (f) => spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=1", "-ar", "24000", path.join(tmp, f)]);
  if (tone("a.wav").status !== 0) ok("dead-air test needs ffmpeg on PATH", false);
  else {
    tone("b.wav");
    const runGap = (gap) => { const tl = path.join(tmp, `t${gap}.json`); fs.writeFileSync(tl, JSON.stringify({ mode: "flow", outDir: `vo${gap}`, captions: "none", lines: [{ id: "v1", text: "One.", audio: "a.wav" }, { id: "v2", text: "Two.", audio: "b.wav", pauseBefore: gap }] })); return spawnSync("node", [path.join(dir, "vo_mix.mjs"), tl], { encoding: "utf8" }); };
    const long = runGap(2.5), short = runGap(0.8);
    ok("vo_mix fails a 2.5 s voice gap as dead air", long.status === 3 && /FAIL\s+no dead air.*v2/.test(long.stdout), (long.stdout + long.stderr).split("\n").filter((l) => /dead|rror/.test(l)).join(" | "));
    ok("vo_mix passes a 0.8 s voice gap", /PASS\s+no dead air/.test(short.stdout), (short.stdout + short.stderr).split("\n").filter((l) => /dead|rror/.test(l)).join(" | "));
  }
  fs.rmSync(tmp, { recursive: true, force: true });
}
const v = spawnSync("node", [path.join(dir, "vo_mix.mjs")], { encoding: "utf8" });
ok("vo_mix prints usage without a timeline", v.status === 1 && /Usage/.test(v.stderr));
console.log(fails ? `${fails} failed` : "all passed");
process.exit(fails ? 1 : 0);
