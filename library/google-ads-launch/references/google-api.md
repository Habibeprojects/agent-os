# The `google-ads` MCP server

the owner's own server, built 17 Dec 2026: source and README in the OS folder `apps/google-ads-mcp` (python3, stdlib only). Each account uses one of two routes: the **script route** (a Google Ads Script inside the account and a private Google Sheet; Client A uses it) or the **API route** (Google Ads API, REST v26; Google refused access for Client A on 17 Dec 2026). Version 1.0 (17 Dec 2026) added the brief, the audit, winners, keywords, undo, new campaigns and the copy checks.

## Contents
- Start
- Script route: how it differs
- Tool for each browser step
- Changes: propose, then apply
- Rules the server enforces
- What has really run
- What stays in the browser
- Access it needs
- Google's official server

## Start
Call `ads_status`. "account … OK" → use the tools below. Anything else → it prints the setup steps the owner must do himself; use the browser path (`references/ui-recipes.md`) until then.

## Script route: how it differs
- Reads are a snapshot from the script's last hourly run; the first line of every answer says its age. To refresh now: Google Ads > Tools > Bulk actions > Scripts > "Ads MCP bridge" > Run > "Run without preview" (about 20 seconds). Say the age when you report numbers.
- `PENDING`: that read is new and is now on the script's list. Run the script or wait for the next hour, then ask again. The usual reports for 7 days (overview also for the month, search terms also for 30 days, daily also for 14) are always there.
- `ads_apply` answers `QUEUED`: nothing has changed yet. After the next run, call `ads_apply` again with the same `change_id`: it returns the result and writes the change log. Never tell the owner a queued change is applied. `WAITING` → not run yet. `NOT APPLIED` → read the reason, go back to `ads_propose`.
- Urgent change (stop spending now): apply, press Run on the script, then collect the result; or pause it in the browser.
- An approved change expires if no run picks it up within 3 hours. The script itself refuses removals and a daily budget above its cap (Client A: 400 DH, the owner's choice on 17 Dec 2026; raising it means pasting the script again).

## Tool for each browser step
| Job | Tool call |
|---|---|
| The interview and the money check (`references/brief.md`) | `ads_brief` |
| Account audit, ranked | `ads_audit` |
| Which ad wins, lines to keep or replace | `ads_winners` |
| Searches to add or block, verdict on ideas | `ads_keywords` (`candidates`, `offer`) |
| By 3-hour block, weekday and device | `ads_report` kind `hours` |
| Account check, weekly check steps 1 to 3, impression share diagnostic | `ads_overview` (range `month`, `7d`, `yesterday`…) |
| Spend and impression share per day ("budget raised, no more results" steps 1, 2, 4) | `ads_report` kind `daily`, with the campaign |
| Per-ad status, approval, strength, impressions; enabled ads per ad group | `ads_report` kind `ads` |
| Keywords with Quality Score | `ads_report` kind `keywords` |
| Search-terms review (W = 3+ clicks and 0 conversions, + = converted, not a keyword) | `ads_report` kind `search_terms` |
| Existing negatives, sitelinks and callouts, change history | `ads_report` kinds `negatives`, `assets`, `changes` |
| Anything else that is a read | `ads_query` with GAQL |
| Bulk build (ad groups, keywords, ads, sitelinks, negatives) | `ads_propose` with `plan_path` (the same `plan.json` as `scripts/build_bulk.py`); no CSV, no upload |

Report rows carry ids ready for a change: campaigns and ad groups by id, ads and keywords as `adgroupid~id`.

## Changes: propose, then apply
1. `ads_propose` with the changes (its description lists every `op`) and `offer`, the brief they belong to. It reads the current values, runs Google's dry run (API route only) and returns the preview table with a `change_id`. Nothing has changed.
2. Show the owner that table (`references/change-workflow.md` still decides what needs his yes). If the preview prints STOP or REFUSED, go back and change the proposal. If it prints READ BY EYE, show him those ad lines word for word and replace any he cannot confirm. For a new ad, show him the HEADLINES and DESCRIPTIONS lines in full.
3. `ads_apply` with the `change_id` and his words. It applies (script route: queues, then call it again after the run), reads every value back, reports verified or failed per line, and appends the change log file of the account. Do not write that log by hand.
4. To go back: `ads_undo` with the same `change_id` returns a new preview with the old values; new items are paused. More than 25 lines come back in parts: apply, then call `ads_undo` again with the same id. Negatives, sitelinks and new campaigns are listed as "by hand".
A preview is valid 30 minutes. If a value changed in between, apply stops: propose again. `UNKNOWN` means the change was sent once and the answer was lost. The server never sends it again: look in the account before proposing anything. `BRIEF_CHANGED` means the brief was edited after the preview: propose again. Pass his words exactly. A condition, a correction or an unknown word ("yes once the photos are changed", "ok but 250") is refused: settle it, then ask for a plain yes.

## Rules the server enforces
- Never removes; new items start paused; at most 25 changes to live items per approval.
- **Brief:** every change that can spend needs a READY brief. A budget above the brief's daily amount is refused, and so is a page on another site than the brief's. The brief is read again at apply.
- **Facts:** an ad or sitelink with a price, date, number, guarantee or "best" that is not in the brief is refused, and so is one whose page does not answer or does not show that price or date.
- **Quality:** an ad under 60/100 is refused with the list of what to fix.
- **STOP** (apply is blocked until the owner accepts that line): a pause that hits the serving ad or leaves a group without ads; enabling something with refused, outdated or wrong ads, or a keyword a negative blocks; all running campaigns together above the account limit or the confirmed briefs; the campaigns of one brief together above its daily amount or past its total; a start before the brief's start date; a campaign with no daily budget; a country or language the brief does not name; an undo that puts spending back without a brief; an ad whose text or page nobody could read; a target above what a lead is worth; a plan with refused lines.
- A negative that blocks an active keyword or a converting search is refused; campaign, ad-group and shared-list negatives are all read. Other spellings are printed, not blocked.
- A bid limit of 0 (Google reads it as no limit) is refused. A change that is safe (pause, lower, negative) is never held back by a missing brief on another line.
- Broad match, over-length text and banned claims are refused. A performance pause prints the minimum clicks, or HOLD.

Still the agent's job: the funds runway (Billing), the automated-rules timeline, the quality of the angle, whether a translated line reads well, and every NOT CHECKED line.

## What has really run
- Real Client A account, 17 Dec 2026: all the reads of the first version, and one budget change (applied, read back, reverted).
- Fake backend only: status, bid, keyword, negative, ad, sitelink, ad group, new campaign and undo. Check the first real one of each in Google Ads. The first new campaign: one test campaign, left paused, every setting compared by eye.

## What stays in the browser
Automated rules, prepaid funds and billing, policy appeals ("Dispute decision"), Ad preview and diagnosis, a bid strategy switch, callouts, snippets, call and image assets, editing an existing sitelink or promotion, Keyword Planner (the API allows it from Basic access only).

## Access it needs
- Script route (use this for a new client account): no API approval. A service account key, one private Sheet shared with it, and the script pasted and authorized in the client's Google Ads. Steps: the app's `README.md`, "Setup, script route". Key downloads and the Authorize click go through the owner's Chrome (passkey). The Authorize popup may end on a Google Drive error page: the grant usually went through, so check that the yellow "Authorize" bar is gone.
- API route: a Google Cloud project with the Google Ads API enabled, and Explorer access for real accounts (2,880 operations a day; applied for on the project's Google Ads API overview page). Google often refuses it without a reason; get it before building on it. Developer tokens ended on 9 September 2026.
- An OAuth "Desktop app" client and one sign-in by the owner (`auth.py`). He creates the client and signs in himself; the files stay outside every repository.
- Checked on 17 Dec 2026 against Google's pages (release notes, access levels, REST auth). The v26 REST reference pages could not be opened that day, so the request shapes follow the REST guide and earlier versions.

## Google's official server
`github.com/googleads/google-ads-mcp` (checked 17 Dec 2026, version 0.0.7) reads through GAQL and manages assets, labels and negative keywords. It cannot pause, enable or change campaigns, ad groups, ads, budgets or bids, and cannot link assets. Not installed; the server above covers its reads.
