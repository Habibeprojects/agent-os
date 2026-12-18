// Offline smoke test for viral-patterns scripts: no network, no browser. Run: node evals/test_scripts.mjs
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const dir = path.join(root, "scripts");
let fails = 0;
const ok = (name, cond, info = "") => { console.log(`${cond ? "PASS" : "FAIL"}  ${name}${cond ? "" : "  " + info}`); if (!cond) fails++; };
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "viral-"));
const LOG = path.join(tmp, "log.csv");
const run = (args) => spawnSync("node", [path.join(dir, "log.mjs"), ...args, "--log", LOG], { encoding: "utf8" });

for (const f of ["log.mjs", "originality.mjs"]) ok(`syntax ${f}`, spawnSync("node", ["--check", path.join(dir, f)]).status === 0);
{ // the Workflow runtime runs the body inside an async function (top-level await and return are legal): check it that way
  const src = fs.readFileSync(path.join(root, "workflows", "viral.js"), "utf8");
  const meta = /^export const meta = \{[\s\S]*?\n\}\n/.exec(src); ok("workflow starts with a literal meta block", !!meta);
  const esm = path.join(tmp, "viral.check.mjs"); fs.writeFileSync(esm, (meta ? meta[0] : "") + "async function __body() {\n" + src.slice(meta ? meta[0].length : 0) + "\n}\n");
  const r = spawnSync("node", ["--check", esm], { encoding: "utf8" }); ok("workflow script body parses", r.status === 0, r.stderr.split("\n").slice(0, 3).join(" | "));
}

const row = { platform: "tiktok", niche: "riads", url: "https://www.tiktok.com/@x/video/1", creator: "x", creator_followers: 10000, format: "video", length_s: 34, posted_date: "2026-09-01", views: 300000, likes: 20000, comments: 500, shares: 900, saves: 1200, hook_text: "POV: you open the riad door", hook_type: "pov", visual_pattern: "walk-in", audio: "voice", text_overlay: "no", story_structure: "transformation", emotion: "awe", curiosity_gap: "what is behind the door", social_proof: "none", novelty_controversy: "none", cta: "send this to your travel buddy", loop_replay: "no", shareability: "friends planning Morocco", pacing: "fast", why_it_worked: "awe reveal", pattern_name: "door reveal", reusability_score: 4 };
const rowsFile = path.join(tmp, "rows.json");
fs.writeFileSync(rowsFile, JSON.stringify([row, { ...row, url: "https://bad", platform: "snapchat" }, { ...row, url: "https://www.tiktok.com/@x/video/2", views: 0, likes: 0 }]));
const add = run(["add", rowsFile]);
ok("log add: valid row added, computes ratio and velocity", /added v-\d{8}-001 tiktok\/riads ratio 30 velocity \d+\/day/.test(add.stdout), add.stdout + add.stderr);
ok("log add: bad platform rejected with the list", /platform must be one of linkedin, instagram/.test(add.stderr));
ok("log add: zero views and likes rejected", /views and likes are both 0/.test(add.stderr));
ok("log add: exit 2 when some rows were skipped", add.status === 2);
ok("log add: duplicate url refused", /already logged/.test(run(["add", rowsFile]).stderr));
ok("log top ranks by ratio", /door reveal/.test(run(["top", "--platform", "tiktok"]).stdout));
ok("log top: empty filter names the log", /no rows match/.test(run(["top", "--platform", "x"]).stderr));
const card = run(["card", "v-" + new Date().toISOString().slice(0, 10).replace(/-/g, "") + "-001", "--out", path.join(tmp, "cards")]);
const cardFile = fs.existsSync(path.join(tmp, "cards")) ? fs.readdirSync(path.join(tmp, "cards"))[0] : null;
ok("log card writes a Pattern Card from the template", card.status === 0 && cardFile && /door reveal/.test(fs.readFileSync(path.join(tmp, "cards", cardFile), "utf8")), card.stderr);
ok("log card never overwrites", run(["card", "v-" + new Date().toISOString().slice(0, 10).replace(/-/g, "") + "-001", "--out", path.join(tmp, "cards")]).status === 1);
const id1 = "v-" + new Date().toISOString().slice(0, 10).replace(/-/g, "") + "-001";
const up = run(["update", id1, "views=600000", "likes=30000"]);
ok("log update re-reads numbers and keeps the old ones in notes", up.status === 0 && /ratio 60/.test(up.stdout) && /prev views=300000/.test(fs.readFileSync(LOG, "utf8")), up.stdout + up.stderr);
ok("log update refuses unknown fields", /cannot update/.test(run(["update", id1, "url=x"]).stderr));
fs.writeFileSync(rowsFile, JSON.stringify([{ ...row, url: "https://www.tiktok.com/@x/video/3", reusability_score: undefined, source_text: "POV: you open the riad door. Full caption here." }]));
const add2 = run(["add", rowsFile]);
ok("log add: unscored row allowed and source_text saved to sources/", add2.status === 0 && fs.existsSync(path.join(tmp, "sources", id1.replace(/001$/, "002") + ".txt")), add2.stdout + add2.stderr);
ok("log check passes a clean log", run(["check"]).status === 0);
ok("log fields prints the schema", /hook_type/.test(run(["fields"]).stdout));

