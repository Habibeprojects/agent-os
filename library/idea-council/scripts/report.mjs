#!/usr/bin/env node
// Renders an Idea Council result (the workflow's return value saved as council.json) into one HTML page.
//   node report.mjs <runDir>        reads <runDir>/council.json, writes <runDir>/report.html (quotes linked to sources)
import fs from "node:fs";
import path from "node:path";

const runDir = process.argv[2];
if (!runDir || !fs.existsSync(path.join(runDir, "council.json"))) die(`Usage: report.mjs <runDir> (needs <runDir>/council.json; found: ${runDir && fs.existsSync(runDir) ? fs.readdirSync(runDir).join(", ") : "no such folder"})`);
const C = JSON.parse(fs.readFileSync(path.join(runDir, "council.json"), "utf8"));
const ev = {};
const evDir = path.join(runDir, "evidence");
if (fs.existsSync(evDir)) for (const f of fs.readdirSync(evDir)) for (const l of fs.readFileSync(path.join(evDir, f), "utf8").split("\n")) { try { const e = JSON.parse(l); ev[e.id] = e; } catch {} }
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const link = (id) => ev[id] ? `<a href="${esc(ev[id].url)}" title="${esc((ev[id].text || "").slice(0, 200))}">${esc(id)}</a>` : (/^https?:/.test(id) ? `<a href="${esc(id)}">source</a>` : esc(id));
const M = C.memo || {}, R = M.recommended || {}, V = M.validation_plan || {}, B = M.mvp_brief || {};
const total = Object.keys(ev).length;
const bySource = Object.entries(Object.values(ev).reduce((m, e) => ((m[e.source] = (m[e.source] || 0) + 1), m), {})).sort((a, b) => b[1] - a[1]);
const list = (a) => (a || []).map((x) => `<li>${esc(x)}</li>`).join("");

