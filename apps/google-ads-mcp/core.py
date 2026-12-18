#!/usr/bin/env python3
"""Google Ads MCP core: REST client, compact reports, two-step changes with a change log. Stdlib only."""
import datetime as dt
import http.client as http_client
import json
import math
import os
import pathlib
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import brief
import copycheck
import words
from bridge import QUEUE_HOURS, RUN_HINT, ApiError, Bridge, Pending, hm, resolve_dates

HOME = pathlib.Path(os.environ.get("GADS_MCP_HOME") or "~/.config/google-ads-mcp").expanduser()
TOKEN_URL = "https://oauth2.googleapis.com/token"
RANGES = {"today": "TODAY", "yesterday": "YESTERDAY", "7d": "LAST_7_DAYS", "14d": "LAST_14_DAYS",
          "30d": "LAST_30_DAYS", "month": "THIS_MONTH", "last_month": "LAST_MONTH"}
LIMITS = {"headline": 30, "description": 90, "path": 15, "sitelink": 25, "sitelink_desc": 35}
MAX_UPDATES = 25
MAX_CREATES = 400
PROPOSAL_MINUTES = 30
M = "metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions"
NOT_IN_API = ("Not in the API or the script (use the browser): automated rules, prepaid funds and billing, policy appeals, "
              "Ad preview, Keyword Planner (needs Basic access).")
SETUP = """Setup steps (the owner does 1 to 4 himself, once):
1. Google Cloud console: create or pick a project, then enable the Google Ads API
   (https://console.cloud.google.com/flows/enableapi?apiid=googleads.googleapis.com).
2. On https://console.cloud.google.com/google/ads-apis/overview open "Upgrade access level" and apply for Explorer
   (real accounts, 2,880 operations a day).
3. Google Auth Platform: set the app up as External and publish it (in "Testing" the sign-in ends after 7 days),
   then Clients > Create client > Desktop app > download the JSON file. Keep it outside every repository.
4. In a terminal: python3 "{here}/auth.py" /path/to/client_secret.json  and sign in with the Google account
   that manages the ads.
5. Add the account: python3 "{here}/core.py" add-account ALIAS CUSTOMER_ID "NAME" "/path/to/change-log-folder"
"""


def load_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def config():
    cfg = load_json(HOME / "config.json", {}) or {}
    cfg.setdefault("api_version", "v26")
    cfg.setdefault("accounts", {})
    return cfg


def http(method, url, headers, body=None, timeout=90):
    data = None
    if body is not None:
        if headers.get("Content-Type") == "application/x-www-form-urlencoded":
            data = urllib.parse.urlencode(body).encode()
        else:
            data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except urllib.error.URLError as e:
        raise ApiError(f"NETWORK: {e.reason}")
    except (OSError, http_client.HTTPException) as e:
        raise ApiError(f"NETWORK: {type(e).__name__}: {e}")


def fetch_page(method, url, headers, body=None, timeout=25):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=method, headers=headers), timeout=timeout) as r:
            return r.status, r.read(6_000_000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url


def compact_error(status, txt):
    try:
        e = json.loads(txt)
    except ValueError:
        return f"HTTP {status}: {txt[:300]}"
    if isinstance(e, list):
        e = e[0] if e else {}
    err = e.get("error", {}) if isinstance(e, dict) else {}
    parts = [f"HTTP {status} {err.get('status', '')}: {str(err.get('message', ''))[:240]}"]
    for d in err.get("details", []):
        for x in d.get("errors", []):
            code = ", ".join(f"{k}={v}" for k, v in (x.get("errorCode") or {}).items())
            loc = ".".join(str(p.get("fieldName", "")) for p in (x.get("location") or {}).get("fieldPathElements", []))
            parts.append(f"- {code}: {str(x.get('message', ''))[:240]}" + (f" @ {loc}" if loc else ""))
        if d.get("requestId"):
            parts.append(f"request-id {d['requestId']}")
    return "\n".join(parts)


class Api:
    def __init__(self, cfg=None, creds=None, transport=None):
        self.cfg = cfg if cfg is not None else config()
        self.creds = creds if creds is not None else load_json(HOME / "credentials.json")
        self.transport = transport or http
        self.page_transport = transport or fetch_page
        self._tok = (None, 0)
        self._bridges = {}
        self.calls = 0

    def bridge(self, acct):
        if not acct.get("bridge"):
            return None
        if acct["alias"] not in self._bridges:
            self._bridges[acct["alias"]] = Bridge(acct, self.transport)
        return self._bridges[acct["alias"]]

    def stamp(self, acct):
        b = self.bridge(acct)
        return b.stamp() + "\n" if b else ""

    def prefetch(self, acct, queries):
        b = self.bridge(acct)
        if b and b.register(queries):
            raise Pending("PENDING: the Ads script has not run these queries yet. They are now on its list and run every hour. "
                          f"To get them now: {RUN_HINT}. Then ask again.")

    def account(self, alias=None):
        accts = self.cfg.get("accounts", {})
        if not accts:
            raise ApiError("NO_ACCOUNT: no account in config.json. Run ads_status for the setup steps.")
        alias = alias or self.cfg.get("default") or (next(iter(accts)) if len(accts) == 1 else None)
        if alias not in accts:
            raise ApiError(f"UNKNOWN_ACCOUNT: give account as one of: {', '.join(accts)}")
        a = dict(accts[alias])
        a["alias"] = alias
        a["customer_id"] = re.sub(r"\D", "", str(a.get("customer_id", "")))
        if len(a["customer_id"]) != 10:
            raise ApiError(f"BAD_ACCOUNT: customer_id of '{alias}' must have 10 digits")
        return a

    def token(self):
        if not self.creds:
            raise ApiError("NOT_SIGNED_IN: no credentials.json yet. Run ads_status for the setup steps.")
        if self._tok[0] and time.time() < self._tok[1] - 60:
            return self._tok[0]
        st, txt = self.transport("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, {
            "client_id": self.creds.get("client_id", ""), "client_secret": self.creds.get("client_secret", ""),
            "refresh_token": self.creds.get("refresh_token", ""), "grant_type": "refresh_token"})
        try:
            j = json.loads(txt)
        except ValueError:
            j = {}
        if st != 200 or "access_token" not in j:
            if j.get("error") == "invalid_grant":
                raise ApiError("SIGN_IN_EXPIRED: Google refused the saved sign-in. The owner runs auth.py again.")
            raise ApiError(f"SIGN_IN_FAILED: HTTP {st} {j.get('error', '')} {str(j.get('error_description', ''))[:120]}")
        self._tok = (j["access_token"], time.time() + int(j.get("expires_in", 3000)))
        return self._tok[0]

    def call(self, method, path, acct=None, body=None):
        headers = {"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json"}
        if acct and acct.get("login_customer_id"):
            headers["login-customer-id"] = re.sub(r"\D", "", str(acct["login_customer_id"]))
        if self.creds.get("developer_token"):
            headers["developer-token"] = self.creds["developer_token"]
        self.calls += 1
        st, txt = self.transport(method, f"https://googleads.googleapis.com/{self.cfg['api_version']}/{path}", headers, body)
        if st != 200:
            raise ApiError(compact_error(st, txt))
        return json.loads(txt) if txt.strip() else {}

    def search(self, acct, query):
        b = self.bridge(acct)
        if b:
            self.calls += 1
            return b.search(query)
        query = resolve_dates(query)
        out = self.call("POST", f"customers/{acct['customer_id']}/googleAds:searchStream", acct, {"query": query})
        chunks = out if isinstance(out, list) else [out]
        rows = []
        for c in chunks:
            if isinstance(c, dict) and c.get("error"):
                raise ApiError(compact_error(200, json.dumps(c)))
            rows.extend(c.get("results", []))
        return rows

    def mutate(self, acct, ops, validate_only):
        if self.bridge(acct):
            raise ApiError("BRIDGE: on the script route changes go through the queue, not a direct call")
        return self.call("POST", f"customers/{acct['customer_id']}/googleAds:mutate", acct,
                         {"mutateOperations": ops, "validateOnly": bool(validate_only)})

    def list_customers(self):
        return [r.split("/")[-1] for r in self.call("GET", "customers:listAccessibleCustomers").get("resourceNames", [])]


def camel(s):
    p = s.split("_")
    return p[0] + "".join(w[:1].upper() + w[1:] for w in p[1:])


def g(row, path, default=None):
    cur = row
    for seg in path.split("."):
        if not isinstance(cur, dict):
            return default
        cur = cur.get(camel(seg))
        if cur is None:
            return default
    return cur


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def dh(micros):
    return "-" if micros in (None, "") else f"{num(micros) / 1e6:.2f}"


def pct(x):
    if x is None:
        return "-"
    x = num(x)
    return "<10%" if abs(x - 0.0999) < 1e-6 else f"{x * 100:.1f}%"


def gq(s):
    return str(s).replace("\\", "\\\\").replace("'", "\\'")


def iid(x):
    s = re.sub(r"[\s-]", "", str(x))
    if not s.isdigit():
        raise ApiError(f"BAD_ID: '{x}' is not a numeric id")
    return int(s)


def pair(x):
    parts = str(x).split("~")
    if len(parts) != 2:
        raise ApiError(f"BAD_ID: '{x}' must be adgroupid~id, as the reports print it")
    return iid(parts[0]), iid(parts[1])


def tsv(headers, rows):
    return "\n".join("\t".join(str(c) for c in r) for r in [headers] + rows)


def date_clause(rng):
    rng = (rng or "7d").strip().lower()
    if rng in RANGES:
        return f"segments.date DURING {RANGES[rng]}"
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})", rng)
    if m:
        return f"segments.date BETWEEN '{m[1]}' AND '{m[2]}'"
    raise ApiError("BAD_RANGE: use today, yesterday, 7d, 14d, 30d, month, last_month or YYYY-MM-DD..YYYY-MM-DD")


ALIVE = "campaign.status != 'REMOVED'"
W = {
    "camp": "SELECT campaign.id, campaign.name, campaign.status, campaign.campaign_budget, campaign_budget.amount_micros, campaign.bidding_strategy_type, "
            "campaign.target_cpa.target_cpa_micros, campaign.maximize_conversions.target_cpa_micros, campaign.target_spend.cpc_bid_ceiling_micros "
            f"FROM campaign WHERE {ALIVE}",
    "group": f"SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group.status FROM ad_group WHERE ad_group.status != 'REMOVED' AND {ALIVE}",
    "ad": "SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group_ad.ad.id, ad_group_ad.status FROM ad_group_ad "
          f"WHERE ad_group_ad.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE}",
    "kw": "SELECT campaign.id, ad_group.id, ad_group.name, ad_group.status, ad_group_criterion.criterion_id, ad_group_criterion.keyword.text, "
          "ad_group_criterion.keyword.match_type, ad_group_criterion.status FROM ad_group_criterion WHERE ad_group_criterion.type = 'KEYWORD' "
          f"AND ad_group_criterion.negative = FALSE AND ad_group_criterion.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE}",
    "kw30": f"SELECT ad_group.id, ad_group_criterion.criterion_id, {M} FROM keyword_view WHERE {ALIVE} AND segments.date DURING LAST_30_DAYS",
    "neg": "SELECT campaign.id, campaign.name, campaign_criterion.keyword.text, campaign_criterion.keyword.match_type FROM campaign_criterion "
           f"WHERE campaign_criterion.type = 'KEYWORD' AND campaign_criterion.negative = TRUE AND campaign_criterion.status != 'REMOVED' AND {ALIVE}",
    "terms30": "SELECT campaign.id, search_term_view.search_term, metrics.conversions, metrics.clicks FROM search_term_view "
               f"WHERE {ALIVE} AND segments.date DURING LAST_30_DAYS AND metrics.clicks > 0",
    "day7": "SELECT campaign.id, segments.date, metrics.cost_micros, metrics.search_budget_lost_impression_share FROM campaign "
            f"WHERE {ALIVE} AND segments.date DURING LAST_7_DAYS",
    "day30": "SELECT campaign.id, segments.date, metrics.cost_micros, metrics.conversions FROM campaign "
             f"WHERE {ALIVE} AND segments.date BETWEEN '{{{{TODAY-90}}}}' AND '{{{{TODAY}}}}'",
    "ad14": "SELECT ad_group.id, ad_group.name, ad_group_ad.ad.id, ad_group_ad.status, metrics.impressions, metrics.clicks FROM ad_group_ad "
            f"WHERE ad_group_ad.status != 'REMOVED' AND {ALIVE} AND segments.date DURING LAST_14_DAYS",
    "text": "SELECT campaign.id, campaign.name, campaign.status, ad_group.id, ad_group.name, ad_group.status, ad_group_ad.ad.id, ad_group_ad.status, ad_group_ad.ad_strength, "
            "ad_group_ad.policy_summary.approval_status, ad_group_ad.policy_summary.policy_topic_entries, ad_group_ad.ad.final_urls, "
            "ad_group_ad.ad.responsive_search_ad.headlines, ad_group_ad.ad.responsive_search_ad.descriptions FROM ad_group_ad "
            f"WHERE ad_group_ad.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE}",
    "neg_ag": "SELECT campaign.id, ad_group.id, ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type FROM ad_group_criterion "
              f"WHERE ad_group_criterion.type = 'KEYWORD' AND ad_group_criterion.negative = TRUE AND ad_group_criterion.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE}",
    "neg_shared": "SELECT shared_set.id, shared_set.name, shared_set.type, shared_criterion.keyword.text, shared_criterion.keyword.match_type FROM shared_criterion "
                  "WHERE shared_criterion.type = 'KEYWORD' AND shared_set.status = 'ENABLED'",
    "neg_links": f"SELECT campaign.id, shared_set.id, shared_set.name FROM campaign_shared_set WHERE campaign_shared_set.status = 'ENABLED' AND {ALIVE}",
}
NEG = ("neg", "neg_ag", "neg_shared", "neg_links")


