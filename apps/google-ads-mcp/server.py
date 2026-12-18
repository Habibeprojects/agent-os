#!/usr/bin/env python3
"""Google Ads MCP server over stdio. Stdlib only: python3 server.py"""
import json
import sys
import traceback

import brief
import core
import insight

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INSTRUCTIONS = (
    "Google Ads for the owner's client accounts. Call ads_status first: it says which route each account uses. "
    "BEFORE any new ad, keyword, raise or restart: ads_brief. It holds every question the person must answer (offer, prices, dates, money, customer, proof, page, "
    "who replies). Fill what the site or flyer already says as found, ask the person the rest, show the summary, confirm with their words. ads_propose refuses "
    "spending changes without a READY brief, and refuses copy with any price, date, number or promise that is not in it or not on the landing page. "
    "To improve a live account: ads_audit (ranked problems), ads_winners (which ad and which headlines win, with how sure), ads_keywords (what to add, block, test). "
    "Plain reads: ads_overview and ads_report (compact tables, ids ready for changes). Change with ads_propose (reads current values, returns a preview and a "
    "change_id; nothing changes), show the preview to the owner, then ads_apply with his words; ads_undo prepares the way back. Copy his words as he wrote them: "
    "only a clear yes to this preview passes; a condition or a correction ('yes but 250', 'yes once the photos are changed') is not one: settle it, then ask again. Show him a new ad's headlines and descriptions in full. A READ BY EYE note lists ad lines no rule could prove: show each line to him, "
    "never summarise it away. A preview with a STOP line cannot be applied unless he read it and accepted it. Nothing is ever removed; new items start paused. "
    "Script route (an Ads script inside the account plus a private Google Sheet): reads come from the script's last hourly run and start with a "
    "line saying how old they are; a read that answers PENDING is now on the script's list, so ask again after its next run. ads_apply answers "
    "QUEUED: nothing has changed yet. The script applies the batch at its next run after re-reading every before-value live; call ads_apply again "
    "with the same change_id to read the result and write the change log. Never tell the owner a queued change is applied. "
    + core.NOT_IN_API)