const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Idea Council report</title><style>
:root{--bg:#0B0D12;--card:#141823;--ink:#EEF1F7;--muted:#9AA3B5;--line:#232A38;--acc:#7C6CFF;--good:#22C55E;--bad:#F43F5E;--warn:#F59E0B}
@media (prefers-color-scheme: light){:root:not([data-theme="dark"]){--bg:#F6F7FB;--card:#FFFFFF;--ink:#10131A;--muted:#5B6474;--line:#E4E7EE}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 Inter,system-ui,sans-serif}
main{max-width:1060px;margin:0 auto;padding:28px 16px 64px}h1{font-size:34px;letter-spacing:-.02em;margin:0 0 4px}h2{font-size:21px;margin:34px 0 12px}h3{margin:0 0 6px;font-size:17px}
.muted{color:var(--muted)}.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin:12px 0}
.hero{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc) inset}.pill{display:inline-block;font-size:12px;font-weight:700;border-radius:999px;padding:3px 10px;background:color-mix(in srgb,var(--acc) 18%,transparent);color:var(--acc);margin-right:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:top}
blockquote{margin:8px 0;padding:8px 12px;border-left:3px solid var(--acc);color:var(--ink);background:color-mix(in srgb,var(--acc) 7%,transparent);border-radius:0 10px 10px 0}
a{color:var(--acc)}.stat{font-size:28px;font-weight:800}.cut{color:var(--muted);text-decoration:line-through}ul{margin:6px 0 6px 18px;padding:0}
</style></head><body><main>
<p class="muted">IDEA COUNCIL · ${esc(total)} evidence items · ${esc((C.board || []).length)} debate rounds · stopped because: ${esc(C.stop_reason)}</p>
<h1>${esc(R.name || "No recommendation")}</h1><p style="font-size:18px">${esc(R.one_liner)}</p>
<div class="grid">
<div class="card"><div class="muted">Buyer</div><div>${esc(R.buyer)}</div></div>
<div class="card"><div class="muted">Price</div><div>${esc(R.price)}</div></div>
<div class="card"><div class="muted">Market (bottom-up)</div><div>${esc(R.market_size)}</div></div></div>
<div class="card hero"><h3>Why this one</h3><p>${esc(R.score_breakdown)}</p><h3>First 10 customers</h3><p>${esc(R.first_10_customers)}</p>
<h3>Kill risks</h3><ul>${list(R.kill_risks)}</ul></div>
<h2>What real people said</h2>${(R.top_quotes || []).map((q) => `<blockquote>“${esc(q.quote)}” <span class="muted">· ${ev[q.id] ? link(q.id) : `<a href="${esc(q.url)}">${esc(q.id)}</a>`}</span></blockquote>`).join("")}
<h2>Competitors</h2><div class="card"><table><tr><th>Name</th><th>Price</th><th>Gap</th></tr>${(R.competitors || []).map((c) => `<tr><td>${c.url ? `<a href="${esc(c.url)}">${esc(c.name)}</a>` : esc(c.name)}</td><td>${esc(c.price)}</td><td>${esc(c.gap)}</td></tr>`).join("")}</table></div>
<h2>Runners-up</h2>${(M.runners_up || []).map((r) => `<div class="card"><h3>${esc(r.name)}</h3><p>${esc(r.one_liner)}</p><p class="muted">Not first because: ${esc(r.why_not_first)}</p></div>`).join("")}
<h2>7-day validation test</h2><div class="card"><p><b>${esc(V.landing_headline)}</b><br><span class="muted">${esc(V.landing_subhead)}</span></p>
<div class="grid"><div><h3>Where to post</h3><ul>${list(V.where_to_post)}</ul></div><div><h3>Interview questions</h3><ul>${list(V.interview_questions)}</ul></div></div>
<p><span class="pill">GO</span>${esc(V.success_threshold)}</p><p><span class="pill" style="color:var(--bad)">KILL</span>${esc(V.kill_threshold)}</p></div>
<h2>MVP brief</h2><div class="card grid"><div><h3>Features</h3><ul>${list(B.features)}</ul></div><div><h3>Pages</h3><ul>${list(B.pages)}</ul></div>
<div><h3>Data model</h3><ul>${list(B.data_model)}</ul></div><div><h3>Integrations</h3><ul>${list(B.integrations)}</ul><p><b>Pricing:</b> ${esc(B.pricing)}<br><b>Build:</b> ${esc(B.build_weeks)}</p></div></div>
<h2>What would change our mind</h2><div class="card"><ul>${list(M.what_would_change_our_mind)}</ul></div>
<h2>The debate</h2>${(C.board || []).map((b) => `<div class="card"><h3>Round ${b.round}</h3><p>${esc(b.summary)}</p><table><tr><th>Idea</th><th>Total</th><th>Reason</th></tr>${(b.ranking || []).map((x) => `<tr class="${x.keep ? "" : "cut"}"><td>${esc(x.idea)}</td><td>${esc(x.total)}</td><td>${esc(x.reason)}</td></tr>`).join("")}</table>${(b.findings || []).length ? `<h3 style="margin-top:12px">New evidence</h3><ul>${b.findings.map((f) => `<li><b>${esc(f.idea)}</b>: ${esc(f.question)} → <i>${esc(f.supports)}</i>: ${esc(f.answer)} ${(f.evidence || []).map(link).join(" ")}</li>`).join("")}</ul>` : ""}</div>`).join("")}
<h2>Top pains found</h2><div class="card"><table><tr><th>#</th><th>Pain</th><th>Buyer</th><th>Score</th><th>Sources</th><th>Evidence</th></tr>${(C.pains || []).map((p) => `<tr><td>${esc(p.id)}</td><td>${esc(p.pain)}</td><td>${esc(p.buyer)}</td><td>${esc(p.score)}</td><td>${esc(p.independent_sources)}</td><td>${(p.evidence_ids || []).slice(0, 4).map(link).join(" ")}</td></tr>`).join("")}</table><p class="muted">${esc(C.coverage_note)}</p></div>
<h2>Evidence collected</h2><div class="card"><div class="stat">${esc(total)}</div><p class="muted">${bySource.map(([s, n]) => `${esc(s)} ${n}`).join(" · ")}</p>
<p class="muted">Public sources only. Scores rank ideas against this evidence; they are not proof of demand. Run the 7-day test before building.</p></div>
</main></body></html>`;
fs.writeFileSync(path.join(runDir, "report.html"), html);
console.log(`Report: ${path.join(runDir, "report.html")} (${total} evidence items, ${(C.board || []).length} rounds)`);
function die(m) { console.error("report: " + m); process.exit(1); }
