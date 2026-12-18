#!/usr/bin/env node
// The viral research log: one CSV in the vault, one row per post or video, never overwritten.
//   node log.mjs add <row.json> [--log <csv>]        validate + compute velocity/ratios + append (dedupes by url)
//   node log.mjs top [--platform X] [--niche Y] [--days 30] [--n 10]   rank rows by viral_ratio, then velocity
//   node log.mjs card <id|url> [--out <dir>]        write a Pattern Card (markdown) from a row
//   node log.mjs fields                             print the schema with one line per field
//   node log.mjs update <id> views=N likes=N comments=N shares=N saves=N [seen_date=YYYY-MM-DD]   re-read numbers (24 h, 7 d); old values kept in notes
//   node log.mjs check                              lint the whole log (missing fields, bad numbers, duplicates)
//   node log.mjs stats                              the counts a headline may use (posts, platforms, viral, below, unmeasured)
// A row may carry "source_text" (the post's full caption or transcript): it is saved to <log dir>/sources/<id>.txt for
// originality.mjs and is not written into the CSV.
// Default log: $VIRAL_LOG or "<vault>/40 Research/Viral Patterns/viral-log.csv" (vault = $OBSIDIAN_VAULT or the user's Documents/Obsidian Vault).
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { fileURLToPath } from "node:url";

export const FIELDS = [
  ["id", "auto: v-YYYYMMDD-nnn"],
  ["date_logged", "auto: today, YYYY-MM-DD"],
  ["platform", "linkedin | instagram | facebook | tiktok | youtube_shorts | x"],
  ["niche", "brand | clinic | riads | local | other:<name>"],
  ["url", "the post or video (public page)"],
  ["creator", "handle or name"],
  ["creator_followers", "number as shown on the profile (0 if hidden)"],
  ["format", "video | reel | carousel | text | thread | image | poll | document"],
  ["length_s", "seconds (0 for text)"],
  ["posted_date", "YYYY-MM-DD as shown (LinkedIn hides it logged-out: activity id >> 22 = epoch ms, an observed convention; say so in notes)"],
  ["seen_date", "YYYY-MM-DD when the numbers were read"],
  ["views", "number as shown (0 if hidden)"],
  ["likes", "reactions / likes"],
  ["comments", "count"],
  ["shares", "reposts / shares / sends if shown, else 0"],
  ["saves", "if shown, else 0"],
  ["hook_text", "the first line or the first 3 s, verbatim (quote, short)"],
  ["hook_type", "open_loop | contrarian | number | secret | before_after | challenge | confession | pov | list | curation | pattern_interrupt | proof_first | question | other"],
  ["visual_pattern", "what is on screen (talking head, screen record, b-roll, text on image, animation...)"],
  ["audio", "voice | trending sound (name) | music | silent"],
  ["text_overlay", "yes/no + what (captions, big title, numbers)"],
  ["story_structure", "hook_build_payoff | problem_agitate_solve | setup_twist | listicle | transformation | loop | other"],
  ["emotion", "awe | anger | surprise | amusement | anxiety | pride | relief | envy | curiosity | other"],
  ["curiosity_gap", "what question the hook opens and when it is answered"],
  ["social_proof", "numbers, names, screenshots, testimonials used"],
  ["novelty_controversy", "what is new or contrarian"],
  ["cta", "verbatim CTA (comment X, send to, save, follow for part 2, link in bio, none)"],
  ["loop_replay", "does the end send you back to the start / part 2 (yes/no + how)"],
  ["shareability", "who would send this to whom, and why"],
  ["pacing", "cuts per 10 s or words per line; 'slow' / 'fast'"],
  ["why_it_worked", "one or two sentences, from the evidence above"],
  ["pattern_name", "short reusable name, e.g. 'argued into existence', 'comment-gated giveaway'"],
  ["reusability_score", "0-5; 0 = not scored yet (set after analysis with update): how well the PATTERN, not the content, transfers"],
  ["velocity_per_day", "auto: views (or likes if views hidden) / days since posted"],
  ["viral_ratio", "auto: views (or likes) / creator_followers (0 when followers unknown)"],
  ["source_agent", "who logged it (claude, researcher-agent, you)"],
  ["notes", "anything else"],
];
const NAMES = FIELDS.map((f) => f[0]);
const NUMERIC = ["creator_followers", "length_s", "views", "likes", "comments", "shares", "saves", "reusability_score"];
const PLATFORMS = ["linkedin", "instagram", "facebook", "tiktok", "youtube_shorts", "x"];