class Negatives:
    def __init__(self, rows):
        kw = lambda r, path: (g(r, path + ".keyword.text", ""), g(r, path + ".keyword.match_type", "PHRASE"))
        self.camp, self.groups, self.everywhere, lists = {}, {}, [], {}
        for r in rows("neg"):
            self.camp.setdefault(str(g(r, "campaign.id")), []).append((*kw(r, "campaign_criterion"), "campaign"))
        for r in rows("neg_ag"):
            self.groups.setdefault(str(g(r, "ad_group.id")), []).append((*kw(r, "ad_group_criterion"), "ad group"))
        for r in rows("neg_shared"):
            row = (*kw(r, "shared_criterion"), f"list {g(r, 'shared_set.name')}")
            if g(r, "shared_set.type") == "ACCOUNT_LEVEL_NEGATIVE_KEYWORDS":
                self.everywhere.append(row)
            else:
                lists.setdefault(str(g(r, "shared_set.id")), []).append(row)
        for r in rows("neg_links"):
            self.camp.setdefault(str(g(r, "campaign.id")), []).extend(lists.get(str(g(r, "shared_set.id")), []))

    def for_group(self, camp, group=None):
        return self.camp.get(str(camp), []) + self.everywhere + (self.groups.get(str(group), []) if group else [])


def negatives(rows):
    return Negatives(rows)


EQ = {"camp": "campaign.id", "group": "ad_group.id", "ad": "ad_group_ad.ad.id", "crit": "ad_group_criterion.criterion_id"}


def only(rows, campaign):
    if campaign in (None, ""):
        return rows
    s = re.sub(r"[\s-]", "", str(campaign))
    if s.isdigit():
        return [r for r in rows if str(g(r, "campaign.id")) == str(int(s))]
    low = str(campaign).strip().lower()
    return [r for r in rows if low in str(g(r, "campaign.name", "")).lower()]


def mcols(r):
    i, c, cost, conv = (num(g(r, "metrics.impressions")), num(g(r, "metrics.clicks")),
                        num(g(r, "metrics.cost_micros")) / 1e6, num(g(r, "metrics.conversions")))
    return [int(i), int(c), f"{c / i * 100:.1f}%" if i else "-", f"{cost:.2f}", f"{conv:g}", f"{cost / conv:.2f}" if conv else "-"]


MH = ["impr", "clicks", "ctr", "cost", "conv", "cost/conv"]


def bid_label(r):
    t = g(r, "campaign.bidding_strategy_type", "")
    if t == "TARGET_CPA":
        return f"tCPA {dh(g(r, 'campaign.target_cpa.target_cpa_micros'))}"
    if t == "MAXIMIZE_CONVERSIONS":
        v = g(r, "campaign.maximize_conversions.target_cpa_micros")
        return "MaxConv" + (f" tCPA {dh(v)}" if num(v) else "")
    if t == "TARGET_SPEND":
        v = g(r, "campaign.target_spend.cpc_bid_ceiling_micros")
        return "MaxClicks" + (f" cap {dh(v)}" if num(v) else "")
    return t.title().replace("_", "")


def overview(api, alias=None, rng="month"):
    acct = api.account(alias)
    rows = api.search(acct, f"SELECT campaign.id, campaign.name, campaign.status, campaign.primary_status, "
                            f"campaign.advertising_channel_type, campaign.bidding_strategy_type, campaign_budget.amount_micros, "
                            f"campaign.target_cpa.target_cpa_micros, campaign.maximize_conversions.target_cpa_micros, "
                            f"campaign.target_spend.cpc_bid_ceiling_micros, {M}, metrics.search_impression_share, "
                            f"metrics.search_budget_lost_impression_share, metrics.search_rank_lost_impression_share "
                            f"FROM campaign WHERE campaign.status != 'REMOVED' AND {date_clause(rng)}")
    rows.sort(key=lambda r: (g(r, "campaign.status") != "ENABLED", -num(g(r, "metrics.cost_micros"))))
    out, tot, live_budget = [], {"impressions": 0, "clicks": 0, "costMicros": 0, "conversions": 0}, 0.0
    for r in rows:
        on = g(r, "campaign.status") == "ENABLED"
        st = g(r, "campaign.primary_status", "ENABLED") if on else "PAUSED"
        if on:
            live_budget += num(g(r, "campaign_budget.amount_micros")) / 1e6
        for k in tot:
            tot[k] += num((r.get("metrics") or {}).get(k))
        out.append([g(r, "campaign.id"), g(r, "campaign.name"), st, g(r, "campaign.advertising_channel_type", "").title(),
                    dh(g(r, "campaign_budget.amount_micros")), bid_label(r)] + mcols(r) +
                   [pct(g(r, "metrics.search_impression_share")), pct(g(r, "metrics.search_budget_lost_impression_share")),
                    pct(g(r, "metrics.search_rank_lost_impression_share"))])
    enabled = sum(1 for r in rows if g(r, "campaign.status") == "ENABLED")
    head = f"{acct.get('name', acct['alias'])} (…{acct['customer_id'][-4:]}), {rng}: {enabled} of {len(rows)} campaigns enabled, enabled budgets {live_budget:.2f}/day"
    table = tsv(["id", "campaign", "status", "type", "budget/day", "bid"] + MH + ["IS", "lost_budget", "lost_rank"], out)
    total = "TOTAL\t" + "\t".join(str(x) for x in mcols({"metrics": tot}))
    return f"{api.stamp(acct)}{head}\n{table}\n{total}"


def r_ads(api, acct, campaign, rng, limit, show_all):
    rows = only(api.search(acct, f"SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group.status, ad_group_ad.ad.id, ad_group_ad.status, "
                                 f"ad_group_ad.ad_strength, ad_group_ad.policy_summary.approval_status, ad_group_ad.policy_summary.policy_topic_entries, "
                                 f"ad_group_ad.ad.final_urls, ad_group_ad.ad.responsive_search_ad.headlines, {M} FROM ad_group_ad "
                                 f"WHERE ad_group_ad.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE} AND {date_clause(rng)}"), campaign)
    rows.sort(key=lambda r: -num(g(r, "metrics.impressions")))
    enabled, out, hidden = {}, [], 0
    for r in rows:
        agn = f"{g(r, 'campaign.name')} > {g(r, 'ad_group.name')}"
        on = g(r, "ad_group_ad.status") == "ENABLED"
        if on:
            enabled[agn] = enabled.get(agn, 0) + 1
        if not show_all and not on and not num(g(r, "metrics.impressions")):
            hidden += 1
            continue
        hs = g(r, "ad_group_ad.ad.responsive_search_ad.headlines", []) or []
        h1 = next((h.get("text", "") for h in hs if h.get("pinnedField") == "HEADLINE_1"), None)
        label = ("pin: " + h1) if h1 else (hs[0].get("text", "") if hs else "")
        url = (g(r, "ad_group_ad.ad.final_urls", []) or [""])[0]
        qs = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
        tag = (qs.get("utm_content") or qs.get("date") or [""])[0]
        appr = g(r, "ad_group_ad.policy_summary.approval_status", "-")
        if appr not in ("APPROVED", "-"):
            topics = sorted({t.get("topic", "") for t in g(r, "ad_group_ad.policy_summary.policy_topic_entries", []) or []})
            appr += " (" + ", ".join(topics) + ")" if topics else ""
        out.append([f"{g(r, 'ad_group.id')}~{g(r, 'ad_group_ad.ad.id')}", agn, g(r, "ad_group_ad.status"), appr,
                    g(r, "ad_group_ad.ad_strength", "-"), label[:34], tag] + mcols(r))
    foot = "enabled ads per ad group: " + ("; ".join(f"{k}: {v}" for k, v in sorted(enabled.items())) or "none")
    if hidden:
        foot += f"\nhidden: {hidden} paused ads with 0 impressions (all=true shows them)"
    return tsv(["id", "ad group", "status", "approval", "strength", "headline", "tag"] + MH, out[:limit]) + "\n" + foot


def kw_fmt(text, match):
    return f"[{text}]" if match == "EXACT" else f'"{text}"' if match == "PHRASE" else text


def r_keywords(api, acct, campaign, rng, limit, show_all):
    rows = only(api.search(acct, f"SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group_criterion.criterion_id, ad_group_criterion.keyword.text, "
                                 f"ad_group_criterion.keyword.match_type, ad_group_criterion.status, ad_group_criterion.quality_info.quality_score, {M} "
                                 f"FROM keyword_view WHERE ad_group_criterion.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE} AND {date_clause(rng)}"), campaign)
    rows.sort(key=lambda r: -num(g(r, "metrics.cost_micros")))
    out, hidden = [], 0
    for r in rows:
        if not show_all and not num(g(r, "metrics.impressions")):
            hidden += 1
            continue
        out.append([f"{g(r, 'ad_group.id')}~{g(r, 'ad_group_criterion.criterion_id')}", g(r, "ad_group.name"),
                    kw_fmt(g(r, "ad_group_criterion.keyword.text", ""), g(r, "ad_group_criterion.keyword.match_type")),
                    g(r, "ad_group_criterion.status"), g(r, "ad_group_criterion.quality_info.quality_score", "-")] + mcols(r))
    foot = f"\nhidden: {hidden} keywords with 0 impressions (all=true shows them)" if hidden else ""
    return tsv(["id", "ad group", "keyword", "status", "QS"] + MH, out[:limit]) + foot


def r_search_terms(api, acct, campaign, rng, limit, show_all):
    rows = only(api.search(acct, f"SELECT campaign.id, campaign.name, ad_group.name, search_term_view.search_term, search_term_view.status, {M} "
                                 f"FROM search_term_view WHERE {ALIVE} AND {date_clause(rng)}"), campaign)
    rows.sort(key=lambda r: -num(g(r, "metrics.cost_micros")))
    out = []
    for r in rows:
        clicks, conv, st = num(g(r, "metrics.clicks")), num(g(r, "metrics.conversions")), g(r, "search_term_view.status", "")
        flag = "+" if conv > 0 and st == "NONE" else "W" if clicks >= 3 and conv == 0 else ""
        out.append([flag, g(r, "search_term_view.search_term"), g(r, "ad_group.name"), st.lower()] + mcols(r))
    foot = (f"{len(rows)} terms, {min(limit, len(rows))} shown by cost. W = 3+ clicks and 0 conversions: read the intent before any negative. "
            "+ = converted and not a keyword yet.")
    return tsv(["flag", "search term", "ad group", "state"] + MH, out[:limit]) + "\n" + foot


def r_daily(api, acct, campaign, rng, limit, show_all):
    rows = only(api.search(acct, f"SELECT segments.date, campaign.id, campaign.name, {M}, metrics.search_impression_share, metrics.search_budget_lost_impression_share, "
                                 f"metrics.search_rank_lost_impression_share FROM campaign WHERE {ALIVE} AND {date_clause(rng)}"), campaign)
    rows.sort(key=lambda r: (g(r, "segments.date", ""), g(r, "campaign.name", "")))
    out = [[g(r, "segments.date"), g(r, "campaign.name")] + mcols(r) +
           [pct(g(r, "metrics.search_impression_share")), pct(g(r, "metrics.search_budget_lost_impression_share")),
            pct(g(r, "metrics.search_rank_lost_impression_share"))] for r in rows]
    return tsv(["date", "campaign"] + MH + ["IS", "lost_budget", "lost_rank"], out[-limit:])


def r_ad_groups(api, acct, campaign, rng, limit, show_all):
    rows = only(api.search(acct, f"SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group.status, {M} FROM ad_group "
                                 f"WHERE ad_group.status != 'REMOVED' AND {ALIVE} AND {date_clause(rng)}"), campaign)
    rows.sort(key=lambda r: -num(g(r, "metrics.cost_micros")))
    return tsv(["id", "campaign", "ad group", "status"] + MH,
               [[g(r, "ad_group.id"), g(r, "campaign.name"), g(r, "ad_group.name"), g(r, "ad_group.status")] + mcols(r) for r in rows][:limit])


def r_negatives(api, acct, campaign, rng, limit, show_all):
    rows = only(api.search(acct, W["neg"]), campaign)
    by = {}
    for r in rows:
        by.setdefault(g(r, "campaign.name"), []).append(kw_fmt(g(r, "campaign_criterion.keyword.text", ""), g(r, "campaign_criterion.keyword.match_type")))
    return "\n".join(f"{c} ({len(v)}): " + ", ".join(sorted(v)) for c, v in sorted(by.items())) or "no campaign negative keywords"


def r_assets(api, acct, campaign, rng, limit, show_all):
    fields = ("asset.id, asset.type, asset.name, asset.final_urls, asset.sitelink_asset.link_text, asset.sitelink_asset.description1, "
              "asset.sitelink_asset.description2, asset.sitelink_asset.end_date, asset.callout_asset.callout_text")
    out = []
    levels = [(level, res, f"SELECT campaign.id, campaign.name, campaign.status, {where}{res}.field_type, {res}.status, {fields} FROM {res} WHERE {res}.status != 'REMOVED' AND {ALIVE}")
              for level, res, where in (("campaign", "campaign_asset", ""), ("ad group", "ad_group_asset", "ad_group.name, "))]
    api.prefetch(acct, [q for _, _, q in levels])
    for level, res, q in levels:
        for r in only(api.search(acct, q), campaign):
            text = g(r, "asset.sitelink_asset.link_text") or g(r, "asset.callout_asset.callout_text") or g(r, "asset.name") or ""
            d = " / ".join(x for x in (g(r, "asset.sitelink_asset.description1"), g(r, "asset.sitelink_asset.description2")) if x)
            owner = g(r, "campaign.name", "") + (f" > {g(r, 'ad_group.name')}" if level == "ad group" else "")
            out.append([g(r, "asset.id"), level, owner, g(r, f"{res}.field_type", "").lower(), g(r, f"{res}.status"),
                        text, d, g(r, "asset.sitelink_asset.end_date", "")])
    out.sort(key=lambda x: (x[3], x[2]))
    return tsv(["asset id", "level", "where", "kind", "status", "text", "lines", "ends"], out[:limit])


def r_changes(api, acct, campaign, rng, limit, show_all):
    m = re.fullmatch(r"(\d+)d", (rng or "7d").strip().lower())
    days = min(int(m[1]) if m else 7, 29)
    rows = api.search(acct, f"SELECT change_event.change_date_time, change_event.user_email, change_event.client_type, "
                            f"change_event.change_resource_type, change_event.resource_change_operation, change_event.changed_fields, campaign.name "
                            f"FROM change_event WHERE change_event.change_date_time >= '{{{{TODAY-{days}}}}}' AND change_event.change_date_time <= '{{{{TODAY}}}} 23:59:59' "
                            f"ORDER BY change_event.change_date_time DESC LIMIT 300")[:min(max(limit, 1), 300)]
    out = [[str(g(r, "change_event.change_date_time", ""))[:16], str(g(r, "change_event.user_email", "")).split("@")[0],
            g(r, "change_event.client_type", "").lower(), g(r, "change_event.change_resource_type", "").lower(),
            g(r, "change_event.resource_change_operation", "").lower(), str(g(r, "change_event.changed_fields", ""))[:70],
            g(r, "campaign.name", "")] for r in rows]
    return (tsv(["when", "who", "via", "what", "action", "fields", "campaign"], out) +
            "\nGoogle publishes this history late, sometimes by hours: a recent change missing here may still have happened. Check the value itself.")


