#!/usr/bin/env node
// Evidence store for an Idea Council run: one JSONL file per writer (no write conflicts between parallel agents),
// read together. Every claim in the debate cites evidence ids (E-<writer>-<n>).
//   node evidence.mjs add <runDir> <writer> <items.json>      items: [{source,url,title?,text,date?,meta?}] -> ids
//   node evidence.mjs stats <runDir>                          counts by source, writer, tag
//   node evidence.mjs search <runDir> "<regex>" [--limit 40] [--source hn]   matching items (id, source, short text, url)
//   node evidence.mjs get <runDir> E-hn-12,E-appstore-3       full items
//   node evidence.mjs chunks <runDir> <size>                  id lists of untagged items, for parallel miners
//   node evidence.mjs dump <runDir> <ids-file|ids> [--chars 500]   compact text of many items (for miners)
//   node evidence.mjs tag <runDir> <writer> <tags.json>       tags: [{id, pain, signals:[spend|workaround|switch|request|complaint|praise], buyer?, intensity:1-5}]
//   node evidence.mjs pains <runDir>                          tag counts by pain label, with independent-source counts
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const [cmd, runDir, ...rest] = process.argv.slice(2);
const flag = (n, d) => { const i = rest.indexOf(n); return i > -1 ? rest[i + 1] : d; };
if (!cmd || !runDir) die("Usage: evidence.mjs add|stats|search|get|chunks|dump|tag|pains <runDir> ... (see header)");
const EV = path.join(runDir, "evidence"), TG = path.join(runDir, "tags");
const readJsonl = (dir) => fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => f.endsWith(".jsonl")).flatMap((f) =>
  fs.readFileSync(path.join(dir, f), "utf8").split("\n").filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean)) : [];
const all = () => readJsonl(EV);
const short = (s, n) => (s || "").replace(/\s+/g, " ").trim().slice(0, n);

