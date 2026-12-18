import copy
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time
import unittest
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_core import CID, TMP, Fake, change_id, ready_brief  # noqa: E402
import bridge  # noqa: E402
import core  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE, OPENSSL = shutil.which("node"), shutil.which("openssl")
SHEET = "sheet-abc"
CAP = 400
MONEY_QUERY = re.search(r'fetchRows\("(SELECT campaign\.id, campaign\.status.*?)"\)', (ROOT / "ads_script.js").read_text(encoding="utf-8"))[1]
KEY = TMP / "sa-key.pem"
SA = TMP / "sa.json"
SCRIPT = TMP / "ads-script.js"


def setup_files():
    if not KEY.exists():
        subprocess.run([OPENSSL, "genrsa", "-out", str(KEY), "2048"], check=True, capture_output=True)
    SA.write_text(json.dumps({"client_email": "bot@proj.iam.gserviceaccount.com", "token_uri": "https://oauth2.googleapis.com/token",
                              "private_key": KEY.read_text()}), encoding="utf-8")
    SCRIPT.write_text((ROOT / "ads_script.js").read_text(encoding="utf-8").replace("__SHEET_ID__", SHEET).replace("__CUSTOMER_ID__", CID)
                      .replace("__MAX_DAILY_BUDGET_MICROS__", str(CAP * 1000000)), encoding="utf-8")


class FakeSheets:
    def __init__(self):
        self.tabs, self.jwts, self.writes = {}, [], 0

    def __call__(self, method, url, headers, body=None):
        if url == "https://oauth2.googleapis.com/token":
            assert body["grant_type"] == "urn:ietf:params:oauth:grant-type:jwt-bearer"
            self.jwts.append(body["assertion"])
            return 200, json.dumps({"access_token": "sheet-tok", "expires_in": 3600})
        assert headers["Authorization"] == "Bearer sheet-tok"
        base = f"{bridge.SHEETS}/{SHEET}"
        assert url.startswith(base), url
        rest = url[len(base):]
        if method == "GET" and rest.startswith("?fields="):
            return 200, json.dumps({"sheets": [{"properties": {"title": t}} for t in self.tabs]})
        if method == "POST" and rest == ":batchUpdate":
            for r in body["requests"]:
                self.tabs[r["addSheet"]["properties"]["title"]] = []
            return 200, "{}"
        if method == "GET" and rest.startswith("/values:batchGet?"):
            ranges = urllib.parse.parse_qs(rest.split("?", 1)[1])["ranges"]
            return 200, json.dumps({"valueRanges": [{"values": [r for r in self.tabs.get(t, [])]} for t in ranges]})
        m = re.fullmatch(r"/values/([^:?]+)(:append)?\?(.*)", rest)
        assert m and "valueInputOption=RAW" in m[3], rest
        tab, _, cell = urllib.parse.unquote(m[1]).partition("!")
        self.writes += 1
        if m[2]:
            self.tabs[tab].extend([list(r) for r in body["values"]])
            return 200, "{}"
        col, row = re.fullmatch(r"([A-Z])(\d+)", cell).groups()
        for dr, vals in enumerate(body["values"]):
            r = int(row) - 1 + dr
            while len(self.tabs[tab]) <= r:
                self.tabs[tab].append([])
            line = self.tabs[tab][r]
            for dc, v in enumerate(vals):
                c = ord(col) - 65 + dc
                while len(line) <= c:
                    line.append("")
                line[c] = v
        return 200, "{}"


def make(**acct):
    setup_files()
    ready_brief()
    sheets, ads = FakeSheets(), Fake()
    a = {"customer_id": "123-456-7890", "name": "Client A", "log_dir": str(TMP / "logs-bridge"), "max_daily_budget": CAP,
         "bridge": {"sheet_id": SHEET, "service_account": str(SA)}}
    a.update(acct)
    api = core.Api({"api_version": "v26", "accounts": {"ad": a}, "default": "ad"}, None, sheets)
    b = api.bridge(api.account("ad"))
    b.sheets.ensure_tabs()
    b.register(core.core_queries(api.account("ad")), core=True)
    return api, sheets, ads


