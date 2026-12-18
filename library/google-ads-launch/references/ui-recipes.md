# Google Ads screen recipes

## Contents
- Which browser
- URLs that work
- Reading tables (virtualised rows)
- Conversion action (WhatsApp click)
- Campaign settings to check
- Bulk upload columns
- Assets without templates
- Assets by direct URL, incl. ad-group level (sitelinks, callouts)
- Budgets: edit one, raise for N days with an automatic revert
- Ads table: per-ad numbers and status changes
- Automated rules on selected ads (one-time enable or pause)
- Funds runway
- Appeal and Ad preview
- Ad preview for many queries at once

## Which browser
- **Built-in browser pane first** (preferred). It is signed in to the owner's Google account, and Search Console and Keyword Planner work there too. Google may open the right account under `/u/1/` instead of `/u/0/`.
- **Claude in Chrome only for file uploads** (bulk-upload CSVs, image assets): the built-in browser has no file-upload tool. Say so in one line and switch for that step only.
- Screenshots in the built-in browser can lag a click by one frame. Confirm a selection or a typed value with JS (dialog text, `input.value`), not with the screenshot.
- The owner may click in the same tab while you work (the tool notes "the user clicked…"). Re-read the URL and the selected account before any save.
- A narrow pane hides table columns. Emulate a 1600×1000 viewport (`resize_window`); screenshots then come back at 800×500 and clicks use the screenshot's frame. After a viewport change the `scroll` action fails until a new screenshot is taken, so scroll with JS. Reset to the `desktop` preset when done.
- Google Sheets (a lead sheet): on 11 Dec 2026 the pane refused docs.google.com. Read the tab with the Google Sheets connector instead, and keep lead details out of reports (count, date, offer, status only).

## URLs that work
Add `?ocid=<account id>&authuser=<n>`. `aw/assetsreport`, `aw/unifiedassetreport` and `aw/tools/adpreview` return 404; reach those screens from the left menu. `aw/assets?campaignId=` also returns 404: the asset report for one campaign is `aw/assetreport/associations?campaignId=<id>`.

## Reading tables (virtualised rows)
Rows are `.particle-table-row` with `[role=gridcell],ess-cell` cells, and only visible rows exist. Scroll `div.main` and key each row by its text. Print short slices: tool output cuts near 1,000 characters and blocks text that looks like a query string, so strip `=&?`.
```js
async function grab(){const out=new Map(); const m=document.querySelector('div.main')||document.scrollingElement; m.scrollTo(0,0); await new Promise(r=>setTimeout(r,800)); for(let i=0;i<16;i++){[...document.querySelectorAll('.particle-table-row')].forEach(r=>{const c=[...r.querySelectorAll('[role=gridcell],ess-cell')].map(x=>x.innerText.replace(/\s+/g,' ').trim()); if(c.length>2) out.set(c.join('|'), c);}); m.scrollBy(0,350); await new Promise(r=>setTimeout(r,450));} return [...out.values()]}
```
Find the column index first by dumping one row as `i:text` pairs (on the keywords page: 2 keyword, 3 match type, 4 ad group, 5 status). Count statuses across rows instead of eyeballing (for example 27 Eligible, 14 "Not eligible: Low search volume").
- Campaigns `aw/campaigns` · Ad groups `aw/adgroups` · Ads `aw/ads`
- Conversions `aw/conversions` · Bulk uploads `aw/bulk/uploads`
- Assets: left menu Assets → Assets (`aw/assetreport/associations?assetType=all`)
- Ad preview: Tools → Troubleshooting → Ad preview and diagnosis. Then use `aw/diagnostic/AdPreview?...&loc=1009979&lang=en&device=30001&st=<search term>` (loc 1009979 = Marrakech).
- Appeals: `aw/policymanager/resubmit`

## Conversion action (WhatsApp click)
Create conversion action → tick Conversions on a website (untick phone calls unless wanted) → Add URL → Scan → tick Google tag → Done → Save and continue → See all → **Contact** → Manually with code → Conversion settings: name "WhatsApp click", Primary, Use the same value (1 MAD), Count **One**, keep 90-day window → Done → Save and continue → See event snippet → copy `send_to` (`AW-XXXXXXXX/label`) → Finish.
On the site: set `send_to`, call `gtag('config','AW-XXXXXXXX')` after the GA config, fire `gtag('event','conversion',{send_to})` on every WhatsApp click.
Live check in the page console:
```js
const a=document.querySelector('a[href*="wa.me"]'); const b=e=>{if(e.target.closest('a')===a)e.preventDefault()};
document.addEventListener('click',b); a.click(); document.removeEventListener('click',b);
dataLayer.map(x=>Array.from(x)).filter(x=>x[1]==='conversion')
```

## Campaign settings to check
Open the gear on the campaign row; scroll so every section loads, then read: name, status, networks (Search only), budget, bidding (Maximize clicks + max CPC limit), conversion goals, **AI Max toggle (off)**, asset optimization (off), locations (Presence only), **start and end dates**, broad match (off), auto-created assets (off). Copy a campaign: tick row → Edit → Copy → Edit → Paste → tick "Pause new campaigns after pasting" → "No EU political ads" → Paste.

