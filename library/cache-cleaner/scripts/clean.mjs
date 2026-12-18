#!/usr/bin/env node
// cache-cleaner: removes ONLY caches that tools rebuild on their own (build caches, Python caches, junk files, old temp files)
// from every project under the configured roots. Never source code, node_modules, .git, build outputs, vaults or excluded folders.
// Default mode "hold": targets are moved (instant rename, same drive) to a holding folder and purged after holdDays, so any
// run can be undone with --restore. Zero dependencies, Node 18+.
//
//   node clean.mjs                      dry run: what would be cleaned and how much space
//   node clean.mjs --apply              clean (hold or delete, per config.json)
//   node clean.mjs --apply --min-age-days 7   only caches untouched for 7+ days (what the scheduled run uses)
//   node clean.mjs --restore [run-id]   put a held run back (default: the latest)
//   node clean.mjs --purge [--all]      empty expired holds now (--all: every hold)
//   node clean.mjs --list               held runs and their size
//   node clean.mjs --report-big         also size node_modules / build outputs (NOT cleaned; for information)
//   --roots "C:/a;C:/b"  --json  --quiet  --scheduled (log only)
import { readdirSync, lstatSync, existsSync, mkdirSync, renameSync, rmSync, readFileSync, writeFileSync, appendFileSync, statSync } from 'node:fs';
import { join, dirname, resolve, basename, parse, sep } from 'node:path';
import { homedir, tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const SKILL = resolve(HERE, '..');
const cfg = JSON.parse(readFileSync(join(SKILL, 'config.json'), 'utf8'));
const argv = process.argv.slice(2);
const flag = (k) => argv.includes(`--${k}`);
const val = (k) => { const i = argv.indexOf(`--${k}`); return i >= 0 && argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : undefined; };
const expand = (p) => resolve(String(p).replace(/^~(?=$|[\\/])/, homedir()).replace(/%TEMP%/gi, tmpdir()).replace(/%USERPROFILE%/gi, homedir()));

const DATA = expand(cfg.dataDir);
const HOLD = join(DATA, 'hold');
const LOGS = join(DATA, 'logs');
const roots = (val('roots') ? val('roots').split(';') : cfg.roots).map(expand).filter((r) => existsSync(r));
const minAgeDays = Number(val('min-age-days') ?? (flag('scheduled') ? cfg.scheduledMinAgeDays : 0));
const quiet = flag('quiet') || flag('scheduled');
const say = (s = '') => { if (!quiet) console.log(s); };
const now = Date.now();
const DAY = 86400000;

const TARGET_DIRS = new Set(cfg.targets.dirs);                // removed as a whole wherever found
const NESTED = cfg.targets.nested;                             // { "node_modules": [".cache", ".vite"], ".next": ["cache"] }
const JUNK = new Set(cfg.targets.files);                       // exact file names
const JUNK_RE = cfg.targets.filePatterns.map((p) => new RegExp(p, 'i'));
const NO_DESCEND = new Set([...cfg.skip.noDescend, ...Object.keys(NESTED)]);
const SKIP_NAMES = new Set(cfg.skip.names.map((s) => s.toLowerCase()));
const SKIP_PATHS = cfg.skip.paths.map((p) => expand(p).toLowerCase());
const REPORT_BIG = new Set(cfg.reportOnly);

/* ── sizing ───────────────────────────────────────────────────────────── */
function measure(p) { // bytes + newest mtime of a tree, without following links
  let bytes = 0, newest = 0, files = 0;
  const stack = [p];
  while (stack.length) {
    const cur = stack.pop();
    let st;
    try { st = lstatSync(cur); } catch { continue; }
    newest = Math.max(newest, st.mtimeMs);
    if (st.isSymbolicLink()) continue;
    if (st.isDirectory()) { let list = []; try { list = readdirSync(cur); } catch { continue; } for (const n of list) stack.push(join(cur, n)); }
    else { bytes += st.size; files++; }
  }
  return { bytes, newest, files };
}
const human = (b) => (b >= 1e9 ? `${(b / 1e9).toFixed(2)} GB` : b >= 1e6 ? `${(b / 1e6).toFixed(1)} MB` : `${Math.round(b / 1e3)} KB`);

/* ── scan ─────────────────────────────────────────────────────────────── */
function skipped(p, name) {
  const low = p.toLowerCase();
  if (SKIP_NAMES.has(name.toLowerCase())) return true;
  if (SKIP_PATHS.some((s) => low === s || low.startsWith(s + sep))) return true;
  return false;
}
function scan(root, out, big) {
  const stack = [root];
  while (stack.length) {
    const dir = stack.pop();
    let entries;
    try { entries = readdirSync(dir, { withFileTypes: true }); } catch { out.errors++; continue; }
    if (entries.some((e) => e.name === '.obsidian' && e.isDirectory())) continue; // an Obsidian vault: never touched
    for (const e of entries) {
      const p = join(dir, e.name);
      if (e.isSymbolicLink()) continue;                         // junctions and links are never followed or removed
      if (e.isDirectory()) {
        if (skipped(p, e.name)) continue;
        if (cfg.skip.homeDotFolders && e.name.startsWith('.') && dir.toLowerCase() === homedir().toLowerCase()) continue; // tool configs and global caches (~/.claude, ~/.cache…)
        if (TARGET_DIRS.has(e.name)) { out.items.push({ path: p, kind: e.name }); continue; }
        if (NESTED[e.name]) for (const sub of NESTED[e.name]) { const q = join(p, sub); try { if (lstatSync(q).isDirectory()) out.items.push({ path: q, kind: `${e.name}/${sub}` }); } catch { /* absent */ } }
        if (REPORT_BIG.has(e.name) && big) big.push(p);
        if (NO_DESCEND.has(e.name)) continue;
        stack.push(p);
      } else if (e.isFile() && (JUNK.has(e.name) || JUNK_RE.some((re) => re.test(e.name)))) out.items.push({ path: p, kind: 'junk file' });
    }
  }
}
function scanTemp(out) { // old entries in %TEMP% (and always the patterns listed in config, e.g. disposable build folders)
  const t = cfg.temp;
  if (!t?.enabled) return;
  const dir = tmpdir();
  let entries = [];
  try { entries = readdirSync(dir, { withFileTypes: true }); } catch { return; }
  const always = (t.always ?? []).map((p) => new RegExp(p, 'i'));
  const keep = new Set((t.keep ?? []).map((s) => s.toLowerCase()));
  for (const e of entries) {
    if (e.isSymbolicLink() || keep.has(e.name.toLowerCase())) continue;
    out.items.push({ path: join(dir, e.name), kind: always.some((re) => re.test(e.name)) ? 'temp (build leftovers)' : 'temp', tempAge: always.some((re) => re.test(e.name)) ? (t.alwaysMinAgeDays ?? 1) : t.minAgeDays }); // a build running right now keeps its folder
  }
  // Claude Code session scratch: %TEMP%\claude\<project>\<session>. A live session keeps touching its folder, so only
  // sessions idle for minAgeDays go (their test builds can weigh gigabytes).
  for (const s of t.sessionRoots ?? []) {
    const base = join(dir, s);
    let projects = [];
    try { projects = readdirSync(base, { withFileTypes: true }).filter((e) => e.isDirectory() && !e.isSymbolicLink()); } catch { continue; }
    for (const p of projects) {
      let sessions = [];
      try { sessions = readdirSync(join(base, p.name), { withFileTypes: true }).filter((e) => e.isDirectory() && !e.isSymbolicLink()); } catch { continue; }
      for (const ses of sessions) out.items.push({ path: join(base, p.name, ses.name), kind: 'temp (old Claude session)', tempAge: t.minAgeDays });
    }
  }
}

/* ── apply ────────────────────────────────────────────────────────────── */
function holdPath(runId, p) { const { root } = parse(p); return join(HOLD, runId, root.replace(/[:\\/]/g, ''), p.slice(root.length)); }
function log(line) { mkdirSync(LOGS, { recursive: true }); appendFileSync(join(LOGS, `${new Date().toISOString().slice(0, 7)}.log`), line + '\n'); }

function purge(all = false) {
  if (!existsSync(HOLD)) return { runs: 0, bytes: 0 };
  let runs = 0, bytes = 0;
  for (const run of readdirSync(HOLD)) {
    const dir = join(HOLD, run);
    const created = Date.parse(run.replace(/^(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})$/, '$1T$2:$3:$4'));
    if (!all && Number.isFinite(created) && now - created < cfg.holdDays * DAY) continue;
    let b = 0;
    try { b = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8')).reduce((s, x) => s + x.bytes, 0); } catch { b = measure(dir).bytes; }
    try { rmSync(dir, { recursive: true, force: true, maxRetries: 2 }); runs++; bytes += b; log(`${new Date().toISOString()} purge ${run} ${human(b)}`); } catch (err) { log(`${new Date().toISOString()} purge-failed ${run} ${err.code}`); }
  }
  return { runs, bytes };
}

function listHolds() {
  if (!existsSync(HOLD)) return [];
  return readdirSync(HOLD).sort().map((run) => {
    let m = [];
    try { m = JSON.parse(readFileSync(join(HOLD, run, 'manifest.json'), 'utf8')); } catch { /* partial */ }
    return { run, items: m.length, bytes: m.reduce((s, x) => s + x.bytes, 0) };
  });
}

function restore(runId) {
  const runs = listHolds();
  const run = runId ?? runs.at(-1)?.run;
  if (!run || !existsSync(join(HOLD, run, 'manifest.json'))) { console.error(`no held run ${runId ?? ''}. Runs: ${runs.map((r) => r.run).join(', ') || 'none'}`); process.exit(1); }
  const m = JSON.parse(readFileSync(join(HOLD, run, 'manifest.json'), 'utf8'));
  let ok = 0, skippedN = 0;
  for (const x of m) {
    if (existsSync(x.from) || !existsSync(x.to)) { skippedN++; continue; }
    try { mkdirSync(dirname(x.from), { recursive: true }); renameSync(x.to, x.from); ok++; } catch { skippedN++; }
  }
  log(`${new Date().toISOString()} restore ${run} ${ok} restored ${skippedN} skipped`);
  console.log(`restored ${ok} item(s) from ${run}${skippedN ? `, ${skippedN} skipped (already present or missing)` : ''}`);
  if (!skippedN) rmSync(join(HOLD, run), { recursive: true, force: true });
}

/* ── main ─────────────────────────────────────────────────────────────── */
if (flag('restore')) { restore(val('restore')); process.exit(0); }
if (flag('list')) { const r = listHolds(); for (const x of r) console.log(`${x.run}  ${String(x.items).padStart(5)} items  ${human(x.bytes)}`); console.log(r.length ? `\nheld for ${cfg.holdDays} days, then purged. Undo: node clean.mjs --restore <run>` : 'nothing held'); process.exit(0); }
if (flag('purge')) { const p = purge(flag('all')); console.log(`purged ${p.runs} held run(s), freed ${human(p.bytes)}`); process.exit(0); }

const t0 = Date.now();
const found = { items: [], errors: 0 };
const big = flag('report-big') ? [] : null;
for (const r of roots) scan(r, found, big);
if (!flag('no-temp') && !val('roots')) scanTemp(found); // --roots limits the run to those folders

// measure + age filter
const items = [];
for (const it of found.items) {
  const m = measure(it.path);
  const ageDays = (now - m.newest) / DAY;
  const need = it.tempAge ?? minAgeDays;
  if (ageDays < need) continue;
  items.push({ ...it, bytes: m.bytes, files: m.files, ageDays: Math.floor(ageDays) });
}
const total = items.reduce((s, x) => s + x.bytes, 0);
const byKind = {};
for (const x of items) { byKind[x.kind] ??= { n: 0, bytes: 0 }; byKind[x.kind].n++; byKind[x.kind].bytes += x.bytes; }

const apply = flag('apply');
const mode = cfg.mode === 'delete' || flag('delete') ? 'delete' : 'hold';
const runId = new Date().toISOString().slice(0, 19).replace(/:/g, '-');
let done = 0, freed = 0, deletedBytes = 0;
const failed = [];
const manifest = [];
if (apply) {
  for (const x of items.sort((a, b) => b.path.length - a.path.length)) {
    try {
      const m = x.kind.startsWith('temp') ? (cfg.temp.mode ?? mode) : mode; // %TEMP% is disposable by definition: deleted, not held
      if (m === 'hold') {
        const to = holdPath(runId, x.path);
        mkdirSync(dirname(to), { recursive: true });
        renameSync(x.path, to); // same drive: instant; locked (in use) or another drive: skipped below
        manifest.push({ from: x.path, to, bytes: x.bytes, kind: x.kind });
      } else { rmSync(x.path, { recursive: true, force: true, maxRetries: 1 }); deletedBytes += x.bytes; }
      done++; freed += x.bytes;
    } catch (err) { failed.push({ path: x.path, code: err.code }); }
  }
  if (manifest.length) writeFileSync(join(HOLD, runId, 'manifest.json'), JSON.stringify(manifest, null, 1));
}
const purged = apply ? purge(false) : { runs: 0, bytes: 0 };

// report
const roleLabel = apply ? 'cleaned' : 'would clean';
if (flag('json')) console.log(JSON.stringify({ roots, minAgeDays, mode, apply, total, byKind, done, failed, purged, items }, null, 1));
else {
  say(`${apply ? '✓' : '· dry run:'} ${roleLabel} ${apply ? done : items.length} item(s), ${human(apply ? freed : total)}  (${roots.length} root(s), caches untouched for ${minAgeDays}+ day(s), ${((Date.now() - t0) / 1000).toFixed(0)}s)`);
  for (const [k, v] of Object.entries(byKind).sort((a, b) => b[1].bytes - a[1].bytes)) say(`   ${k.padEnd(24)} ${String(v.n).padStart(5)}  ${human(v.bytes)}`);
  const topProjects = {};
  for (const x of items) { const proj = x.path.split(/[\\/]/).slice(0, 6).join(sep); topProjects[proj] = (topProjects[proj] ?? 0) + x.bytes; }
  const tops = Object.entries(topProjects).sort((a, b) => b[1] - a[1]).slice(0, 8);
  if (tops.length) { say('   biggest:'); for (const [p, b] of tops) say(`     ${human(b).padStart(9)}  ${p}`); }
  if (failed.length) say(`   ${failed.length} skipped (in use or protected): ${failed.slice(0, 5).map((f) => `${basename(f.path)} ${f.code}`).join(', ')}${failed.length > 5 ? ' …' : ''}`);
  if (apply && deletedBytes) say(`   deleted now (temp): ${human(deletedBytes)} freed`);
  if (apply && manifest.length) say(`   held ${cfg.holdDays} days (${human(manifest.reduce((s, x) => s + x.bytes, 0))}, run ${runId}): undo with  node clean.mjs --restore ${runId}  ·  free it now with  node clean.mjs --purge --all`);
  if (purged.runs) say(`   purged ${purged.runs} expired hold(s): ${human(purged.bytes)} freed`);
  if (!apply) say('   run with --apply to clean');
  if (big) {
    say('\nNot caches (never cleaned, for information): biggest node_modules / build folders');
    const sized = big.map((p) => ({ p, b: measure(p).bytes })).sort((a, b) => b.b - a.b).slice(0, 15);
    for (const s of sized) say(`   ${human(s.b).padStart(9)}  ${s.p}`);
  }
}
if (apply) log(`${new Date().toISOString()} clean ${done} items ${human(freed)} (deleted ${human(deletedBytes)}, held ${human(freed - deletedBytes)}) failed ${failed.length} purged ${purged.runs} (${human(purged.bytes)}) minAge ${minAgeDays} roots ${roots.join(';')}`);