def r_hours(api, acct, campaign, rng, limit, show_all):
    import insight
    return insight.hours(api, acct, campaign)


REPORTS = {"ads": r_ads, "hours": r_hours, "keywords": r_keywords, "search_terms": r_search_terms, "daily": r_daily, "ad_groups": r_ad_groups,
           "negatives": r_negatives, "assets": r_assets, "changes": r_changes}


def report(api, kind, alias=None, campaign=None, rng="7d", limit=40, show_all=False):
    if kind not in REPORTS:
        raise ApiError("BAD_KIND: kind is one of " + ", ".join(REPORTS))
    acct = api.account(alias)
    return api.stamp(acct) + REPORTS[kind](api, acct, campaign, rng, int(limit or 40), bool(show_all))


def query(api, gaql, alias=None, limit=50):
    m = re.match(r"\s*SELECT\s+(.*?)\s+FROM\s", gaql, flags=re.I | re.S)
    if not m:
        raise ApiError("BAD_QUERY: a GAQL query starts with SELECT fields FROM resource")
    fields = [f.strip() for f in m[1].split(",")]
    acct = api.account(alias)
    rows = api.search(acct, gaql)
    out = [[dh(g(r, f)) if f.endswith("_micros") else json.dumps(v, ensure_ascii=False) if isinstance(v := g(r, f, ""), (list, dict)) else v
            for f in fields] for r in rows[:int(limit or 50)]]
    more = f"\n({len(rows) - len(out)} more rows; raise limit)" if len(rows) > len(out) else ""
    return api.stamp(acct) + tsv([f.split(".", 1)[-1] if f.count(".") else f for f in fields], out) + more


def ad_len(t):
    t = re.sub(r"\{COUNTDOWN\([^}]*\)\}", "x" * 8, t, flags=re.I)
    t = re.sub(r"\{LOCATION\([^)]*\):([^}]*)\}", r"\1", t, flags=re.I)
    t = re.sub(r"\{KeyWord:([^}]*)\}", r"\1", t, flags=re.I)
    return len(t)


class Refuse(ApiError):
    pass


class Ctx:
    def __init__(self, api, acct, offer=None, undo=False):
        self.api, self.acct, self.cid = api, acct, acct["customer_id"]
        self.cache, self.temp, self.new_groups, self.new_camps = {}, 0, {}, {}
        self.offer, self.undo, self._brief, self.gaps, self.pages, self._negs = offer, undo, None, [], {}, None
        self.eye, self.told = [], set()
        self.seen_ads, self.seen_fields, self.paused_kws = set(), set(), set()
        self.no_brief, self.dead_camps, self.dead_groups, self.plan_negs, self.plan_kws = "", set(), set(), {}, {}

    def brief(self):
        if self._brief is None and not self.no_brief:
            try:
                self._brief = brief.need(HOME, self.acct, self.offer)
            except ApiError as e:
                if not self.undo:
                    raise
                self.no_brief = str(e)
        return self._brief

    def optional(self, name):
        try:
            return self.q(W[name])
        except Pending:
            raise
        except ApiError as e:
            self.cache[W[name]] = []
            self.gaps.append(f"NOT CHECKED, {name}: {str(e).splitlines()[0][:160]}")
            return []

    def q(self, query):
        if query not in self.cache:
            self.cache[query] = self.api.search(self.acct, query)
        return self.cache[query]

    def one(self, query, what):
        rows = self.q(query)
        if not rows:
            raise ApiError(f"NOT_FOUND: {what}")
        return rows[0]

    def temp_rn(self, coll):
        self.temp -= 1
        return f"customers/{self.cid}/{coll}/{self.temp}"

    def rows(self, name, **eq):
        return [r for r in self.q(W[name]) if all(str(g(r, EQ[k])) == str(v) for k, v in eq.items())]

    def find(self, name, what, **eq):
        rows = self.rows(name, **eq)
        if not rows:
            raise ApiError(f"NOT_FOUND: {what}")
        return rows[0]

    def negatives(self, camp_id, group=None):
        if self._negs is None:
            self._negs = Negatives(lambda name: self.q(W[name]) if name == "neg" else self.optional(name))
        return self._negs.for_group(camp_id, group) + self.plan_negs.get(str(camp_id), [])

    def group(self, ref):
        if str(ref).startswith("new:"):
            name = str(ref)[4:]
            if name in self.dead_groups:
                raise Refuse(f"its ad group '{name}' is refused above")
            if name not in self.new_groups:
                raise ApiError(f"NOT_FOUND: no new ad group named '{name}' earlier in this proposal")
            return dict(self.new_groups[name], new=True)
        i = iid(ref)
        r = self.find("group", f"ad group {i}", group=i)
        return {"rn": f"customers/{self.cid}/adGroups/{i}", "id": i, "camp_id": int(g(r, "campaign.id")),
                "label": f"{g(r, 'campaign.name')} > {g(r, 'ad_group.name')}", "new": False}

    def campaign(self, ref):
        name = str(ref)[4:] if str(ref).startswith("new:") else str(ref)
        if name in self.new_camps:
            return self.new_camps[name], name, "PAUSED"
        if name in self.dead_camps:
            raise Refuse(f"its campaign '{name}' is refused above")
        if str(ref).startswith("new:"):
            raise Refuse(f"no new campaign named '{name}' earlier in this proposal")
        rows = only(self.q(W["camp"]), ref)
        if not rows:
            raise ApiError(f"NOT_FOUND: campaign {ref}")
        exact = [r for r in rows if str(g(r, "campaign.name", "")).lower() == str(ref).strip().lower()]
        if len(rows) > 1 and len(exact) != 1:
            raise ApiError(f"AMBIGUOUS: '{ref}' fits {len(rows)} campaigns: " + "; ".join(f"{g(r, 'campaign.id')} {g(r, 'campaign.name')}" for r in rows[:6]) + ". Give the id.")
        r = (exact or rows)[0]
        return int(g(r, "campaign.id")), g(r, "campaign.name"), g(r, "campaign.status")


def item(what, field, before, after, ops=None, check=None, flags=None, notes=None, refused=None, **extra):
    d = {"what": what, "field": field, "before": before, "after": after, "ops": ops or [], "check": check,
         "flags": flags or [], "notes": notes or [], "refused": refused}
    d.update(extra)
    return d


def pause_notes(c, r, ag, kw, to):
    m = c.rows("kw30", group=ag, crit=kw)
    if not m:
        return ["30d: no clicks"]
    x = mcols(m[0])
    notes = [f"30d: {x[1]} clicks, {x[4]} conv, {x[3]} cost"]
    if to != "PAUSED":
        return notes
    if num(g(m[0], "metrics.conversions")) > 0:
        return notes + ["This keyword brought leads: pausing it loses them."]
    mine = {str(g(k, "ad_group.id")) for k in c.rows("kw", camp=g(r, "campaign.id"))}
    peers = [k for k in c.rows("kw30") if str(g(k, "ad_group.id")) in mine]
    clicks, conv = (sum(num(g(k, f"metrics.{f}")) for k in peers) for f in ("clicks", "conversions"))
    if conv < 5 or not clicks:
        return notes + [f"HOLD unless the intent is wrong: the campaign has {conv:g} conversions, too few to judge a keyword."]
    need = math.ceil(math.log(0.05) / math.log(1 - min(conv / clicks, 0.99)))
    return notes + [f"Past the {need} clicks where bad luck is under 5%." if x[1] >= need else f"HOLD unless the intent is wrong: {x[1]} clicks prove nothing, {need} are needed here."]


def go_live(c, typ, ref):
    b, out = c.brief(), []
    if typ == "keyword":
        ag, kw = pair(ref)
        r = c.find("kw", f"keyword {ref}", group=ag, crit=kw)
        t = g(r, "ad_group_criterion.keyword.text", "")
        block = [kw_fmt(n, m) for n, m, _ in c.negatives(g(r, "campaign.id"), ag) if words.neg_blocks(n, m, t)]
        return [f"STOP: keyword {t!r} cannot show, the negative {', '.join(block[:3])} blocks it."] if block else []
    ads = c.optional("text")
    on = lambda r, p: g(r, p) == "ENABLED"
    if typ == "ad":
        ag, ad = pair(ref)
        ads = [r for r in ads if str(g(r, "ad_group.id")) == str(ag) and str(g(r, "ad_group_ad.ad.id")) == str(ad)]
    elif typ == "ad_group":
        ads = [r for r in ads if str(g(r, "ad_group.id")) == str(iid(ref)) and on(r, "ad_group_ad.status")]
    else:
        ads = [r for r in ads if str(g(r, "campaign.id")) == str(iid(ref)) and on(r, "ad_group_ad.status") and on(r, "ad_group.status")]
    if not ads:
        return [f"STOP: {typ.replace('_', ' ')} {ref} has no enabled ad that could show."]
    for r in ads:
        rsa = "ad_group_ad.ad.responsive_search_ad."
        lines = [x.get("text", "") for k in ("headlines", "descriptions") for x in g(r, rsa + k, []) or []]
        bad, eye = copycheck.facts(lines, b) if b and lines else ([], [])
        new = [t for t in lines if t not in c.told]
        c.told |= set(new)
        c.eye += [f"ad {g(r, 'ad_group_ad.ad.id')} text: " + " | ".join(new)] if new else []
        c.eye += [f"ad {g(r, 'ad_group_ad.ad.id')}: {n}" for n in eye if n.startswith("READ BY EYE")]
        if not lines:
            bad.append("its text cannot be read here (not a search ad), so nobody checked it: open it in Google Ads")
        url = (g(r, "ad_group_ad.ad.final_urls", []) or [""])[0]
        if not url:
            bad.append("no landing page to check")
        else:
            bad += copycheck.right_page(url, b)[0] if b else []
            wrong, unread = copycheck.page(c.api.page_transport, url, lines, c.pages)
            bad += wrong + [n for n in unread if "NOT CHECKED" in n]
        if g(r, "ad_group_ad.policy_summary.approval_status") == "DISAPPROVED":
            bad.append("Google refused this ad")
        if bad:
            out.append(f"STOP: ad {g(r, 'ad_group.id')}~{g(r, 'ad_group_ad.ad.id')} would go live with {len(bad)} problem(s): " + " | ".join(bad[:3]))
    if len(out) > 8:
        out = out[:8] + [f"STOP: {len(out) - 8} more ads have problems of the same kind."]
    return out


def blocked_by(c, camp, group, text):
    return [kw_fmt(t, m) for t, m, _ in c.negatives(camp, group) if words.neg_blocks(t, m, text)]


def c_status(c, ch):
    typ, to = ch.get("type"), str(ch.get("to", "")).upper()
    if to not in ("PAUSED", "ENABLED"):
        raise ApiError("REFUSED: status can be PAUSED or ENABLED only. This server never removes anything.")
    extra = {}
    if typ == "campaign":
        i = iid(ch["id"])
        q, path, key, rn = (f"SELECT campaign.id, campaign.name, campaign.status FROM campaign WHERE campaign.id = {i}",
                            "campaign.status", "campaignOperation", f"customers/{c.cid}/campaigns/{i}")
        r = c.find("camp", f"campaign {i}", camp=i)
        what = f'Campaign "{g(r, "campaign.name")}"'
    elif typ == "ad_group":
        i = iid(ch["id"])
        q, path, key, rn = (f"SELECT campaign.name, ad_group.id, ad_group.name, ad_group.status FROM ad_group WHERE ad_group.id = {i}",
                            "ad_group.status", "adGroupOperation", f"customers/{c.cid}/adGroups/{i}")
        r = c.find("group", f"ad group {i}", group=i)
        what = f'Ad group "{g(r, "campaign.name")} > {g(r, "ad_group.name")}"'
    elif typ == "ad":
        ag, ad = pair(ch["id"])
        q, path, key, rn = (f"SELECT campaign.name, ad_group.name, ad_group_ad.ad.id, ad_group_ad.status FROM ad_group_ad "
                            f"WHERE ad_group.id = {ag} AND ad_group_ad.ad.id = {ad}", "ad_group_ad.status", "adGroupAdOperation",
                            f"customers/{c.cid}/adGroupAds/{ag}~{ad}")
        r = c.find("ad", f"ad {ag}~{ad}", group=ag, ad=ad)
        what = f'Ad {ad} in "{g(r, "ad_group.name")}"'
        extra = {"ad": [ag, ad]}
    elif typ == "keyword":
        ag, kw = pair(ch["id"])
        q, path, key, rn = (f"SELECT ad_group.name, ad_group_criterion.criterion_id, ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type, "
                            f"ad_group_criterion.status FROM ad_group_criterion WHERE ad_group.id = {ag} AND ad_group_criterion.criterion_id = {kw}",
                            "ad_group_criterion.status", "adGroupCriterionOperation", f"customers/{c.cid}/adGroupCriteria/{ag}~{kw}")
        r = c.find("kw", f"keyword {ag}~{kw}", group=ag, crit=kw)
        what = f'Keyword {kw_fmt(g(r, "ad_group_criterion.keyword.text", ""), g(r, "ad_group_criterion.keyword.match_type"))} in "{g(r, "ad_group.name")}"'
        extra = {"notes": pause_notes(c, r, ag, kw, to)}
    else:
        raise ApiError("BAD_CHANGE: status type is campaign, ad_group, ad or keyword")
    before = g(r, path)
    if before == to:
        return item(what, "status", before, to, refused="already " + to.lower(), **extra)
    flags = ["SPENDS MONEY"] if to == "ENABLED" else []
    extra["camp"] = str(g(r, "campaign.id"))
    if to == "ENABLED":
        c.eye, c.told = [], set()
        extra["stops"] = go_live(c, typ, ch["id"])
        extra["notes"] = extra.get("notes", []) + c.eye
        if typ == "keyword":
            c.plan_kws.setdefault(extra["camp"], []).append(g(r, "ad_group_criterion.keyword.text", ""))
    elif typ == "keyword":
        c.paused_kws.add((str(g(r, "ad_group.id")), str(g(r, "ad_group_criterion.criterion_id"))))
    op = {key: {"update": {"resourceName": rn, "status": to}, "updateMask": "status"}}
    return item(what, "status", before, to, [op], {"query": q, "path": path, "expect": to}, flags, **extra)