S = {"type": "string"}
ACCOUNT = {"type": "string", "description": "account alias from config; omit for the default"}
RANGE = {"type": "string", "description": "today, yesterday, 7d, 14d, 30d, month, last_month or YYYY-MM-DD..YYYY-MM-DD"}
CAMPAIGN = {"type": "string", "description": "campaign id or part of its name; omit for all"}
TOOLS = [
    {"name": "ads_status", "description": "Check each account's route (API or Ads script), the script's last run, refused queries and queued changes; prints missing setup steps.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ads_overview", "description": "One row per campaign: status, budget, bidding, impressions, clicks, cost, conversions, impression share lost to budget and rank.",
     "inputSchema": {"type": "object", "properties": {"account": ACCOUNT, "range": RANGE}}},
    {"name": "ads_report", "description": "Compact table. kind: ads (per ad, approval, enabled ads per ad group), keywords (quality score), search_terms (flags waste and winners), "
                                          "daily (per day with impression share), ad_groups, negatives, assets (sitelinks, callouts), hours (by 3-hour block, weekday and device, 30 days), changes (change history; range like 7d).",
     "inputSchema": {"type": "object", "required": ["kind"], "properties": {
         "kind": {"type": "string", "enum": list(core.REPORTS)}, "account": ACCOUNT,
         "campaign": {"type": "string", "description": "campaign id or part of its name; omit for all"}, "range": RANGE,
         "limit": {"type": "integer"}, "all": {"type": "boolean", "description": "also rows with 0 impressions"}}}},
    {"name": "ads_query", "description": "Run a raw GAQL query when no report fits. Micros fields come back as money.",
     "inputSchema": {"type": "object", "required": ["gaql"], "properties": {"gaql": S, "account": ACCOUNT, "limit": {"type": "integer"}}}},
    {"name": "ads_brief", "description": (
        "The questions the person who wants ads must answer before any money is spent, and their answers. Without offer: lists the briefs. With offer: returns the next "
        "open questions, conflicts and the money check. answers = what the person said; found = what you read yourself (give source, they confirm it). "
        "Ask the questions in the person's language, 4 at a time. When all are answered show the summary, then confirm = their own words. Keys: " + ", ".join(brief.KEYS)),
     "inputSchema": {"type": "object", "properties": {
         "offer": {"type": "string", "description": "short name, like istanbul-jan-2027"}, "answers": {"type": "object"}, "found": {"type": "object"},
         "source": {"type": "string", "description": "where the found answers come from: page address, flyer, report"},
         "confirm": {"type": "string", "description": "the person's own words after they read the full summary"},
         "all": {"type": "boolean", "description": "show every open question at once"}, "account": ACCOUNT}}},
    {"name": "ads_audit", "description": "Ranked list of what is wrong and what to fix, last 30 days: tracking, settings, refused or starved ads, expired dates, keywords blocked by negatives, "
                                          "waste, quality score, budget or rank limits, assets, auto-apply.",
     "inputSchema": {"type": "object", "properties": {"account": ACCOUNT, "campaign": CAMPAIGN}}},
    {"name": "ads_winners", "description": "Per ad group: which ad wins and how sure that is, or that the data is too small. Then which headline types and lines to keep, replace and test next.",
     "inputSchema": {"type": "object", "properties": {"account": ACCOUNT, "campaign": CAMPAIGN}}},
    {"name": "ads_keywords", "description": "Searches to add as keywords, negatives already tested against active keywords and converting searches, and a verdict on your own keyword ideas.",
     "inputSchema": {"type": "object", "properties": {"account": ACCOUNT, "campaign": CAMPAIGN, "offer": {"type": "string", "description": "brief to judge intent against"},
                                                      "candidates": {"type": "array", "items": S, "description": "keyword ideas to check"}}}},
    {"name": "ads_propose", "description": (
        "Preview changes; nothing is applied. Spending changes need a READY brief (offer). changes is a list of objects with op: "
        "status {type: campaign|ad_group|ad|keyword, id, to: PAUSED|ENABLED} (ad and keyword ids are adgroupid~id from the reports); "
        "budget {campaign, daily}; target_cpa {campaign, value}; max_cpc {campaign, value}; negative {campaign, text, match: PHRASE|EXACT}; "
        "campaign {name, daily, languages: [fr, ar, en], locations: [Google location ids], one of max_cpc | max_conversions: true | target_cpa, end?, suffix?} (new, paused, Search only); "
        "ad_group {campaign, name}; keyword {ad_group, text, match, status?, url?}; "
        "rsa {ad_group, headlines: [text or {text, pin}], descriptions, url, path?, status?}; "
        "sitelink {campaign or ad_group, text, url, d1?, d2?, end?, status?}. ad_group can be an id or new:NAME for a group created earlier in the same list. "
        "Or give plan_path: a plan.json in the google-ads-launch shape (campaigns, ad groups, keywords, ads, sitelinks, negatives)."),
     "inputSchema": {"type": "object", "properties": {"changes": {"type": "array", "items": {"type": "object"}}, "plan_path": S,
                                                      "offer": {"type": "string", "description": "the brief these changes belong to"},
                                                      "account": ACCOUNT, "note": {"type": "string", "description": "why, for the change log"}}}},
    {"name": "ads_apply", "description": "Apply a previewed proposal after the owner approved that preview. Reads every value back and writes the change log. "
                                         "On the script route the first call queues it (QUEUED, not applied); call again with the same change_id for the result.",
     "inputSchema": {"type": "object", "required": ["change_id", "user_approval"], "properties": {
         "change_id": S, "user_approval": {"type": "string", "description": "the owner's own words approving this preview, copied, not paraphrased; a hedge, a question or a number the preview does not show is refused"},
         "accept_stop": {"type": "boolean", "description": "true only when the owner read the STOP lines of this preview and accepted them"}}}},
    {"name": "ads_undo", "description": "Prepare the way back from an applied change: returns a new preview with the old values (new items are paused). Apply it with ads_apply.",
     "inputSchema": {"type": "object", "required": ["change_id"], "properties": {"change_id": S}}},
]


