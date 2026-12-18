# Hand-offs: what Claude does, what the owner does, and how to ask

The skill's working agreement: **Claude does everything it can reach, prepares everything else so the owner only has to click, paste or film, and keeps a clear list of what is waiting on him.**

## Contents
1. Division of work
2. How to write an action card
3. Asking well: batching and timing
4. Card catalogue H1–H12 (ready-made steps)

---

## 1. Division of work

**Claude can do directly:**
- Read public pages, run `ck_audit.py`, check sitemaps and robots.txt.
- Read SERPs through web search (approximate, not localised), research directories, platforms and competitors.
- In the built-in browser, when the owner is signed in there: read local Google results (`gl=`/`hl=`), Keyword Planner and Search Console (queries, pages, indexing). Search Console may open under `/u/1/` or `/u/2/`; if it says "no access", card H1 becomes "sign in to the owner account in the browser pane", not an export. See `market-ranking-research.md`.
- Analyse CSV exports the owner provides (GSC, Bing, Screaming Frog, Moz).
- Build and score the keyword sheet, plan the site layout, write briefs, titles, meta descriptions and page copy drafts.
- Draft hub pages, schema, captions and video descriptions, directory submissions, expert-quote answers, client messages (Darija / French / English), proposals and reports.
- Edit a local code repo (React/Vite, Next.js) on a branch: routes, components, meta tags, sitemap, prerender config, redirects, image names and alt text. Run builds and local checks.

**Only the owner (or the client) can do:**

| Needs | Why Claude can't |
|---|---|
| Logins and verification: Search Console, Bing, GBP, Meta Debugger, Moz, OTA and directory accounts | Claude never enters passwords, creates accounts or completes CAPTCHAs |
| Exports from logged-in tools | Needs his session |
| Request indexing, GBP edits, directory and platform submissions | Account actions and form submissions |
| Publishing or deploying to a live client site, merging to production | Irreversible and client-facing: needs his explicit yes each time |
| Real-world facts: prices, inclusions, pickup, licences, verified ratings, photos, footage | Inventing them would be fabrication |
| Client approval of titles, prices and claims | The client owns the business |
| Native-speaker check of FR/ES copy | Quality and trust |
| Sending messages: clients, journalists, podcast hosts, directory owners | Outward-facing communication |
| Filming and posting videos; paying for tools | Physical and financial actions |
| Installing desktop software (Screaming Frog) | His machine, his choice |

When unsure whether an action is outward-facing or irreversible, treat it as the owner's and ask.

## 2. How to write an action card

Append cards to `<project>/ACTIONS-FOR-OWNER.md` and show open cards in the chat reply. The format is strict: always use these fields in this order.

```markdown
### A3 · Export Search Console queries · OPEN · blocking: keyword research step 1

**Why:** shows which searches already bring impressions, the fastest wins (positions 6–25).

**Do this (≈5 min):**
1. Open https://search.google.com/search-console and pick the property `example-tours.com`.
2. Left menu: Performance → Search results. Date: Last 12 months (tick Clicks, Impressions, CTR, Position).
3. Top right: Export → Download CSV. Unzip it.
4. Put `Queries.csv` and `Pages.csv` in `$HOME/Documents/seo-work/example-tours.com/inputs/gsc/` (the Documents folder in the owner's user folder).

**Send back:** "done" (Claude reads the folder).

**While you do this, Claude will:** run the site audit and draft the hub page structure.
```

Rules that make cards useful:
- **One outcome per card**, with numbered steps that name the exact menu, button or URL, and a time estimate.
- **"Send back"** names exactly what Claude needs: a file dropped in `inputs/`, a yes/no, a URL, or a pasted value. Never a password; if a step needs one, the owner types it himself in his own browser.
- **Blocking label:** which step waits on this card, or "not blocking".
- **"While you do this"** shows the work continues, so the request doesn't stall the project.
- Use **drafts, not instructions**, wherever possible. For "Submit to 15 directories", attach a filled `directory-log.csv` with ready text. For "Send client the facts form", attach the message in the client's language.
- Mark cards `DONE` or `SKIPPED (reason)` and move them to the done log. Keep `project.json` `open_actions` current (`ck_init.py <domain>` recounts).

## 3. Asking well

- Inspect first: check the repo, the live site and the `inputs/` folder before asking for anything they already contain.
- On a new project, ask **one batch** of the blocking essentials (usually H1/H2 access or exports, H4 client facts, and the repo path or CMS access). Everything else waits until the step that needs it.
- **Show at most 5 open cards at a time**, ordered by how much work each unlocks.
- Never stop the whole job for a non-blocking card. Mark the gap (`[NEEDS the owner: A4]`) and continue.
- At the end of each work session, finish the reply with an **"Open actions for you"** list: card id, title, time estimate, blocking or not.