if (cmd === "add") {
  const [writer, file] = rest;
  if (!/^[a-z0-9-]{2,24}$/.test(writer || "")) die("writer must be 2-24 chars a-z0-9- (e.g. hn, appstore, scout-reviews)");
  if (!file || !fs.existsSync(file)) die(`items file not found: ${file}`);
  let items = JSON.parse(fs.readFileSync(file, "utf8").replace(/^﻿/, ""));
  if (!Array.isArray(items)) die("items file must be a JSON array");
  fs.mkdirSync(EV, { recursive: true });
  const seen = new Set(all().map((e) => e.hash));
  const out = path.join(EV, `${writer}.jsonl`);
  let n = fs.existsSync(out) ? fs.readFileSync(out, "utf8").split("\n").filter(Boolean).length : 0, added = 0, dup = 0, bad = 0;
  const lines = [];
  for (const it of items) {
    if (!it || !it.url || !/^https?:\/\//.test(it.url) || !(it.text || it.title) || !it.source) { bad++; continue; }
    const hash = crypto.createHash("sha1").update(`${it.url}|${short(it.text || it.title, 300)}`).digest("hex").slice(0, 16);
    if (seen.has(hash)) { dup++; continue; }
    seen.add(hash); n++; added++;
    lines.push(JSON.stringify({ id: `E-${writer}-${n}`, hash, source: it.source, url: it.url, title: short(it.title, 200), text: short(it.text, 2000),
      date: it.date || null, meta: it.meta || {}, writer }));
  }
  if (lines.length) fs.appendFileSync(out, lines.join("\n") + "\n");
  console.log(`added ${added}, duplicates ${dup}, rejected ${bad} (need source, url, text or title) -> ${out}`);
} else if (cmd === "stats") {
  const ev = all(), tags = readJsonl(TG);
  const by = (k) => Object.entries(ev.reduce((m, e) => ((m[e[k]] = (m[e[k]] || 0) + 1), m), {})).sort((a, b) => b[1] - a[1]).map(([a, n]) => `${a}:${n}`).join("  ");
  console.log(`items: ${ev.length}  tagged: ${new Set(tags.map((t) => t.id)).size}\nby source: ${by("source")}\nby writer: ${by("writer")}`);
} else if (cmd === "search") {
  const re = new RegExp(rest[0] || ".", "i"), lim = +flag("--limit", 40), src = flag("--source");
  const hits = all().filter((e) => (!src || e.source === src) && re.test(`${e.title} ${e.text}`));
  console.log(`${hits.length} matches`);
  for (const e of hits.slice(0, lim)) console.log(`${e.id} [${e.source}] ${short(e.title ? e.title + " | " + e.text : e.text, 220)} <${e.url}>`);
} else if (cmd === "get") {
  const ids = new Set((rest[0] || "").split(","));
  for (const e of all().filter((x) => ids.has(x.id))) console.log(JSON.stringify(e));
} else if (cmd === "chunks") {
  const size = +(rest[0] || 150), tagged = new Set(readJsonl(TG).map((t) => t.id));
  const ids = all().filter((e) => !tagged.has(e.id)).map((e) => e.id);
  const chunks = []; for (let i = 0; i < ids.length; i += size) chunks.push(ids.slice(i, i + size));
  console.log(JSON.stringify(chunks));
} else if (cmd === "dump") {
  const arg = rest[0] || "";
  const ids = new Set((fs.existsSync(arg) ? fs.readFileSync(arg, "utf8") : arg).split(/[,\s]+/).filter(Boolean));
  const chars = +flag("--chars", 500);
  for (const e of all().filter((x) => ids.has(x.id))) console.log(`${e.id} [${e.source}${e.meta?.rating ? " " + e.meta.rating + "*" : ""}${e.meta?.app ? " " + e.meta.app : ""}] ${short(e.title ? e.title + " | " + e.text : e.text, chars)}`);
} else if (cmd === "tag") {
  const [writer, file] = rest;
  if (!writer || !file || !fs.existsSync(file)) die("Usage: tag <runDir> <writer> <tags.json>");
  const tags = JSON.parse(fs.readFileSync(file, "utf8").replace(/^﻿/, ""));
  const known = new Set(all().map((e) => e.id));
  const ok = tags.filter((t) => t && known.has(t.id) && t.pain);
  fs.mkdirSync(TG, { recursive: true });
  fs.appendFileSync(path.join(TG, `${writer}.jsonl`), ok.map((t) => JSON.stringify(t)).join("\n") + (ok.length ? "\n" : ""));
  console.log(`tagged ${ok.length}, skipped ${tags.length - ok.length} (unknown id or no pain)`);
} else if (cmd === "pains") {
  const ev = Object.fromEntries(all().map((e) => [e.id, e]));
  const m = {};
  for (const t of readJsonl(TG)) {
    if (!t.pain || /^(none|irrelevant|n\/a)$/i.test(t.pain)) continue;
    const k = t.pain.toLowerCase().trim(), e = ev[t.id] || {};
    m[k] ??= { pain: t.pain, n: 0, sources: new Set(), hosts: new Set(), signals: {}, intensity: 0, ids: [] };
    const p = m[k]; p.n++; p.sources.add(e.source); p.ids.push(t.id); p.intensity += +t.intensity || 0;
    try { p.hosts.add(new URL(e.url).hostname); } catch {}
    for (const s of t.signals || []) p.signals[s] = (p.signals[s] || 0) + 1;
  }
  const rows = Object.values(m).sort((a, b) => b.n - a.n).slice(0, +flag("--limit", 40));
  for (const p of rows) console.log(`${String(p.n).padStart(4)}  ${p.pain}  | sources ${p.sources.size} (${[...p.sources].join(",")}) | spend ${p.signals.spend || 0} workaround ${p.signals.workaround || 0} switch ${p.signals.switch || 0} request ${p.signals.request || 0} | intensity ${(p.intensity / p.n).toFixed(1)} | e.g. ${p.ids.slice(0, 4).join(",")}`);
} else die(`unknown command ${cmd}`);
function die(m) { console.error("evidence: " + m); process.exit(1); }