KINDS = {"string": str, "array": list, "object": dict, "boolean": bool, "integer": int}


def check(name, a):
    tool = next((t for t in TOOLS if t["name"] == name), None)
    if not tool:
        raise core.ApiError(f"UNKNOWN_TOOL: {name}")
    if not isinstance(a, dict):
        raise core.ApiError("BAD_ARGUMENT: arguments must be an object")
    props = tool["inputSchema"].get("properties", {})
    allowed = "it takes " + (", ".join(props) or "no arguments")
    unknown = [k for k in a if k not in props]
    if unknown:
        raise core.ApiError(f"BAD_ARGUMENT: {name} does not know {', '.join(map(repr, unknown))}; {allowed}. Nothing was done.")
    lost = [k for k in tool["inputSchema"].get("required", []) if a.get(k) in (None, "")]
    if lost:
        raise core.ApiError(f"BAD_ARGUMENT: {name} needs {', '.join(lost)}; {allowed}. Nothing was done.")
    for k, v in a.items():
        want = props[k].get("type")
        if v is not None and want in KINDS and (not isinstance(v, KINDS[want]) or want == "integer" and isinstance(v, bool)):
            raise core.ApiError(f"BAD_ARGUMENT: {k} must be {want}, not {type(v).__name__}. Nothing was done.")


def run(name, a):
    check(name, a)
    api = core.Api()
    if name == "ads_status":
        return core.status(api)
    if name == "ads_overview":
        return core.overview(api, a.get("account"), a.get("range") or "month")
    if name == "ads_report":
        return core.report(api, a.get("kind"), a.get("account"), a.get("campaign"), a.get("range") or "7d", a.get("limit") or 40, a.get("all"))
    if name == "ads_query":
        return core.query(api, a.get("gaql", ""), a.get("account"), a.get("limit") or 50)
    if name == "ads_propose":
        return core.propose(api, a.get("changes"), a.get("account"), a.get("note") or "", a.get("plan_path"), a.get("offer"))
    if name == "ads_apply":
        return core.apply(api, a.get("change_id"), a.get("user_approval"), a.get("accept_stop") is True)
    if name == "ads_undo":
        return core.undo(api, a.get("change_id"))
    if name == "ads_brief":
        return brief.view(core.HOME, api.account(a.get("account")), a.get("offer"), a.get("answers"), a.get("found"), a.get("source") or "", a.get("confirm") or "", bool(a.get("all")))
    if name == "ads_audit":
        return insight.audit(api, a.get("account"), a.get("campaign"))
    if name == "ads_winners":
        return insight.winners(api, a.get("account"), a.get("campaign"))
    if name == "ads_keywords":
        return insight.keywords(api, a.get("account"), a.get("campaign"), a.get("candidates"), a.get("offer"))
    raise core.ApiError(f"UNKNOWN_TOOL: {name}")


def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        want = (msg.get("params") or {}).get("protocolVersion")
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": want if want in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
            "serverInfo": {"name": "google-ads", "version": "1.0.0"}, "instructions": INSTRUCTIONS}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params") if isinstance(msg.get("params"), dict) else {}
        try:
            text, err = run(p.get("name"), p.get("arguments") or {}), False
        except core.ApiError as e:
            text, err = str(e), True
        except Exception as e:
            traceback.print_exc(file=sys.stderr)
            text, err = f"SERVER_ERROR: {type(e).__name__}: {e}", True
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": text}], "isError": err}}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}


def main():
    sys.stdout.reconfigure(errors="backslashreplace")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            out = handle(json.loads(line))
        except Exception:
            traceback.print_exc(file=sys.stderr)
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "one JSON object per line, please"}}
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