## 4. Card catalogue (adapt names, paths and property to the project)

### H1 · Connect Search Console and Bing (≈15–30 min, blocking: baseline)
1. https://search.google.com/search-console → Add property → **Domain** → enter the domain → copy the TXT record.
2. Add the TXT record at the DNS provider (Vercel: Project → Settings → Domains, or the registrar's DNS page) → back in GSC click Verify. It can take a few minutes.
3. Sitemaps (left menu) → submit `sitemap.xml` (Claude tells you the exact URL).
4. https://www.bing.com/webmasters → sign in → **Import from Google Search Console** → allow → select the site.
5. If the site belongs to a client: the client adds the owner as a user (GSC → Settings → Users and permissions → Add user → Full).
**Send back:** "verified" plus the sitemap URL(s) shown as Success.

### H2 · Export Search Console data (≈5 min, blocking: baseline and keyword research)
Use the card in section 2. Also save the export from the first time as the dated **baseline** (`inputs/gsc/baseline-YYYY-MM-DD/`) before any site changes.

### H3 · Request indexing for new or changed URLs (≈1 min per URL, not blocking)
1. GSC top bar → paste the URL → Enter.
2. "URL is not on Google" or changed → **Request indexing** → wait for the confirmation.
**Send back:** "requested" (Claude updates `site-layout.csv` `indexing_requested`).

### H4 · Get the client's facts and photos (≈2 min to send; client replies later; blocking: page copy)
1. Claude prepares `client-facts-form.md` for the specific tours, in the client's language (Darija / French / English).
2. The owner sends it on WhatsApp or email and collects the answers.
3. Photos go into `inputs/photos/<tour-slug>/`, with a yes from the client that they may be used online.
**Send back:** the answers pasted in chat, or saved to `inputs/client/`.

### H5 · Native check of French / Spanish copy (≈10 min per page, blocking: publishing that language)
1. Open the draft Claude names (`briefs/...fr.md`).
2. Fix anything a native traveller wouldn't say (a native-speaker friend, the client, or a paid proofreader).
**Send back:** "approved" or the corrected text.

### H6 · Review and publish (≈10 min per batch, blocking: launch)
- **Repo sites:** Claude works on a branch and runs the build → the owner opens the preview deployment (e.g. the Vercel preview URL) → checks pages on mobile → merges or deploys. Claude never pushes to production without an explicit yes for that batch.
- **CMS sites (WordPress, Wix...):** Claude supplies copy-paste blocks per field (slug, title, meta, H1, sections, alt text, file names) → the owner pastes and publishes.
**Send back:** "live" plus the URLs.

### H7 · Google Business Profile updates (≈15 min, not blocking)
1. Owner account → Google Maps or Search "your business name" → Edit profile.
2. Paste Claude's drafts: description (keyword-led and natural, never stuffed into the business name), services or products with names and descriptions, opening hours, website link to the hub page where relevant.
3. Add real photos. Check that NAP matches the website exactly.
**Send back:** "updated" plus anything GBP refused.

### H8 · Read authority scores for shortlisted keywords (≈1 min per keyword, not blocking)
1. Install MozBar (free Moz account) or the Detailed.com extension in Chrome.
2. Google each keyword Claude lists (in an incognito window, set to the target language).
3. Note the DA of results 1–5 in `keywords.csv` `top_da`.
**Send back:** "filled".

### H9 · Film and post short videos (≈30–60 min per batch, not blocking)
1. Claude provides `video-seo.csv` rows: keyword-first title, caption, hashtags, shot list.
2. The owner or the client films real footage (or sends existing client-owned clips).
3. Post on YouTube Shorts / Reels / TikTok with the exact title and caption.
**Send back:** the video URLs.

### H10 · Directory and platform submissions (≈5 min each, not blocking)
1. Claude provides `directory-log.csv` with directory URL, submission name, tagline, description and the URL to point to.
2. The owner creates or uses the business account (the client's email where the client should own the listing), pastes the text, submits and confirms by email.
3. Passwords go in a password manager, never in the sheet.
**Send back:** the status column filled (submitted date, listing URL).

### H11 · Send outward messages (≈2 min each, not blocking)
Expert-quote answers, podcast pitches, client proposals, follow-ups. Claude drafts them; the owner edits and sends from his own accounts.
**Send back:** "sent" (and any replies, pasted in chat).

### H12 · Optional crawl with Screaming Frog (≈15 min, when the audit flags JS rendering)
1. Download from the official site (screamingfrog.co.uk) and install.
2. Configuration → Spider → Rendering → **Text Only** → crawl the domain → Internal tab, filter HTML → Export.
3. Change Rendering to **JavaScript** → crawl again → Export.
4. Save both CSVs in `inputs/crawl/`.
**Send back:** "done" (Claude compares word counts and links between the two crawls).
