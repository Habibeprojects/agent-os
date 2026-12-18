import datetime as dt
import pathlib
import random
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_core import DESCS, GOOD_AD, HEADS, TODAY, change_id, make, ready_brief  # noqa: E402
import held_third as third  # noqa: E402
import test_bridge as tb  # noqa: E402
import brief  # noqa: E402
import copycheck  # noqa: E402
import core  # noqa: E402
import insight  # noqa: E402
import server  # noqa: E402
import words  # noqa: E402

UNCLEAR = {"Paiement en 3 fois sans frais", "الأداء على 3 مرات"}
on = lambda i, to="ENABLED": {"op": "status", "type": "campaign", "id": i, "to": to}
bud = lambda i, d: {"op": "budget", "campaign": i, "daily": d}


def packed(d):
    return {"offer": "x", "answers": {k: {"value": brief.clean(k, v)} for k, v in d.items()}}


def more(fake, n=2, daily=25):
    for k in range(n):
        i = 222 + 111 * k
        fake.budgets[f"B{i}"] = str(daily * 10 ** 6)
        fake.camps[i] = dict(fake.camps[222], name=f"Camp {i}", budget=f"B{i}", status="PAUSED", cost=0, clicks=0)
        fake.negs[i], fake.groups[i], fake.ads[(i, i + 1)] = [], {"camp": i, "name": f"G{i}", "status": "ENABLED"}, {"status": "ENABLED", "impr": 0, "clicks": 0}


def clean_home():
    for p in core.HOME.glob("*/**/*.json"):
        p.unlink()
    (core.HOME / "links.json").unlink(missing_ok=True)


class Lines(unittest.TestCase):
    def test_no_false_line_is_silent(self):
        for b, rows in ((packed(third.HORSE), third.HF), (packed(third.COURSE), third.CF)):
            for t in rows:
                bad, notes = copycheck.facts([t], b, third.TODAY)
                self.assertTrue(bad or any("READ BY EYE" in n or "check" in n for n in notes), t)

    def test_true_lines(self):
        for b, rows in ((packed(third.HORSE), third.HT), (packed(third.COURSE), third.CT)):
            for t in rows:
                if t not in UNCLEAR:
                    self.assertEqual(copycheck.facts([t], b, third.TODAY)[0], [], t)

    def test_days_and_items(self):
        h, c = packed(third.HORSE), packed(third.COURSE)
        for b, t in ((h, "Ouvert le lundi"), (h, "Ouvert tous les jours"), (h, "Photos incluses"), (h, "Pourboire inclus"), (c, "Logement inclus"), (c, "Ordinateur inclus"), (c, "Cours le vendredi"),
                     (h, "250 درهم للكبار و350 للأطفال")):
            self.assertTrue(copycheck.facts([t], b, third.TODAY)[0], t)
        self.assertIn("google", copycheck.odd_words("Formateur ex-Google", c))


class Approval(unittest.TestCase):
    def test_every_no_is_refused(self):
        for t in third.NO + ["yes next week", "oui si tu baisses le prix", "نعم بعد رمضان", "oui, enlève la ligne 2", "ok once paid", "yes for the first one", "turn it off?", "stop"]:
            self.assertTrue(words.refusal(t), t)

    def test_plain_yeses_pass(self):
        for t in third.YES + ["ça marche", "top", "super", "bien sûr", "ship it", "يالاه", "على بركة الله"]:
            self.assertIsNone(words.refusal(t), t)

    def test_the_old_number_is_not_a_yes_to_the_new_one(self):
        api, fake = make()
        cid = change_id(core.propose(api, [bud(111, 390)], offer="istanbul"))
        for t in ("ok 330", "pause it", "yes once the photos are changed"):
            with self.assertRaises(core.ApiError, msg=t):
                core.apply(api, cid, t)
        self.assertEqual(fake.applied, [])
        self.assertIn("APPLIED", core.apply(api, cid, "ok 330 to 390"))


