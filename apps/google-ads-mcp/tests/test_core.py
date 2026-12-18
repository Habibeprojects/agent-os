import datetime as dt
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import unittest

TMP = pathlib.Path(tempfile.mkdtemp(prefix="gads-mcp-test-"))
os.environ["GADS_MCP_HOME"] = str(TMP / "home")
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import brief  # noqa: E402
import core  # noqa: E402

TODAY = dt.date.today()
FR = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
DEP, END = TODAY + dt.timedelta(days=45), TODAY + dt.timedelta(days=20)
DEP_FR = f"{DEP.day} {FR[DEP.month]}"
ANSWERS = {"product": "Istanbul 8 jours, vol et hotel 4 etoiles depuis Casablanca", "goal": "vendre 10 places", "prices": {"double": 8300, "enfant": 6900},
           "currency": "MAD", "duration": "8 jours, 7 nuits", "price_until": END.isoformat(), "dates": [DEP.isoformat()], "book_by": END.isoformat(), "included": ["vol RAM", "hotel 4 etoiles", "petit dejeuner", "guide arabe"],
           "not_included": ["repas du midi", "visa"], "daily_budget": 400, "total_budget": 1500, "sale_value": 1000, "close_rate": 2, "audience": "familles et couples",
           "why_us": ["vol direct", "guide arabe"], "objections": ["paiement en 2 fois ?"], "languages": ["fr", "ar"], "places": ["Maroc"], "competitors": ["X"],
           "landing_url": ["https://example.com/fr/x"], "tracking": "clic WhatsApp, teste le 17 dec", "reply_by": "Amina, lun-sam 9-19", "proof": ["Google 5/5, 60 avis"],
           "never_say": ["visa garanti"], "images": "dossier Drive", "seats": 5, "start_date": TODAY.isoformat(), "end_date": END.isoformat(),
           "tried_before": "rien", "approver": "the owner"}
PAGE = (200, f'<html lang="fr"><body>Voyage Istanbul 8 jours, hôtel 4 étoiles, 8&nbsp;300 DH, enfant 6 900 DH, départ {DEP_FR}, 60 avis Google <a href="https://wa.me/212">WhatsApp</a></body></html>')
HEADS = ["Voyage Istanbul 8 jours", "Prix voyage Istanbul", "Istanbul dès 8 300 DH", f"Départ le {DEP_FR}", "Avis Google 5/5", "Vol RAM inclus", "Idéal en famille",
         "Réservez sur WhatsApp", "Hôtel 4 étoiles", "Guide arabe sur place", "Enfant : 6 900 DH", "60 avis de voyageurs", "Petit-déjeuner inclus", "Agence à Agadir", "Une question ?"]
DESCS = ["Vol, hôtel 4 étoiles et petit-déjeuner. 8 jours à Istanbul.", "Réservez sur WhatsApp, réponse rapide.", "Guide arabe et vol direct depuis Casablanca.", "Noté 5/5 par 60 clients sur Google."]
GOOD_AD = {"op": "rsa", "ad_group": 10, "url": "https://example.com/fr/x", "headlines": HEADS, "descriptions": DESCS, "path": ["istanbul"]}


def ready_brief(offer="istanbul", alias="ad", **over):
    acct = {"alias": alias, "name": "Client A"}
    brief.view(core.HOME, acct, offer, dict(ANSWERS, **over))
    return brief.view(core.HOME, acct, offer, confirm="oui, c'est bon")

CID = "1234567890"
SECRET = "-".join(["refresh", "SECRET", "value"])


