# Keyword and competitor research scripts

## Contents
- Keyword Planner (read rows from the page)
- Meta Ad Library
- Google Ads Transparency Center

## Keyword Planner (read rows from the page)
Discover new keywords: type up to 10 seeds as chips → Get results → language selector (French or Arabic; there is no "all languages" in ideas) → set Show rows to **500** at the bottom (`find` "Show rows", then the "500" option; the page then says "1 - 500 of N").
- End each seed with a comma, **except the last one**: a trailing comma leaves an "(Invalid characters)" chip that greys out Get results. Backspace on empty text deletes whole chips, so screenshot the chips before running.
- Arabic seeds: click the "French (default)" language text, type "Arabic" in its search box, pick it.
- In a narrow pane, collapse the left menu first ("Collapse" at the bottom left) so Get started / Get results is clickable.
- Keyword Planner merges close variants (`عمرة` = `العمرة` = 1,900); don't add them up. Spellings can still differ: `عمره` (no ة) had 4,400.
- Market-wide research (who ranks, Search Console, competitor agents, ranking plan) belongs to `compact-keywords-seo` → `references/market-ranking-research.md`. This file covers keywords for ads. For a curated list: Get search volume and forecasts → set the textarea with the native setter (do not type long lists):
```js
const ta=document.querySelector('textarea'); Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(ta, LIST);
ta.dispatchEvent(new Event('input',{bubbles:true})); ta.dispatchEvent(new Event('change',{bubbles:true}));
```
Scrape (start it, wait ~30 s, then read `window.__kp`):
```js
window.__kp={}; (async()=>{const sc=document.querySelector('div.main'); const g=()=>document.querySelectorAll('div.particle-table-row').forEach(r=>{const c=[...r.querySelectorAll('ess-cell')].map(x=>x.innerText.trim().replace(/\s+/g,' ')); if(c.length>3&&c[0]) window.__kp[c[0]]=c;});
sc.scrollTop=0; let last=-1,same=0; for(let i=0;i<1500;i++){g(); sc.scrollTop+=80; await new Promise(r=>setTimeout(r,120)); if(Math.abs(sc.scrollTop-last)<1){if(++same>8)break}else same=0; last=sc.scrollTop;} g(); window.__kpDone=true;})();
```
Columns: 0 keyword, 1 volume, 2 three-month change, 3 YoY, 4 competition, 6 bid low, 7 bid high. Tool output truncates around 1,000 characters: read 20–25 rows per call. The Forecast tab gives clicks, cost, average CPC and top regions.

## Meta Ad Library
URL: `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=MA&q=<term>&search_type=keyword_unordered&media_type=all` (works without login in the built-in browser; set the viewport to 1400×900). Scroll loop, then extract on the same page, because Facebook clears storage between searches:
```js
window.__st={done:false}; (async()=>{let n0=0,s=0; for(let i=0;i<300;i++){scrollTo(0,document.body.scrollHeight-200); await new Promise(r=>setTimeout(r,700)); scrollTo(0,document.body.scrollHeight); await new Promise(r=>setTimeout(r,1500));
const n=(document.body.innerText.match(/Library ID: /g)||[]).length; if(n>=150)break; if(n===n0){if(++s>20)break}else s=0; n0=n;} window.__st.done=true;})();
window.__recs=()=>document.body.innerText.split('Library ID: ').slice(1).map(p=>{const started=(p.match(/Started running on ([^\n·]+)/)||['',''])[1].trim(); const after=p.split(/See (?:ad|summary) details\n/)[1]||''; const L=after.split('\n').filter(Boolean); const si=L.indexOf('Sponsored'); return {started,adv:L[0]||'',body:L.slice(si+1).join(' ')};});
```
Pull prices with `/\d{1,3}[ ,. ]?\d{3}\s*(?:درهم|DH|dh|Dhs|MAD)/g`. Good searches for Moroccan travel: `omra`, `عمرة`, `رمضان 2027`, `أكادير عمرة`, `voyage turquie`. Write findings to a notes file after every search.

## Google Ads Transparency Center
`https://adstransparency.google.com/?region=MA&domain=<domain>`. Count:
```js
document.body.innerText.split('\n').filter(l=>/^\D{0,12}\d[\d\s.,+]*\s*annonces?$/i.test(l.trim())).join(',')
```
Text ads render in cross-origin frames: read them from a zoomed screenshot. Treat "0 annonce" as "none seen", not "none run".
