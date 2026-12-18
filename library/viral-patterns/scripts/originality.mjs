#!/usr/bin/env node
// Originality check: a draft (script, caption, post) against the source post(s) it was patterned on.
//   node originality.mjs <draft.txt|.md> <source1.txt> [source2.txt ...] [--max-shared 2] [--ngram 5]
// Flags shared word sequences of --ngram words or more (default 5), proper nouns and numbers that appear in both
// (a source figure in the draft fails unless --allow-numbers: a public fact with its source),
// and prints a verdict. Exit 2 when more than --max-shared sequences are shared (default 2): rewrite before using.
// This catches copied wording; it cannot judge ideas. Structure and format may be reused; expression may not.
import fs from "node:fs";

const args = process.argv.slice(2), opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const files = args.filter((a, i) => !a.startsWith("--") && (i === 0 || !args[i - 1].startsWith("--")));
if (files.length < 2) { console.error("usage: node originality.mjs <draft> <source...> [--max-shared 2] [--ngram 5]"); process.exit(1); }
const N = +opt("--ngram", 5), MAX = +opt("--max-shared", 2);
const read = (f) => { if (!fs.existsSync(f)) { console.error(`originality: file not found: ${f}`); process.exit(1); } return fs.readFileSync(f, "utf8"); };
const words = (t) => t.toLowerCase().replace(/[^\p{L}\p{N}'’\s]/gu, " ").split(/\s+/).filter(Boolean);
const grams = (w) => { const s = new Map(); for (let i = 0; i + N <= w.length; i++) { const g = w.slice(i, i + N).join(" "); if (!s.has(g)) s.set(g, i); } return s; };
const propers = (t) => new Set((t.match(/\b[A-Z][a-zA-Z]{2,}\b/g) || []).filter((w) => !/^(The|This|That|These|Those|Then|When|What|Why|How|And|But|For|With|From|One|Here|There|Want|First|Now|Not|Your|You|They|Their|Our|Its|Under|Comment|Just|Also|Every|Each|After|Before)$/.test(w)));
const numbers = (t) => new Set((t.match(/\$?\d[\d,.]*%?/g) || []).map((x) => x.replace(/[,.]$/, "")).filter((x) => /[$%]/.test(x) || x.replace(/\D/g, "").length >= 3));   // money, percentages and figures of 3+ digits only

const draft = read(files[0]), dw = words(draft), dg = grams(dw);
let shared = [], sharedP = new Set(), sharedN = new Set();
for (const f of files.slice(1)) {
  const src = read(f), sg = grams(words(src));
  const hits = [...dg.keys()].filter((g) => sg.has(g));
  // merge overlapping n-grams into runs so a copied sentence counts once
  const idx = hits.map((g) => dg.get(g)).sort((a, b) => a - b); let runs = [];
  for (const i of idx) { const last = runs[runs.length - 1]; if (last && i <= last.end + 1) last.end = i + N - 1; else runs.push({ start: i, end: i + N - 1 }); }
  shared.push(...runs.map((r) => ({ file: f, text: dw.slice(r.start, r.end + 1).join(" ") })));
  for (const p of propers(src)) if (propers(draft).has(p)) sharedP.add(p);
  for (const n of numbers(src)) if (numbers(draft).has(n)) sharedN.add(n);
}
console.log(`Draft: ${files[0]} (${dw.length} words) vs ${files.length - 1} source(s), ${N}-word sequences`);
if (shared.length) { console.log(`Shared wording (${shared.length}):`); shared.forEach((s) => console.log(`  "${s.text}"  <- ${s.file}`)); } else console.log("Shared wording: none");
console.log(`Shared proper nouns: ${sharedP.size ? [...sharedP].join(", ") : "none"}${sharedP.size ? "  (fine only if they are OUR brand, client or a public fact)" : ""}`);
console.log(`Shared numbers: ${sharedN.size ? [...sharedN].join(", ") : "none"}${sharedN.size ? "  (our numbers must be our own measurements)" : ""}`);
// fail on: more runs than allowed, any run of 8+ words (a copied sentence), or copied words above 8% of the draft
const longest = Math.max(0, ...shared.map((s) => s.text.split(" ").length)), copied = shared.reduce((a, s) => a + s.text.split(" ").length, 0);
const why = sharedN.size && !args.includes("--allow-numbers") ? `the source's figures appear in the draft (${[...sharedN].join(", ")}); a client's proof must be its own number (--allow-numbers only for a public fact with its source)` : shared.length > MAX ? `${shared.length} shared sequences (max ${MAX})` : longest >= 8 ? `a ${longest}-word run is copied` : copied / dw.length > 0.08 ? `${Math.round((100 * copied) / dw.length)}% of the draft's words are copied` : "";
console.log(why ? `\nFAIL: ${why}. Rewrite the flagged lines in our words; keep only the structure.` : `\nPASS: wording is original (${shared.length} short shared sequence${shared.length === 1 ? "" : "s"}, longest ${longest} words). Check ideas and visuals by eye: this tool only sees words.`);
const bad = !!why;
process.exit(bad ? 2 : 0);