class Fake:
    def __init__(self):
        b1, b2 = f"customers/{CID}/campaignBudgets/9", f"customers/{CID}/campaignBudgets/8"
        self.budgets = {b1: "330000000", b2: "25000000"}
        self.camps = {111: {"name": "Turquie Istanbul - Search - Maroc", "status": "ENABLED", "budget": b1, "strategy": "TARGET_CPA", "tcpa": "40000000",
                            "impr": 2226, "clicks": 490, "cost": 1758470000, "conv": 34, "lost_budget": 0.0024},
                      222: {"name": "Turquie vol + hotel", "status": "PAUSED", "budget": b2, "strategy": "TARGET_SPEND", "cap": "5000000",
                            "impr": 4, "clicks": 2, "cost": 3440000, "conv": 0, "lost_budget": 0.82}}
        self.groups = {10: {"camp": 111, "name": "Istanbul", "status": "ENABLED"}}
        self.ads = {(10, 501): {"status": "ENABLED", "impr": 900, "clicks": 90}, (10, 502): {"status": "ENABLED", "impr": 20, "clicks": 1},
                    (10, 503): {"status": "PAUSED", "impr": 0, "clicks": 0}}
        self.kws = {(10, 71): {"text": "voyage istanbul", "match": "EXACT", "status": "ENABLED"}}
        self.negs = {111: [("billet", "PHRASE")], 222: []}
        self.group_negs, self.shared = {}, []
        self.terms = [{"camp": 111, "term": "voyage istanbul prix", "clicks": 5, "conv": 1}, {"camp": 111, "term": "emploi istanbul", "clicks": 4, "conv": 0}]
        self.applied, self.validated, self.queries, self.fail_mutate = [], 0, [], None

    def __call__(self, method, url, headers, body=None, timeout=90):
        if url.startswith("https://example.com"):
            self.fetched = getattr(self, "fetched", []) + [url]
            return getattr(self, "page", PAGE)
        if url == core.TOKEN_URL:
            assert body["refresh_token"] == SECRET
            return 200, json.dumps({"access_token": "tok", "expires_in": 3600})
        assert headers["Authorization"] == "Bearer tok"
        if url.endswith("customers:listAccessibleCustomers"):
            return 200, json.dumps({"resourceNames": [f"customers/{CID}"]})
        if url.endswith("googleAds:searchStream"):
            self.queries.append(body["query"])
            return 200, json.dumps([{"results": self.search(body["query"])}])
        if url.endswith("googleAds:mutate"):
            if self.fail_mutate:
                return 400, json.dumps({"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "Request contains an invalid argument.", "details": [
                    {"errors": [{"errorCode": {"policyFindingError": "POLICY_FINDING"}, "message": self.fail_mutate}], "requestId": "req-1"}]}})
            if body["validateOnly"]:
                self.validated += 1
                return 200, "{}"
            return 200, json.dumps({"mutateOperationResponses": [self.mutate(op) for op in body["mutateOperations"]]})
        return 404, "{}"

    def camp_row(self, i, extra=None):
        c = self.camps[i]
        row = {"campaign": {"id": str(i), "name": c["name"], "status": c["status"], "primaryStatus": "ELIGIBLE", "advertisingChannelType": "SEARCH",
                            "biddingStrategyType": c["strategy"], "campaignBudget": c["budget"], "targetCpa": {"targetCpaMicros": c.get("tcpa", "0")},
                            "targetSpend": {"cpcBidCeilingMicros": c.get("cap", "0")}},
               "campaignBudget": {"amountMicros": self.budgets[c["budget"]]},
               "metrics": {"impressions": str(c["impr"]), "clicks": str(c["clicks"]), "costMicros": str(c["cost"]), "conversions": c["conv"],
                           "searchBudgetLostImpressionShare": c["lost_budget"], "searchRankLostImpressionShare": 0.48, "searchImpressionShare": 0.51}}
        row.update(extra or {})
        return row

    def search(self, q):
        res = re.search(r"FROM (\w+)", q)[1]
        num = lambda pat: (lambda m: int(m[1]) if m else None)(re.search(pat, q))
        camp, ag, ad, crit = num(r"campaign\.id = (\d+)"), num(r"ad_group\.id = (\d+)"), num(r"ad_group_ad\.ad\.id = (\d+)"), num(r"criterion_id = (\d+)")
        like = re.search(r"campaign\.name LIKE '%(.*?)%'", q)
        camps = [i for i, c in self.camps.items() if (camp is None or i == camp) and (not like or like[1] in c["name"])]
        if res == "customer":
            return [{"customer": {"id": CID, "descriptiveName": "Client A", "currencyCode": "MAD"}}]
        if res == "campaign":
            if "segments.date," in q:
                return [dict(self.camp_row(i), segments={"date": f"2026-12-1{d}"}) for i in camps for d in range(3)]
            return [self.camp_row(i) for i in camps]
        if res == "ad_group":
            name = re.search(r"ad_group\.name = '(.*?)'", q)
            return [{"campaign": {"id": str(g["camp"]), "name": self.camps[g["camp"]]["name"]}, "adGroup": {"id": str(i), "name": g["name"], "status": g["status"]},
                     "metrics": {"impressions": "920", "clicks": "91", "costMicros": "300000000", "conversions": 6}}
                    for i, g in self.groups.items() if (ag is None or i == ag) and g["camp"] in camps and (not name or name[1] == g["name"])]
        if res == "ad_group_ad":
            only_on = "ad_group_ad.status = 'ENABLED'" in q
            return [{"campaign": {"id": str(self.groups[a]["camp"]), "name": self.camps[self.groups[a]["camp"]]["name"]},
                     "adGroup": {"id": str(a), "name": self.groups[a]["name"], "status": "ENABLED"},
                     "adGroupAd": {"status": v["status"], "adStrength": "GOOD", "policySummary": {"approvalStatus": "APPROVED"},
                                   "ad": {"id": str(b), "finalUrls": ["https://example.com/fr/x?utm_content=jan27-prix"],
                                          "responsiveSearchAd": {"headlines": [{"text": v.get("text", "Voyage Istanbul"), "pinnedField": "HEADLINE_1"}]}}},
                     "metrics": {"impressions": str(v["impr"]), "clicks": str(v["clicks"]), "costMicros": "1000000", "conversions": 0}}
                    for (a, b), v in self.ads.items() if (ag is None or a == ag) and (ad is None or b == ad) and (not only_on or v["status"] == "ENABLED")]
        if res == "ad_group_criterion" and "negative = TRUE" in q:
            return [{"campaign": {"id": str(self.groups[a]["camp"])}, "adGroup": {"id": str(a)}, "adGroupCriterion": {"keyword": {"text": t, "matchType": m}}}
                    for a, rows in self.group_negs.items() for t, m in rows]
        if res == "shared_criterion":
            return [{"sharedSet": {"id": "5", "name": "Emploi"}, "sharedCriterion": {"keyword": {"text": t, "matchType": m}}} for t, m in self.shared]
        if res == "campaign_shared_set":
            return [{"campaign": {"id": "111"}, "sharedSet": {"id": "5", "name": "Emploi"}}] if self.shared else []
        if res in ("ad_group_criterion", "keyword_view"):
            return [{"campaign": {"id": str(self.groups[a]["camp"]), "name": self.camps[self.groups[a]["camp"]]["name"]},
                     "adGroup": {"id": str(a), "name": self.groups[a]["name"], "status": self.groups[a]["status"]},
                     "adGroupCriterion": {"criterionId": str(k), "status": v["status"], "keyword": {"text": v["text"], "matchType": v["match"]},
                                          "qualityInfo": {"qualityScore": 10}},
                     "metrics": {"impressions": "500", "clicks": "50", "costMicros": "200000000", "conversions": 4}}
                    for (a, k), v in self.kws.items() if (ag is None or a == ag) and (crit is None or k == crit) and self.groups[a]["camp"] in camps]
        if res == "campaign_criterion":
            return [{"campaign": {"id": str(i), "name": self.camps[i]["name"]}, "campaignCriterion": {"keyword": {"text": t, "matchType": m}}}
                    for i in camps for t, m in self.negs[i]]
        if res == "search_term_view":
            return [{"campaign": {"id": str(t["camp"]), "name": self.camps[t["camp"]]["name"]}, "adGroup": {"name": "Istanbul"}, "searchTermView": {"searchTerm": t["term"], "status": "NONE"},
                     "metrics": {"impressions": "30", "clicks": str(t["clicks"]), "costMicros": "9000000", "conversions": t["conv"]}}
                    for t in self.terms if t["camp"] in camps]
        return []

    def mutate(self, op):
        key, body = next(iter(op.items()))
        self.applied.append(op)
        if "update" in body:
            rn = body["update"]["resourceName"]
            tail = rn.split("/")[-1]
            if key == "campaignOperation":
                c = self.camps[int(tail)]
                c["status"] = body["update"].get("status", c["status"])
                if "targetCpa" in body["update"]:
                    c["tcpa"] = body["update"]["targetCpa"]["targetCpaMicros"]
                if "targetSpend" in body["update"]:
                    c["cap"] = body["update"]["targetSpend"]["cpcBidCeilingMicros"]
            elif key == "campaignBudgetOperation":
                self.budgets[rn] = body["update"]["amountMicros"]
            elif key == "adGroupAdOperation":
                a, b = tail.split("~")
                self.ads[(int(a), int(b))]["status"] = body["update"]["status"]
            elif key == "adGroupOperation":
                self.groups[int(tail)]["status"] = body["update"]["status"]
            elif key == "adGroupCriterionOperation":
                a, b = tail.split("~")
                self.kws[(int(a), int(b))]["status"] = body["update"]["status"]
            return {key.replace("Operation", "Result"): {"resourceName": rn}}
        return {key.replace("Operation", "Result"): {"resourceName": f"customers/{CID}/new/{9000 + len(self.applied)}"}}