const src = path.join(tmp, "src.txt"), bad = path.join(tmp, "bad.txt"), good = path.join(tmp, "good.txt");
fs.writeFileSync(src, "I stopped brainstorming SaaS ideas. Now 57 AI agents argue about them. I built an Idea Council in Claude Code.");
fs.writeFileSync(bad, "I stopped brainstorming SaaS ideas. Now 57 AI agents argue about them. Riads are nice.");
fs.writeFileSync(good, "Six agents spent an hour fighting over which riad offer to sell. One survived.");
const o = (d) => spawnSync("node", [path.join(dir, "originality.mjs"), d, src], { encoding: "utf8" });
ok("originality fails a copied sentence", o(bad).status === 2 && /word run is copied/.test(o(bad).stdout));
ok("originality passes an original draft", o(good).status === 0 && /PASS/.test(o(good).stdout));
const nums = path.join(tmp, "nums.txt"); fs.writeFileSync(nums, "Our riad hosts 3,018 guests a year and charges $24 a night.");
const srcN = path.join(tmp, "srcn.txt"); fs.writeFileSync(srcN, "Scouts read 3,018 public posts. The idea costs $24/mo flat.");
const on = spawnSync("node", [path.join(dir, "originality.mjs"), nums, srcN], { encoding: "utf8" });
ok("originality fails when the source's figures appear in the draft", on.status === 2 && /figures appear/.test(on.stdout), on.stdout);
ok("originality --allow-numbers lets a sourced public figure through", spawnSync("node", [path.join(dir, "originality.mjs"), nums, srcN, "--allow-numbers"], { encoding: "utf8" }).status === 0);
ok("originality usage without files", spawnSync("node", [path.join(dir, "originality.mjs")], { encoding: "utf8" }).status === 1);

// score_post.mjs: caption rules, error messages, validation on a small fixture (no ffmpeg needed)
{
  const sp = (a) => spawnSync("node", [path.join(dir, "score_post.mjs"), ...a], { encoding: "utf8" });
  ok("syntax score_post.mjs", spawnSync("node", ["--check", path.join(dir, "score_post.mjs")]).status === 0);
  const strong = path.join(tmp, "strong.txt");
  fs.writeFileSync(strong, "My daughter asked me what Claude does all day.\nIt is hard to explain a terminal.\nSo I made a fluffy guy who acts it out.\nHe types when it writes code.\nHe waves when it needs me.\nIt took 3 evenings and 412 lines.\nWhat would you build for your kids?");
  const s1 = sp(["--caption", strong]);
  ok("score_post: a first-person story caption passes C1-C3 and scores high", s1.status === 0 && /ok\s+C1/.test(s1.stdout) && /ok\s+C2/.test(s1.stdout) && /Score (9\d|100)\/100/.test(s1.stdout), s1.stdout);
  const weak = path.join(tmp, "weak.txt");
  fs.writeFileSync(weak, "Every Great Journey Starts With A Simple Plan.\nVisit [link] #travel #tours #morocco #holiday #trip");
  const s2 = sp(["--caption", weak, "--account", "company"]);
  ok("score_post: a slogan from a page with a link and hashtags fails C7, C8, C10, C11", /FIX\s+C7/.test(s2.stdout) && /FIX\s+C8/.test(s2.stdout) && /FIX\s+C10/.test(s2.stdout) && /FIX\s+C11/.test(s2.stdout), s2.stdout);
  ok("score_post: prints the judged items", /Still to judge by eye/.test(s1.stdout));
  ok("score_post: missing caption file is named", /caption file not found: .*nope\.txt/.test(sp(["--caption", path.join(tmp, "nope.txt")]).stderr));
  ok("score_post: unknown rules version lists the real ones", /unknown rules "v9"; use one of v1, v2/.test(sp(["--caption", strong, "--rules", "v9"]).stderr));
  const fx = [];
  for (let i = 0; i < 12; i++) fx.push({ q: "t", i, kind: i % 3 ? "person" : "co", ageDays: 2, followers: 1000 * (i + 1), re: i % 3 ? 40 + 10 * i : 2, co: i % 3 ? 5 : 0, rp: 0, v: { dur: 40, fmt: "16:9", changeShare: 0.8, firstChangeAt: 0.5, maxStillS: 1 }, text: i % 3 ? "I built this last week.\nIt took 9 days.\nHere is what happened.\nThe first client said yes.\nWhat would you try?" : "Introducing Our New Product Today For Everyone" });
  const fxf = path.join(tmp, "fx.json"); fs.writeFileSync(fxf, JSON.stringify(fx));
  const val = sp(["--validate", fxf]);
  ok("score_post --validate reports a rank correlation on a fixture", val.status === 0 && /rank correlation, score vs engagement per follower adjusted for account size: 0\.\d+/.test(val.stdout), val.stdout + val.stderr);
}

fs.rmSync(tmp, { recursive: true, force: true });
console.log(fails ? `${fails} failed` : "all passed");
process.exitCode = fails ? 1 : 0;