const args = process.argv.slice(2);
const cmd = args[0];
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const vault = process.env.OBSIDIAN_VAULT || path.join(os.homedir(), "Documents", "Obsidian Vault");
const LOG = path.resolve(opt("--log", process.env.VIRAL_LOG || path.join(vault, "40 Research", "Viral Patterns", "viral-log.csv")));
const die = (m) => { console.error("log: " + m); process.exit(1); };
const today = () => new Date().toISOString().slice(0, 10);
const csvCell = (v) => { const s = String(v ?? ""); return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
function parseCsv(text) {
  const rows = [], re = /("([^"]|"")*"|[^,\r\n]*)(,|\r?\n|$)/g; let row = [], m;
  while ((m = re.exec(text)) && m[0] !== "") { row.push(m[1].startsWith('"') ? m[1].slice(1, -1).replace(/""/g, '"') : m[1]); if (m[3] !== ",") { rows.push(row); row = []; } if (m[3] === "") break; }
  return rows.filter((r) => r.length > 1 || r[0]);
}
function readLog() {
  if (!fs.existsSync(LOG)) return [];
  const [head, ...rows] = parseCsv(fs.readFileSync(LOG, "utf8"));
  if (!head || head.join() !== NAMES.join()) die(`${LOG} has a different header than this schema. Expected: ${NAMES.join(",")}`);
  return rows.map((r) => Object.fromEntries(NAMES.map((n, i) => [n, r[i] ?? ""])));
}
const daysSince = (d) => { const t = Date.parse(d); return Number.isFinite(t) ? Math.max(1, Math.round((Date.now() - t) / 86400000)) : null; };
function enrich(row) {
  const base = +row.views > 0 ? +row.views : +row.likes || 0, days = daysSince(row.posted_date);
  row.velocity_per_day = days ? Math.round(base / days) : 0;
  row.viral_ratio = +row.creator_followers > 0 ? +(base / +row.creator_followers).toFixed(2) : 0;
  return row;
}
function validate(row, existing) {
  const errs = [];
  for (const n of ["platform", "niche", "url", "creator", "format", "hook_text", "hook_type", "cta", "why_it_worked", "pattern_name", "posted_date"]) if (!String(row[n] ?? "").trim()) errs.push(`missing ${n}`);
  if (!PLATFORMS.includes(row.platform)) errs.push(`platform must be one of ${PLATFORMS.join(", ")} (got "${row.platform}")`);
  for (const n of NUMERIC) if (row[n] !== undefined && row[n] !== "" && !Number.isFinite(+row[n])) errs.push(`${n} must be a number (got "${row[n]}")`);
  if (row.reusability_score !== undefined && row.reusability_score !== "" && (+row.reusability_score < 0 || +row.reusability_score > 5)) errs.push("reusability_score must be 0-5 (0 = not scored yet)");
  if (row.posted_date && !/^\d{4}-\d{2}-\d{2}$/.test(row.posted_date)) errs.push("posted_date must be YYYY-MM-DD");
  if (+row.views === 0 && +row.likes === 0) errs.push("views and likes are both 0: read the numbers from the page (likes at least) or the row cannot be ranked");
  const unknown = Object.keys(row).filter((k) => !NAMES.includes(k) && k !== "source_text");
  if (unknown.length) errs.push(`unknown fields: ${unknown.join(", ")} (run: node log.mjs fields)`);
  if (existing.some((r) => r.url.trim() === String(row.url).trim())) errs.push(`already logged: ${row.url}`);
  return errs;
}

