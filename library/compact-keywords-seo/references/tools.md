# Tool stack

Default to the free stack. Prices change, so anything marked **check** needs a look at the vendor's current pricing page before Claude tells the owner a cost or recommends paying.

## Minimum free stack (runs the whole method)

| Job | Tool | Who operates it |
|---|---|---|
| Indexing, queries, positions, request indexing | Google Search Console | The owner (login); Claude analyses exports |
| Second index, free backlink view | Bing Webmaster Tools | The owner; Claude analyses |
| Crawl audit | `scripts/ck_audit.py` (raw HTML) · Screaming Frog free ≤500 URLs (rendered crawl) | Claude runs the script; the owner runs Screaming Frog when needed |
| Keyword decisions | `scripts/ck_keywords.py` + live SERP checks (web search) | Claude |
| GSC opportunities | `scripts/ck_gsc_triage.py` | Claude |
| Sheets | Google Sheets / Excel (CSV assets in the project) | Both |
| Share previews | Meta Sharing Debugger | The owner (Facebook login) or Claude if accessible without login |
| Images | TinyPNG or build-pipeline WebP compression | Claude in the repo, or the owner |
| Local | Google Business Profile | Client or the owner (owner access) |
| Writing help | Claude / ChatGPT for briefs, drafts and "list errors only" checks; a native speaker for FR/ES | Claude drafts, humans approve |
| Video | YouTube Studio, TikTok, Instagram, Descript free tier | The owner or client posts; Claude writes titles and captions |

## Optional paid or limited tools (course defaults)

| Tool | Course use | Cost | When it's worth it |
|---|---|---|---|
| Moz Pro: Keyword Explorer, SERP Analysis, Explore by Site, True Competitor, On-Page Grader, keyword lists, rank tracking | The instructor's whole research workflow | Paid; a free account gives limited queries (**check**); keyword-list add-on heard as ~$25 | For big competitor exports, or once there's retainer income |
| MozBar (extension) | DA/PA on SERPs, on-page fields | Free with account (**check**) | Handy for quick DA reads during SERP checks |
| Ahrefs | Alternative suite; Ahrefs Webmaster Tools is free for verified sites (**check**) | Paid / free AWT | Free AWT for client sites the owner verifies |
| Semrush / Semrush Local | Alternative suite; bulk directory listings | Paid (**check**) | Later |
| Detailed.com extension | Quick on-page check | Free | Free MozBar substitute |
| Grammarly | Error checks (EN) | Free tier | Optional |
| Copyscape | Plagiarism check for submitted or outsourced copy | Paid per search (**check**) | Only with outsourced writers |
| GPTZero / ZeroGPT | AI detection | Free tier | Hints only; unreliable |
| Elementor Pro, Yoast | WordPress building, titles, sitemaps | Yoast free, Elementor Pro paid | WordPress clients only |
| repurpose.io | Cross-posting video | Paid (**check**) | After a video routine proves itself |
| PodMatch / MatchMaker.fm | Podcast bookings | Free tiers (**check**) | the owner's personal brand |
| Source of Sources · Featured.com · Help a B2B Writer · Quoted | Expert quotes | Free / free tier / free / paid | Free ones now |
| Product Hunt · BetaList | Launches | Free (BetaList paid fast-track, **check**) | the owner's tools |
| PRLog | Press releases | Heard as $615 top tier, probably misheard (**check**) | Skip for now |
| Boost Benchmark | Directory list (instructor affiliate) | Heard as $67 (**check**) | Optional; vet first |
| Meetup organiser plans | Event tactic | Paid (**check**) | Low fit |

## Without Moz or Ahrefs: getting SERP data

1. Claude runs web searches for the keyword (with language or market in the query) and records the top domains, whether titles and URLs contain the exact phrase, and the result type.
2. The owner, with MozBar or Detailed.com installed, reads the DA of the top results for shortlisted keywords only (`handoffs.md` H8). About 1 minute per keyword.
3. GSC impressions stand in for volume on sites that already get traffic.

Web-search results are not localised exactly like a traveller's Google. Label SERP reads done this way as `approx` in the notes. For any decision about who the competitors are in one country, read google.com with `gl=<country>&hl=<lang>` in the built-in browser instead, one query per navigation with about 6 s waits (`market-ranking-research.md` §4.4). On the first run, WebSearch showed foreign OTAs while the Moroccan results were Moroccan agencies.