## Bulk upload columns
Templates (CSV) live at `https://www.gstatic.com/adwords/campaignmgmt/templates/<name>.csv` (fetch with curl; the browser blocks it by CORS): `campaign_template`, `ad_group_template`, `keyword_template`, `responsive_search_ad_template`, `ad_group_negative_keyword_template`, `sitelink_template`. There is no callout or snippet template.
Strict column sets that uploaded with 0 errors:
- Ad groups: `Row Type,Action,Ad group status,Campaign,Ad group,Ad group type,Final URL suffix` (`Ad group,Add,Enabled,…,Standard,utm_source=google&utm_medium=cpc&utm_campaign=x`)
- Keywords: `Row Type,Action,Keyword status,Campaign,Ad group,Keyword,Type,Final URL` (Type = `Exact match` / `Phrase match`)
- Ads: `Row Type,Action,Ad status,Campaign,Ad group,Ad type,Headline 1..15,Description 1..4,Path 1,Path 2,Final URL` (Ad type = `Responsive search ad`)
- Negatives: `Row Type,Action,Keyword status,Level,Campaign,Ad group,Negative keyword,Type` (Row Type `Negative keyword`, Level `Campaign`, Ad group empty)
- Sitelinks: `Row Type,Action,Asset action,Level,Campaign,Ad group,Sitelink text,Final URL,Description,Description 2` (`Sitelink,Add,Create new,Campaign|Ad group,…`)
Upload: + → Select source → Upload a file → file input (`file_upload` tool) → Preview → read Changes/Successful/Errors → Apply.

## Assets without templates
Assets → + Create asset → Callout / Structured snippet / Call. Add to → **Campaign** → tick campaigns → Done. Snippet header language French → header type Services or Destinations, at least 3 values. Call: country Morocco → number → Save (leave bid adjustment empty).

## Assets by direct URL, incl. ad-group level (sitelinks, callouts)
Faster than the + menu, which often fails to open in a narrow pane:
- Sitelink: `aw/adextensions/new?campaignId=<id>&ocid=<acct>&placeholderType=1&assetFieldType=31&legacy=false&authuser=<n>`
- Callout: same with `placeholderType=17` and no `assetFieldType`.

The form opens with "Add to: Campaign" set to that campaign. Steps:
1. `read_page` with `filter: interactive`. The first unnamed button after the help link is the level dropdown; click it, then `find` "Ad group" and click it.
2. In "Select ad groups", type in the search box (for example `AR`) and click the row's checkbox.
3. **Verify with JS before Done.** The checkbox screenshot lags, and a second click un-ticks it:
   ```js
   ([...document.querySelectorAll('[role=dialog],material-dialog')].pop()||document).innerText.replace(/\s+/g,' ').slice(0,300)
   ```
   Expect "1 selected … <ad group name>". Then `find` "Done" and click it.
4. Fill the fields by their `read_page` refs. Check with `[...document.querySelectorAll('input[type=text]')].map(i=>i.value).filter(Boolean).join(' || ')`.
5. `find` "Save" (the first generic "Save"), scroll to it, click. The page returns to the asset report.
6. Read back on `aw/assetreport/associations?campaignId=<id>`: the new rows show "Pending · Under review" with the right level.

What to add, and where:
- **Arabic ad groups need ad-group-level Arabic callouts and sitelinks.** Otherwise the campaign's French ones show on the Arabic ads.
- **A reviews sitelink with the real Google rating** ("Avis Google 4,95/5" · "40 avis de nos voyageurs" → `/reviews`). Use the number from the profile or the site's reviews source; never schema.
- **Check every image shows something the trip really includes.** An AI picture of lantern-lit outdoor hot pools in snow was not what the Moulay Yacoub bath looks like, so it misleads. Prefer the client's own photos.
- **Before adding anything, list what the campaign already has** (associations report). On Client A, everything "missing" had been added two days earlier; Ad preview's "2 of your extensions are not being shown" is normal rotation, not a gap.
- Check every asset claim with the owner ("bookings without prepayment" was confirmed true by the owner before it stayed).

## Budgets: edit one, raise for N days with an automatic revert
1. Campaigns page: list rows as `campaign | budget` with JS first. Two campaigns can share a budget value, and a paused "Campaign #1" (51.66/day) sat between them. `find` "MAD50.00/day" returns refs in row order, so map each ref to a row before clicking.
2. Click the budget cell. A popover opens with the amount field, a monthly cap line and Save. Triple-click the field, type the new amount, Save. Expect the "Your change has been saved" toast.
3. Read every budget back with the row list again.
4. **Temporary raise ("for today and tomorrow"):** tick the campaigns' checkboxes by screen coordinate (a JS click on the checkbox does nothing), then Edit → `find` "Create an automated rule". In the rule:
   - Name: "<campaigns> budget back to <old> (<date>)".
   - Action: Change budgets → Filter by: Avg. Daily → Set new budget → Amount <old>.
   - Frequency: `find` "Once" (the default is Daily) → date → `find` "11:00 PM – 12:00 AM".
   - `find` "Save rule".
