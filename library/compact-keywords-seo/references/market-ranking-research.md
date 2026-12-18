# Market ranking research (who ranks, where we stand, what to do)

Use this path when the owner wants a client to "rank above the competitors", "get ranked for the top keywords" or a whole-market keyword and competitor plan, not one page. Output: one ranking plan file in the client repo (`docs/seo/ranking-plan-YYYY-MM-DD.md`) plus the competitor files it cites. First run: Client A, Agadir travel agency, 27 Nov 2026 (worked example at the end).

## Contents
- 1. Must-hold rules for this path
- 2. Checklist
- 3. Step details
- 4. Browser snippets (tested 27 Nov 2026)
- 5. Competitor agent brief (template, strict fields)
- 6. Ranking plan template (strict sections, default wording)
- 7. Worked example: Client A
- 8. Pitfalls seen on the first run

## 1. Must-hold rules for this path
1. **Local results come from a real local browser, never from WebSearch.** WebSearch is US-localised: on the first run it showed foreign OTAs (voyage-prive, logitravel, tourradar) for Moroccan queries, while google.com with `gl=ma` from Morocco showed Moroccan agencies (competitor-a, competitor-b, competitor-d). The wrong picture leads to the wrong competitor list. Use the built-in browser with `&gl=<country>&hl=<lang>`.
2. **Read one results page at a time with normal navigation and about 6 s between searches.** A scripted `fetch('/search?…')` loop got "unusual traffic" on its first request. A CAPTCHA or "unusual traffic" page means stop and tell the owner. Never solve or bypass it.
3. **Search Console is the truth for the client's own positions.** It beats any single live search, which varies by user. On the first run, one live check missed `/umrah/agadir`, which Search Console showed at position 3.7.
4. **Hard truth first in the plan.** Say who owns the head terms and why more copy won't beat them, before any to-do list. Don't promise rankings or dates.
5. **Pages only for products the client sells.** Big destination names (90,500 searches) are informational. They become pages only where the client runs a trip there.
6. Everything else from the skill's must-hold rules applies: no invented facts, numbers labelled verified/approximate, the owner's yes before publishing.