def c_budget(c, ch):
    i = iid(ch["campaign"])
    new = finite(ch, "daily")
    if new <= 0:
        raise ApiError("REFUSED: a daily budget must be above 0. To stop a campaign, pause it.")
    q = (f"SELECT campaign.id, campaign.name, campaign.campaign_budget, campaign_budget.amount_micros FROM campaign WHERE campaign.id = {i}")
    r = c.find("camp", f"campaign {i}", camp=i)
    old = num(g(r, "campaign_budget.amount_micros")) / 1e6
    what = f'Campaign "{g(r, "campaign.name")}"'
    cap = c.acct.get("max_daily_budget")
    if cap and new > float(cap) and new > old:
        return item(what, "daily budget", f"{old:.2f}", f"{new:.2f}", refused=f"above this account's max_daily_budget ({cap}) in config.json")
    if abs(old - new) < 0.005:
        return item(what, "daily budget", f"{old:.2f}", f"{new:.2f}", refused="already that amount")
    b = c.brief() if new > old else None
    agreed = brief.val(b, "daily_budget") if b else None
    over = f"the brief '{b['offer']}' allows {agreed:g} per day" if agreed and new > agreed else ""
    if over and not c.undo:
        return item(what, "daily budget", f"{old:.2f}", f"{new:.2f}", refused=over + ". Change the brief with the person first")
    days = c.rows("day7", camp=i)
    notes, flags = [], []
    if days:
        costs = [num(g(d, "metrics.cost_micros")) / 1e6 for d in days]
        lost = [num(g(d, "metrics.search_budget_lost_impression_share")) for d in days if g(d, "metrics.search_budget_lost_impression_share") is not None]
        avg_lost = sum(lost) / len(lost) if lost else None
        notes.append(f"last 7d: spent {sum(costs) / len(costs):.2f}/day on average, highest day {max(costs):.2f}, cap {old:.2f}; "
                     f"lost to budget {pct(avg_lost)}")
        if new > old and avg_lost is not None and avg_lost < 0.05:
            notes.append("The budget is not the limit (under 5% of searches lost to budget): a raise will not add results.")
    else:
        notes.append("no spend in the last 7 days")
    if new > old:
        flags.append("SPENDS MONEY")
        notes.append("Funds runway is not in the API: read Billing before a raise. A temporary raise needs its revert planned now.")
        if old and (new - old) / old > 0.25:
            notes.append(f"Step is {(new - old) / old * 100:.0f}% (the rule is about 20% at a time, 3 to 5 days apart).")
    mates = [g(x, "campaign.name") for x in c.q(W["camp"]) if g(x, "campaign.campaign_budget") == g(r, "campaign.campaign_budget") and str(g(x, "campaign.id")) != str(i)]
    if mates:
        notes.append("SHARED BUDGET: this also changes " + ", ".join(f'"{m}"' for m in mates))
    micros = str(int(round(new * 100)) * 10000)
    op = {"campaignBudgetOperation": {"update": {"resourceName": g(r, "campaign.campaign_budget"), "amountMicros": micros}, "updateMask": "amount_micros"}}
    return item(what, "daily budget", f"{old:.2f}", f"{new:.2f}", [op],
                {"query": q, "path": "campaign_budget.amount_micros", "expect": micros, "before_raw": str(g(r, "campaign_budget.amount_micros"))}, flags, notes,
                camp=str(i), stops=["STOP: " + over] if over else [])


def c_bid(c, ch):
    i = iid(ch["campaign"])
    new = finite(ch, "value")
    q = (f"SELECT campaign.id, campaign.name, campaign.bidding_strategy_type, campaign.target_cpa.target_cpa_micros, "
         f"campaign.maximize_conversions.target_cpa_micros, campaign.target_spend.cpc_bid_ceiling_micros FROM campaign WHERE campaign.id = {i}")
    if not new > 0:
        raise ApiError(f"REFUSED: {ch['op']} must be above 0. Zero means no limit at all, so it would spend more, not less.")
    r = c.find("camp", f"campaign {i}", camp=i)
    strat, what = g(r, "campaign.bidding_strategy_type", ""), f'Campaign "{g(r, "campaign.name")}"'
    table = {("target_cpa", "TARGET_CPA"): ("campaign.target_cpa.target_cpa_micros", "targetCpa", "targetCpaMicros", "target CPA"),
             ("target_cpa", "MAXIMIZE_CONVERSIONS"): ("campaign.maximize_conversions.target_cpa_micros", "maximizeConversions", "targetCpaMicros", "target CPA"),
             ("max_cpc", "TARGET_SPEND"): ("campaign.target_spend.cpc_bid_ceiling_micros", "targetSpend", "cpcBidCeilingMicros", "max CPC limit")}
    if (ch["op"], strat) not in table:
        raise ApiError(f"REFUSED: {ch['op']} does not fit this campaign's bidding ({strat}). A bid strategy switch stays in the browser.")
    path, outer, inner, field = table[(ch["op"], strat)]
    old = num(g(r, path)) / 1e6
    if abs(old - new) < 0.005:
        return item(what, field, f"{old:.2f}", f"{new:.2f}", refused="already that value")
    micros = str(int(round(new * 100)) * 10000)
    up = old > 0 and new > old
    notes = ["Restarts learning. Wait 1 to 2 weeks before the next bid change."]
    if old and abs(new - old) / old > 0.15:
        notes.append(f"Step is {abs(new - old) / old * 100:.0f}% (the rule is 10 to 15% at a time).")
    stops = []
    if not old:
        notes.append("It had no limit before, so this one holds the cost down.")
    top = brief.max_lead_cost(b) if up and (b := c.brief()) else None
    if top and ch["op"] == "max_cpc" and new > top:
        stops.append(f"STOP: LOSES MONEY: one click could cost {new:g} and a whole lead is worth at most {top:.0f} (from the brief).")
    if top and ch["op"] == "target_cpa" and new > top:
        stops.append(f"STOP: LOSES MONEY: a lead is worth at most {top:.0f} (profit x buyers, from the brief). A target of {new:g} pays more than it earns.")
    mask = path.split(".", 1)[1]
    op = {"campaignOperation": {"update": {"resourceName": f"customers/{c.cid}/campaigns/{i}", outer: {inner: micros}}, "updateMask": mask}}
    return item(what, field, f"{old:.2f}", f"{new:.2f}", [op], {"query": q, "path": path, "expect": micros, "before_raw": str(g(r, path, "0"))},
                ["SPENDS MONEY"] if up else [], notes, camp=str(i), stops=stops)


def match_of(ch, allowed=("EXACT", "PHRASE")):
    m = str(ch.get("match", "PHRASE")).upper()
    if m not in allowed:
        raise ApiError(f"REFUSED: match type {m}. Use {' or '.join(allowed)}; broad match stays off.")
    return m


def plain_text(ch, key):
    if not isinstance(ch[key], str):
        raise ApiError(f"BAD_CHANGE: {key} must be text, got {ch[key]!r}")
    return ch[key].strip()


def finite(ch, key):
    n = float(ch[key])
    if isinstance(ch[key], bool) or not math.isfinite(n):
        raise ApiError(f"BAD_CHANGE: {key} must be a plain number, got {ch[key]!r}")
    return round(n, 2)


def c_negative(c, ch):
    i, name, _ = c.campaign(ch["campaign"])
    text, match = plain_text(ch, "text"), match_of(ch)
    what, shown = f'Campaign "{name}"', kw_fmt(text, match)
    wrong = words.bad_negative(text)
    if wrong:
        return item(what, "negative keyword", "-", shown, refused=wrong)
    if any(words.tokens(t) == words.tokens(text) and m == match for t, m, _ in c.negatives(i)):
        return item(what, "negative keyword", "-", shown, refused="already a negative there")
    kws = [g(r, "ad_group_criterion.keyword.text", "") for r in c.rows("kw", camp=i)
           if g(r, "ad_group_criterion.status") == "ENABLED" and g(r, "ad_group.status") == "ENABLED"
           and (str(g(r, "ad_group.id")), str(g(r, "ad_group_criterion.criterion_id"))) not in c.paused_kws]
    kws += c.plan_kws.get(str(i), [])
    hit = sorted({k for k in kws if words.neg_blocks(text, match, k)})
    if hit:
        return item(what, "negative keyword", "-", shown, refused="it would block active keywords: " + ", ".join(hit[:5]))
    terms = c.rows("terms30", camp=i)
    term = lambda t: g(t, "search_term_view.search_term", "")
    conv = sorted({term(t) for t in terms if num(g(t, "metrics.conversions")) > 0 and words.neg_blocks(text, match, term(t))})
    if conv:
        return item(what, "negative keyword", "-", shown, refused="it would block searches that converted in the last 30 days: " + ", ".join(conv[:5]))
    blocked = [t for t in terms if words.neg_blocks(text, match, term(t))]
    near = sorted({term(t) for t in terms if words.neg_near(text, match, term(t))})
    notes = [f"30d: blocks {len(blocked)} searches, {int(sum(num(g(t, 'metrics.clicks')) for t in blocked))} clicks, 0 conversions"]
    if near:
        notes.append("Other spellings it does NOT block (accents, plurals, Arabic forms): " + ", ".join(near[:6]))
    op = {"campaignCriterionOperation": {"create": {"campaign": f"customers/{c.cid}/campaigns/{i}", "negative": True,
                                                    "keyword": {"text": text, "matchType": match}}}}
    c.plan_negs.setdefault(str(i), []).append((text, match, "this proposal"))
    return item(what, "negative keyword", "-", shown, [op], None, [], notes)


def c_keyword(c, ch):
    grp = c.group(ch["ad_group"])
    text, match = plain_text(ch, "text"), match_of(ch)
    status = str(ch.get("status", "ENABLED" if grp["new"] else "PAUSED")).upper()
    b = c.brief()
    what, shown = f'Ad group "{grp["label"]}"', kw_fmt(text, match)
    wrong = words.bad_negative(text)
    if wrong:
        return item(what, "keyword", "-", shown, refused=wrong.replace(": write it without the minus", ""))
    if ch.get("url") and (wrong := copycheck.right_page(str(ch["url"]), b)[0]):
        return item(what, "keyword", "-", shown, refused="; ".join(wrong))
    block = blocked_by(c, grp["camp_id"], grp["id"], text)
    if block:
        return item(what, "keyword", "-", shown, refused="the campaign negative " + ", ".join(block[:3]) + " would block it")
    import insight
    why = insight.words_why(text, insight.known_text(c.acct, [r for r in c.q(W["kw"]) if g(r, "ad_group_criterion.status") == "ENABLED"], b))
    notes = [f"WRONG INTENT? it reads like a search for {why}, not for buying"] if why else []
    same = [r for r in c.rows("kw", camp=grp["camp_id"]) if words.fold(g(r, "ad_group_criterion.keyword.text", "")) == words.fold(text)
            and g(r, "ad_group_criterion.keyword.match_type") == match]
    for r in same:
        if not grp["new"] and str(g(r, "ad_group.id")) == str(grp["id"]):
            return item(what, "keyword", "-", shown, refused="already in the ad group")
    if same:
        notes.append(f"{shown} is also in \"{g(same[0], 'ad_group.name')}\": one keyword belongs in one ad group")
    if grp["new"]:
        if (text.lower(), match) in grp["seen"]:
            return item(what, "keyword", "-", shown, refused="twice in this ad group")
        grp["seen"].add((text.lower(), match))
        grp["kws"].append(text)
    c.plan_kws.setdefault(str(grp["camp_id"]), []).append(text)
    body = {"adGroup": grp["rn"], "status": status, "keyword": {"text": text, "matchType": match}}
    if ch.get("url"):
        body["finalUrls"] = [ch["url"]]
    flags = ["SPENDS MONEY"] if status == "ENABLED" and not grp["new"] else []
    return item(what, "keyword", "-", f"{shown} ({status.lower()})", [{"adGroupCriterionOperation": {"create": body}}], None, flags, notes, camp=str(grp["camp_id"]))


def texts(lst, kind, pins):
    out = []
    for x in lst or []:
        t, pin = (x.get("text"), x.get("pin")) if isinstance(x, dict) else (x, None)
        if not isinstance(t, str) or not t.strip():
            raise ApiError(f"BAD_CHANGE: each {kind} is text or {{text, pin}}, got {x!r}")
        d = {"text": t}
        if pin:
            if int(pin) not in pins:
                raise ApiError(f"BAD_CHANGE: {kind} pin is one of {pins}")
            d["pinnedField"] = f"{kind.upper()}_{int(pin)}"
        out.append(d)
    return out


def copy_errors(c, pieces, extra_banned=()):
    banned = [b.lower() for b in list(c.acct.get("banned", [])) + list(extra_banned)]
    errs = []
    for kind, t in pieces:
        if ad_len(t) > LIMITS[kind]:
            errs.append(f"{kind} is {ad_len(t)} chars (max {LIMITS[kind]}): {t!r}")
        errs += [f"banned claim {b!r} in {t!r}" for b in banned if b in t.lower()]
    return errs


def unread(notes):
    return ["STOP: it would go live and its " + n for n in notes if n.startswith("page NOT CHECKED")]