5. Read it back at `aw/bulk/rules/management`: "Set campaign budget to MAD <old> · Selected 2 campaigns · One time on <date>".

## Ads table: per-ad numbers and status changes
- Read per ad: status, ad strength, impressions, clicks, CTR, cost, conversions. The default sort is by clicks, so the ads that serve are at the top.
- The table's search box does not filter ads by headline text. Reach a row with JS (`scrollIntoView` on the `.particle-table-row` whose text holds the headline), then take a screenshot.
- Change one ad: click the status dot at the left of its row. A small menu opens with Enable, Pause and Remove, close together. Take a screenshot once it is open and click the item you can read; never click from a remembered offset.
- After the last change, reload the page and scan every row (Show rows 100, scroll `div.main`). Report the enabled ads per ad group: expect 1 to 3.

## Automated rules on selected ads (one-time enable or pause)
Ends a temporary ad change at a set hour. Before any status change, list the rules at `aw/bulk/rules/management` and note which ones touch the same ads (by selection, or by a URL or label filter).
1. Ads table: tick the rows by screen coordinate → Edit → `find` "Create an automated rule". The form shows "Apply to: Selected ads" and "N ads": check N.
2. Name it with the action and the date. Action: Enable ads or Pause ads.
3. Frequency: `find` "Once" (the default is Daily). The date defaults to tomorrow: click the date field, click the day in the calendar, and read the field back. Then open the time dropdown and `find` the slot (for example "10:00 PM – 11:00 PM").
4. Click Preview; it changes nothing. Wait up to 20 s for the dialog. It must list exactly the ads meant, each with "Ad status changed from paused to enabled" (or the reverse). If it lists anything else, Close, fix the selection and return to step 1.
5. Click Save in the preview dialog. The page returns to the Ads table.
6. Read it back at `aw/bulk/rules/management`. The list is virtualised and not sorted by date: scroll, collect every row, and compare the "1 - N of N" count with the count before. Record the 8-digit rule ID. If the rule is missing or its date or hour is wrong, open it with Edit and go back to step 3.

Two rules on the same ads in one evening: give them different hour slots, the enabling rule one hour before the pausing rule, so the ad group is never empty. Check the 3-ad limit for the hour in between.

## Funds runway
On prepaid accounts, ads stop at 0 funds. `aw/billing/summary`: read "Available funds" and the last payment. Runway in days = available funds ÷ the sum of enabled campaigns' daily budgets. When the campaigns spend under their caps, give a second figure at the real daily spend (Client A, 11 Dec 2026: 1,035.92 DH is about 5 days at the 200 DH cap and 8–9 days at the real spend). Tell the owner the date the ads stop whenever a budget changes or the balance banner shows. Adding funds is his call; never enter payment details.

## Appeal and Ad preview
Ads page → hover the "Disapproved" status → Appeal → Dispute decision → All affected ads in specific campaigns → Select eligible campaigns → Select all → Apply selection → tick the confirmation → Submit. Track it in Policy manager → Appeal history.
Ad preview results: "Your ad is showing" = live. "probably shown at times" = live, but not shown in this test. "low Ad Rank" = raise the max CPC limit or improve the ad.
"Your ad's Destination URL isn't working" right after new ads are uploaded usually means the ads are still in review. Check the landing URLs once with an AdsBot user agent (`curl -A "AdsBot-Google (+http://www.google.com/adsbot.html)" -sI <url>`), then recheck the preview after review. On Client A it cleared the same day without any change.

## Ad preview for many queries at once
URL: `aw/diagnostic/AdPreview?ocid=<acct>&authuser=<n>&loc=1009979&lang=fr|ar&device=30001&st=<query>&activeTab=0`. Loop through queries with same-origin iframes, then read `window.__res` in later calls (each JS call has about a 45 s limit):
```js
const qs=[['voyage organisé merzouga','fr'],['مرزوكة','ar']]; window.__res=[]; (async()=>{for(const [q,l] of qs){const f=document.createElement('iframe'); f.style.cssText='width:1400px;height:900px;position:fixed;left:-3000px'; f.src='/aw/diagnostic/AdPreview?ocid=<acct>&authuser=0&loc=1009979&lang='+l+'&device=30001&st='+encodeURIComponent(q)+'&activeTab=0'; document.body.appendChild(f); let t=''; for(let i=0;i<30;i++){await new Promise(r=>setTimeout(r,1000)); try{t=f.contentDocument.body.innerText; if(/Your ad (is|isn)/.test(t)&&/Keyword|matched/.test(t)) break;}catch(e){}} const i=t.indexOf('Your ad'); window.__res.push(q+' :: '+t.slice(i,i+420).replace(/\s+/g,' ')); f.remove();}})(); 'started'
```
For each "isn't showing", read the text after "Reasons" (low Ad Rank, or shown at times).