class Money(unittest.TestCase):
    def setUp(self):
        clean_home()

    def test_three_small_previews_do_not_pass_the_limit(self):
        api, fake = make(max_daily_budget=400)
        more(fake)
        ids = [change_id(core.propose(api, x, offer="istanbul")) for x in ([on(111, "PAUSED"), on(222), on(333)], [bud(222, 400)], [bud(333, 400)])]
        for i in (1, 2):
            core.apply(api, ids[i], "oui")
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, ids[0], "oui")
        self.assertIn("STATE_CHANGED", str(e.exception))
        self.assertEqual(fake.camps[333]["status"], "PAUSED")

    def test_a_budget_changed_elsewhere_stops_the_restart(self):
        api, fake = make()
        more(fake, 1)
        cid = change_id(core.propose(api, [on(111, "PAUSED"), on(222)], offer="istanbul"))
        fake.budgets["B222"] = "60000000"
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, cid, "oui")
        self.assertIn("is now 60, not 25", str(e.exception))

    def test_one_brief_does_not_use_the_limit_of_another(self):
        api, fake = make()
        more(fake, 1, 400)
        fake.camps[111]["status"] = "PAUSED"
        ready_brief("umrah", daily_budget=400)
        core.apply(api, change_id(core.propose(api, [on(111)], offer="istanbul")), "oui")
        self.assertIn("the campaigns of this brief could spend 730.00", core.propose(api, [on(222)], offer="istanbul"))

    def test_another_campaign_does_not_restart_the_stop_rule(self):
        api, fake = make()
        more(fake, 1)
        ready_brief(total_budget=500, start_date="2026-12-01")
        fake.camps[111]["status"] = "PAUSED"
        self.assertIn("STOP: stop rule", core.propose(api, [on(222)], offer="istanbul"))

    def test_a_total_budget_is_not_zero(self):
        api, fake = make()
        more(fake, 1)
        real = fake.camp_row

        def row(i, extra=None):
            r = real(i, extra)
            if i == 222:
                r["campaignBudget"] = {"totalAmountMicros": "9000000000"}
            return r
        fake.camp_row = row
        self.assertIn("STOP: campaign 222 shows no daily budget", core.propose(api, [on(222)], offer="istanbul"))

    def test_another_brief_lowered_after_the_preview(self):
        api, fake = make()
        more(fake, 1, 390)
        ready_brief("umrah", daily_budget=400)
        cid = change_id(core.propose(api, [on(222)], offer="istanbul"))
        brief.view(core.HOME, {"alias": "ad"}, "umrah", {"daily_budget": 20})
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, cid, "oui")
        self.assertIn("STATE_CHANGED", str(e.exception))

    def test_the_start_date_counts(self):
        api, fake = make()
        more(fake, 1)
        ready_brief(start_date=(TODAY + dt.timedelta(days=10)).isoformat())
        self.assertIn("STOP: the brief says the ads start on", core.propose(api, [on(222)], offer="istanbul"))

    def test_one_shared_budget_is_changed_once(self):
        api, fake = make()
        fake.camps[222]["budget"] = fake.camps[111]["budget"]
        self.assertIn("changed twice", core.propose(api, [bud(111, 300), bud(222, 200)]))

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "node and openssl")
    def test_a_raise_goes_through_the_script(self):
        api, sheets, ads = tb.make()
        tb.run_script(api, sheets, ads)
        for _ in range(3):
            try:
                cid = change_id(core.propose(api, [bud(111, 380)], offer="istanbul"))
                break
            except core.Pending:
                tb.run_script(api, sheets, ads)
        self.assertIn("QUEUED", core.apply(api, cid, "yes"))
        tb.run_script(api, sheets, ads)
        self.assertIn("1 of 1 verified", core.apply(api, cid, "yes"))
        self.assertEqual(ads.budgets[ads.camps[111]["budget"]], "380000000")


class Shown(unittest.TestCase):
    def test_the_whole_ad_is_in_the_preview(self):
        api, _ = make()
        out = core.propose(api, [GOOD_AD], offer="istanbul")
        for t in HEADS + DESCS:
            self.assertIn(t, out)

    def test_the_country_and_language_are_checked(self):
        api, _ = make()
        new = {"op": "campaign", "name": "New", "daily": 60, "languages": ["en"], "locations": [2840], "max_cpc": 3}
        out = core.propose(api, [new], offer="istanbul")
        self.assertIn("STOP: it would show in all of the United States, the brief says Maroc", out)
        self.assertIn("STOP: it targets people who use Google in en", out)
        out = core.propose(api, [dict(new, languages=["fr"], locations=[2504])], offer="istanbul")
        self.assertIn("SHOWN IN: Morocco; languages fr", out)
        self.assertNotIn("STOP", out)


class Answers(unittest.TestCase):
    def test_numbers_people_really_write(self):
        self.assertEqual(brief.clean("close_rate", "5%"), 0.5)
        for k, v in (("daily_budget", "150 par semaine"), ("daily_budget", "-100"), ("daily_budget", float("nan")), ("daily_budget", float("inf")), ("seats", "9" * 400), ("total_budget", 10 ** 400)):
            with self.assertRaises(brief.ApiError, msg=(k, str(v)[:20])):
                brief.clean(k, v)

    def test_another_currency_is_asked_again(self):
        out = brief.view(core.HOME, {"alias": "cur", "name": "C"}, "x", {"currency": "MAD", "daily_budget": "15 EUR"})
        self.assertIn("is not in MAD", out)
        self.assertNotIn("daily_budget", (brief.load(core.HOME, "cur", "x") or {})["answers"])


class Winner(unittest.TestCase):
    def test_equal_ads_rarely_win(self):
        rnd, wins = random.Random(5), 0
        for _ in range(600):
            d = [(a, [2000, 200, 10.0, float(sum(rnd.random() < 0.01 for _ in range(2000)))]) for a in ("a", "b")]
            d.sort(key=lambda x: -x[1][3])
            wins += insight.verdict(d, sum(x[1][3] for x in d)).startswith("WINNER")
        self.assertLess(wins / 600, 0.06)


class Server(unittest.TestCase):
    def test_odd_calls_are_answered(self):
        self.assertTrue(server.handle({"id": 1, "method": "tools/call", "params": [1]})["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