def c_rsa(c, ch):
    grp = c.group(ch["ad_group"])
    hs, ds = texts(ch.get("headlines"), "headline", (1, 2, 3)), texts(ch.get("descriptions"), "description", (1, 2))
    path = [ch["path"]] if isinstance(ch.get("path"), str) else list(ch.get("path") or [])
    if len(path) > 2 or any(not isinstance(p, str) for p in path):
        raise ApiError("BAD_CHANGE: path is one or two short words")
    url = str(ch.get("url", ""))
    status = str(ch.get("status", "ENABLED" if grp["new"] else "PAUSED")).upper()
    what = f'Ad group "{grp["label"]}"'
    same = (str(ch["ad_group"]), json.dumps([hs, ds, path, url], ensure_ascii=False))
    if same in c.seen_ads:
        return item(what, "new ad", "-", hs[0]["text"] if hs else "", refused="the same ad is twice in this proposal")
    c.seen_ads.add(same)
    if not grp["new"]:
        rsa = "ad_group_ad.ad.responsive_search_ad."
        lines = lambda r, k: sorted(x.get("text", "") for x in g(r, rsa + k, []) or [])
        twin = next((r for r in c.optional("text") if str(g(r, "ad_group.id")) == str(grp["id"]) and lines(r, "headlines") == sorted(h["text"] for h in hs)
                     and lines(r, "descriptions") == sorted(d["text"] for d in ds)), None)
        if twin:
            return item(what, "new ad", "-", hs[0]["text"] if hs else "", refused=f"this ad is already there: {grp['id']}~{g(twin, 'ad_group_ad.ad.id')}, {g(twin, 'ad_group_ad.status')}")
    errs = copy_errors(c, [("headline", h["text"]) for h in hs] + [("description", d["text"]) for d in ds] + [("path", p) for p in path], ch.get("banned", ()))
    if not 3 <= len(hs) <= 15:
        errs.append(f"{len(hs)} headlines (need 3 to 15)")
    if not 2 <= len(ds) <= 4:
        errs.append(f"{len(ds)} descriptions (need 2 to 4)")
    dup = sorted({h["text"] for h in hs if [x["text"] for x in hs].count(h["text"]) > 1})
    if dup:
        errs.append(f"duplicate headlines {dup}")
    if not url.startswith("https://"):
        errs.append(f"final url must start with https:// (got {url!r})")
    first = hs[0]["text"] if hs else ""
    b = c.brief()
    heads, descs = [h["text"] for h in hs], [d["text"] for d in ds]
    bad, notes = copycheck.style(heads, descs)
    errs += bad
    bad, more = copycheck.facts(heads + descs + path, b)
    errs, notes = errs + bad, notes + more
    bad, more = copycheck.right_page(url, b)
    errs, notes = errs + bad, notes + more
    if not errs:
        bad, more = copycheck.page(c.api.page_transport, url, heads + descs, c.pages)
        errs, notes = errs + bad, notes + more
    kws = list(grp.get("kws") or []) if grp["new"] else [g(r, "ad_group_criterion.keyword.text", "") for r in c.rows("kw", group=grp["id"])
                                                         if g(r, "ad_group_criterion.status") == "ENABLED"]
    pts, fix = copycheck.score(heads, descs, [int(h["pinnedField"][-1]) for h in hs if h.get("pinnedField")], kws, b)
    if not errs and pts < copycheck.MIN_SCORE:
        errs.append(f"weak ad, {pts}/100 (needs {copycheck.MIN_SCORE}): " + "; ".join(fix))
    if errs:
        return item(what, "new ad", "-", first, refused="; ".join(errs))
    notes.insert(0, f"HEADLINES: {' | '.join(heads)}")
    notes.insert(1, f"DESCRIPTIONS: {' | '.join(descs)}")
    notes.insert(2, f"PAGE: {url}" + (", shown as /" + "/".join(path) if path else ""))
    notes.append(f"completeness {pts}/100, not a forecast" + (": " + "; ".join(fix) if fix else ""))
    lead = copycheck.angle(first)
    if lead in grp.get("leads", []):
        notes.append(f"it opens with the same reason to click as the ad before it ({lead}): two ads that say the same thing test nothing")
    if grp["new"]:
        grp["leads"].append(lead)
    if not grp["new"] and status == "ENABLED":
        on = sum(1 for r in c.rows("ad", group=grp["id"]) if g(r, "ad_group_ad.status") == "ENABLED")
        if on >= 3:
            notes.append(f"the ad group already has {on} enabled ads (max 3)")
    rsa = {"headlines": hs, "descriptions": ds}
    for k, p in zip(("path1", "path2"), path):
        rsa[k] = p
    op = {"adGroupAdOperation": {"create": {"adGroup": grp["rn"], "status": status, "ad": {"finalUrls": [url], "responsiveSearchAd": rsa}}}}
    flags = ["SPENDS MONEY"] if status == "ENABLED" and not grp["new"] else []
    return item(what, "new ad", "-", f"{first} +{len(hs) - 1}h/{len(ds)}d ({status.lower()})", [op], None, flags, notes, camp=str(grp["camp_id"]), stops=unread(notes) if flags else [])


LANG = {"ar": 1019, "fr": 1002, "en": 1000, "es": 1003, "de": 1001, "it": 1004, "nl": 1010}


COUNTRY = {"2504": ("Morocco", ["maroc", "morocco", "المغرب"]), "2250": ("France", ["france", "فرنسا"]), "2724": ("Spain", ["espagne", "spain", "اسبانيا"]),
           "2056": ("Belgium", ["belgique", "belgium", "بلجيكا"]), "2528": ("the Netherlands", ["pays bas", "netherlands", "hollande", "هولندا"]), "2276": ("Germany", ["allemagne", "germany", "المانيا"]),
           "2380": ("Italy", ["italie", "italy", "ايطاليا"]), "2826": ("the United Kingdom", ["royaume uni", "angleterre", "uk", "united kingdom", "بريطانيا"]), "2840": ("the United States", ["etats unis", "usa", "united states", "امريكا"]),
           "2124": ("Canada", ["canada", "كندا"]), "2784": ("the Emirates", ["emirats", "uae", "dubai", "الامارات"]), "2682": ("Saudi Arabia", ["arabie saoudite", "saudi arabia", "السعودية"]), "2756": ("Switzerland", ["suisse", "switzerland", "سويسرا"])}


def reach(b, places, codes):
    agreed, speak = brief.val(b, "places") or [], [str(x).lower()[:2] for x in brief.val(b, "languages") or []]
    said, stops, notes = " | ".join(map(str, agreed)), [], []
    for p in places:
        name, names = COUNTRY.get(p, (None, []))
        if not name:
            notes.append(f"location id {p}: look in Google Ads that it is {said}")
        elif not words.has(said, names):
            stops.append(f"STOP: it would show in all of {name}, the brief says {said}.")
    lang = [x for x in codes if speak and x not in speak]
    if lang:
        stops.append(f"STOP: it targets people who use Google in {', '.join(lang)}, the brief says {', '.join(speak)}.")
    return stops, [f"SHOWN IN: {', '.join(COUNTRY.get(p, ('id ' + p,))[0] for p in places)}; languages {', '.join(codes)}"] + notes


def c_campaign(c, ch):
    name, daily = str(ch["name"]).strip(), finite(ch, "daily")
    b, what = c.brief(), f'New campaign "{str(ch["name"]).strip()}"'
    errs, cap = [], c.acct.get("max_daily_budget")
    if any(str(g(r, "campaign.name", "")).lower() == name.lower() for r in c.q(W["camp"])) or name in c.new_camps:
        return item(what, "campaign", "-", name, refused="a campaign with this name already exists")
    if daily <= 0:
        errs.append("the daily budget must be above 0")
    if cap and daily > float(cap):
        errs.append(f"above this account's max_daily_budget ({cap})")
    if b and daily > brief.val(b, "daily_budget", 0):
        errs.append(f"the brief '{b['offer']}' allows {brief.val(b, 'daily_budget', 0):g} per day")
    codes = [str(x).lower() for x in ch.get("languages") or []]
    if not codes or any(x not in LANG for x in codes):
        errs.append("languages: one or more of " + ", ".join(LANG))
    places = [re.sub(r"\D", "", str(x)) for x in ch.get("locations") or []]
    if not places or not all(places):
        errs.append("locations: Google's numeric location ids, for example 2504 for Morocco")
    end = str(ch.get("end") or (brief.val(b, "end_date") if b else ""))
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", end):
        errs.append("end: the last day as YYYY-MM-DD")
    elif end < dt.date.today().isoformat():
        errs.append(f"end: {end} has passed")
    elif b and end > brief.val(b, "end_date", "9999"):
        errs.append(f"it ends after the brief's end date ({brief.val(b, 'end_date')})")
    bids = [k for k in ("max_cpc", "target_cpa", "max_conversions") if ch.get(k)]
    errs += [f"{x} must be above 0" for x in ("max_cpc", "target_cpa") if ch.get(x) is not None and not float(ch[x]) > 0]
    if ch.get("max_cpc") and daily > 0 and float(ch["max_cpc"]) > daily / 4:
        errs.append(f"one click could cost {float(ch['max_cpc']):g}, more than a quarter of the day's {daily:g}: lower max_cpc or raise the budget")
    if ch.get("target_cpa") and b and (top := brief.max_lead_cost(b)) and float(ch["target_cpa"]) > top:
        errs.append(f"target_cpa {float(ch['target_cpa']):g} is above what a lead is worth ({top:.0f}, from the brief)")
    if len(bids) != 1:
        errs.append("give one bidding choice: max_cpc (a new account), max_conversions: true, or target_cpa (30+ conversions a month)")
    if errs:
        return item(what, "campaign", "-", name, refused="; ".join(errs))
    micros = lambda x: str(int(round(float(x) * 100)) * 10000)
    bid = {"max_cpc": lambda: {"targetSpend": {"cpcBidCeilingMicros": micros(ch["max_cpc"])}}, "max_conversions": lambda: {"maximizeConversions": {}},
           "target_cpa": lambda: {"maximizeConversions": {"targetCpaMicros": micros(ch["target_cpa"])}}}[bids[0]]()
    budget, camp = c.temp_rn("campaignBudgets"), c.temp_rn("campaigns")
    c.new_camps[name] = int(camp.rsplit("/", 1)[1])
    body = {"resourceName": camp, "name": name, "status": "PAUSED", "advertisingChannelType": "SEARCH", "campaignBudget": budget,
            "networkSettings": {"targetGoogleSearch": True, "targetSearchNetwork": False, "targetContentNetwork": False, "targetPartnerSearchNetwork": False},
            "geoTargetTypeSetting": {"positiveGeoTargetType": "PRESENCE", "negativeGeoTargetType": "PRESENCE"}, "aiMaxSetting": {"enableAiMax": False},
            "containsEuPoliticalAdvertising": "DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING", "endDateTime": f"{end} 23:59:59", **bid}
    if ch.get("suffix"):
        body["finalUrlSuffix"] = ch["suffix"]
    ops = [{"campaignBudgetOperation": {"create": {"resourceName": budget, "name": f"{name} {secrets.token_hex(2)}", "amountMicros": micros(daily), "explicitlyShared": False}}},
           {"campaignOperation": {"create": body}}]
    ops += [{"campaignCriterionOperation": {"create": {"campaign": camp, "location": {"geoTargetConstant": f"geoTargetConstants/{p}"}}}} for p in places]
    ops += [{"campaignCriterionOperation": {"create": {"campaign": camp, "language": {"languageConstant": f"languageConstants/{LANG[x]}"}}}} for x in codes]
    stops, where = reach(b, places, codes) if b else ([], [])
    return item(what, "campaign", "-", f"{name} (paused, {daily:.2f}/day, {bids[0]} {ch[bids[0]] if bids[0] != 'max_conversions' else ''}, ends {end})".replace(" ,", ","), ops, None, [],
                where + ["Search only, people inside the area only, AI Max off. Nothing spends until the campaign is enabled."], stops=stops)


def c_ad_group(c, ch):
    c.brief()
    i, name, _ = c.campaign(ch["campaign"])
    new = str(ch["name"]).strip()
    what = f'Campaign "{name}"'
    if any(str(g(r, "ad_group.name", "")).lower() == new.lower() for r in c.rows("group", camp=i)):
        return item(what, "new ad group", "-", new, refused="an ad group with this name already exists")
    rn = c.temp_rn("adGroups")
    c.new_groups[new] = {"rn": rn, "id": None, "camp_id": i, "label": f"{name} > {new}", "kws": [], "seen": set(), "leads": []}
    body = {"resourceName": rn, "campaign": f"customers/{c.cid}/campaigns/{i}", "name": new, "status": "PAUSED", "type": "SEARCH_STANDARD"}
    if ch.get("suffix"):
        body["finalUrlSuffix"] = ch["suffix"]
    return item(what, "new ad group", "-", f"{new} (paused)", [{"adGroupOperation": {"create": body}}])


def c_sitelink(c, ch):
    text, url, d1, d2 = str(ch.get("text", "")), str(ch.get("url", "")), str(ch.get("d1", "")), str(ch.get("d2", ""))
    status = str(ch.get("status", "PAUSED")).upper()
    if ch.get("ad_group"):
        grp = c.group(ch["ad_group"])
        what, key, owner = f'Ad group "{grp["label"]}"', "adGroupAssetOperation", {"adGroup": grp["rn"]}
        live, i = not grp["new"], grp["camp_id"]
    else:
        i, name, _ = c.campaign(ch["campaign"])
        what, key, owner, live = f'Campaign "{name}"', "campaignAssetOperation", {"campaign": f"customers/{c.cid}/campaigns/{i}"}, True
    errs = copy_errors(c, [("sitelink", text), ("sitelink_desc", d1), ("sitelink_desc", d2)])
    if not url.startswith("https://"):
        errs.append("url must start with https://")
    if bool(d1) != bool(d2):
        errs.append("give both description lines or none")
    if ch.get("end") and str(ch["end"]) < dt.date.today().isoformat():
        errs.append(f"its end date {ch['end']} has passed")
    b, lines = c.brief(), [x for x in (text, d1, d2) if x]
    bad, notes = copycheck.style(lines, [])
    errs += bad
    for bad, more in (copycheck.facts(lines, b), copycheck.right_page(url, b)):
        errs, notes = errs + bad, notes + more
    if not errs:
        bad, more = copycheck.page(c.api.page_transport, url, lines, c.pages)
        errs, notes = errs + bad, notes + [n for n in more if "NOT CHECKED" in n]
    if errs:
        return item(what, "new sitelink", "-", text, refused="; ".join(errs))
    rn = c.temp_rn("assets")
    sl = {"linkText": text}
    if d1:
        sl.update({"description1": d1, "description2": d2})
    if ch.get("end"):
        sl["endDate"] = ch["end"]
    ops = [{"assetOperation": {"create": {"resourceName": rn, "finalUrls": [url], "sitelinkAsset": sl}}},
           {key: {"create": dict(owner, asset=rn, fieldType="SITELINK", status=status)}}]
    end = f", ends {ch['end']}" if ch.get("end") else ""
    return item(what, "new sitelink", "-", f"{text} ({status.lower()}{end})", ops, None, ["SPENDS MONEY"] if status == "ENABLED" and live else [], notes,
                camp=str(i), stops=unread(notes) if status == "ENABLED" and live else [])