def make(log_dir=None, **acct):
    fake = Fake()
    ready_brief()
    a = {"customer_id": "123-456-7890", "name": "Client A", "log_dir": str(log_dir or TMP / "logs")}
    a.update(acct)
    api = core.Api({"api_version": "v26", "accounts": {"ad": a}, "default": "ad"}, {"client_id": "c", "client_secret": "s", "refresh_token": SECRET}, fake)
    return api, fake


def change_id(text):
    return re.search(r"change_id ([0-9a-f]{6})", text)[1]


class Reports(unittest.TestCase):
    def test_overview(self):
        api, fake = make()
        out = core.overview(api)
        self.assertIn("1 of 2 campaigns enabled, enabled budgets 330.00/day", out)
        self.assertIn("111\tTurquie Istanbul - Search - Maroc\tELIGIBLE\tSearch\t330.00\ttCPA 40.00\t2226\t490\t22.0%\t1758.47\t34\t51.72\t51.0%\t0.2%\t48.0%", out)
        self.assertIn("MaxClicks cap 5.00", out)
        self.assertTrue(out.strip().splitlines()[-1].startswith("TOTAL\t2230\t492"))
        self.assertEqual(api.calls, 1)

    def test_ads_report_hides_dead_rows_and_counts_enabled(self):
        api, _ = make()
        out = core.report(api, "ads", campaign="111")
        self.assertIn("10~501", out)
        self.assertNotIn("10~503", out)
        self.assertIn("enabled ads per ad group: Turquie Istanbul - Search - Maroc > Istanbul: 2", out)
        self.assertIn("pin: Voyage Istanbul\tjan27-prix", out)
        self.assertIn("10~503", core.report(api, "ads", campaign="111", show_all=True))

    def test_search_terms_flags(self):
        api, _ = make()
        out = core.report(api, "search_terms", campaign="Istanbul")
        self.assertIn("+\tvoyage istanbul prix", out)
        self.assertIn("W\temploi istanbul", out)

    def test_other_reports_run(self):
        api, _ = make()
        self.assertIn("[voyage istanbul]", core.report(api, "keywords"))
        self.assertIn('"billet"', core.report(api, "negatives"))
        self.assertIn("2026-12-10", core.report(api, "daily", campaign="111"))
        self.assertIn("Istanbul", core.report(api, "ad_groups"))
        core.report(api, "assets")
        core.report(api, "changes", rng="7d")
        self.assertIn("name\tstatus", core.query(api, "SELECT campaign.name, campaign.status FROM campaign"))

    def test_bad_inputs(self):
        api, _ = make()
        for call in (lambda: core.report(api, "nope"), lambda: core.report(api, "ads", rng="lastweek"), lambda: core.query(api, "DROP x")):
            with self.assertRaises(core.ApiError):
                call()


