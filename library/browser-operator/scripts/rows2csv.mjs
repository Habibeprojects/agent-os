#!/usr/bin/env node
// JSON rows -> CSV, with proper quoting (commas, quotes, newlines) and a UTF-8 BOM so Excel shows
// Arabic and French correctly. Zero dependencies.
//   node scripts/rows2csv.mjs rows.json out.csv [--cols name,price,rating]
// rows.json: an array of objects, or several arrays concatenated across files with --append.
//   node scripts/rows2csv.mjs part2.json out.csv --append      adds rows, skipping keys already present
import { readFileSync, writeFileSync, existsSync } from "node:fs";

const args = process.argv.slice(2);
const [src, out] = args.filter((a, i) => !a.startsWith("--") && args[i - 1] !== "--cols");
const colsArg = args.includes("--cols") ? args[args.indexOf("--cols") + 1] : null;
const append = args.includes("--append");
if (!src || !out) { console.error("usage: node scripts/rows2csv.mjs rows.json out.csv [--cols a,b,c] [--append]"); process.exit(1); }
if (!existsSync(src)) { console.error(`rows2csv: input not found: ${src}`); process.exit(1); }

let rows;
try { rows = JSON.parse(readFileSync(src, "utf8")); } catch (e) { console.error(`rows2csv: ${src} is not valid JSON (${e.message}). It must be an array of objects.`); process.exit(1); }
if (!Array.isArray(rows)) { console.error(`rows2csv: ${src} holds a ${typeof rows}, not an array of objects.`); process.exit(1); }

// Split one CSV line, honouring quotes (so names with commas keep their column).
const parseLine = (line) => {
  const out = []; let cur = ""; let q = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (q) { if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
    else if (ch === '"') q = true; else if (ch === ",") { out.push(cur); cur = ""; } else cur += ch;
  }
  out.push(cur); return out;
};

const cell = (v) => {
  if (v == null) return "";
  const s = typeof v === "object" ? JSON.stringify(v) : String(v);
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};

let cols = colsArg ? colsArg.split(",") : [...new Set(rows.flatMap((r) => Object.keys(r)))];
let lines = [];
const seen = new Set();
if (append && existsSync(out)) {
  const old = readFileSync(out, "utf8").replace(/^﻿/, "").split(/\r?\n/).filter(Boolean);
  cols = parseLine(old[0]);
  lines = old;
  const keyIdx = cols.indexOf("key");
  if (keyIdx < 0) console.error("rows2csv: the existing CSV has no 'key' column, so duplicates can't be detected. Include key in --cols.");
  else for (const l of old.slice(1)) seen.add(parseLine(l)[keyIdx]);
} else {
  lines.push(cols.map(cell).join(","));
}
let added = 0, skipped = 0;
for (const r of rows) {
  if (r.key != null && seen.has(String(r.key))) { skipped++; continue; }
  if (r.key != null) seen.add(String(r.key));
  lines.push(cols.map((c) => cell(r[c])).join(",")); added++;
}
writeFileSync(out, "﻿" + lines.join("\r\n") + "\r\n", "utf8");
const empty = cols.filter((c) => rows.every((r) => r[c] == null || r[c] === ""));
console.log(`${out}: ${added} rows added${skipped ? `, ${skipped} duplicates skipped` : ""}, ${lines.length - 1} total, columns: ${cols.join(", ")}${empty.length ? `. Always empty: ${empty.join(", ")} (check the extractor)` : ""}`);
