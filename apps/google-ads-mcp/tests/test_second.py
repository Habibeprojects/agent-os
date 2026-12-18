import datetime as dt
import json
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_core import ANSWERS, DESCS, GOOD_AD, HEADS, ROOT, TMP, Fake, change_id, make, ready_brief  # noqa: E402
import held_lines  # noqa: E402
import test_bridge as tb  # noqa: E402
import brief  # noqa: E402
import copycheck  # noqa: E402
import core  # noqa: E402
import insight  # noqa: E402
import words  # noqa: E402

DAY = dt.date(2026, 12, 17)
BOTH = dict(reply_by="Amina, Mon-Sat 9-19, under 15 min on WhatsApp and phone", currency="MAD", start_date="2026-12-20")
UMRAH = dict(BOTH, product="Umrah, 15 days, direct Saudia flight and 4-star hotel 400 m from the Haram, from Morocco", prices={"quint room": 15000, "double room": 21500}, duration="15 days",
             dates=["2027-02-10", "2027-03-03"], book_by="2027-01-25", included=["Saudia direct flight", "visa", "4-star hotel 400 m from the Haram", "breakfast"], not_included=["lunch", "dinner"],
             audience="Families and couples from Morocco going on Umrah", why_us=["direct flight with Saudia", "hotel 400 m from the Haram"], objections=["Is the visa included?", "How far is the hotel?"],
             places=["Morocco"], landing_url=["https://example.com/fr/omra"], proof=["Google 4.9/5, 120 reviews"], seats=7, end_date="2027-01-24")
DENTAL = dict(BOTH, product="Dental clinic in Casablanca: teeth cleaning and dental implants", prices={"cleaning": 400, "implant": 7000}, included=["free parking"],
              audience="Adults in Casablanca who need a cleaning or an implant", why_us=["dentist with 12 years of experience", "open Monday to Saturday, 9:00 to 19:00", "payment in 3 times without fees", "free parking"],
              objections=["Can I pay in several times?"], places=["Casablanca"], landing_url=["https://example.com/fr/dentiste"], end_date="2027-02-28")


def packed(d):
    return {"offer": "x", "answers": {k: {"value": brief.clean(k, v)} for k, v in d.items()}}


class Lines(unittest.TestCase):
    def test_false_lines_are_refused_or_listed_for_the_eye(self):
        for name, b in (("A", packed(UMRAH)), ("B", packed(DENTAL))):
            for t, why in getattr(held_lines, name + "_FALSE"):
                bad, notes = copycheck.facts([t], b, DAY)
                self.assertTrue(bad or any("READ BY EYE" in n for n in notes), (t, why))

    def test_true_lines_are_not_refused(self):
        for name, b in (("A", packed(UMRAH)), ("B", packed(DENTAL))):
            for t, _ in getattr(held_lines, name + "_TRUE"):
                self.assertEqual(copycheck.facts([t], b, DAY)[0], [], t)

    def test_unknown_words_reach_the_preview(self):
        api, _ = make()
        out = core.propose(api, [dict(GOOD_AD, headlines=HEADS[:14] + ["Blanchiment à Rabat"])], offer="istanbul")
        self.assertIn("READ BY EYE", out)
        self.assertIn("Blanchiment", out)


    def test_unknown_words_are_listed_when_an_old_ad_goes_on(self):
        api, fake = make()
        fake.ads[(10, 503)]["text"] = "Blanchiment Istanbul"
        self.assertIn("Blanchiment", core.propose(api, [{"op": "status", "type": "ad", "id": "10~503", "to": "ENABLED"}], offer="istanbul").split("READ BY EYE", 1)[-1])