def run_script(api, sheets, ads, preview=False, fail=None, customer="123-456-7890", errors=()):
    norm = lambda q: " ".join(bridge.resolve_dates(str(q)).split())
    queries = [r[1] for r in sheets.tabs["standing"][1:]] + [MONEY_QUERY]
    payloads = {}
    for r in sheets.tabs["payloads"][1:]:
        payloads.setdefault(r[0], []).append(r[3])
    ops = []
    for r in sheets.tabs["queue"][1:]:
        if r[3] == "approved" and r[0] in payloads:
            try:
                items = json.loads(bridge.unchunk(payloads[r[0]]))["items"]
            except ValueError:
                continue
            queries += [i["check"]["query"] for i in items if i.get("check")]
            ops += [op for i in items for op in i["ops"]]
    after = copy.deepcopy(ads)
    for op in ops:
        try:
            after.mutate(op)
        except (KeyError, ValueError, AttributeError):
            pass
    table = lambda f: {norm(q): ({"__error": "QueryError.UNRECOGNIZED_FIELD: bad field"} if any(e in q for e in errors) else f.search(norm(q))) for q in queries}
    state = TMP / f"state-{time.time_ns()}.json"
    state.write_text(json.dumps({"sheet_id": SHEET, "tabs": sheets.tabs, "ads": {"preview": preview, "customer": customer, "fail_mutate": fail,
                                                                                "before": table(ads), "after": table(after)}}), encoding="utf-8")
    p = subprocess.run([NODE, str(ROOT / "tests" / "run_script.mjs"), str(SCRIPT), str(state)], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    out = json.loads(state.read_text(encoding="utf-8"))
    sheets.tabs = out["tabs"]
    if out["ads"]["mutated"]:
        for call in out["ads"]["mutate_calls"]:
            for op in call["ops"]:
                ads.mutate(op)
    api._bridges.clear()
    return out["ads"]


def raw_queue(sheets, cid, items, approval="yes", created=None, customer=CID):
    sheets.tabs["payloads"].append([cid, 1, 1, "J:" + json.dumps({"items": items})])
    sheets.tabs["queue"].append([cid, customer, created or int(time.time()), "approved", approval, "", 1, "", "", ""])


def queue_row(sheets, cid):
    return next(r for r in sheets.tabs["queue"][1:] if r[0] == cid)


@unittest.skipUnless(NODE and OPENSSL, "needs node and openssl")
class BridgeTests(unittest.TestCase):
    def test_a_change_is_claimed_before_google_is_called(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        cid = change_id(core.propose(api, [{"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}]))
        core.apply(api, cid, "pause it")
        info = run_script(api, sheets, ads)
        self.assertEqual((info["claimed"], info["flushed"], len(info["mutate_calls"])), (1, 1, 1))

    def test_a_row_left_running_is_never_tried_again(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        cid = change_id(core.propose(api, [{"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}]))
        core.apply(api, cid, "pause it")
        queue_row(sheets, cid)[3] = "running"
        info = run_script(api, sheets, ads)
        self.assertEqual(info["mutate_calls"], [])
        self.assertIn("UNKNOWN", core.apply(api, cid, "pause it"))
        self.assertEqual(ads.ads[(10, 502)]["status"], "ENABLED")

    def test_service_account_token_is_signed_correctly(self):
        api, sheets, _ = make()
        n, e, _ = bridge.rsa_key(KEY.read_text())
        head, claims, sig = sheets.jwts[0].split(".")
        pad = lambda s: s + "=" * (-len(s) % 4)
        em = pow(int.from_bytes(__import__("base64").urlsafe_b64decode(pad(sig)), "big"), e, n).to_bytes((n.bit_length() + 7) // 8, "big")
        self.assertTrue(em.endswith(bridge.SHA256_PREFIX + hashlib.sha256(f"{head}.{claims}".encode()).digest()))
        self.assertTrue(em.startswith(b"\x00\x01\xff"))
        c = json.loads(__import__("base64").urlsafe_b64decode(pad(claims)))
        self.assertEqual((c["iss"], c["scope"]), ("bot@proj.iam.gserviceaccount.com", bridge.SCOPE))
        self.assertEqual(len(sheets.jwts), 1)

    def test_reads_wait_for_the_first_run_then_match_the_api_numbers(self):
        api, sheets, ads = make()
        with self.assertRaises(bridge.Pending):
            core.overview(api)
        self.assertIn("has not finished a run", core.status(api))
        info = run_script(api, sheets, ads)
        self.assertFalse(any("{{" in q for q in info["searched"]))
        out = core.overview(api)
        self.assertTrue(out.startswith("data from the Ads script, "))
        self.assertIn("111\tTurquie Istanbul - Search - Maroc\tELIGIBLE\tSearch\t330.00\ttCPA 40.00\t2226\t490\t22.0%\t1758.47\t34\t51.72\t51.0%\t0.2%\t48.0%", out)
        self.assertIn("10~501", core.report(api, "ads", campaign="111"))
        self.assertIn("+\tvoyage istanbul prix", core.report(api, "search_terms", campaign="Istanbul"))
        self.assertIn('"billet"', core.report(api, "negatives"))
        core.report(api, "assets")
        self.assertIn("Google publishes this history late", core.report(api, "changes"))
        st =core.status(api)
        self.assertIn("script route: OK, Client A, MAD, script v2", st)
        self.assertIn("0 failed", st)
        self.assertNotIn("apply for Explorer", st)

    def test_a_new_query_is_added_to_the_list_and_served_after_the_next_run(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        q = "SELECT campaign.name, campaign.status FROM campaign"
        with self.assertRaises(bridge.Pending) as e:
            core.query(api, q)
        self.assertIn("Scripts > 'Ads MCP bridge' > Run", str(e.exception))
        before = len(sheets.tabs["standing"])
        with self.assertRaises(bridge.Pending):
            core.query(api, q)
        self.assertEqual(len(sheets.tabs["standing"]), before)
        run_script(api, sheets, ads)
        self.assertIn("Turquie vol + hotel\tPAUSED", core.query(api, q))

    def test_a_query_google_refuses_shows_googles_error(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads, errors=("FROM search_term_view",))
        with self.assertRaises(core.ApiError) as e:
            core.report(api, "search_terms")
        self.assertIn("GOOGLE_ADS_REFUSED_QUERY: QueryError.UNRECOGNIZED_FIELD", str(e.exception))
        self.assertIn("query refused by Google Ads: SELECT campaign.id, campaign.name, ad_group.name, search_term_view", core.status(api))

    def test_pause_goes_through_the_queue_and_is_logged(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        pre = core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "paused"}], note="stop all")
        self.assertIn("ENABLED -> PAUSED", pre)
        self.assertIn("No Google dry run on the script route", pre)
        cid = change_id(pre)
        out = core.apply(api, cid, "stop all google ads ok")
        self.assertIn(f"QUEUED {cid}", out)
        self.assertIn("NOT APPLIED YET", out)
        self.assertEqual(ads.camps[111]["status"], "ENABLED")
        self.assertIn(f"WAITING {cid}", core.apply(api, cid, "x"))
        self.assertIn(cid, core.status(api))
        info = run_script(api, sheets, ads)
        self.assertEqual(info["mutate_calls"][0]["opts"], {"partialFailure": False})
        self.assertEqual(ads.camps[111]["status"], "PAUSED")
        done = core.apply(api, cid, "x")
        self.assertIn("ENABLED -> PAUSED\tverified", done)
        self.assertIn("1 of 1 verified", done)
        log = next((TMP / "logs-bridge").glob("*-google-changes.md")).read_text(encoding="utf-8")
        self.assertIn("through the Ads script: stop all", log)
        self.assertIn('the owner: "stop all google ads ok"', log)
        with self.assertRaises(core.ApiError):
            core.apply(api, cid, "again")
        self.assertIn("PAUSED", core.overview(api).split("111\t")[1].split("\n")[0])
        run_script(api, sheets, ads)
        self.assertEqual(len(ads.applied), 1)

    def test_nothing_is_applied_when_the_account_changed_since_the_preview(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        cid = change_id(core.propose(api, [{"op": "budget", "campaign": 111, "daily": 350}]))
        core.apply(api, cid, "ok 350")
        ads.budgets[f"customers/{CID}/campaignBudgets/9"] = "200000000"
        run_script(api, sheets, ads)
        out = core.apply(api, cid, "x")
        self.assertIn("NOT APPLIED", out)
        self.assertIn("state_changed", out)
        self.assertIn("is now 200000000", out)
        self.assertEqual(ads.applied, [])

    def test_a_preview_run_checks_but_changes_nothing(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        cid = change_id(core.propose(api, [{"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}]))
        core.apply(api, cid, "pause it")
        run_script(api, sheets, ads, preview=True)
        self.assertEqual(ads.applied, [])
        self.assertEqual(queue_row(sheets, cid)[3], "approved")
        out = core.apply(api, cid, "x")
        self.assertIn("WAITING", out)
        self.assertIn("preview_ok", out)
        run_script(api, sheets, ads)
        self.assertIn("verified", core.apply(api, cid, "x"))

    def test_google_refusing_the_batch_applies_nothing(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        cid = change_id(core.propose(api, [{"op": "negative", "campaign": 111, "text": "emploi", "match": "phrase"}]))
        core.apply(api, cid, "add it")
        run_script(api, sheets, ads, fail="PolicyViolationError: not allowed")
        out = core.apply(api, cid, "x")
        self.assertIn("NOT APPLIED", out)
        self.assertIn("PolicyViolationError", out)
        self.assertEqual(ads.applied, [])

    def test_new_items_are_created_paused_with_temporary_ids(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        pre = core.propose(api, [{"op": "ad_group", "campaign": 111, "name": "Agence Turquie"},
                                 {"op": "keyword", "ad_group": "new:Agence Turquie", "text": "agence voyage turquie", "match": "exact"}])
        core.apply(api, change_id(pre), "yes build")
        run_script(api, sheets, ads)
        out = core.apply(api, change_id(pre), "x")
        self.assertIn("2 of 2 verified", out)
        self.assertEqual(ads.applied[0]["adGroupOperation"]["create"]["status"], "PAUSED")
        self.assertTrue(ads.applied[1]["adGroupCriterionOperation"]["create"]["adGroup"].endswith("/-1"))

    def test_the_script_itself_refuses_unsafe_queue_rows(self):
        api, sheets, ads = make()
        run_script(api, sheets, ads)
        camp = f"customers/{CID}/campaigns/111"
        budget = f"customers/{CID}/campaignBudgets/9"
        pause = {"campaignOperation": {"update": {"resourceName": camp, "status": "PAUSED"}, "updateMask": "status"}}
        raw_queue(sheets, "aaaaa1", [{"what": "c", "field": "status", "before": "ENABLED", "after": "x", "ops": [{"campaignOperation": {"remove": camp}}], "check": None}])
        raw_queue(sheets, "aaaaa2", [{"what": "c", "field": "status", "before": "ENABLED", "after": "REMOVED", "check": None,
                                      "ops": [{"campaignOperation": {"update": {"resourceName": camp, "status": "REMOVED"}, "updateMask": "status"}}]}])
        raw_queue(sheets, "aaaaa3", [{"what": "c", "field": "budget", "before": "330", "after": "900", "check": {"query": core.W["camp"], "path": "campaign_budget.amount_micros", "expect": "900000000", "before_raw": "330000000"},
                                      "ops": [{"campaignBudgetOperation": {"update": {"resourceName": budget, "amountMicros": "900000000"}, "updateMask": "amount_micros"}}]}])
        raw_queue(sheets, "aaaaa4", [{"what": "c", "field": "status", "before": "ENABLED", "after": "PAUSED", "ops": [pause], "check": None}], customer="9999999999")
        raw_queue(sheets, "aaaaa5", [{"what": "c", "field": "status", "before": "ENABLED", "after": "PAUSED", "ops": [pause], "check": None}], approval="")
        raw_queue(sheets, "aaaaa6", [{"what": "c", "field": "status", "before": "ENABLED", "after": "PAUSED", "ops": [pause], "check": None}], created=int(time.time()) - 4 * 3600)
        raw_queue(sheets, "aaaaa7", [{"what": "c", "field": "x", "before": "", "after": "", "ops": [{"customerOperation": {"update": {}}}], "check": None}])
        raw_queue(sheets, "aaaaa8", [{"what": "c", "field": "x", "before": "", "after": "", "ops": [pause], "check": None}])
        raw_queue(sheets, "aaaaa9", [{"what": "c", "field": "x", "before": "", "after": "", "ops": [{"campaignOperation": {"create": {"name": "n", "status": "ENABLED"}}}], "check": None}])
        raw_queue(sheets, "aaaab1", [{"what": "c", "field": "x", "before": "", "after": "", "ops": [{"campaignBudgetOperation": {"create": {"totalAmountMicros": "9000000000"}}}], "check": None}])
        info = run_script(api, sheets, ads)
        self.assertEqual(info["mutate_calls"], [])
        self.assertEqual(ads.applied, [])
        got = {r[0]: r[3] for r in sheets.tabs["queue"][1:]}
        self.assertEqual(got, {"aaaaa1": "refused", "aaaaa2": "refused", "aaaaa3": "refused", "aaaaa4": "refused", "aaaaa5": "refused", "aaaaa6": "expired", "aaaaa7": "refused", "aaaaa8": "refused", "aaaaa9": "refused", "aaaab1": "refused"})
        for cid, why in (("aaaaa8", "without its before-value"), ("aaaaa9", "must start paused"), ("aaaab1", "only daily budgets")):
            self.assertIn(why, queue_row(sheets, cid)[8])
        self.assertIn("above the script limit 400", queue_row(sheets, "aaaaa3")[8])

    def test_a_core_query_dropped_from_the_code_is_retired(self):
        api, sheets, ads = make()
        b = api.bridge(api.account("ad"))
        old = "SELECT campaign.id, old.field FROM campaign"
        b.register([old], core=True)
        self.assertEqual(b.retire(core.core_queries(api.account("ad"))), 1)
        self.assertEqual(b.retire(core.core_queries(api.account("ad"))), 0)
        info = run_script(api, sheets, ads, errors=("old.field",))
        self.assertNotIn(old, info["searched"])
        self.assertIn("0 failed", core.status(api))

    def test_a_question_dropped_after_a_week_comes_back_when_asked_again(self):
        api, sheets, ads = make()
        q = "SELECT campaign.name, campaign.status FROM campaign"
        with self.assertRaises(bridge.Pending):
            core.query(api, q)
        row = next(r for r in sheets.tabs["standing"] if r[1] == q)
        row[3] = row[4] = int(time.time()) - 8 * 86400
        self.assertNotIn(q, run_script(api, sheets, ads)["searched"])
        with self.assertRaises(bridge.Pending):
            core.query(api, q)
        run_script(api, sheets, ads)
        self.assertIn("Turquie vol + hotel\tPAUSED", core.query(api, q))

    def test_a_retired_query_can_become_core_again(self):
        api, sheets, ads = make()
        b = api.bridge(api.account("ad"))
        q = "SELECT campaign.name, campaign.status FROM campaign"
        b.register([q], core=True)
        b.retire(core.core_queries(api.account("ad")))
        b.register([q], core=True)
        self.assertTrue(b.standing()[bridge.qkey(q)]["core"])
        self.assertIn(q, run_script(api, sheets, ads)["searched"])

    def test_a_script_run_in_another_account_does_nothing(self):
        api, sheets, ads = make()
        info = run_script(api, sheets, ads, customer="999-999-9999")
        self.assertEqual(info["searched"], [])
        self.assertIn("Nothing done", core.status(api))


if __name__ == "__main__":
    unittest.main()