CHANGES = {"status": c_status, "campaign": c_campaign, "budget": c_budget, "target_cpa": c_bid, "max_cpc": c_bid, "negative": c_negative,
           "keyword": c_keyword, "rsa": c_rsa, "ad_group": c_ad_group, "sitelink": c_sitelink}
FIELDS = {"status": ["type", "id", "to"], "budget": ["campaign", "daily"], "target_cpa": ["campaign", "value"], "max_cpc": ["campaign", "value"],
          "negative": ["campaign", "text", "match"], "ad_group": ["campaign", "name", "suffix"],
          "campaign": ["name", "daily", "languages", "locations", "max_cpc", "max_conversions", "target_cpa", "end", "suffix"],
          "keyword": ["ad_group", "text", "match", "status", "url"],
          "rsa": ["ad_group", "headlines", "descriptions", "url", "path", "status", "banned"],
          "sitelink": ["campaign", "ad_group", "text", "url", "d1", "d2", "end", "status"]}


def rotation_notes(c, items):
    groups = {}
    for it in items:
        if it.get("ad") and not it["refused"]:
            groups.setdefault(it["ad"][0], {})[str(it["ad"][1])] = it
    out = []
    for ag, planned in groups.items():
        rows = c.rows("ad14", group=ag)
        if not rows:
            continue
        name = g(rows[0], "ad_group.name")
        impr = {str(g(r, "ad_group_ad.ad.id")): int(num(g(r, "metrics.impressions"))) for r in rows}
        after = {str(g(r, "ad_group_ad.ad.id")): g(r, "ad_group_ad.status") for r in rows}
        now_on = [a for a, s in after.items() if s == "ENABLED"]
        for a, it in planned.items():
            after[a] = it["after"]
            it["notes"].append(f"14d: {impr.get(a, 0)} impressions of {sum(impr.values())} in the ad group")
        stay = [a for a, s in after.items() if s == "ENABLED"]
        for a, it in planned.items():
            if it["after"] == "PAUSED" and now_on and impr.get(a, 0) == max(impr[x] for x in now_on) and impr.get(a, 0) > 0 \
                    and any(impr.get(x, 0) < impr[a] for x in stay):
                out.append(f'STOP (never-miss rule 9): ad {a} is the one that serves in "{name}" ({impr[a]} impressions in 14d). Pause the weakest ad instead.')
            if it["after"] == "ENABLED" and impr.get(a, 0) == 0:
                it["notes"].append("untested: no impressions in 14d")
        if len(stay) == 0:
            out.append(f'STOP: ad group "{name}" would have 0 enabled ads.')
        elif len(stay) > 3:
            out.append(f'WARNING: ad group "{name}" would have {len(stay)} enabled ads (keep 1 to 3).')
    return out


def money_state(rows):
    on = {str(g(r, "campaign.id")): g(r, "campaign.status") == "ENABLED" for r in rows}
    purse = {str(g(r, "campaign.id")): str(g(r, "campaign.campaign_budget")) for r in rows}
    return on, purse, {str(g(r, "campaign.campaign_budget")): num(g(r, "campaign_budget.amount_micros")) / 1e6 for r in rows}


def money_moves(items):
    out = []
    for i in items:
        ch = i.get("change") or {}
        if i["refused"]:
            continue
        if ch.get("op") == "status" and ch.get("type") == "campaign":
            out.append(["on", str(iid(ch["id"])), i["after"] == "ENABLED"])
        elif ch.get("op") == "budget":
            out.append(["daily", str(iid(ch["campaign"])), float(ch["daily"])])
    return out


def moved(state, moves):
    on, purse, daily = dict(state[0]), state[1], dict(state[2])
    for kind, i, v in moves:
        if i in purse:
            if kind == "on":
                on[i] = v
            else:
                daily[purse[i]] = v
    return on, purse, daily


def per_day(state, only=None):
    on, purse, daily = state
    return sum(daily[p] for p in {purse[i] for i, x in on.items() if x and (only is None or i in only)})


def waiting_moves(acct, but=None):
    out = []
    for p in sorted((HOME / "queued").glob("*.json")) if (HOME / "queued").exists() else []:
        q = load_json(p) or {}
        if q.get("account") == acct["alias"] and q.get("id") != but and time.time() - q.get("queued_at", 0) < QUEUE_HOURS * 3600:
            out += money_moves(q.get("items", []))
    return out


def upward(state, moves):
    for m in moves:
        new = moved(state, [m])
        if per_day(new) > per_day(state) or (m[0] == "daily" and m[1] in state[1] and new[2][state[1][m[1]]] > state[2][state[1][m[1]]]):
            state = new
    return state


def spent_since(c, b, ids):
    start, rows = brief.day(b, "start_date"), c.optional("day30")
    mine = [r for r in rows if str(g(r, "campaign.id")) in ids and (not start or str(g(r, "segments.date")) >= start.isoformat())]
    return sum(num(g(r, "metrics.cost_micros")) for r in mine) / 1e6, sum(num(g(r, "metrics.conversions")) for r in mine)


def linked(acct):
    return (load_json(HOME / "links.json", {}) or {}).get(acct["alias"], {})


def link(acct, prop):
    camps = {str(i["camp"]) for i in prop["items"] if not i["refused"] and i.get("camp") and "SPENDS MONEY" in i["flags"] and int(i["camp"]) > 0}
    if prop.get("brief") and camps:
        every = load_json(HOME / "links.json", {}) or {}
        every.setdefault(acct["alias"], {}).update({i: prop["brief"]["offer"] for i in camps})
        (HOME / "links.json").write_text(json.dumps(every), encoding="utf-8")


def risky(items):
    return any("SPENDS MONEY" in i["flags"] for i in items if not i["refused"])


def budget_notes(c, items):
    now = upward(money_state(c.q(W["camp"])), waiting_moves(c.acct))
    moves = money_moves(items)
    after, touched = moved(now, moves), {m[1] for m in moves}
    changed = bool(moves)
    touched |= {it["camp"] for it in items if not it["refused"] and it.get("camp") in after[0] and "SPENDS MONEY" in it["flags"]}
    old, new, cap = per_day(now), per_day(after), c.acct.get("max_daily_budget")
    out = [f"All enabled budgets together: {old:.2f} -> {new:.2f} per day"] if changed else []
    family = set(touched)
    if c._brief:
        offer, ready = c._brief["offer"], brief.ready(HOME, c.acct)
        family |= set(after[0]) if ready == 1 else {i for i, o in linked(c.acct).items() if o == offer}
    c.purses = {i: now[2][now[1][i]] for i in touched if i in now[1]}
    for i in sorted(touched):
        if i in after[0] and after[0][i] and not after[2][after[1][i]] > 0:
            out.append(f"STOP: campaign {i} shows no daily budget, so it may have one total amount for its whole life: nobody here can say what it would spend. Open its budget in Google Ads.")
    start = brief.day(c._brief, "start_date") if c._brief else None
    if start and start > dt.date.today() and any(m[0] == "on" and m[2] for m in moves):
        out.append(f"STOP: the brief says the ads start on {start}, this would start them now.")
    spends = any("SPENDS MONEY" in it["flags"] for it in items if not it["refused"])
    if new > old and cap and new > float(cap):
        out.append(f"STOP: {new:.2f} per day for the whole account is above its limit ({float(cap):g}).")
    if spends and c._brief:
        agreed, mine = brief.val(c._brief, "daily_budget", 0), per_day(after, family)
        if mine > agreed:
            out.append(f"STOP: the campaigns of this brief could spend {mine:.2f} per day, the brief '{c._brief['offer']}' allows {agreed:g}.")
        elif new > (both := brief.allowance(HOME, c.acct)):
            out.append(f"STOP: every campaign that is on could spend {new:.2f} per day together, the confirmed briefs allow {both:g}.")
    if spends and c._brief and (total := brief.val(c._brief, "total_budget")):
        spent, leads = spent_since(c, c._brief, family)
        if spent >= total:
            out.append(f"STOP: stop rule. These campaigns spent {spent:.0f} since the brief's start ({leads:g} leads), the brief says to stop at {total:g} with no sale. Ask how many sales came before spending more.")
        elif spent:
            out.append(f"Stop rule: {spent:.0f} of {total:g} spent since the brief's start, {leads:g} leads. Ask how many of them paid.")
    if spends and c.no_brief:
        out.append(f"STOP: this undo puts spending back and no brief covers it, so texts and limits were not compared with one. {c.no_brief.split('. ')[0]}.")
    limits = [float(x) for x in (cap, brief.allowance(HOME, c.acct) if c._brief else None) if x]
    c.ceiling = (max(new, min(limits)) if limits else max(new, old)) if spends else None
    return out


def plan_changes(c, plan):
    camps, out = plan.get("campaigns", {}), []
    known = {str(g(r, "campaign.name", "")).lower(): str(g(r, "campaign.id")) for r in c.q(W["camp"])}

    def exact(name):
        if str(name).lower() in known:
            return known[str(name).lower()]
        if (camps.get(name) or {}).get("daily"):
            return "new:" + name
        raise ApiError(f"BAD_PLAN: no campaign is named exactly {name!r}. Give its full name, or a daily budget to create it")

    out += [dict(v, op="campaign", name=n) for n, v in camps.items() if v.get("daily") and n.lower() not in known]
    match = {"exact": ["EXACT"], "phrase": ["PHRASE"], "exact+phrase": ["EXACT", "PHRASE"]}
    for ag in plan.get("ad_groups", []):
        ref = "new:" + ag["name"]
        out.append({"op": "ad_group", "campaign": exact(ag["campaign"]), "name": ag["name"], "suffix": (camps.get(ag["campaign"]) or {}).get("suffix")})
        for k in ag.get("keywords", []):
            if k.get("match") not in match:
                raise ApiError(f"BAD_PLAN: keyword {k.get('kw')!r} match {k.get('match')!r} (use exact, phrase or exact+phrase)")
            out += [{"op": "keyword", "ad_group": ref, "text": k["kw"], "match": m, "url": k.get("url")} for m in match[k["match"]]]
        ads = ag.get("ads") or [{"headlines": ag.get("headlines", []), "descriptions": ag.get("descriptions", [])}]
        if len(ads) > 3:
            raise ApiError(f"BAD_PLAN: {ag['name']} has {len(ads)} ads (max 3)")
        out += [{"op": "rsa", "ad_group": ref, "headlines": a.get("headlines"), "descriptions": a.get("descriptions"), "url": ag.get("url"),
                 "path": ag.get("path"), "banned": plan.get("banned", [])} for a in ads]
        out += [dict(s, op="sitelink", ad_group=ref, status="ENABLED") for s in ag.get("sitelinks", [])]
    out += [dict(s, op="sitelink", campaign=exact(s["campaign"]), status=s.get("status", "PAUSED")) for s in plan.get("campaign_sitelinks", [])]
    for n in plan.get("negatives", []):
        for name in (list(camps) if n.get("campaign") == "*" else [n["campaign"]]):
            out.append({"op": "negative", "campaign": exact(name), "text": n["keyword"], "match": n.get("match", "phrase")})
    return out