class Approval(unittest.TestCase):
    def test_only_a_clear_yes_is_a_yes(self):
        for t in ("ما بغيتش", "c'est trop cher", "maybe", "make it 350 instead", "yes but tomorrow", "oui mais 150 pas 300", "laisse tomber", "بلاتي", "ماديرش هادشي", "hmm", "I saw it", "ok?", "not now", "yes, no wait"):
            self.assertTrue(words.refusal(t), t)
        for t in ("yes, don't touch the others", "ok, ne change pas le reste", "ne t'inquiète pas, vas-y", "Non rien à redire, vas-y", "pause it, don't wait", "لا مشكل", "Yes, do all 3 (Recommended)", "do all please", "Yes, test it", "build it", "واخا", "safi"):
            self.assertIsNone(words.refusal(t), t)

    def test_stop_means_yes_only_for_a_pause(self):
        self.assertIsNone(words.refusal("stop", stopping=True))
        self.assertTrue(words.refusal("stop"))

    def test_another_number_is_not_this_preview(self):
        api, fake = make()
        cid = change_id(core.propose(api, [{"op": "budget", "campaign": 111, "daily": 300}]))
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, cid, "ok 250")
        self.assertIn("250 is not in what he was shown", str(e.exception))
        self.assertEqual(fake.applied, [])
        self.assertIn("APPLIED", core.apply(api, cid, "ok 300"))


RAISE = [{"op": "budget", "campaign": 111, "daily": 380}]
RESTART = [{"op": "status", "type": "campaign", "id": 222, "to": "ENABLED"}]


class Money(unittest.TestCase):
    def test_two_previews_cannot_pass_the_limit_together(self):
        api, fake = make(max_daily_budget=400)
        a, b = (change_id(core.propose(api, x, offer="istanbul")) for x in (RAISE, RESTART))
        core.apply(api, a, "yes")
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, b, "yes", True)
        self.assertIn("STATE_CHANGED", str(e.exception))
        self.assertEqual(fake.camps[222]["status"], "PAUSED")

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "node and openssl")
    def test_two_queued_previews_cannot_either(self):
        api, sheets, ads = tb.make()
        tb.run_script(api, sheets, ads)
        pre = []
        for x in (RAISE, RESTART):
            try:
                pre.append(core.propose(api, x, offer="istanbul"))
            except core.Pending:
                tb.run_script(api, sheets, ads)
                pre.append(core.propose(api, x, offer="istanbul"))
        core.apply(api, change_id(pre[0]), "yes")
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, change_id(pre[1]), "yes", True)
        self.assertIn("STATE_CHANGED", str(e.exception))

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "node and openssl")
    def test_the_script_checks_the_total_itself(self):
        api, sheets, ads = tb.make()
        tb.run_script(api, sheets, ads)
        try:
            pre = core.propose(api, RAISE, offer="istanbul")
        except core.Pending:
            tb.run_script(api, sheets, ads)
            pre = core.propose(api, RAISE, offer="istanbul")
        cid = change_id(pre)
        core.apply(api, cid, "yes")
        ads.camps[222]["status"] = "ENABLED"
        tb.run_script(api, sheets, ads)
        self.assertEqual(ads.budgets[ads.camps[111]["budget"]], "330000000")
        out = core.apply(api, cid, "yes")
        self.assertIn("NOT APPLIED", out)
        self.assertIn("all budgets together would be 405", out)

    def test_the_stop_rule_is_enforced(self):
        api, _ = make()
        ready_brief(total_budget=1500, start_date="2026-12-01")
        self.assertIn("STOP: stop rule", core.propose(api, RAISE, offer="istanbul"))
        ready_brief(total_budget=900000, start_date="2026-12-01")
        self.assertNotIn("STOP: stop rule", core.propose(api, RAISE, offer="istanbul"))

    def test_a_shared_budget_counts_once_and_is_said(self):
        api, fake = make(max_daily_budget=400)
        fake.camps[222].update(budget=fake.camps[111]["budget"], status="ENABLED")
        out = core.propose(api, [{"op": "budget", "campaign": 111, "daily": 300}])
        self.assertIn("330.00 -> 300.00", out)
        self.assertIn("SHARED BUDGET", out)

    def test_the_same_budget_twice_is_refused(self):
        api, _ = make()
        self.assertIn("changed twice", core.propose(api, [{"op": "budget", "campaign": 111, "daily": 300}, {"op": "budget", "campaign": 111, "daily": 200}]))