if (cmd === "fields") { for (const [n, d] of FIELDS) console.log(n.padEnd(20), d); }
else if (cmd === "add") {
  const file = args[1]; if (!file || !fs.existsSync(file)) die("add needs a JSON file with one row or an array of rows (see: node log.mjs fields)");
  const data = JSON.parse(fs.readFileSync(file, "utf8")), rows = Array.isArray(data) ? data : [data], existing = readLog();
  fs.mkdirSync(path.dirname(LOG), { recursive: true });
  if (!fs.existsSync(LOG)) fs.writeFileSync(LOG, NAMES.join(",") + "\n");
  let n = existing.length, added = 0;
  for (const raw of rows) {
    const row = { ...raw }; row.date_logged ||= today(); row.seen_date ||= today(); row.source_agent ||= "claude"; row.reusability_score ??= 0;
    const srcText = row.source_text; delete row.source_text;
    const errs = validate(row, existing); if (errs.length) { console.error(`skipped ${row.url || "(no url)"}: ${errs.join("; ")}`); continue; }
    row.id = `v-${today().replace(/-/g, "")}-${String(++n).padStart(3, "0")}`; enrich(row);
    fs.appendFileSync(LOG, NAMES.map((k) => csvCell(row[k])).join(",") + "\n"); existing.push(row); added++;
    if (srcText) { const sd = path.join(path.dirname(LOG), "sources"); fs.mkdirSync(sd, { recursive: true }); fs.writeFileSync(path.join(sd, row.id + ".txt"), String(srcText)); console.log(`  source text -> sources/${row.id}.txt`); }
    console.log(`added ${row.id} ${row.platform}/${row.niche} ratio ${row.viral_ratio} velocity ${row.velocity_per_day}/day "${row.pattern_name}"`);
  }
  console.log(`${added} of ${rows.length} rows added -> ${LOG}`); if (added < rows.length) process.exit(2);
} else if (cmd === "top") {
  const days = +opt("--days", 365), n = +opt("--n", 10), P = opt("--platform"), N = opt("--niche");
  const rows = readLog().map(enrich).filter((r) => (!P || r.platform === P) && (!N || r.niche === N) && (daysSince(r.posted_date) ?? 9e9) <= days);
  rows.sort((a, b) => b.viral_ratio - a.viral_ratio || b.velocity_per_day - a.velocity_per_day);
  if (!rows.length) die(`no rows match (log: ${LOG}, ${readLog().length} rows total)`);
  console.table(rows.slice(0, n).map((r) => ({ id: r.id, platform: r.platform, niche: r.niche, ratio: r.viral_ratio, per_day: r.velocity_per_day, hook: r.hook_type, pattern: r.pattern_name, reuse: r.reusability_score, url: r.url.slice(0, 60) })));
} else if (cmd === "card") {
  const key = args[1] || die("card needs an id or url"), r = readLog().find((x) => x.id === key || x.url === key) || die(`no row ${key}`);
  const outDir = path.resolve(opt("--out", path.join(path.dirname(LOG), "pattern-cards"))); fs.mkdirSync(outDir, { recursive: true });
  if (!(+r.reusability_score >= 1)) console.warn(`warning: ${r.id} is not scored yet (node log.mjs update ${r.id} reusability_score=N after the analysis)`);
  const file = path.join(outDir, `${r.id}-${r.pattern_name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}.md`);
  if (fs.existsSync(file)) die(`${file} exists (cards are never overwritten; edit it or delete it first)`);
  const tpl = fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "templates", "pattern-card.md"), "utf8");
  fs.writeFileSync(file, tpl.replace(/\{\{(\w+)\}\}/g, (_, k) => String(r[k] ?? "")));
  console.log(`Pattern Card -> ${file}  (fill the "Transfer" section by hand: it is the part that makes it reusable)`);
} else if (cmd === "update") {
  const id = args[1] || die("update needs an id, then field=value pairs (views, likes, comments, shares, saves, creator_followers, reusability_score, seen_date, notes)");
  const allowed = ["views", "likes", "comments", "shares", "saves", "creator_followers", "reusability_score", "seen_date", "notes"];
  const rows = readLog(), r = rows.find((x) => x.id === id) || die(`no row ${id} in ${LOG}`);
  const changes = args.slice(2).filter((a) => a.includes("=") && !a.startsWith("--")).map((a) => { const i = a.indexOf("="); return [a.slice(0, i), a.slice(i + 1)]; });
  if (!changes.length) die("nothing to update: give field=value pairs");
  const prev = [];
  for (const [k, v] of changes) {
    if (!allowed.includes(k)) die(`cannot update ${k} (allowed: ${allowed.join(", ")})`);
    if (NUMERIC.includes(k) && !Number.isFinite(+v)) die(`${k} must be a number (got "${v}")`);
    if (k !== "notes" && k !== "seen_date") prev.push(`${k}=${r[k]}@${r.seen_date}`);
    r[k] = v;
  }
  if (!changes.some(([k]) => k === "seen_date")) r.seen_date = today();
  if (prev.length) r.notes = (r.notes ? r.notes + " | " : "") + "prev " + prev.join(" ");
  enrich(r);
  fs.writeFileSync(LOG, NAMES.join(",") + "\n" + rows.map((x) => NAMES.map((k) => csvCell(x[k])).join(",")).join("\n") + "\n");
  console.log(`updated ${id}: ${changes.map(([k, v]) => k + "=" + v).join(" ")} (seen ${r.seen_date}; ratio ${r.viral_ratio}, velocity ${r.velocity_per_day}/day; old values kept in notes)`);
} else if (cmd === "check") {
  const rows = readLog(); const seen = new Set(); let bad = 0;
  rows.forEach((r, i) => { const errs = validate(r, []).filter((e) => !e.startsWith("already")); if (seen.has(r.url)) errs.push("duplicate url"); seen.add(r.url); if (errs.length) { bad++; console.log(`row ${i + 2} ${r.id}: ${errs.join("; ")}`); } });
  console.log(`${rows.length} rows, ${bad} with problems (${LOG})`); if (bad) process.exit(2);
} else if (cmd === "stats") {
  // The numbers a headline may use ("24 posts, 10 really viral"): read them here, never count by hand.
  // Base for every x: views (or likes) / followers = viral_ratio. Print the base next to every x you publish.
  const rows = readLog().map(enrich), measured = rows.filter((r) => r.viral_ratio > 0);
  const viral = measured.filter((r) => r.viral_ratio >= 3), by = {};
  for (const r of rows) by[r.platform] = (by[r.platform] || 0) + 1;
  console.log(`posts: ${rows.length} on ${Object.keys(by).length} platforms (${Object.entries(by).map(([k, v]) => `${k} ${v}`).join(", ")})`);
  console.log(`measured (followers known): ${measured.length} · viral (>= 3x followers): ${viral.length} · below the bar: ${measured.length - viral.length} · not measurable: ${rows.length - measured.length}`);
  console.log(`viral rows: ${viral.map((r) => `${r.id.slice(-3)} ${r.viral_ratio}x`).join(", ")}`);
  console.log("base: viral_ratio = views (or likes) / followers; say \"N x its followers\" when you publish an x.");
} else die("commands: fields, add <row.json>, top, card <id|url>, update <id> field=value, check, stats");
