# Google Ads MCP

A small MCP server that reads and changes Google Ads accounts without driving the Google Ads website. Python standard library only, no install. Each account uses one of two routes:

| Route | How it reaches the account | State on 17 Dec 2026 |
|---|---|---|
| **Ads script** (`bridge` in the account's config) | A Google Ads Script inside the account runs every hour, writes the account's numbers to a private Google Sheet and applies approved changes from a queue in that sheet. The server only talks to the sheet. Needs no API approval. | Live on the Client A account, hourly. All reports ran on real data (21 of 21 queries), and a budget change was applied, verified and reverted. Other kinds of change have only run on fakes. `tests/test_bridge.py` runs the real script file in Node. |
| **Ads API** (REST v26, no `bridge`) | Direct calls with a developer token and a sign-in. | Built, tested on a fake backend only (`tests/test_core.py`). Blocked for the Client A account: Google refused Explorer access for the Cloud project on 17 Dec 2026, without a reason. |

## Tools
| Tool | What it does |
|---|---|
| `ads_status` | Says which route each account uses, the script's last run, queries Google Ads refused, queued changes; prints missing setup steps |
| `ads_overview` | One row per campaign: status, budget, bidding, impressions, clicks, cost, conversions, impression share lost to budget and to rank |
| `ads_report` | `ads`, `keywords`, `search_terms`, `daily`, `ad_groups`, `negatives`, `assets`, `changes` as compact tables; ids are ready to use in a change |
| `ads_query` | A raw GAQL query when no report fits |
| `ads_brief` | The questions the person who wants ads must answer, their answers, conflicts, the money check and their confirmation. Saved in `~/.config/google-ads-mcp/briefs/` |
| `ads_audit` | Ranked problems over 30 days, each with its fix, and what it could not check |
| `ads_winners` | Per ad group: the winning ad and how sure that is, or that the data is too small; lines to keep, replace and test next |
| `ads_keywords` | Searches to add, negatives already tested, a verdict on keyword ideas |
| `ads_propose` | Previews changes: reads the current values and applies the rules below. Changes nothing. Returns a `change_id` |
| `ads_apply` | Applies a previewed proposal with the owner's words, reads every value back, writes the change log |
| `ads_undo` | Prepares the preview that puts an applied change back |

Changes it can make: pause or enable a campaign, ad group, ad or keyword; daily budget; target CPA; max CPC limit; campaign negative keywords; new campaigns (Search, paused), ad groups, keywords, responsive search ads and sitelinks (also from a `plan.json` in the `google-ads-launch` shape).

## How the script route behaves
- **Reads are a snapshot.** Every answer starts with `data from the Ads script, HH:MM (N min ago)`. The script runs hourly; to refresh now: Google Ads > Tools > Bulk actions > Scripts > "Ads MCP bridge" > Run.
- **A new kind of read answers `PENDING`.** The query was added to the sheet's `standing` list; the script runs it from its next run on. The usual reports and ranges are on the list from setup. Queries keep stable text (relative ranges, `{{TODAY}}` / `{{TODAY-7}}` placeholders) so one stored query serves every day. A query nobody asked for in 7 days stops running.
- **Changes are queued.** `ads_apply` answers `QUEUED` and nothing has changed yet. At its next run the script refuses anything that is not a create or update of an allowed type, anything that removes, a daily budget above the cap written in the script, more than 25 changes to live items, an approval older than 3 hours or a queue row for another account. Then it re-reads every before-value live, sends the whole batch to Google as all-or-nothing, reads the values back and writes the result. Calling `ads_apply` again with the same `change_id` returns that result and writes the change log.
- **No Google dry run.** Ads scripts have none. A script Preview run checks queued changes without applying them and writes the verdict in the queue's `preview` column.
- **The sheet holds the account's numbers and is the path for changes.** Keep it private: shared only with the Google account that owns the script and the service account. Whoever can edit the sheet can queue changes inside the script's limits.

## Rules built into the server
- Two steps always: preview, then apply. A preview is valid 30 minutes; apply stops if a value changed in between.
- Nothing is ever removed. New items start paused unless the change says `ENABLED`.
- At most 25 changes to live items per approval.
- Pausing the ad that serves, or leaving an ad group with no enabled ad, prints STOP in the preview.
- A budget raise shows the last 7 days of spend against the cap and the share of searches lost to budget.
- A negative keyword that would block an active keyword or a search that converted is refused.
- Broad match is refused. Ad text over the length limits, or with a banned claim, is refused.
- **Once only.** A change is marked as sent before it leaves. A lost answer gives `UNKNOWN` and is never sent again; a queue row that appears twice runs once (script version 2).
- **A clear yes only.** `ads_apply` needs a yes or an order (French, English, Arabic, Darija), and every other word must be one it knows as harmless or one the preview shows. Any other word is refused by name ("yes once the photos are changed"), and so is a number that is not a new value of the preview. A yes it does not know is refused too: ask again. It also stops if the brief changed after the preview.
- **Brief gate.** A change that can spend (new campaign, ad group, keyword, ad or sitelink, anything enabled, a higher budget or bid) needs a READY brief: every question answered, no conflict, confirmed by the person within 30 days. Pauses, lower amounts and negatives never need one.
- **Fact check.** A price (with its buyer and currency), a date (with its role), a number, guarantee or superlative that is not in the brief is refused, so is a page on another site or one that redirects there, and so is an ad whose page does not answer or does not show its price and date. A price belongs to its service: the cleaning price on an implant line is refused.
- **Read by eye.** Word lists cannot know every claim. Each ad line with a word the brief does not have is listed as `READ BY EYE` in the preview, for new ads and for old ads being turned on. A person reads those lines; the server does not vouch for them. The preview prints every headline and description of a new ad, and the country and language of a new campaign; both must be in the brief.
- **Completeness.** An ad under 60/100 is refused with the list of what to add. The score is not a forecast.
- **Money limits.** All running campaigns together, with changes still in the queue, are compared with the account cap and the confirmed briefs, at the preview and again at `ads_apply`; script version 2 checks the total a third time just before Google is called. A shared budget counts once. A budget that changed after the preview, or another brief that was lowered, stops the apply. Campaigns are tied to the brief they were started with (`links.json`), so one brief's daily amount and stop rule cover all of them. A campaign without a daily budget (one total amount) prints STOP, and so does starting before the brief's start date. When the campaigns have spent the brief's total, a change that spends prints STOP (spend is read over the last 90 days). A bid limit of 0 is refused, because Google reads it as no limit. An undo that puts spending back needs a brief or an accepted STOP.
- **Winners.** An ad wins only against every fair rival, with a threshold that gets stricter as more ads, lines or words are compared.
- **STOP lines block `ads_apply`** until the owner has read and accepted them (`accept_stop`).
- `max_daily_budget` and `banned` per account in `config.json` add a spend ceiling and banned claims.
- Every applied change is appended to `<log_dir>/YYYY-MM-DD-google-changes.md`.

## What neither route has (use the browser)
Automated rules, prepaid funds and billing, policy appeals, Ad preview and diagnosis, bid strategy switches, callouts, snippets, call and image assets, Keyword Planner.

## Setup, script route (once per account)
1. Google Cloud console, any project: enable the Google Sheets API. IAM > Service accounts > create one (no roles) > Keys > Add key > JSON. Move the file to `~/.config/google-ads-mcp/`, owner-only. Never commit or print it.
2. Create an empty Google Sheet with the Google account that manages the ads. Share it as Editor with the service account's email (it ends in `iam.gserviceaccount.com`).
3. `python3 core.py add-account ALIAS CUSTOMER_ID "NAME" "/path/to/change-log-folder"` if the account is not in the config yet.
4. `python3 core.py bridge-init ALIAS SHEET_URL ~/.config/google-ads-mcp/KEY.json MAX_DAILY_BUDGET` creates the tabs and the list of standing queries.
5. `python3 core.py bridge-script ALIAS` writes the script, with the sheet id, the account id and the budget cap filled in, to `~/.config/google-ads-mcp/ads-script-ALIAS.js`.
6. Google Ads > Tools > Bulk actions > Scripts > + New script: name it "Ads MCP bridge", paste the file, Authorize, Preview, then Run once and set Frequency to Hourly.
7. `python3 core.py status`. A "query refused by Google Ads" line means a query needs fixing in `core.py`; then run step 4 again (it adds the fixed query and retires the old one) and Run the script.

After an update of the server that adds queries: `python3 core.py bridge-refresh ALIAS`, then one run of the script.

Changing `ads_script.js` means running step 5 and pasting again. The cap in the script only changes that way. Version 2 marks a queue row `running` before it calls Google, so an interrupted or second run can never apply a change twice; the server works with version 1 too.

## Setup, API route (once)
1. Google Cloud console: create or pick a project and enable the Google Ads API.
2. On the Google Ads API overview page of that project, open "Upgrade access level" and apply for Explorer. Wait for the answer before building on it: without it every call on a real account fails with `CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION`.
3. Google Auth Platform: External app, published (in "Testing" the sign-in ends after 7 days). Clients → Create client → Desktop app → download the JSON. Keep it outside every repository.
4. `python3 auth.py /path/to/client_secret.json` and sign in with the Google account that manages the ads. The sign-in is saved in `~/.config/google-ads-mcp/credentials.json`, readable by the owner only.
5. `python3 core.py add-account ALIAS CUSTOMER_ID "NAME" "/path/to/change-log-folder"`, then `python3 core.py status`.

Register in Claude Code: `python3 register.py` (adds "google-ads" to `~/.claude.json`, with a backup; loads in the next session).

## Files
`core.py` (reports, changes, API client), `brief.py` (questions and gate), `copycheck.py` (facts, style, score, landing page), `insight.py` (audit, winners, keywords), `words.py` (reading French, Arabic and English text), `bridge.py` (sheet client, service-account signing, queue protocol), `ads_script.js` (the script template), `server.py` (MCP over stdio), `auth.py` (API sign-in), `register.py`, `tests/`. Settings, previews and queued changes live in `~/.config/google-ads-mcp/` (`GADS_MCP_HOME` overrides it).

Tests: `python3 -B tests/test_core.py`, `python3 -B tests/test_brief.py`, `python3 -B tests/test_review.py` (the first reviews), `python3 -B tests/test_second.py` (a later review, with its own true and false ad lines in `held_lines.py`) and `python3 -B tests/test_bridge.py` (the last needs `node` and `openssl`).