class Changes(unittest.TestCase):
    def test_path_as_text_and_shown(self):
        api, _ = make()
        self.assertIn("shown as /istanbul", core.propose(api, [dict(GOOD_AD, path="istanbul")], offer="istanbul"))

    def test_pause_a_keyword_and_block_its_words(self):
        api, _ = make()
        out = core.propose(api, [{"op": "status", "type": "keyword", "id": "10~71", "to": "PAUSED"}, {"op": "negative", "campaign": 111, "text": "voyage istanbul", "match": "EXACT"}])
        self.assertIn("change_id", out)
        self.assertNotIn("REFUSED", out)

    def test_undo_of_a_first_limit_says_where(self):
        api, fake = make()
        fake.camps[222]["cap"] = "0"
        cid = change_id(core.propose(api, [{"op": "max_cpc", "campaign": 222, "value": 4}]))
        core.apply(api, cid, "yes")
        self.assertEqual(fake.camps[222]["cap"], "4000000")
        self.assertIn("remove it in the browser", core.undo(api, cid))

    def test_an_ad_already_there_is_not_added_again(self):
        api, fake = make()
        real = fake.search

        def search(q):
            rows = real(q)
            for r in rows:
                ad = r.get("adGroupAd", {}).get("ad")
                if ad and ad["id"] == "503":
                    ad["responsiveSearchAd"] = {"headlines": [{"text": t} for t in HEADS], "descriptions": [{"text": t} for t in DESCS]}
            return rows
        fake.search = search
        self.assertIn("already there: 10~503", core.propose(api, [GOOD_AD], offer="istanbul"))

    def test_bad_shapes_are_explained(self):
        api, _ = make()
        bad = [["pause 111"], [dict(GOOD_AD, headlines=[5, None])], [{"op": "max_cpc", "campaign": 222, "value": float("inf")}], [{"op": "negative", "campaign": 111, "text": None, "match": "EXACT"}],
               [{"op": "budget", "campaign": 111, "daily": float("nan")}], "pause 111"]
        for x in bad:
            with self.assertRaises(core.ApiError, msg=x):
                core.propose(api, x, offer="istanbul")

    def test_bad_plan_files_are_explained(self):
        api, _ = make()
        for n, text in enumerate(("{broken", json.dumps({"ad_groups": [{"name": "x"}]}), json.dumps({"ad_groups": [{"name": "x", "campaign": "Turquie Istanbul - Search - Maroc", "keywords": ["voyage"]}]}))):
            p = TMP / f"bad-plan-{n}.json"
            p.write_text(text, encoding="utf-8")
            with self.assertRaises(core.ApiError) as e:
                core.propose(api, None, plan_path=str(p), offer="istanbul")
            self.assertIn("BAD_PLAN", str(e.exception))

    def test_the_server_survives_a_batch_line(self):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "server.py")], input='[{"id": 1}]\n{"jsonrpc": "2.0", "id": 2, "method": "ping"}\n', capture_output=True, text=True, timeout=30)
        lines = [json.loads(x) for x in p.stdout.splitlines()]
        self.assertEqual([x["id"] for x in lines], [None, 2])


class Reading(unittest.TestCase):
    def test_ratings_and_hours_are_not_dates(self):
        for t in ("Noté 4,9/5", "24/7", "7/7", "5/5 sur Google"):
            self.assertEqual(words.days(t), [], t)
        self.assertTrue(words.days("Départ 16/01"))

    def test_part_leads_give_no_false_winner(self):
        self.assertGreater(insight.luck((10.4, 100), (10.4, 100), True), 0.3)
        self.assertGreater(insight.luck((0.4, 50), (0.3, 50), True), 0.3)

    def test_the_trade_is_not_a_wrong_intent(self):
        self.assertIsNone(insight.words_why("dentiste casablanca", "Dental clinic in Casablanca: teeth cleaning and dental implants"))
        self.assertIsNone(insight.words_why("formation excel casablanca", "Excel training in Casablanca"))

    def test_a_page_that_moves_to_another_site(self):
        moved = lambda *a, **k: (200, "<html><body>8 300 DH</body></html>", "https://other.com/x")
        bad, _ = copycheck.page(moved, "https://example.com/fr/x", ["Istanbul dès 8 300 DH"], {})
        self.assertIn("another site", bad[0])


if __name__ == "__main__":
    unittest.main()
