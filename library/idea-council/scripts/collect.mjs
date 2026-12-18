#!/usr/bin/env node
// Free, public, official sources -> the evidence store (no AI tokens per item). Polite: one request at a time.
//   node collect.mjs hn <runDir> "<query>" [--tags comment|story] [--pages 2] [--since 2024-10-01] [--writer hn]   (default since: 2 years ago; also for se)
//        Hacker News via the Algolia API (full comment text).
//   node collect.mjs appstore <runDir> "<search term>" [--apps 5] [--pages 4] [--max-stars 3] [--country us] [--writer appstore]
//        Apple App Store: top apps for the term by rating count, their recent 1-3 star reviews (50 per page, max 10 pages).
//   node collect.mjs se <runDir> "<query>" [--site softwarerecs] [--pages 1] [--writer se]
//        Stack Exchange (softwarerecs = "I'm looking for software that..."; also webapps, superuser, workplace...). 300 calls/day without a key.
//   node collect.mjs gh <runDir> "<query>" [--limit 50] [--writer gh]
//        GitHub issues (feature requests, "would pay") via the gh CLI.
//   node collect.mjs web <runDir> <url> [--writer web] [--chunk 700]
//        Any public page through the Jina reader (r.jina.ai), stored as ~700-char chunks (reviews, forum threads).
// Prints how many items were added. Never logs in, never bypasses blocks: a blocked page is reported and skipped.
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const [src, runDir, q, ...rest] = process.argv.slice(2);
const flag = (n, d) => { const i = rest.indexOf(n); return i > -1 ? rest[i + 1] : d; };
if (!src || !runDir || !q) die("Usage: collect.mjs hn|appstore|se|gh|web <runDir> <query|url> [options] (see header)");
const since = flag("--since", new Date(Date.now() - 730 * 864e5).toISOString().slice(0, 10));   // default: last 2 years
const sinceTs = Math.floor(new Date(since).getTime() / 1000);
const UA = { "User-Agent": "idea-council/0.1 (market research; public data)" };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const strip = (h) => (h || "").replace(/<p>/g, "\n").replace(/<[^>]+>/g, "").replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/&gt;/g, ">").replace(/&lt;/g, "<").replace(/&#x2F;/g, "/");
async function getJson(url, headers = {}) {
  for (let a = 1; a <= 3; a++) {
    try {
      const r = await fetch(url, { headers: { ...UA, ...headers } });
      if (r.status === 429 || r.status >= 500) { await sleep(3000 * a); continue; }
      if (!r.ok) return { _error: `HTTP ${r.status}` };
      return await r.json();
    } catch (e) { if (a === 3) return { _error: e.message }; await sleep(2000 * a); }
  }
  return { _error: "rate-limited" };
}
function store(writer, items) {
  if (!items.length) return console.log(`no items for "${q}"`);
  const tmp = path.join(os.tmpdir(), `ic-${writer}-${process.pid}.json`);
  fs.writeFileSync(tmp, JSON.stringify(items));
  const r = spawnSync("node", [path.join(path.dirname(fileURLToPath(import.meta.url)), "evidence.mjs"), "add", runDir, writer, tmp], { encoding: "utf8" });
  fs.rmSync(tmp, { force: true });
  process.stdout.write(`[${src}] "${q}": fetched ${items.length}; ${r.stdout || r.stderr}`);
}

if (src === "hn") {
  const tags = flag("--tags", "comment"), pages = +flag("--pages", 2), items = [];
  for (let p = 0; p < pages; p++) {
    const j = await getJson(`https://hn.algolia.com/api/v1/search?query=${encodeURIComponent(q)}&tags=${tags}&hitsPerPage=100&page=${p}&numericFilters=created_at_i>${sinceTs}&advancedSyntax=true`);
    if (j._error) { console.log(`hn error: ${j._error}`); break; }
    for (const h of j.hits || []) {
      const text = strip(h.comment_text || h.story_text || "");
      if (tags === "comment" && text.length < 60) continue;
      items.push({ source: "hn", url: `https://news.ycombinator.com/item?id=${h.objectID}`, title: h.story_title || h.title || "", text: text || h.title,
        date: h.created_at?.slice(0, 10), meta: { points: h.points ?? null, query: q } });
    }
    if (p + 1 >= (j.nbPages || 0)) break;
    await sleep(400);
  }
  store(flag("--writer", "hn"), items);
} else if (src === "appstore") {
  const country = flag("--country", "us"), maxStars = +flag("--max-stars", 3), nApps = +flag("--apps", 5), pages = Math.min(10, +flag("--pages", 4));
  const s = await getJson(`https://itunes.apple.com/search?term=${encodeURIComponent(q)}&entity=software&limit=25&country=${country}`);
  if (s._error) die(`app store search failed: ${s._error}`);
  const apps = (s.results || []).filter((a) => (a.userRatingCount || 0) >= 30).sort((a, b) => b.userRatingCount - a.userRatingCount).slice(0, nApps);
  if (!apps.length) console.log(`no apps with 30+ ratings for "${q}"`);
  const items = [];
  for (const a of apps) {
    for (let p = 1; p <= pages; p++) {
      const j = await getJson(`https://itunes.apple.com/${country}/rss/customerreviews/page=${p}/id=${a.trackId}/sortby=mostrecent/json`);
      const entries = [].concat(j?.feed?.entry || []).filter((e) => e["im:rating"]);
      if (!entries.length) break;
      for (const e of entries) {
        const stars = +e["im:rating"].label;
        if (stars > maxStars) continue;
        items.push({ source: "appstore", url: a.trackViewUrl.split("?")[0], title: e.title?.label || "", text: e.content?.label || "",
          date: e.updated?.label?.slice(0, 10), meta: { app: a.trackName, rating: stars, price: a.formattedPrice, app_ratings: a.userRatingCount, query: q } });
      }
      await sleep(400);
    }
    console.log(`  ${a.trackName} (${a.userRatingCount} ratings, ${a.formattedPrice})`);
  }
  store(flag("--writer", "appstore"), items);
} else if (src === "se") {
  const site = flag("--site", "softwarerecs"), pages = +flag("--pages", 1), items = [];
  for (let p = 1; p <= pages; p++) {
    const j = await getJson(`https://api.stackexchange.com/2.3/search/advanced?q=${encodeURIComponent(q)}&site=${site}&pagesize=100&page=${p}&order=desc&sort=relevance&filter=withbody&fromdate=${sinceTs}`, { "Accept-Encoding": "gzip" });
    if (j._error || j.error_id) { console.log(`stackexchange error: ${j._error || j.error_message}`); break; }
    for (const it of j.items || []) items.push({ source: `se-${site}`, url: it.link, title: strip(it.title), text: strip(it.body).slice(0, 1800),
      date: new Date(it.creation_date * 1000).toISOString().slice(0, 10), meta: { score: it.score, answers: it.answer_count, views: it.view_count, query: q } });
    if (!j.has_more) break;
    if (j.quota_remaining < 20) { console.log(`stackexchange quota low (${j.quota_remaining} left today): stopping`); break; }
    await sleep(500);
  }
  store(flag("--writer", "se"), items);
} else if (src === "gh") {
  const r = spawnSync("gh", ["api", "-X", "GET", "search/issues", "-f", `q=${q} is:issue`, "-f", `per_page=${Math.min(100, +flag("--limit", 50))}`], { encoding: "utf8" });
  if (r.status !== 0) die(`gh failed (is gh installed and logged in?): ${r.stderr.slice(0, 200)}`);
  const j = JSON.parse(r.stdout);
  const items = (j.items || []).map((i) => ({ source: "github", url: i.html_url, title: i.title, text: (i.body || "").slice(0, 1800) || i.title,
    date: i.created_at?.slice(0, 10), meta: { reactions: i.reactions?.total_count ?? 0, comments: i.comments, repo: i.repository_url?.split("/repos/")[1], query: q } }));
  store(flag("--writer", "gh"), items);
} else if (src === "web") {
  if (!/^https?:\/\//.test(q)) die("web needs a full URL");
  const r = await fetch(`https://r.jina.ai/${q}`, { headers: { ...UA, "X-Return-Format": "text" } }).catch((e) => ({ ok: false, status: e.message }));
  if (!r.ok) die(`page not readable (${r.status}): skipped, not bypassed`);
  const text = await r.text();
  if (text.length < 200 || /captcha|access denied|cloudflare/i.test(text.slice(0, 600))) die(`page blocked or empty (${text.length} chars): skipped, not bypassed`);
  const size = +flag("--chunk", 700), items = [];
  const paras = text.split(/\n{2,}/).map((s) => s.trim()).filter((s) => s.length > 40);
  let buf = "";
  for (const p of paras) { if ((buf + "\n" + p).length > size && buf) { items.push(buf); buf = ""; } buf += (buf ? "\n" : "") + p; }
  if (buf) items.push(buf);
  store(flag("--writer", "web"), items.map((t, i) => ({ source: `web-${new URL(q).hostname.replace(/^www\./, "")}`, url: `${q}#chunk${i + 1}`, text: t, meta: { query: q } })));
} else die(`unknown source "${src}": use hn, appstore, se, gh or web`);
function die(m) { console.error("collect: " + m); process.exit(1); }
