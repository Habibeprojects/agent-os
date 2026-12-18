#!/usr/bin/env node
// PreToolUse hook on Flow's generate tool (mcp__flow__flow_generate) for the story-serial skill. The skill's rule:
// no video clip is queued without an agreed credit limit, a max_credits cap on the scene, and room left in the
// episode's ledger. Exit 2 = block, reason on stderr. A call that is not a story-serial episode passes untouched.
// The episode is found from the scene's file paths (first_frame or reference_images under <episode folder>/keys or
// /cast): the folder that holds episode.json. Limit = series.budget_credits; spent = spend.json (scripts/spend.py).
// Reads the hook's JSON on stdin; needs Node 18+, no packages.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, isAbsolute, join } from "node:path";

const block = (why) => {
  console.error(`story-serial spend guard: blocked. ${why}`);
  process.exit(2);
};
const episodeRoot = (p) => {
  if (typeof p !== "string" || !isAbsolute(p)) return null;
  let d = dirname(p);
  for (let i = 0; i < 4; i++) {
    if (existsSync(join(d, "episode.json"))) return d;
    if (dirname(d) === d) break;
    d = dirname(d);
  }
  return null;
};

let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let input = {};
  try { input = JSON.parse(raw).tool_input || {}; } catch { process.exit(0); }
  const scenes = Array.isArray(input.scenes) ? input.scenes : [];
  const videos = scenes.filter((s) => s && (s.type ?? "video") === "video");
  if (!videos.length) process.exit(0);
  const roots = new Set();
  for (const s of videos) {
    for (const p of [s.first_frame, s.last_frame, ...(s.reference_images || [])]) {
      const r = episodeRoot(p);
      if (r) roots.add(r);
    }
  }
  if (!roots.size) process.exit(0);
  if (roots.size > 1) block("the scenes belong to more than one episode folder; queue one episode per call.");
  const root = [...roots][0];
  const uncapped = videos.filter((s) => !Number.isInteger(s.max_credits));
  if (uncapped.length) {
    block(`${uncapped.length} video scene(s) carry no max_credits. Take the scenes from prompts/clips.json ` +
      `(make_prompts.py sets the cap per clip) and send them unchanged.`);
  }
  let budget, spent = 0, allow = false;
  try { budget = JSON.parse(readFileSync(join(root, "episode.json"), "utf8")).series?.budget_credits; } catch { process.exit(0); }
  if (!budget) {
    block(`${join(root, "episode.json")} has no series.budget_credits. Agree a credit limit with the user ` +
      `(retakes included), write it there and in BRIEF.md, then queue.`);
  }
  try {
    const L = JSON.parse(readFileSync(join(root, "spend.json"), "utf8"));
    spent = (L.entries || []).reduce((a, e) => a + (Number(e.credits) || 0), 0);
    allow = Boolean(L.allow_past_80);
  } catch { /* no ledger yet: nothing spent */ }
  try {
    for (const d of readdirSync(root, { withFileTypes: true })) {
      const p = join(root, d.name, "spend.json");
      if (d.isDirectory() && existsSync(p)) {
        spent += (JSON.parse(readFileSync(p, "utf8")).entries || []).reduce((a, e) => a + (Number(e.credits) || 0), 0);
      }
    }
  } catch { /* archived ledgers unreadable: count the live one only */ }
  const ask = videos.reduce((a, s) => a + s.max_credits * (s.variants || 1), 0);
  if (spent + ask > budget) {
    block(`this call may cost up to ${ask} credits; ${spent} of ${budget} are spent. It would pass the agreed ` +
      `limit. Queue fewer clips, or ask the user for a new limit and write it in episode.json and BRIEF.md.`);
  }
  if (spent + ask > 0.8 * budget && !allow) {
    block(`this call may cost up to ${ask} credits; ${spent} of ${budget} are spent. It would pass 80% of the ` +
      `limit. Tell the user what is left to make and what it costs; after their yes run: ` +
      `python3 scripts/spend.py <episode.json> allow "<their words>". Or queue fewer clips now.`);
  }
  process.exit(0);
});