## 2. Checklist
Copy and tick:
- [ ] 1. **Inventory.** Live sitemap, titles and H1s of the money pages, earlier research files in the repo (`docs/seo`, `docs/ads`), project memory. *If the repo already has a plan from the last 30 days, extend it instead of starting over.*
- [ ] 2. **Volumes.** Keyword Planner: a curated list of about 100 keywords across every product line and language, then ideas from 6–10 seeds per language (Show rows 500). *If a language returns no ideas, check the language selector (ideas can't use "all languages") and return to Step 2.*
- [ ] 3. **Who ranks.** 15–25 searches in the built-in browser (`gl=`, `hl=`): head terms, money product, city-modifier searches where the client may already win, seasonal terms. Record top-10 hosts, AI Overview and map pack per query into `serp.json`, then run `ck_market.py serp`. *If a CAPTCHA appears, stop and tell the owner; continue with what you have and mark the rest MISSING.*
- [ ] 4. **Where we stand.** Search Console (last 28 days, or 3 months for small sites): queries, pages and page indexing, saved as CSV, then `ck_market.py gsc --topics … --pages …`. Confirm each cannibalisation flag in the UI (filter the query, then the Pages tab). *No access: ask the owner to sign in to the owner account in the built-in browser (it opens under `/u/1/` or `/u/2/`); meanwhile mark positions MISSING.*
- [ ] 5. **Competitors.** At most 2 profiling agents (Sonnet), each with the brief in §5 and the measured shortlist from Step 3, never "find the competitors". Then spot-check the one claim the plan leans on most (a licence number, a price) in the browser. *If the spot-check fails, re-read that agent's file line by line before using any of it.*
- [ ] 6. **Plan.** Write it with the template in §6. Check: every number has a source and date, every page idea maps to a product the client sells and to no existing page, every "the owner must" item is in "What agents cannot do". *If a check fails, return to the step that owns the data.*
- [ ] 7. **Report.** Short chat reply: hard truth, 3–5 biggest moves, what the owner must do, the file link. Save the key facts to the client's project memory (account the Search Console opens under, positions, competitor shortlist).

## 3. Step details

**Step 1, inventory.** Run the sitemap and titles snippet (§4.1) on the live site. List the money pages with their title and H1. This catches two costly mistakes: proposing a page that exists (`/umrah/agadir` already existed on the first run), and missing two pages that already compete.

**Step 2, volumes.** Curated list first (exact volumes, YoY, bids), using the native textarea setter (§4.2). Then ideas: French seeds with French language, Arabic seeds with Arabic language. Keyword Planner merges close variants (`عمرة` and `العمرة` both 1,900), so don't add them up. Spelling variants can differ hugely (`عمره` without ة was 4,400 vs `عمرة` 1,900): put both forms in headings or FAQ text. Mark trends: big +% over 3 months means a season is starting; "new" (+∞) means a dated product (Ramadan 2027).

**Step 3, who ranks.** For each query, note the order of hosts, `[AI]` when an AI Overview shows and `[MAP]` when a map pack shows. A map pack means the query is won on Google Business Profile, not on the website. Include the client's city-modifier queries ("… depuis agadir", "… من اكادير"): that's usually where a young site already wins and where to start.

**Step 4, Search Console.** All rows load in the DOM (no paging needed for about 1,000 rows). Read with §4.4, save as CSV through the Write tool (print about 40 CSV lines per call; tool output truncates near 1,000 characters). Topic regexes are per client; order them most-specific first. Read the output like this:
- **Authority gap:** a topic with hundreds of impressions at position 30+. Google already relates the site to the topic but doesn't trust it. The fix is links, reviews and consolidation, not new pages.
- **Near page 1** (positions 3–20, 8+ impressions): the cheapest wins. Strengthen the ranking page with the exact query and an answer in the first lines.
- **Cannibalisation:** two same-language pages for one topic with a wide position gap (the blog post at 35.5 beat the hub at 62 for the same price searches). Retarget, merge or link; never add a third page.
- **Page indexing → "Discovered, currently not indexed":** open it (§4.5). Generic posts that sell nothing are the usual suspects. A key trust page there (reviews) needs "Request indexing" (the owner's click, or Claude's in the owner session with his yes).

**Step 5, competitors.** Agents fetch pages fine but can't search locally, so hand them the shortlist from Step 3. Ask for title tag, H1, prices with URLs, languages, page types, schema types, sitemap size, licence/trust signals and hooks. Expect agent errors: on the first run, one agent called the struck-through old price "two unlabelled prices". Check before repeating any claim about the client's own site.

**Step 6, plan.** Tiers decide the order of work:
1. Agency/"near me" searches: win them on Maps, with the profile, reviews and photos.
2. The money product the site already shows for: fix the authority gap and cannibalisation.
3. Seasonal searches where only news or school sites rank: a dated calendar page can win.
4. Head terms held by long-standing agencies: links and time.
5. Destination names: only where the client sells a trip.

## 4. Browser snippets (tested 27 Nov 2026)
Run them with the browser's JavaScript tool. Strip `=&?` from printed text if the tool blocks query-string-like output.

**4.1 Site inventory** (on any page of the client site):
```js
const t=await (await fetch('/sitemap.xml')).text(); const u=[...t.matchAll(/<loc>https:\/\/[^/]+\/fr\/([^<]*)<\/loc>/g)].map(m=>m[1]||'(home)'); u.length+'\n'+u.join('\n')
```
```js
const ps=['fr/umrah','ar/umrah','fr/turkey']; const out=[]; for(const p of ps){const d=new DOMParser().parseFromString(await (await fetch('/'+p)).text(),'text/html'); out.push(p+' | '+d.title.slice(0,75)+' | H1: '+(d.querySelector('h1')?.innerText||'').replace(/\s+/g,' ').slice(0,60))} out.join('\n')
```

**4.2 Keyword Planner, curated list** (Get search volume and forecasts; one keyword per line):
```js
const ta=document.querySelector('textarea'); Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(ta, LIST); ta.dispatchEvent(new Event('input',{bubbles:true})); ta.dispatchEvent(new Event('change',{bubbles:true}));
```
Then click "Get started" by its `find` ref (collapse the left menu first in a narrow pane). Scrape and sort:
```js
window.__kp={}; await (async()=>{const sc=document.querySelector('div.main')||document.scrollingElement; const g=()=>document.querySelectorAll('div.particle-table-row').forEach(r=>{const c=[...r.querySelectorAll('ess-cell')].map(x=>x.innerText.trim().replace(/\s+/g,' ')); if(c.length>3&&c[0]) window.__kp[c[0]]=c;}); sc.scrollTop=0; let last=-1,same=0; for(let i=0;i<400;i++){g(); sc.scrollTop+=100; await new Promise(r=>setTimeout(r,80)); if(Math.abs(sc.scrollTop-last)<1){if(++same>8)break}else same=0; last=sc.scrollTop;} g();})();
const p=s=>{s=(s||'').replace(/,/g,''); let m=s.match(/([\d.]+)\s*([KM]?)/); return m?+m[1]*(m[2]==='K'?1e3:m[2]==='M'?1e6:1):0}; window.__rows=Object.values(window.__kp).filter(c=>!/^Total|Keyword/.test(c[0])).map(c=>[c[0],c[1].split(' ')[0],c[2],c[3],c[4],c[6],c[7]]).sort((a,b)=>p(b[1])-p(a[1])); window.__rows.slice(0,22).map(r=>r.join('|')).join('\n')
```
Columns: keyword, volume, 3-month change, YoY, competition, bid low, bid high. Print 22–26 rows per call.

**4.3 Keyword ideas.** Discover new keywords → type seeds as chips ending each with a comma, but **not after the last one** (a trailing comma makes an "(Invalid characters)" chip that blocks Get results; Backspace can also delete chips, so check them in a screenshot). Language: click the language button and type "Arabic" for Arabic seeds. After results, set **Show rows: 500** (`find` "Show rows" → option "500"), then reuse the scraper above. The page shows "1 - 500 of N".

**4.4 Google results from the country** (one navigation per query, then):
```js
/sorry|unusual traffic/i.test(document.body.innerText+location.href) ? 'BLOCKED' : (/Aperçu IA|AI Overview|نظرة عامة/.test(document.body.innerText)?'[AI] ':'')+(/Entreprises|Places|أماكن/.test(document.body.innerText)?'[MAP] ':'')+[...new Set([...document.querySelectorAll('#search a h3')].map(h=>new URL(h.closest('a').href).hostname.replace('www.','')))].map((d,i)=>(i+1)+'.'+d).join(', ')
```
URL: `https://www.google.com/search?q=<url-encoded>&gl=ma&hl=fr` (`hl=ar` for Arabic). Wait about 6 s after each navigation. Put the hosts in order into `serp.json`.

**4.5 Search Console.** URL `https://search.google.com/u/<n>/search-console/performance/search-analytics?resource_id=sc-domain%3A<domain>&num_of_days=28&metrics=CLICKS%2CIMPRESSIONS%2CCTR%2CPOSITION` (add `&breakdown=page` for pages). "Oops, you don't have access" = wrong Google account: try `/u/1/`, `/u/2/` or ask the owner to sign in. Read rows:
```js
window.__gsc=[...document.querySelectorAll('table tbody tr')].map(r=>{const c=[...r.querySelectorAll('td')].map(t=>t.innerText.trim()); return {q:c[0].replace(/\s*Copy URL to clipboard.*$/,''),cl:+c[1].replace(/,/g,''),im:+c[2].replace(/,/g,''),pos:parseFloat(c[4])}}).filter(x=>x.q); window.__gsc.sort((a,b)=>b.im-a.im); window.__gsc.length
```
Print as CSV in chunks, then Write `queries.csv` (header `Top queries,Clicks,Impressions,CTR,Position`, quote any query containing a comma):
```js
window.__gsc.slice(0,40).map(x=>'"'+x.q.replace(/"/g,'""')+'",'+x.cl+','+x.im+',,'+x.pos).join('\n')
```
Indexing: `…/search-console/index?resource_id=sc-domain%3A<domain>`, then click the reason row from JS (the row has no accessible name):
```js
[...document.querySelectorAll('tr,[role=row]')].find(x=>/Discovered - currently not indexed/.test(x.innerText))?.click()
```
Then read `table tbody tr` again for the URL list.

Run the script on the saved files:
```bash
python3 <skill>/scripts/ck_market.py serp serp.json --site <client-domain> --out build/
python3 <skill>/scripts/ck_market.py gsc queries.csv --topics topics.json --pages pages.csv --out build/
```

## 5. Competitor agent brief (template, strict fields)
Give each agent: the client in 3 lines (city, products with real prices, languages, rating), the **measured** list of competitor domains with the queries each ranks for, and this list of fields per domain:
- city/address; offer lines; published prices for comparable products with the source URL each;
- languages; page types (a page per trip or departure, blog, FAQ, calendar);
- title tag and H1 of the ranking page; trust signals (licence/IATA number, years, review count);
- JSON-LD types; sitemap `<loc>` count; hooks (instalments, seat counters, WhatsApp, Darija, countdowns).

Then: a comparison table; per domain, the one visible thing that explains its ranking (labelled hypothesis); the 5 moves the client can copy or beat. Rules: real data with URLs, MISSING when not visible, never estimate traffic or authority; public pages only, skip blocked sites; save the report file early (by tool call ~12) with Bash heredoc into `docs/seo/`; end with Facts / Hypotheses / Missing; final message = path + 10-line summary. Model: Sonnet. Two agents in parallel at most (about 150–190k tokens each on the first run).

## 6. Ranking plan template (strict sections, default wording)
1. **Sources**: each with tool, scope, date.
2. **The hard truth first**:
   - who owns the big searches;
   - whether the gap is on-page or authority;
   - what Google can see as proof (reviews, links);
   - where the client already wins (table).
3. **Our real positions** (Search Console):
   - totals;
   - topic table;
   - pages table;
   - the problems it proves (authority gap, cannibalisation);
   - near-page-1 table;
   - indexing.
4. **Keywords with real volumes**: tiers A (agency/Maps), B (money product), C, D (head terms and group trips), E (seasonal, weak results), F (destination names: only if sold). Each with "who ranks".
5. **Who we're up against**: a table (base, prices, why it ranks); what nobody does that we can; what to copy; price position.
6. **The plan in phases**:
   - Phase 1, no code: profile, reviews, Search Console routine, name/address/phone citations.
   - Phase 1b, quick wins from Search Console.
   - Phase 2, pages (each needs the owner's OK to deploy).
   - Phase 3, links.
   - Re-check monthly.
7. **What agents cannot do**: logins, reviews, real facts (licence, hotel names, dates), press links.
8. **Facts / Hypotheses / Missing.**

Default wording rules: plain English, numbers with sources, no "best/guaranteed", tables over prose.

## 7. Worked example: Client A (27 Nov 2026)
- **Volumes:**
  - agence de voyage 4,400 · à proximité 1,900;
  - عمره 4,400 · ثمن العمرة من المغرب 1,300 · omra 2026 480 (+182%) · عمرة رمضان 2027 260 (new);
  - voyage organisé turquie 1,900;
  - vacances scolaires maroc 3,600 · عطلة مدرسية 8,100 (+238% over 3 months, only news and school sites rank).
- **Who ranks:** competitor-a, competitor-b, competitor-c, competitor-d, competitor-e, competitor-f, competitor-j and competitor-g appear across almost every head term. Client A ranks #1 for "voyage organisé depuis agadir", #2 for "رحلات منظمة من اكادير" and #3 for "voyage organisé merzouga agadir".
- **Search Console (28 days):**
  - 190 clicks, 10.8K impressions, average position 39.2.
  - Umrah: 207 queries, 6,846 impressions at 55.5 → authority gap.
  - `/umrah/agadir` at 3.7 (fr) and 6.6 (ar) → the local win.
  - `/ar/blog/prix-omra` 35.5 vs `/ar/umrah` 62 → cannibalisation.
  - 34 pages "Discovered, not indexed", including `/fr/reviews`.
- **Competitor proof gap:** none of 10 ranking agencies shows a Google rating; only competitor-j prints a licence number (checked on its homepage).
- **Moves:**
  1. Google Business Profile and reviews for the Maps searches.
  2. Fix the Umrah cannibalisation and strengthen the near-page-1 pages.
  3. A school-holiday calendar page.
  4. A legal footer with the real licence when supplied.
  5. Links from local press and partners.
- **Files:** `docs/seo/ranking-plan-2026-11-27.md`, `competitors-serp-leaders-2026-11-27.md`, `competitors-organic-2026-11-27.md` in the Client A repo.

## 8. Pitfalls seen on the first run
- A scripted `fetch` of Google results was blocked at once; normal navigation with waits worked for 20+ queries.
- Results vary by user: a single live check said Client A wasn't in the top 9 for "omra agadir", but Search Console showed the Agadir Umrah page at 3.7. Use Search Console for the client's own positions; use live results for who else ranks.
- Search Console opened under `/u/1/` (the owner account), not the default `/u/0/`. The owner switched accounts in the pane; he may also click around in the same tab, so re-read the URL before acting.
- Search Console hides most clicks from query rows (190 clicks in total, about 17 tied to a visible query). Don't present query clicks as the total.
- Titles and H1s were already keyword-exact; the gap was authority. Check this before proposing rewrites.
- An agent's "the site contradicts itself" claims were half wrong (a struck-through old price, two real departure cities). Verify each one on the live page before listing it as a fix.