def propose(api, changes=None, alias=None, note="", plan_path=None, offer=None, undo=False, trim=False):
    acct = api.account(alias)
    api.prefetch(acct, list(W.values()))
    c = Ctx(api, acct, offer, undo)
    if changes is not None and not isinstance(changes, (list, tuple)):
        raise ApiError("BAD_CHANGE: changes is a list of objects")
    changes = list(changes or [])
    if plan_path:
        try:
            plan = load_json(plan_path)
        except (OSError, ValueError) as e:
            raise ApiError(f"BAD_PLAN: {plan_path} is not readable JSON: {str(e)[:120]}")
        if plan is None:
            raise ApiError(f"NOT_FOUND: plan file {plan_path}")
        try:
            changes += plan_changes(c, plan)
        except KeyError as e:
            raise ApiError(f"BAD_PLAN: the field {e} is missing")
        except (TypeError, ValueError, AttributeError) as e:
            raise ApiError(f"BAD_PLAN: a value has the wrong shape, compare with scripts/example-plan.json: {e}")
    if not changes:
        raise ApiError("BAD_CHANGE: give changes or plan_path")
    items, waits = [], []
    for n, ch in enumerate(changes, 1):
        if not isinstance(ch, dict):
            raise ApiError(f"BAD_CHANGE: change {n} must be an object with op, got {ch!r}")
        if ch.get("op") not in CHANGES:
            raise ApiError(f"BAD_CHANGE: change {n} op is one of " + ", ".join(CHANGES))
        odd = [k for k in ch if k != "op" and k not in FIELDS[ch["op"]]]
        if odd:
            raise ApiError(f"BAD_CHANGE: change {n} ({ch['op']}) does not know {', '.join(map(repr, odd))}; it takes {', '.join(FIELDS[ch['op']])}")
        try:
            key = "campaign" if ch["op"] in ("budget", "target_cpa", "max_cpc") else "id" if ch["op"] == "status" and ch.get("type") == "campaign" else None
            if key and not re.sub(r"[\s-]", "", str(ch[key])).isdigit():
                ch = dict(ch, **{key: str(c.campaign(ch[key])[0])})
            it = dict(CHANGES[ch["op"]](c, ch), change=ch)
            field = it["check"] and (next(iter(it["ops"][0].values()))["update"]["resourceName"] if it["ops"] else it["what"], it["check"]["path"]) or None
            if field and not it["refused"] and (field in c.seen_fields or c.seen_fields.add(field)):
                it.update(refused="the same thing is changed twice in this proposal", ops=[], check=None, flags=[], notes=[], stops=[])
            items.append(it)
        except KeyError as e:
            raise ApiError(f"BAD_CHANGE: change {n} ({ch['op']}) misses the field {e}")
        except (TypeError, ValueError, AttributeError, OverflowError) as e:
            raise ApiError(f"BAD_CHANGE: change {n} ({ch['op']}) has a value of the wrong kind: {e}")
        except ApiError as e:
            lost = trim and str(e).startswith("NOT_FOUND")
            if not isinstance(e, Refuse) and not str(e).startswith("BRIEF_") and not lost:
                raise
            waits += [] if isinstance(e, Refuse) or lost else [e]
            where = ch.get("id") or ch.get("ad_group") or ch.get("campaign") or ch.get("name")
            new = ch.get("to") or ch.get("daily") or ch.get("value") or ch.get("text") or ch.get("name") or "new"
            items.append(item(str(where), ch["op"], "-", str(new), refused=str(e).replace("\n", " "), change=ch))
        if items[-1]["refused"] and ch["op"] == "campaign":
            c.dead_camps.add(str(ch.get("name", "")).strip())
        if items[-1]["refused"] and ch["op"] == "ad_group":
            c.dead_groups.add(str(ch.get("name", "")).strip())
    if waits and all(i["refused"] for i in items):
        raise waits[0]
    left = 0
    if trim:
        items = [i for i in items if not (i["refused"] or "").startswith("already")]
        go = [i for i in items if not i["refused"]]
        left = max(0, len(go) - MAX_UPDATES)
        late = {id(i) for i in go[MAX_UPDATES:]}
        items = [i for i in items if id(i) not in late]
        if not items:
            return "Nothing left to undo: every line already has its old value."
    live = [i for i in items if not i["refused"]]
    updates, creates = [i for i in live if i["check"]], [i for i in live if not i["check"]]
    if len(updates) > MAX_UPDATES:
        raise ApiError(f"REFUSED: {len(updates)} changes to live items. At most {MAX_UPDATES} per approval: split the batch.")
    if len(creates) > MAX_CREATES:
        raise ApiError(f"REFUSED: {len(creates)} new items in one proposal (max {MAX_CREATES}).")
    alerts = rotation_notes(c, items) + [s for i in live for s in i.get("stops", [])] + budget_notes(c, items)
    refused = len(items) - len(live)
    if refused and (plan_path or c.new_groups or c.new_camps):
        alerts.append(f"STOP: {refused} of {len(items)} lines are refused, so this build would be incomplete. Fix them and propose the whole plan again.")
    stops = [a for a in alerts if a.startswith("STOP")]
    ops = [op for i in live for op in i["ops"]]
    lines = [f"PREVIEW, {acct.get('name', acct['alias'])} (…{acct['customer_id'][-4:]})" + (f": {note}" if note else "") +
             (f" [brief: {c._brief['offer']}]" if c._brief else ""),
             tsv(["#", "what", "field", "before -> after", "flags"],
                 [[n, i["what"], i["field"], f"{i['before']} -> {i['after']}", "REFUSED: " + i["refused"] if i["refused"] else ", ".join(i["flags"])]
                  for n, i in enumerate(items, 1)])]
    lines += [f"#{n} {x}" for n, i in enumerate(items, 1) for x in i["notes"] if not i["refused"]]
    lines += alerts + c.gaps
    if not ops:
        return "\n".join(lines + ["Nothing to apply."])
    scripted = bool(api.bridge(acct))
    if scripted:
        lines.insert(0, "Before-values: " + api.stamp(acct).strip())
    else:
        try:
            api.mutate(acct, ops, True)
        except ApiError as e:
            return "\n".join(lines + ["GOOGLE REJECTED THE DRY RUN, nothing saved:", str(e)])
    pid = secrets.token_hex(3)
    (HOME / "pending").mkdir(parents=True, exist_ok=True)
    (HOME / "pending" / f"{pid}.json").write_text(json.dumps(
        {"id": pid, "account": acct["alias"], "created": time.time(), "note": note, "items": items, "alerts": alerts, "ceiling": getattr(c, "ceiling", None), "purses": getattr(c, "purses", {}),
         "brief": {"offer": c._brief["offer"], "digest": brief.digest(c._brief)} if c._brief else None}, ensure_ascii=False), encoding="utf-8")
    spend = sum(1 for i in live if "SPENDS MONEY" in i["flags"])
    if scripted:
        lines.append(f"{len(ops)} operations ready. change_id {pid}, valid {PROPOSAL_MINUTES} min. Nothing has changed yet. No Google dry run on the script route: "
                     "the script re-reads every before-value live, then Google checks the whole batch and applies all of it or none.")
    else:
        lines.append(f"Google's dry run passed for {len(ops)} operations. change_id {pid}, valid {PROPOSAL_MINUTES} min. Nothing has changed yet.")
    lines.append("Show the owner this table" + (f" ({spend} lines spend money)" if spend else "") +
                 ", then ads_apply with his words. To go back later: ads_undo with this change_id.")
    if stops:
        lines.append(f"BLOCKED by {len(stops)} STOP line(s): fix them and propose again. ads_apply refuses this preview unless he read the STOP lines and accepted them.")
    if left:
        lines.append(f"{left} more lines wait: apply this one, then call ads_undo again with the same change_id.")
    return "\n".join(lines)


def write_log(acct, prop, approval, results, when, via="through the Ads MCP"):
    folder = acct.get("log_dir")
    if not folder:
        return "no log_dir for this account in config.json: nothing logged"
    p = pathlib.Path(folder).expanduser() / f"{when:%Y-%m-%d}-google-changes.md"
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        head = "" if p.exists() else f"# Google Ads changes, {when.day} {when:%b %Y}\n"
        rows = "\n".join(f"| {i['what']}, {i['field']} | {i['before']} → {i['after']} | {res} |" for i, res in results)
        note = f": {prop['note']}" if prop.get("note") else ""
        with p.open("a", encoding="utf-8") as f:
            f.write(f"{head}\n## {when:%H:%M}, {via}{note}\nthe owner: \"{approval}\"\n\n| What | Before → after | Result |\n|---|---|---|\n{rows}\n\n"
                    "Rollback: set the 'before' values again. New items: pause them.\n")
        return f"logged in {p}"
    except OSError as e:
        return f"LOG NOT WRITTEN ({e.strerror}): write these rows into the change log by hand"


def undo(api, change_id):
    if not re.fullmatch(r"[0-9a-f]{6}", str(change_id)):
        raise ApiError("BAD_ID: change_id is the 6-character id of an applied change")
    rec = load_json(HOME / "applied" / f"{change_id}.json")
    if not rec:
        raise ApiError("NOT_FOUND: no applied change with this id on this Mac. The change log has the 'before' values: propose them.")
    changes, hand = [], []
    for it, res in zip(rec["items"], rec["results"]):
        ch, done = it.get("change") or {}, res.split(" ", 1)[-1]
        op = ch.get("op")
        if not res.startswith(("verified", "created", "applied")) or (res.startswith("applied") and not it.get("check")):
            if not res.startswith("FAILED"):
                hand.append(f"{it['what']}, {it['field']}: {it['after']} ({res})")
            continue
        if op == "status":
            changes.append(dict(ch, to=it["before"]))
        elif op == "budget":
            changes.append(dict(ch, daily=float(it["before"])))
        elif op in ("target_cpa", "max_cpc") and float(it["before"]) > 0:
            changes.append(dict(ch, value=float(it["before"])))
        elif op == "rsa":
            changes.append({"op": "status", "type": "ad", "id": done, "to": "PAUSED"})
        elif op == "keyword":
            changes.append({"op": "status", "type": "keyword", "id": done, "to": "PAUSED"})
        elif op == "ad_group":
            changes.append({"op": "status", "type": "ad_group", "id": done, "to": "PAUSED"})
        elif op in ("target_cpa", "max_cpc"):
            hand.append(f"{it['what']}, {it['field']}: {it['after']} (there was no limit before: remove it in the browser, in the campaign's bidding settings)")
        else:
            hand.append(f"{it['what']}, {it['field']}: {it['after']}" + (" (remove it in the browser, this server never removes)" if op == "negative" else " (pause it in the browser if it is on)"))
    fresh = time.time() - rec["applied_at"] < 86400
    head = "BY HAND:\n" + "\n".join("- " + h for h in hand) + "\n\n" if hand else ""
    if not changes:
        return head + "Nothing else to undo."
    return head + propose(api, changes, rec["account"], f"undo of {change_id}", undo=fresh, trim=True)


def deeds(items):
    out = set()
    for i in items:
        try:
            up = float(i["after"]) > float(i["before"])
            out |= {"up", "on"} if up else {"down"}
        except ValueError:
            out |= {"pause"} if i["after"] == "PAUSED" else {"on"} if i["after"] == "ENABLED" else {"new", "on"}
    return out


def apply(api, change_id, user_approval, accept_stop=False):
    if not re.fullmatch(r"[0-9a-f]{6}", str(change_id)):
        raise ApiError("BAD_ID: change_id is the 6-character id from ads_propose")
    if queued := load_json(HOME / "queued" / f"{change_id}.json"):
        return collect(api, queued)
    if begun := load_json(HOME / "started" / f"{change_id}.json"):
        return doubtful(api, begun)
    said = str(user_approval or "").strip()
    if len(said) < 2:
        raise ApiError("REFUSED: user_approval must quote the owner's own words approving this preview.")
    path = HOME / "pending" / f"{change_id}.json"
    prop = load_json(path)
    if not prop:
        raise ApiError("NOT_FOUND: no pending proposal with this id (already applied, or expired and cleared)")
    todo = [i for i in prop["items"] if not i["refused"]]
    seen = set(words.numbers(" | ".join([str(i[k]) for i in todo for k in ("what", "after")] + [str(len(todo))])))
    old = set(words.numbers(" | ".join(str(i["before"]) for i in todo)))
    seen |= old if any(n in words.numbers(" | ".join(str(i["after"]) for i in todo)) for n in words.numbers(said)) else set()
    if no := words.refusal(said, all(i["after"] == "PAUSED" for i in todo), seen, deeds(todo) | ({"back"} if str(prop.get("note") or "").startswith("undo of") else set()), " ".join(f"{i['what']} {i['after']}" for i in todo)):
        raise ApiError(f"REFUSED: {said[:80]!r} is not a clear yes ({no}). Nothing was done. Ask him again, or change the proposal.")
    if time.time() - prop["created"] > PROPOSAL_MINUTES * 60:
        path.unlink()
        raise ApiError("EXPIRED: the preview is older than 30 minutes. Propose again so the numbers are fresh.")
    acct = api.account(prop["account"])
    if why := brief.still(HOME, acct, prop.get("brief")):
        path.unlink()
        raise ApiError(f"BRIEF_CHANGED: {why}. Nothing applied. Propose again.")
    stops = [a for a in prop.get("alerts", []) if a.startswith("STOP")]
    if stops and accept_stop is not True:
        raise ApiError("BLOCKED: " + " ".join(stops)[:900] + " Fix and propose again, or show the owner these lines; only if he accepts them, call again with accept_stop true.")
    live = [i for i in prop["items"] if not i["refused"]]
    prop["approval"] = said
    b = api.bridge(acct)
    if prop.get("ceiling") is not None:
        api._fresh = True
        seen_now = money_state(api.search(acct, W["camp"]))
        for i, was in (prop.get("purses") or {}).items():
            if i in seen_now[1] and abs(seen_now[2][seen_now[1][i]] - was) > 0.005:
                path.unlink()
                raise ApiError(f"STATE_CHANGED: the daily budget of campaign {i} is now {seen_now[2][seen_now[1][i]]:g}, not {was:g} as it was at the preview. Nothing applied. Propose again.")
        base = upward(seen_now, waiting_moves(acct, change_id))
        if (both := per_day(moved(base, money_moves(live)))) > prop["ceiling"] + 0.005:
            path.unlink()
            raise ApiError(f"STATE_CHANGED: with the changes made since this preview, all budgets together would be {both:.2f} per day, above {prop['ceiling']:g}. Nothing applied. Propose again.")
        c = Ctx(api, acct, (prop.get("brief") or {}).get("offer"))
        c._brief = brief.need(HOME, acct, c.offer) if c.offer else None
        bare = lambda s: re.sub(r"[\d.,]+", "", s)
        fresh = [s for s in budget_notes(c, live) if s.startswith("STOP") and bare(s) not in {bare(x) for x in stops}]
        if fresh:
            path.unlink()
            raise ApiError("STATE_CHANGED: something changed since this preview. " + " ".join(fresh)[:700] + " Nothing applied. Propose again.")
    link(acct, prop)
    if b:
        prop["queued_at"] = time.time()
        claim(path, "queued", prop)
        try:
            b.enqueue(change_id, live, said, prop.get("note"), prop.get("ceiling"), prop.get("purses"))
        except Exception as e:
            return (f"UNKNOWN {change_id}: the sheet did not confirm the queue row ({str(e)[:160]}). Do not propose it again yet. "
                    "Call ads_apply with this change_id in a minute: it reads the queue and says whether the row arrived.")
        return (f"QUEUED {change_id}: {sum(len(i['ops']) for i in live)} operations wait for the Ads script. "
                f"It applies them at its next hourly run, or now: {RUN_HINT}. It re-reads every before-value live and applies nothing if one changed. "
                f"NOT APPLIED YET. Call ads_apply again with this change_id to read the result and write the change log. Unapplied after {QUEUE_HOURS} hours, it expires.")
    for i in live:
        if i["check"]:
            now = read_back(api, acct, i, "0")
            if now != i["check"].get("before_raw", i["before"]):
                path.unlink()
                raise ApiError(f"STATE_CHANGED: {i['what']} {i['field']} is now {now}, not {i['before']} as previewed. Nothing applied. Propose again.")
    begun = claim(path, "started", prop)
    ops = [op for i in live for op in i["ops"]]
    try:
        resp = api.mutate(acct, ops, False).get("mutateOperationResponses", [])
    except Exception as e:
        if isinstance(e, ApiError) and re.match(r"HTTP 4|SIGN_IN|NOT_SIGNED_IN", str(e)):
            begun.unlink()
            raise ApiError(f"NOT APPLIED {change_id}: Google refused the whole batch, nothing changed.\n{e}")
        prop["why"] = f"{type(e).__name__}: {e}"[:200]
        begun.write_text(json.dumps(prop, ensure_ascii=False), encoding="utf-8")
        return doubtful(api, prop)
    results, k = [], 0
    for i in live:
        mine = resp[k:k + len(i["ops"])]
        k += len(i["ops"])
        if i["check"]:
            try:
                now = read_back(api, acct, i)
                results.append((i, "verified" if now == i["check"]["expect"] else f"FAILED (reads {now})"))
            except Exception as e:
                results.append((i, f"applied, not read back ({str(e)[:80]})"))
        else:
            made = [next(iter(m.values()), {}).get("resourceName", "") for m in mine if isinstance(m, dict) and m]
            ok = len(made) == len(i["ops"]) and all(made)
            results.append((i, "created " + made[-1].split("/")[-1] if ok else "unknown (no resource name returned)"))
    out = applied_text(acct, prop, said, results, dt.datetime.now(), "through the Ads MCP")
    begun.unlink()
    return out