class Changes(unittest.TestCase):
    def test_pause_campaign_end_to_end(self):
        logs = TMP / "logs-pause"
        api, fake = make(logs)
        pre = core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "paused"}], note="stop all")
        self.assertIn("ENABLED -> PAUSED", pre)
        self.assertEqual(fake.validated, 1)
        self.assertEqual(fake.applied, [])
        self.assertEqual(fake.camps[111]["status"], "ENABLED")
        out = core.apply(api, change_id(pre), "stop all google ads ok")
        self.assertEqual(fake.camps[111]["status"], "PAUSED")
        self.assertIn("verified", out)
        self.assertIn("1 of 1 verified", out)
        log = next(logs.glob("*-google-changes.md")).read_text(encoding="utf-8")
        self.assertIn('the owner: "stop all google ads ok"', log)
        self.assertIn("ENABLED → PAUSED | verified", log)
        with self.assertRaises(core.ApiError):
            core.apply(api, change_id(pre), "again")

    def test_never_removes(self):
        api, fake = make()
        with self.assertRaises(core.ApiError) as e:
            core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "REMOVED"}])
        self.assertIn("never removes", str(e.exception))

    def test_apply_needs_approval_and_fresh_state(self):
        api, fake = make()
        pre = core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "PAUSED"}])
        with self.assertRaises(core.ApiError):
            core.apply(api, change_id(pre), "")
        fake.camps[111]["status"] = "PAUSED"
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, change_id(pre), "yes")
        self.assertIn("STATE_CHANGED", str(e.exception))
        self.assertEqual(fake.applied, [])

    def test_expired_proposal(self):
        api, fake = make()
        pid = change_id(core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "PAUSED"}]))
        p = core.HOME / "pending" / f"{pid}.json"
        d = json.loads(p.read_text())
        d["created"] = time.time() - 3600
        p.write_text(json.dumps(d))
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, pid, "yes")
        self.assertIn("EXPIRED", str(e.exception))
        self.assertEqual(fake.applied, [])

    def test_already_paused_is_no_change(self):
        api, fake = make()
        out = core.propose(api, [{"op": "status", "type": "campaign", "id": 222, "to": "PAUSED"}])
        self.assertIn("REFUSED: already paused", out)
        self.assertIn("Nothing to apply", out)
        self.assertEqual(fake.validated, 0)

    def test_pausing_the_serving_ad_stops(self):
        api, _ = make()
        out = core.propose(api, [{"op": "status", "type": "ad", "id": "10~501", "to": "PAUSED"}])
        self.assertIn("STOP (never-miss rule 9): ad 501 is the one that serves", out)
        self.assertIn("14d: 900 impressions of 920", out)
        weak = core.propose(api, [{"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}])
        self.assertNotIn("STOP", weak)

    def test_zero_enabled_ads_stops(self):
        api, _ = make()
        out = core.propose(api, [{"op": "status", "type": "ad", "id": "10~501", "to": "PAUSED"}, {"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}])
        self.assertIn("would have 0 enabled ads", out)

    def test_budget_raise_says_budget_is_not_the_limit(self):
        api, fake = make()
        pre = core.propose(api, [{"op": "budget", "campaign": 111, "daily": 400}])
        self.assertIn("330.00 -> 400.00\tSPENDS MONEY", pre)
        self.assertIn("The budget is not the limit", pre)
        self.assertIn("Funds runway is not in the API", pre)
        out = core.apply(api, change_id(pre), "Raise to 400")
        self.assertEqual(fake.budgets[f"customers/{CID}/campaignBudgets/9"], "400000000")
        self.assertIn("verified", out)

    def test_changes_take_campaign_names(self):
        api, fake = make()
        pre = core.propose(api, [{"op": "budget", "campaign": "Istanbul", "daily": 300}])
        self.assertIn('Campaign "Turquie Istanbul - Search - Maroc"', pre)
        self.assertIn("330.00 -> 300.00", pre)
        core.apply(api, change_id(pre), "ok 300")
        self.assertEqual(fake.budgets[f"customers/{CID}/campaignBudgets/9"], "300000000")
        self.assertIn("PAUSED", core.propose(api, [{"op": "status", "type": "campaign", "id": "Istanbul", "to": "PAUSED"}]))
        for op, key in (("budget", "daily"), ("target_cpa", "value")):
            with self.assertRaises(core.ApiError) as e:
                core.propose(api, [{"op": op, "campaign": "Turquie", key: 30}])
            self.assertIn("AMBIGUOUS", str(e.exception))

    def test_a_misspelled_field_is_refused(self):
        api, fake = make()
        with self.assertRaises(core.ApiError) as e:
            core.propose(api, [{"op": "negative", "campaign": 111, "text": "visa", "macth": "EXACT"}])
        self.assertIn("'macth'", str(e.exception))
        self.assertEqual(set(core.FIELDS), set(core.CHANGES))

    def test_budget_cap_from_config(self):
        api, fake = make(max_daily_budget=350)
        out = core.propose(api, [{"op": "budget", "campaign": 111, "daily": 400}])
        self.assertIn("REFUSED: above this account's max_daily_budget", out)
        self.assertEqual(fake.validated, 0)

    def test_target_cpa_and_wrong_strategy(self):
        api, fake = make()
        pre = core.propose(api, [{"op": "target_cpa", "campaign": 111, "value": 45}])
        self.assertIn("40.00 -> 45.00", pre)
        core.apply(api, change_id(pre), "ok 45")
        self.assertEqual(fake.camps[111]["tcpa"], "45000000")
        with self.assertRaises(core.ApiError):
            core.propose(api, [{"op": "max_cpc", "campaign": 111, "value": 6}])

    def test_negative_that_blocks_a_keyword_is_refused(self):
        api, fake = make()
        out = core.propose(api, [{"op": "negative", "campaign": 111, "text": "istanbul", "match": "phrase"},
                                 {"op": "negative", "campaign": 111, "text": "emploi", "match": "phrase"},
                                 {"op": "negative", "campaign": 111, "text": "billet", "match": "phrase"},
                                 {"op": "negative", "campaign": 111, "text": "prix", "match": "phrase"}])
        self.assertIn("REFUSED: it would block active keywords: voyage istanbul", out)
        self.assertIn("REFUSED: already a negative there", out)
        self.assertIn("REFUSED: it would block searches that converted", out)
        self.assertIn("blocks 1 searches, 4 clicks, 0 conversions", out)
        core.apply(api, change_id(out), "add emploi")
        self.assertEqual(len(fake.applied), 1)
        self.assertEqual(fake.applied[0]["campaignCriterionOperation"]["create"]["keyword"], {"text": "emploi", "matchType": "PHRASE"})

    def test_keyword_rules(self):
        api, _ = make()
        with self.assertRaises(core.ApiError) as e:
            core.propose(api, [{"op": "keyword", "ad_group": 10, "text": "istanbul", "match": "broad"}])
        self.assertIn("broad match stays off", str(e.exception))
        out = core.propose(api, [{"op": "keyword", "ad_group": 10, "text": "billet istanbul", "match": "exact"},
                                 {"op": "keyword", "ad_group": 10, "text": "voyage istanbul", "match": "exact"},
                                 {"op": "keyword", "ad_group": 10, "text": "sejour istanbul", "match": "exact"}])
        self.assertIn('REFUSED: the campaign negative "billet" would block it', out)
        self.assertIn("REFUSED: already in the ad group", out)
        self.assertIn("[sejour istanbul] (paused)", out)

    def test_rsa_copy_limits(self):
        api, fake = make(banned=["croisière"])
        heads = [{"text": HEADS[0], "pin": 1}, {"text": HEADS[1], "pin": 1}] + HEADS[2:]
        ok = dict(GOOD_AD, headlines=heads)
        long = dict(ok, headlines=["x" * 31] + HEADS[1:])
        banned = dict(ok, descriptions=["Une croisière au Bosphore."] + DESCS[1:])
        countdown = dict(ok, headlines=["Fin dans {COUNTDOWN(" + END.isoformat() + " 23:59:59,6)}"] + HEADS[1:])
        out = core.propose(api, [ok, long, banned, countdown, dict(ok, url="http://example.com")])
        lines = out.splitlines()
        self.assertIn("Voyage Istanbul 8 jours +14h/4d (paused)", lines[2])
        self.assertIn("headline is 31 chars (max 30)", lines[3])
        self.assertIn("banned claim 'croisière'", lines[4])
        self.assertNotIn("REFUSED", lines[5])
        self.assertIn("final url must start with https://", lines[6])
        core.apply(api, change_id(out), "yes build")
        made = fake.applied[0]["adGroupAdOperation"]["create"]
        self.assertEqual(made["status"], "PAUSED")
        self.assertEqual(made["ad"]["responsiveSearchAd"]["headlines"][0], {"text": "Voyage Istanbul 8 jours", "pinnedField": "HEADLINE_1"})

    def test_plan_builds_a_paused_group(self):
        api, fake = make()
        plan = {"campaigns": {"Turquie Istanbul - Search - Maroc": {"suffix": "utm_source=google"}},
                "ad_groups": [{"campaign": "Turquie Istanbul - Search - Maroc", "name": "Agence Turquie", "url": "https://example.com/fr/turkey", "path": ["turquie"],
                               "keywords": [{"kw": "agence voyage turquie", "match": "exact+phrase"}],
                               "headlines": ["Agence Voyage Turquie", "Agence de voyage Turquie"] + HEADS[2:], "descriptions": DESCS,
                               "sitelinks": [{"text": f"{DEP.day}/{DEP.month} : 8 300 DH", "url": "https://example.com/fr/x", "d1": "Istanbul 8 jours", "d2": "Vol RAM inclus"}]}],
                "negatives": [{"campaign": "*", "keyword": "pdf", "match": "phrase"}]}
        path = TMP / "plan.json"
        path.write_text(json.dumps(plan), encoding="utf-8")
        pre = core.propose(api, plan_path=str(path))
        self.assertIn("Agence Turquie (paused)", pre)
        self.assertIn("dry run passed for 7 operations", pre)
        out = core.apply(api, change_id(pre), "Yes, build both")
        self.assertIn("6 of 6 verified", out)
        group = fake.applied[0]["adGroupOperation"]["create"]
        self.assertEqual((group["status"], group["finalUrlSuffix"]), ("PAUSED", "utm_source=google"))
        self.assertEqual(fake.applied[1]["adGroupCriterionOperation"]["create"]["adGroup"], group["resourceName"])
        self.assertTrue(group["resourceName"].endswith("/-1"))

    def test_batch_limit(self):
        api, fake = make()
        fake.kws = {(10, 100 + n): {"text": f"voyage {n}", "match": "EXACT", "status": "ENABLED"} for n in range(26)}
        with self.assertRaises(core.ApiError) as e:
            core.propose(api, [{"op": "status", "type": "keyword", "id": f"10~{100 + n}", "to": "PAUSED"} for n in range(26)])
        self.assertIn("At most 25 per approval", str(e.exception))

    def test_google_rejection_saves_nothing(self):
        api, fake = make()
        fake.fail_mutate = "A policy was violated."
        out = core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "PAUSED"}])
        self.assertIn("GOOGLE REJECTED THE DRY RUN", out)
        self.assertIn("policyFindingError=POLICY_FINDING: A policy was violated.", out)
        self.assertNotIn("change_id", out)


class Safety(unittest.TestCase):
    def test_no_secret_in_any_output(self):
        api, fake = make()
        texts = [core.status(api), core.overview(api), core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "PAUSED"}])]
        api2 = core.Api({"api_version": "v26", "accounts": {}}, {"client_id": "c", "client_secret": "s", "refresh_token": SECRET},
                        lambda *a, **k: (400, json.dumps({"error": "invalid_grant"})))
        try:
            api2.token()
        except core.ApiError as e:
            texts.append(str(e))
        self.assertIn("SIGN_IN_EXPIRED", texts[-1])
        for t in texts:
            self.assertNotIn(SECRET, t)
            self.assertNotIn("Bearer", t)

    def test_status_without_setup_lists_the_steps(self):
        api = core.Api({"api_version": "v26", "accounts": {}}, {})
        api.creds = None
        out = core.status(api)
        self.assertIn("sign-in: missing", out)
        self.assertIn("apply for Explorer", out)
        with self.assertRaises(core.ApiError):
            core.overview(api)

    def test_mcp_stdio(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ads_status", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "ads_overview", "arguments": {}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "ads_query", "arguments": {"query": "SELECT campaign.id FROM campaign"}}},
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "ads_apply", "arguments": {"change_id": "abc123"}}},
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "ads_propose", "arguments": {"changes": "pause all"}}}]
        env = dict(os.environ, GADS_MCP_HOME=str(TMP / "empty-home"), PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, str(ROOT / "server.py")], input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, env=env, timeout=30)
        out = [json.loads(line) for line in p.stdout.strip().splitlines()]
        self.assertEqual([o["id"] for o in out], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(out[0]["result"]["protocolVersion"], "2025-06-18")
        names = [t["name"] for t in out[1]["result"]["tools"]]
        self.assertEqual(names, ["ads_status", "ads_overview", "ads_report", "ads_query", "ads_brief", "ads_audit", "ads_winners", "ads_keywords",
                                 "ads_propose", "ads_apply", "ads_undo"])
        self.assertIn("Setup steps", out[2]["result"]["content"][0]["text"])
        self.assertTrue(out[3]["result"]["isError"])
        self.assertIn("NO_ACCOUNT", out[3]["result"]["content"][0]["text"])
        for n, want in ((4, "does not know 'query'"), (5, "needs user_approval"), (6, "changes must be array")):
            self.assertTrue(out[n]["result"]["isError"])
            self.assertIn(want, out[n]["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
