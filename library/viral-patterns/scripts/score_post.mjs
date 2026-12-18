#!/usr/bin/env node
// Pre-publish score for a LinkedIn video post: the caption and (optionally) the video file, against rules measured on
// real LinkedIn posts (study 2026-10-20, references/linkedin-video-checklist.md). Prints each rule, pass/fail, and the fix.
//   node score_post.mjs --caption post.txt [--video film.mp4 | --features feats.json] [--account person|company] [--json]
//   node score_post.mjs --validate study.json [more.json ...]   score every researched post blind (numbers unused) and
//                                                                report the rank correlation with real engagement
// Rules v1 were frozen on 2026-10-20 from 35 posts (two searches) before the held-out searches were scored.
// The automated score covers what a script can measure; the judged items it prints still need a fresh-eye review.
import fs from "node:fs";
import { spawnSync } from "node:child_process";

const args = process.argv.slice(2);
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const has = (k) => args.includes(k);

export function textFeatures(text) {
  const t = (text || "").replace(/​/g, "").trim();
  const lines = t.split("\n").map((s) => s.trim()).filter(Boolean);
  const hook = lines[0] || "";
  const last = lines.slice(-3).join(" ");
  const nums = t.match(/\d[\d,.']*%?/g) || [];
  const odd = nums.filter((n) => { const v = n.replace(/[,.'%]/g, ""); return v.length >= 2 && !/0{2,}$/.test(v); });
  return {
    chars: t.length, lines: lines.length, hook, hookChars: hook.length,
    hookI: /\b(I|I'm|I've|We|we|my|My|our|Our|Me)\b/.test(hook),
    hookQ: /\?\s*$/.test(hook), hookDefinition: /^(what is|what are|ever wondered|did you know|introducing)\b/i.test(hook),
    avgLine: Math.round(t.length / Math.max(1, lines.length)),
    hashtags: (t.match(/#[\p{L}\d_]+/gu) || []).length,
    link: /https?:\/\/|lnkd\.in|\[link\]|\b\w+\.(com|ai|io|dev|co|me|app)\/\S*/i.test(t),
    endQ: /\?/.test(last),
    cta: /comment\s+["'“”‘’]?[A-Z]{3,}|repost|♻️|follow (me|for|us)|save this|send this/i.test(t),
    story: /\b(yesterday|last (week|month|year)|years? ago|when I|I was|in 20\d\d|today I|this morning|asked me|told me)\b/i.test(t),
    quotes: Math.floor(((t.match(/["“”]/g) || []).length) / 2),
    oddNums: odd.length,
    slogan: (() => { const w = hook.replace(/[^\p{L}\s']/gu, " ").split(/\s+/).filter((x) => x.length > 1); if (w.length < 4) return false;
      return w.filter((x) => /^\p{Lu}/u.test(x)).length / w.length >= 0.7 || w.filter((x) => x.length >= 3 && x === x.toUpperCase()).length / w.length >= 0.3; })(),
  };
}

export function videoFeatures(file) {
  const probe = spawnSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", file], { encoding: "utf8" });
  if (probe.status !== 0) throw new Error(`ffprobe could not read ${file}: ${probe.stderr.trim().split("\n").pop()} (is ffmpeg installed and the path right?)`);
  const p = JSON.parse(probe.stdout); const st = p.streams?.[0] || {}; const dur = +p.format?.duration || 0;
  const W = 48, H = Math.max(2, Math.round((48 * st.height) / st.width / 2) * 2);
  const raw = spawnSync("ffmpeg", ["-v", "error", "-i", file, "-t", "90", "-vf", `fps=2,scale=${W}:${H},format=gray`, "-f", "rawvideo", "-"], { maxBuffer: 1 << 28 });
  if (raw.status !== 0) throw new Error(`ffmpeg could not decode ${file}: ${String(raw.stderr).trim().split("\n").pop()}`);
  const buf = raw.stdout, n = Math.floor(buf.length / (W * H)), step = 0.5, d = [];
  for (let k = 0; k < n; k++) {
    let diff = 0; if (k) { for (let i = 0; i < W * H; i++) diff += Math.abs(buf[k * W * H + i] - buf[(k - 1) * W * H + i]); diff /= W * H; }
    d.push([k * step, diff]);
  }
  const changes = d.filter((r) => r[1] >= 3).length;
  let run = 0, maxStill = 0; for (const r of d.slice(1)) { if (r[1] < 1) { run += step; maxStill = Math.max(maxStill, run); } else run = 0; }
  const ar = st.width / st.height;
  return { dur: +dur.toFixed(1), fmt: ar < 0.7 ? "9:16" : ar < 0.95 ? "4:5" : ar < 1.1 ? "1:1" : "16:9", changeShare: +(changes / Math.max(1, d.length)).toFixed(2), firstChangeAt: (d.find((r) => r[0] > 0 && r[1] >= 3) || [null])[0], maxStillS: +maxStill.toFixed(1) };
}

// Rules v1, frozen 2026-10-20 23:45 UTC from 35 posts. Held-out (travel + Marrakech, 24 posts): rho 0.11. Kept for the record.
// Points, check, and the fix printed when it fails.
const CAPTION_RULES = [
  ["C1 hook in the first person", 12, (f) => (f.hookI ? 1 : 0), "Open with I/my/we and a real moment ('My daughter asked me…', 'I stopped…'). Measured on 88 posts: ~4.5x an account of the same size."],
  ["C2 a specific moment or quote", 8, (f) => (f.story || f.quotes > 0 ? 1 : 0), "Put one concrete scene in the text: when, who, what was said."],
  ["C3 hook is not a question or a definition", 6, (f) => (f.hookQ || f.hookDefinition ? 0 : 1), "Replace 'What is X?' / a question opener with a statement of what happened or what you found."],
  ["C4 hook fits before 'see more' (<= 110 chars)", 4, (f) => (f.hookChars <= 110 ? 1 : 0), "Cut the first line to one sentence under 110 characters."],
  ["C5 short-line rhythm (>= 5 lines, avg <= 90 chars)", 10, (f) => ((f.lines >= 5) + (f.avgLine <= 90)) / 2, "Break the caption into short lines, one idea each."],
  ["C6 a specific number", 4, (f) => (f.oddNums >= 1 ? 1 : 0), "Add one real, precise number from your own work (14.9 s, 356 comments, $220), sourced."],
  ["C7 hashtags <= 3", 3, (f) => (f.hashtags <= 3 ? 1 : 0), "Keep 0-3 hashtags."],
  ["C8 no link in the body", 3, (f) => (f.link ? 0 : 1), "Move the link to the first comment."],
  ["C9 ends with one action", 4, (f) => (f.endQ || f.cta ? 1 : 0), "End with one real question people can answer from experience, or one ask (repost / comment WORD for a real asset)."],
  ["C10 posted from a person, not a page", 6, (f, ctx) => (ctx.account === "company" ? 0 : 1), "Post from the person (founder, clinician, owner); share it from the page afterwards."],
];
const VIDEO_RULES = [
  ["V1 length <= 60 s", 10, (v) => (v.dur <= 60 ? 1 : v.dur <= 90 ? 0.5 : 0), "Cut to 60 s or less (90 s at most): shorter videos did better at every account size."],
  ["V2 something moves by 0.5 s", 5, (v) => (v.firstChangeAt !== null && v.firstChangeAt <= 0.5 ? 1 : 0), "Start on motion: a camera already moving, a word landing, a person mid-sentence."],
  ["V3 no frozen picture over 2 s", 10, (v) => (v.maxStillS <= 2 ? 1 : v.maxStillS <= 4 ? 0.5 : 0), "Add a meaningful move to every still stretch (a word, a zoom, a number)."],
  ["V4 the picture changes in >= 60% of moments", 5, (v) => (v.changeShare >= 0.6 ? 1 : 0), "More visual beats: one every 2-4 s."],
  ["V5 vertical 9:16 or 4:5", 5, (v) => (v.fmt === "9:16" || v.fmt === "4:5" ? 1 : v.fmt === "1:1" ? 0.6 : 0), "Export a 4:5 or 9:16 cut for the feed."],
];
// Rules v2, frozen 2026-10-20 23:48 UTC from 59 posts (4 searches; in-sample rho 0.47): who posts and how the caption reads carried across niches;
// video length and vertical format did not (they flipped between niches), so they are advice, not points.
const RULE = (name) => [...CAPTION_RULES, ...VIDEO_RULES].find((r) => r[0].startsWith(name));
const W = (name, pts, fn) => { const r = RULE(name); return [r[0], pts, fn || r[2], r[3]]; };
const RULESETS = {
  v1: { caption: CAPTION_RULES, video: VIDEO_RULES },
  v2: {
    caption: [W("C1", 12), W("C2", 8), W("C3", 6), W("C4", 3), W("C5", 8), W("C6", 3), W("C7", 6), W("C8", 5), W("C9", 3), W("C10", 12),
      ["C11 hook is not a slogan or an alert", 4, (f) => (f.slogan ? 0 : 1), "Rewrite a Title Case slogan or ALL-CAPS alert as one plain sentence about something that happened."]],
    video: [["V1 length <= 90 s", 5, (v) => (v.dur <= 90 ? 1 : 0), "Cut to 90 s or less."], W("V2", 5), W("V3", 10), W("V4", 5)],
  },
};
export const DEFAULT_RULES = "v2";

export const JUDGED = [
  "Frame 0 is a finished picture and the payoff or the most striking real number is on screen by 1.5 s (muted autoplay)",
  "A person, their voice or their own artifact is in the film (founder, clinician, owner, the thing they built)",
  "Words on screen carry the story with the sound off (burned captions or kinetic type, >= 34 px at 1080 wide)",
  "The video matches the caption (LinkedIn names mismatched videos as bait, 2026)",
  "The post is worth something on its own; any comment-gated asset exists and will be sent",
  "Client lines present (clinic: educational line, 988; no tool names in client films; disclosure when paid)",
];

export function score(text, v, ctx = {}) {
  const set = RULESETS[ctx.rules || DEFAULT_RULES];
  if (!set) throw new Error(`unknown rules "${ctx.rules}"; use one of ${Object.keys(RULESETS).join(", ")}`);
  const f = textFeatures(text);
  const rows = []; let got = 0, max = 0;
  for (const [name, pts, fn, fix] of set.caption) { const s = fn(f, ctx); rows.push({ rule: name, points: +(s * pts).toFixed(1), of: pts, fix: s < 1 ? fix : "" }); got += s * pts; max += pts; }
  if (v) for (const [name, pts, fn, fix] of set.video) { const s = fn(v); rows.push({ rule: name, points: +(s * pts).toFixed(1), of: pts, fix: s < 1 ? fix : "" }); got += s * pts; max += pts; }
  return { score: Math.round((100 * got) / max), got: +got.toFixed(1), max, rows, hook: f.hook, rules: ctx.rules || DEFAULT_RULES };
}

function rank(xs) { const o = xs.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]); const r = Array(xs.length); for (let i = 0; i < o.length;) { let j = i; while (j + 1 < o.length && o[j + 1][0] === o[i][0]) j++; for (let k = i; k <= j; k++) r[o[k][1]] = (i + j) / 2 + 1; i = j + 1; } return r; }
function spearman(a, b) { const ra = rank(a), rb = rank(b), m = (ra.length + 1) / 2; let n = 0, da = 0, db = 0; for (let i = 0; i < ra.length; i++) { n += (ra[i] - m) * (rb[i] - m); da += (ra[i] - m) ** 2; db += (rb[i] - m) ** 2; } return da && db ? +(n / Math.sqrt(da * db)).toFixed(2) : null; }

function validate(files) {
  const rows = files.flatMap((f) => JSON.parse(fs.readFileSync(f, "utf8")));
  const use = rows.filter((r) => r.followers >= 100 && r.v && !r.v.err && (r.ageDays || 0) >= 0.3);
  if (use.length < 8) { console.error(`only ${use.length} usable rows (need followers >= 100, a measured video, age >= 0.3 d); files: ${files.join(", ")}`); process.exit(1); }
  for (const r of use) {
    r.er = (1000 * ((r.re || 0) + 2 * (r.co || 0) + 3 * (r.rp || 0))) / r.followers;
    r.y = Math.log10(r.er + 0.05); r.lf = Math.log10(r.followers);
    r.s = score(r.text || "", r.v, { account: r.kind === "co" ? "company" : "person", rules: opt("--rules") }).score;
  }
  const mx = use.reduce((a, r) => a + r.lf, 0) / use.length, my = use.reduce((a, r) => a + r.y, 0) / use.length;
  const b = use.reduce((a, r) => a + (r.lf - mx) * (r.y - my), 0) / use.reduce((a, r) => a + (r.lf - mx) ** 2, 0);
  for (const r of use) r.res = r.y - (my + b * (r.lf - mx));
  const rhoRes = spearman(use.map((r) => r.s), use.map((r) => r.res)), rhoRaw = spearman(use.map((r) => r.s), use.map((r) => r.y));
  console.log(`validated on ${use.length} posts from ${files.length} file(s) (numbers unused when scoring)`);
  console.log(`rank correlation, score vs engagement per follower adjusted for account size: ${rhoRes}`);
  console.log(`rank correlation, score vs engagement per follower (raw): ${rhoRaw}`);
  const q = [...use].sort((a, c) => c.s - a.s), third = Math.max(1, Math.floor(use.length / 3));
  const med = (xs) => { const s = [...xs].sort((a, c) => a - c); return s[Math.floor(s.length / 2)]; };
  console.log(`median engagement per 1k followers: top third by score ${med(q.slice(0, third).map((r) => r.er)).toFixed(1)}, bottom third ${med(q.slice(-third).map((r) => r.er)).toFixed(1)}`);
  return { n: use.length, rhoRes, rhoRaw };
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, "/").replace(/^([A-Za-z]):/, "/$1:")}` || process.argv[1].endsWith("score_post.mjs")) {
  if (has("--validate")) { const files = args.filter((a, i) => !a.startsWith("--") && args[i - 1] !== "--rules"); validate(files); process.exit(0); }
  const capFile = opt("--caption");
  if (!capFile && !opt("--text")) { console.error("usage: node score_post.mjs --caption post.txt [--video film.mp4 | --features feats.json] [--account person|company] [--json]\n       node score_post.mjs --validate study.json [...]"); process.exit(1); }
  if (capFile && !fs.existsSync(capFile)) { console.error(`caption file not found: ${capFile}`); process.exit(1); }
  const text = capFile ? fs.readFileSync(capFile, "utf8") : opt("--text");
  let v = null;
  try { if (opt("--video")) v = videoFeatures(opt("--video")); else if (opt("--features")) v = JSON.parse(fs.readFileSync(opt("--features"), "utf8")); }
  catch (e) { console.error(e.message); process.exit(1); }
  const res = score(text, v, { account: opt("--account") || "person", rules: opt("--rules") });
  if (has("--json")) { console.log(JSON.stringify({ ...res, video: v, judged: JUDGED }, null, 2)); process.exit(0); }
  console.log(`Score ${res.score}/100 (${res.got} of ${res.max} points${v ? "" : ", caption only: pass --video to score the film"})`);
  console.log(`Hook: ${res.hook}`);
  if (v) console.log(`Video: ${v.dur} s ${v.fmt}, first move ${v.firstChangeAt} s, longest still ${v.maxStillS} s, changing ${Math.round(v.changeShare * 100)}%`);
  for (const r of res.rows) console.log(`${r.fix ? "FIX " : "ok  "} ${r.rule}: ${r.points}/${r.of}${r.fix ? "  -> " + r.fix : ""}`);
  console.log("Still to judge by eye (fresh reviewer, references/linkedin-video-checklist.md):");
  for (const j of JUDGED) console.log(`  [ ] ${j}`);
}