def claim(path, folder, prop):
    to = HOME / folder / path.name
    to.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.rename(to)
    except FileNotFoundError:
        raise ApiError(f"ALREADY_STARTED: another call is applying {prop['id']} right now. Call ads_apply again in a minute to read the result.")
    to.write_text(json.dumps(prop, ensure_ascii=False), encoding="utf-8")
    return to


def read_back(api, acct, i, empty=None):
    rows = api.search(acct, i["check"]["query"])
    return str(g(rows[0], i["check"]["path"], empty)) if rows else None


def doubtful(api, prop):
    acct, lines = api.account(prop["account"]), []
    for i in (x for x in prop["items"] if not x["refused"]):
        if not i["check"]:
            lines.append((i, "UNKNOWN: look for it in the account"))
            continue
        try:
            now = read_back(api, acct, i)
        except Exception:
            lines.append((i, "UNKNOWN: could not read it"))
            continue
        lines.append((i, "applied (read back)" if now == i["check"]["expect"] else "not applied (still the old value)" if now == i["check"].get("before_raw", i["before"]) else f"UNKNOWN: reads {now}"))
    log = ""
    if not prop.get("logged"):
        log = " " + write_log(acct, prop, prop.get("approval", ""), lines, dt.datetime.now(), "through the Ads MCP, answer lost")
        prop["logged"] = True
        (HOME / "started" / f"{prop['id']}.json").write_text(json.dumps(prop, ensure_ascii=False), encoding="utf-8")
    table = tsv(["what", "field", "before -> after", "what the account shows"], [[i["what"], i["field"], f"{i['before']} -> {i['after']}", r] for i, r in lines])
    return (f"UNKNOWN {prop['id']}: it was sent to Google once and the answer was lost ({prop.get('why', 'the call was interrupted')}). It will NOT be sent again.\n{table}\n"
            f"Google applies a batch whole or not at all. Check the account for the new items before you propose anything again.{log}")


def applied_text(acct, prop, approval, results, when, via):
    (HOME / "applied").mkdir(parents=True, exist_ok=True)
    (HOME / "applied" / f"{prop['id']}.json").write_text(json.dumps(
        {"id": prop["id"], "account": acct["alias"], "applied_at": when.timestamp(), "approval": approval, "items": [i for i, _ in results], "results": [r for _, r in results]},
        ensure_ascii=False), encoding="utf-8")
    log = write_log(acct, prop, approval, results, when, via)
    bad = sum(1 for _, r in results if not r.startswith(("verified", "created")))
    table = tsv(["what", "field", "before -> after", "result"], [[i["what"], i["field"], f"{i['before']} -> {i['after']}", r] for i, r in results])
    tail = f"{len(results) - bad} of {len(results)} verified by reading back. {log}"
    if bad:
        tail += "\nSTOP: a line did not read back as expected. Check it in the account before any further change."
    return f"APPLIED {when:%d %b %H:%M}\n{table}\n{tail}"


def collect(api, prop):
    acct = api.account(prop["account"])
    b = api.bridge(acct)
    if not b:
        raise ApiError("BRIDGE_NOT_SET_UP: this change was queued for the Ads script, but the account has no script route now.")
    out = b.outcome(prop["id"])
    file, cid = HOME / "queued" / f"{prop['id']}.json", prop["id"]
    if out is None:
        if time.time() - prop.get("queued_at", 0) < 120:
            return f"UNKNOWN {cid}: the row is not in the sheet's queue yet. Wait two minutes and call ads_apply with this change_id again. Do not propose it again yet."
        file.unlink(missing_ok=True)
        raise ApiError(f"NOT_FOUND: change {cid} is not in the sheet's queue: it never arrived, or the row was removed. Check the account, then propose again.")
    if out["status"] == "approved":
        pre = out["preview"]
        note = f" A preview run of the script says: {pre.get('status')} {pre.get('error', '')}".rstrip() + "." if pre else ""
        return (f"WAITING {cid}: queued at {hm(prop.get('queued_at'))}, the Ads script has not applied it yet (last run {hm(b.meta().get('last_run_end'))}). "
                f"To apply it now: {RUN_HINT}.{note}")
    res, live = out["result"], [i for i in prop["items"] if not i["refused"]]
    if out["status"] == "running":
        return (f"UNKNOWN {cid}: the Ads script started this change and has not written the result. If it is running now, the result comes within minutes: call ads_apply again. "
                "If this answer stays the same for 30 minutes, the script stopped in the middle. It will NOT be tried again: look in the account before you propose anything again.")
    if out["status"] == "unknown" or (out["status"] == "failed" and not str(res.get("error", "")).startswith("#")):
        log = write_log(acct, prop, prop.get("approval", ""), [(i, "UNKNOWN: check it in the account") for i in live], dt.datetime.now(), "through the Ads script, result lost")
        file.unlink(missing_ok=True)
        return (f"UNKNOWN {cid}: the script got an error while or after it sent this change: {str(res.get('error', ''))[:400]}\nGoogle may have applied it. It will NOT be tried again. "
                f"Run the script once, then compare with ads_report before you propose anything again. {log}")
    if out["status"] != "done":
        file.unlink(missing_ok=True)
        return (f"NOT APPLIED {cid}: {out['status']}. {res.get('error', '')}\nNothing changed in the account. "
                "Read the reason, then propose again if the change is still wanted.")
    got = list(res.get("items") or [])
    results = [(i, got[n] if n < len(got) else "unknown (no result line from the script)") for n, i in enumerate(live)]
    when = dt.datetime.fromtimestamp(out["done_at"]) if out["done_at"] else dt.datetime.now()
    text = applied_text(acct, prop, prop.get("approval", ""), results, when, "through the Ads script")
    file.unlink(missing_ok=True)
    return text


def status(api):
    here = pathlib.Path(__file__).resolve().parent
    lines = [f"config: {HOME / 'config.json'} ({'found' if (HOME / 'config.json').exists() else 'missing'}), API {api.cfg['api_version']}",
             f"sign-in: {'saved' if api.creds else 'missing'}"]
    accts = api.cfg.get("accounts", {})
    direct = [a for a, v in accts.items() if not v.get("bridge")]
    ok = bool(api.creds)
    if api.creds and (direct or not accts):
        try:
            seen = api.list_customers()
            lines.append(f"Google lets this sign-in reach {len(seen)} account(s): " + ", ".join("…" + s[-4:] for s in seen))
        except ApiError as e:
            ok = False
            lines.append("sign-in check failed: " + str(e))
    all_ok = True
    for alias in accts:
        try:
            a = api.account(alias)
            if a.get("bridge"):
                good, text = bridge_status(api, a)
                all_ok = all_ok and good
                lines.append(text)
            elif ok:
                r = api.search(a, "SELECT customer.id, customer.descriptive_name, customer.currency_code FROM customer LIMIT 1")
                lines.append(f"account '{alias}' (…{a['customer_id'][-4:]}): OK, {g(r[0], 'customer.descriptive_name') if r else '?'}, "
                             f"{g(r[0], 'customer.currency_code') if r else '?'}, log folder {a.get('log_dir') or 'not set'}")
            else:
                all_ok = False
                lines.append(f"account '{alias}' (…{a['customer_id'][-4:]}): not tested (no working sign-in)")
        except ApiError as e:
            all_ok = False
            lines.append(f"account '{alias}': " + str(e))
    if not accts:
        all_ok = False
        lines.append("accounts: none in config.json")
    if not all_ok and (direct or not accts):
        lines.append(SETUP.format(here=here))
    lines.append(NOT_IN_API)
    return "\n".join(lines)


def bridge_status(api, a):
    head = f"account '{a['alias']}' (…{a['customer_id'][-4:]}), script route"
    try:
        b = api.bridge(a)
        m = b.meta()
    except ApiError as e:
        return False, f"{head}: {e}"
    if not m.get("last_run_end"):
        err = f" Last error: {m.get('last_error')}." if m.get("last_error") else ""
        return False, f"{head}: the sheet is reachable but the Ads script has not finished a run.{err} Install or run it: {RUN_HINT}."
    lines = [f"{head}: OK, {m.get('account_name', '?')}, {m.get('currency', '?')}, script v{m.get('script_version', '?')}, "
             f"last {m.get('last_run_mode', 'run')} {b.stamp().split(', ', 1)[-1]}, {m.get('queries_ok', 0)} queries ok, "
             f"{m.get('queries_failed', 0)} failed, log folder {a.get('log_dir') or 'not set'}"]
    good = True
    if str(m.get("customer_id", "")) != a["customer_id"]:
        good = False
        lines.append(f"  WRONG ACCOUNT: the script ran in …{str(m.get('customer_id', ''))[-4:]}")
    if m.get("last_error"):
        lines.append(f"  script error: {str(m['last_error'])[:300]}")
    lines += [f"  query refused by Google Ads: {q} -> {e}" for q, e in b.failures()]
    waiting = sorted(p.stem for p in (HOME / "queued").glob("*.json")) if (HOME / "queued").exists() else []
    if waiting:
        lines.append("  queued changes not collected yet (call ads_apply with the id): " + ", ".join(waiting))
    begun = sorted(p.stem for p in (HOME / "started").glob("*.json")) if (HOME / "started").exists() else []
    if begun:
        lines.append("  sent to Google, answer lost (call ads_apply with the id to see what the account shows): " + ", ".join(begun))
    lines.append(f"  Reads come from the last run; a new kind of read and every change wait for the next hourly run, or: {RUN_HINT}.")
    return good, "\n".join(lines)


DEFAULT_READS = [("overview", "month"), ("overview", "7d"), ("ads", "7d"), ("keywords", "7d"), ("search_terms", "7d"), ("search_terms", "30d"),
                 ("daily", "7d"), ("daily", "14d"), ("ad_groups", "7d"), ("negatives", "7d"), ("assets", "7d"), ("changes", "7d")]


class Recorder:
    def __init__(self, acct):
        self.acct, self.queries = acct, []

    def account(self, alias=None):
        return self.acct

    def search(self, acct, query):
        self.queries.append(query)
        return []

    def stamp(self, acct):
        return ""

    def prefetch(self, acct, queries):
        self.queries += list(queries)


def core_queries(acct):
    rec = Recorder(acct)
    for kind, rng in DEFAULT_READS:
        if kind == "overview":
            overview(rec, rng=rng)
        else:
            report(rec, kind, rng=rng)
    import insight
    return list(dict.fromkeys(list(W.values()) + rec.queries + insight.core_queries()))


def bridge_init(alias, sheet_id, sa_file, max_budget=None):
    cfg = config()
    if alias not in cfg["accounts"]:
        sys.exit(f"unknown account '{alias}': add it first with add-account")
    m = re.search(r"/d/([A-Za-z0-9_-]+)", sheet_id)
    cfg["accounts"][alias]["bridge"] = {"sheet_id": m[1] if m else sheet_id, "service_account": str(pathlib.Path(sa_file).expanduser())}
    if max_budget:
        cfg["accounts"][alias]["max_daily_budget"] = float(max_budget)
    (HOME / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    bridge_refresh(alias)
    print("next: python3 core.py bridge-script " + alias)


def bridge_refresh(alias):
    api = Api()
    acct = api.account(alias)
    if not acct.get("bridge"):
        sys.exit("run bridge-init first")
    b = api.bridge(acct)
    new = b.sheets.ensure_tabs()
    queries = core_queries(acct)
    added = b.register(queries, core=True)
    retired = b.retire(queries)
    print(f"sheet ready ({len(new)} tabs created, {added} standing queries added, {retired} old ones retired) for account '{alias}'")


def bridge_script(alias):
    api = Api()
    acct = api.account(alias)
    if not acct.get("bridge"):
        sys.exit("run bridge-init first")
    cap = int(round(float(acct.get("max_daily_budget") or 0) * 1e6))
    if cap <= 0:
        sys.exit("set max_daily_budget for this account first (bridge-init ALIAS SHEET SA_FILE MAX_DAILY_BUDGET)")
    src = (pathlib.Path(__file__).resolve().parent / "ads_script.js").read_text(encoding="utf-8")
    out = HOME / f"ads-script-{alias}.js"
    out.write_text(src.replace("__SHEET_ID__", acct["bridge"]["sheet_id"]).replace("__CUSTOMER_ID__", acct["customer_id"])
                   .replace("__MAX_DAILY_BUDGET_MICROS__", str(cap)), encoding="utf-8")
    print(f"script written to {out}\npaste it in {RUN_HINT.rsplit(' > ', 2)[0]} > + New script, name it 'Ads MCP bridge', authorize, preview, then set Frequency to Hourly")


def main(argv):
    if len(argv) >= 4 and argv[1] == "add-account":
        cfg = config()
        cid = re.sub(r"\D", "", argv[3])
        if len(cid) != 10:
            sys.exit("customer id must have 10 digits")
        cfg["accounts"][argv[2]] = {"customer_id": cid, "name": argv[4] if len(argv) > 4 else argv[2], "log_dir": argv[5] if len(argv) > 5 else ""}
        cfg.setdefault("default", argv[2])
        HOME.mkdir(parents=True, exist_ok=True)
        (HOME / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"saved account '{argv[2]}' in {HOME / 'config.json'}")
    elif len(argv) >= 2 and argv[1] == "status":
        print(status(Api()))
    elif len(argv) >= 5 and argv[1] == "bridge-init":
        bridge_init(argv[2], argv[3], argv[4], argv[5] if len(argv) > 5 else None)
    elif len(argv) >= 3 and argv[1] == "bridge-refresh":
        bridge_refresh(argv[2])
    elif len(argv) >= 3 and argv[1] == "bridge-script":
        bridge_script(argv[2])
    else:
        print('usage: core.py status | core.py add-account ALIAS CUSTOMER_ID "NAME" "/path/to/change-log-folder" | '
              'core.py bridge-init ALIAS SHEET_ID_OR_URL SERVICE_ACCOUNT.json [MAX_DAILY_BUDGET] | core.py bridge-refresh ALIAS | core.py bridge-script ALIAS')


if __name__ == "__main__":
    main(sys.argv)
