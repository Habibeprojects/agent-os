// Run in the same signed-in tab. Replace COMMUNITY with the slug (skool.com/<slug>/classroom).
// Step A (this script, first half): fetch every course page and walk its lesson tree.
// Step B (second half): fetch each OPEN lesson page (?md=<id>) in the background, 0.6 s apart, with the
//   exporter's retry/back-off (403/429/5xx are transient rate limits). Poll window.__prog until finished.
// Locked courses (lock != 0) are recorded and never fetched: this skill does not bypass access controls.
const COMMUNITY = 'REPLACE_ME';
const NEXT = /<script id="__NEXT_DATA__"[^>]*>(.*?)<\/script>/s;
const d0 = JSON.parse(document.getElementById('__NEXT_DATA__').textContent).props.pageProps;

async function props(url) {
  for (const wait of [0, 2000, 5000, 12000]) {
    if (wait) await new Promise(r => setTimeout(r, wait));
    const r = await fetch(url, { credentials: 'include' });
    if (r.ok) {
      const m = NEXT.exec(await r.text());
      if (!m) throw new Error('no __NEXT_DATA__ (session expired?)');
      return JSON.parse(m[1]).props.pageProps;
    }
    if (![403, 429, 500, 502, 503, 504].includes(r.status)) throw new Error('HTTP ' + r.status);
  }
  throw new Error('retries exhausted');
}
function walk(node, trail, out) {
  const cur = node.course || node, meta = cur.metadata || {}, title = meta.title || cur.name || 'Untitled', kids = node.children || [];
  if (!kids.length) out.push({ id: cur.id, title, trail, meta });
  else kids.forEach(k => walk(k, trail.concat([title]), out));
}
function findLeaf(node, id) {
  const cur = node.course || node;
  if (String(cur.id) === String(id)) return cur;
  for (const k of node.children || []) { const h = findLeaf(k, id); if (h) return h; }
  return null;
}

window.__trees = {}; window.__lessons = {}; window.__prog = { done: 0, total: 0, fail: [], finished: false };
const summary = [];
for (const c of d0.allCourses) {
  try {
    const p = await props(`/${COMMUNITY}/classroom/${c.name}`);
    const leaves = []; walk(p.course, [], leaves);
    window.__trees[c.id] = { name: c.name, title: c.metadata.title, lock: c.metadata.privacy, leaves };
    summary.push({ title: c.metadata.title, lock: c.metadata.privacy, lessons: leaves.length,
      withVideo: leaves.filter(l => l.meta.videoLink).length });
  } catch (e) { summary.push({ title: c.metadata.title, err: String(e) }); }
  await new Promise(r => setTimeout(r, 600));
}
const jobs = [];
for (const c of Object.values(window.__trees)) if (c.lock === 0) for (const l of c.leaves) jobs.push({ c, l });
window.__prog.total = jobs.length;
(async () => {
  for (const j of jobs) {
    try {
      const p = await props(`/${COMMUNITY}/classroom/${j.c.name}?md=${j.l.id}`);
      const leaf = findLeaf(p.course || {}, j.l.id);
      const meta = Object.assign({}, j.l.meta);
      // the course-level payload carries a body for ~1 lesson only; the per-lesson page has the real one
      for (const [k, v] of Object.entries((leaf && leaf.metadata) || {})) if (v !== null && v !== '' && v !== '[]' && !meta[k]) meta[k] = v;
      window.__lessons[j.l.id] = { course: j.c.title, id: j.l.id, title: j.l.title, trail: j.l.trail, meta };
    } catch (e) { window.__prog.fail.push(j.c.title + ' / ' + j.l.title + ': ' + e); }
    window.__prog.done++;
    await new Promise(r => setTimeout(r, 600));
  }
  // assemble the payload in course order; strip signed stream URLs (they expire and are not needed)
  const order = [];
  for (const c of Object.values(window.__trees)) if (c.lock === 0) for (const l of c.leaves) {
    const m = window.__lessons[l.id]; if (!m) continue;
    order.push({ course: c.title, trail: l.trail, id: l.id, title: l.title, meta: {
      desc: m.meta.desc || '', videoLink: m.meta.videoLink || '', videoLenMs: m.meta.videoLenMs || 0,
      resources: m.meta.resources || '', hasAccess: m.meta.hasAccess } });
  }
  const locked = Object.values(window.__trees).filter(c => c.lock !== 0).map(c => ({ title: c.title, lock: c.lock, lessons: c.leaves.map(l => l.title) }));
  window.__payload = { scrapedAt: new Date().toISOString(), community: COMMUNITY, lessons: order, locked };
  window.__prog.finished = true;
})();
({ courses: summary, openLessons: jobs.length, note: 'poll window.__prog until finished:true, then run 3_copy_payload.js' })
