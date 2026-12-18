#!/usr/bin/env node
// Space report: which folders use the disk. Read-only: it never deletes or moves anything.
//   node space.mjs [root] [--min-gb 0.5] [--depth 6] [--out report.json]
// Walks `root` (default C:\) without following junctions/symlinks, sums file sizes per folder and writes every folder at least
// --min-gb big (down to --depth levels) as JSON, plus the root's own large files (pagefile.sys, hiberfil.sys…).
import { readdirSync, lstatSync, writeFileSync } from 'node:fs';
import { join, sep } from 'node:path';

const argv = process.argv.slice(2);
const val = (k, d) => { const i = argv.indexOf(`--${k}`); return i >= 0 ? argv[i + 1] : d; };
const root = argv.find((a, i) => !a.startsWith('--') && !(i > 0 && argv[i - 1].startsWith('--'))) ?? 'C:\\';
const minBytes = Number(val('min-gb', 0.5)) * 1e9;
const maxDepth = Number(val('depth', 6));
const out = val('out');
const t0 = Date.now();
const big = [];
let files = 0, unreadable = 0;

function walk(dir, depth) {
  let entries;
  try { entries = readdirSync(dir, { withFileTypes: true }); } catch { unreadable++; return 0; }
  let total = 0;
  for (const e of entries) {
    const p = join(dir, e.name);
    if (e.isSymbolicLink()) continue;
    if (e.isDirectory()) total += walk(p, depth + 1);
    else {
      try { const s = lstatSync(p).size; total += s; files++; if (depth === 0 && s >= minBytes) big.push({ path: p, bytes: s, depth: 1, file: true }); } catch { unreadable++; }
    }
  }
  if (depth > 0 && depth <= maxDepth && total >= minBytes) big.push({ path: dir, bytes: total, depth });
  return total;
}

const total = walk(root.endsWith(sep) ? root : root + sep, 0);
const report = { root, total, files, unreadable, secs: Math.round((Date.now() - t0) / 1000), folders: big.sort((a, b) => b.bytes - a.bytes) };
if (out) writeFileSync(out, JSON.stringify(report, null, 1));
const gb = (b) => `${(b / 1e9).toFixed(1)} GB`;
console.log(`${root}: ${gb(total)} in ${files} files (${unreadable} unreadable, ${report.secs}s)`);
for (const f of report.folders.filter((x) => x.depth <= 2).slice(0, 25)) console.log(`${gb(f.bytes).padStart(9)}  ${f.path}${f.file ? '  (file)' : ''}`);
