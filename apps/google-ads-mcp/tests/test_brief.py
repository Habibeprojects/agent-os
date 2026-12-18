import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_core import ANSWERS, DEP, DEP_FR, DESCS, END, GOOD_AD, HEADS, PAGE, TMP, TODAY, change_id, make, ready_brief  # noqa: E402
import brief  # noqa: E402
import copycheck  # noqa: E402
import core  # noqa: E402
import insight  # noqa: E402
import words  # noqa: E402

ACCT = {"alias": "t", "name": "Test", "max_daily_budget": 400}
REF = dt.date(2026, 12, 17)


def home(name):
    return TMP / ("home-" + name)


def full(**over):
    return {"offer": "x", "answers": {k: {"value": brief.clean(k, v)} for k, v in dict(ANSWERS, **over).items()}}


class Words(unittest.TestCase):
    def test_negatives_match_like_google(self):
        yes = [("gratuit", "BROAD", "voyage istanbul gratuit"), ("istanbul emploi", "BROAD", "emploi a istanbul"), ("vol", "PHRASE", "vol istanbul"), ("Istanbul", "EXACT", "istanbul")]
        no = [("istanbul emploi", "PHRASE", "emploi istanbul"), ("istanbul", "EXACT", "voyage istanbul"), ("gratuit", "BROAD", "gratuite istanbul"), ("hotel", "PHRASE", "hotels istanbul")]
        for n, m, t in yes:
            self.assertTrue(words.neg_blocks(n, m, t), (n, m, t))
        for n, m, t in no:
            self.assertFalse(words.neg_blocks(n, m, t), (n, m, t))

    def test_other_spellings_are_flagged_not_assumed(self):
        self.assertTrue(words.neg_near("gratuit", "PHRASE", "istanbul gratuits"))
        self.assertFalse(words.neg_near("emploi", "PHRASE", "voyage istanbul"))

    def test_prices(self):
        for t, want in (("Dès 8 300 DH", [8300]), ("8 300 MAD", [8300]), ("16 janvier 8 300 DH", [8300]), ("من 8300 درهم", [8300]), ("8 jours", []), ("Hôtel 4 étoiles", [])):
            self.assertEqual(words.prices(t), want, t)

    def test_days(self):
        for t, want in (("Départ 16 janvier", [(16, 1, None)]), ("29 décembre 2026", [(29, 12, 2026)]), ("16/01", [(16, 1, None)]), ("janvier 8 300 DH", []), ("انطلاق 16 يناير", [(16, 1, None)])):
            self.assertEqual(words.days(t), want, t)
        self.assertEqual(words.nearest(16, 1, None, REF), dt.date(2027, 1, 16))
        self.assertIsNone(words.nearest(31, 2, None, REF))


class Brief(unittest.TestCase):
    def test_questions_come_four_at_a_time_until_ready(self):
        h = home("flow")
        out = brief.view(h, ACCT, "Istanbul Jan")
        self.assertIn("BRIEF istanbul-jan: OPEN, 0 of", out)
        self.assertEqual(out.count("\n- "), 4)
        with self.assertRaises(brief.ApiError) as e:
            brief.need(h, ACCT, "istanbul-jan")
        self.assertIn("BRIEF_NEEDED", str(e.exception))
        brief.view(h, ACCT, "istanbul-jan", {"product": "Istanbul 8 jours"})
        with self.assertRaises(brief.ApiError) as e:
            brief.need(h, ACCT, "istanbul-jan")
        self.assertIn("BRIEF_NOT_READY", str(e.exception))
        out = brief.view(h, ACCT, "istanbul-jan", ANSWERS)
        self.assertIn("UNCONFIRMED", out)
        self.assertIn("the most one message may cost: 1000 profit x 2 in 10 = 200", out)
        self.assertIn("READY", brief.view(h, ACCT, "istanbul-jan", confirm="oui c'est bon"))
        self.assertEqual(brief.need(h, ACCT)["offer"], "istanbul-jan")

    def test_a_changed_answer_needs_a_new_yes(self):
        h = home("changed")
        brief.view(h, ACCT, "a", ANSWERS)
        brief.view(h, ACCT, "a", confirm="oui")
        self.assertIn("UNCONFIRMED", brief.view(h, ACCT, "a", {"prices": {"double": 8850}}))
        with self.assertRaises(brief.ApiError):
            brief.need(h, ACCT, "a")

    def test_old_yes_expires(self):
        h = home("old")
        far = (TODAY + dt.timedelta(days=90)).isoformat()
        brief.view(h, ACCT, "a", dict(ANSWERS, book_by=far, price_until=far, dates=[far]))
        brief.view(h, ACCT, "a", confirm="oui")
        with self.assertRaises(brief.ApiError) as e:
            brief.need(h, ACCT, "a", TODAY + dt.timedelta(days=31))
        self.assertIn("NOT_READY", str(e.exception))

    def test_bad_answers_are_refused(self):
        for k, v in (("dates", "16 janvier"), ("daily_budget", "cheap"), ("landing_url", "example.com"), ("prices", "8300"), ("reply_by", "unknown"), ("nope", 1), ("close_rate", 40)):
            with self.assertRaises(brief.ApiError, msg=k):
                brief.clean(k, v)
        self.assertEqual(brief.clean("sale_value", "unknown"), "UNKNOWN")

    def test_conflicts(self):
        late = (END + dt.timedelta(days=5)).isoformat()
        self.assertTrue(any("after" in c for c in brief.conflicts(full(end_date=late), TODAY)))
        self.assertTrue(any("above this account's limit" in c for c in brief.conflicts(full(daily_budget=500), TODAY, ACCT)))
        self.assertTrue(any("have passed" in c for c in brief.conflicts(full(dates=["2026-01-01"]), TODAY)))
        self.assertEqual(brief.conflicts(full(), TODAY, ACCT), [])


class Copy(unittest.TestCase):
    def bad(self, *texts, **over):
        return " | ".join(copycheck.facts(list(texts), full(**over))[0])

    def test_only_facts_from_the_brief(self):
        self.assertEqual(self.bad(*HEADS, *DESCS), "")
        for t, why in (("Istanbul dès 7 900 DH", "price 7900"), ("Séjour de 10 jours", "'10 days' is not"), ("Hôtel 5 étoiles", "'5 stars' is not"), ("8 nuits sur place", "'8 nights' is not"), ("10 أيام في إسطنبول", "'10 days' is not"), ("La meilleure agence", "best / cheapest"), ("Visa inclus", "not included"),
                       ("Remboursable sans frais", None), ("Excursions gratuites", None), ("Tout compris", "is false"), ("Départ garanti", "a guarantee"), ("أفضل وكالة", "best / cheapest")):
            got = self.bad(t)
            if why:
                self.assertIn(why, got, t)
        self.assertIn("promised but the brief does not say it", self.bad("Annulation gratuite"))

    def test_dates(self):
        old = TODAY - dt.timedelta(days=3)
        self.assertIn("has passed", self.bad(f"Départ {old.day}/{old.month}/{old.year}"))
        other = DEP + dt.timedelta(days=1)
        self.assertIn("is not in the brief", self.bad(f"Départ {other.day}/{other.month}"))

    def test_last_seats_needs_a_number(self):
        self.assertIn("urgency without", self.bad("Dernières places", seats="unknown"))
        self.assertEqual(self.bad("Dernières places"), "")

    def test_never_say(self):
        self.assertIn("never to write", self.bad("Visa garanti"))

    def test_score(self):
        pts, _ = copycheck.score(HEADS, DESCS, [], ["voyage istanbul", "prix voyage istanbul"], full())
        self.assertGreaterEqual(pts, 80)
        pts, fix = copycheck.score(["Voyage Istanbul", "Voyage à Istanbul", "Istanbul voyage"], ["Partez.", "Venez."], [1], ["voyage istanbul"], full())
        self.assertLess(pts, copycheck.MIN_SCORE)
        self.assertTrue(fix)

    def test_page(self):
        get = lambda r: (lambda *a: r)
        u = "https://example.com/fr/x"
        self.assertEqual(copycheck.page(get(PAGE), u, HEADS), ([], []))
        self.assertIn("does not show it", copycheck.page(get(PAGE), u, ["Dès 7 900 DH"])[0][0])
        self.assertIn("answers 404", copycheck.page(get((404, "")), u, HEADS)[0][0])
        hidden = (200, '<html lang="fr"><body>Voyage Istanbul avec hotel et guide pour toute la famille <script>{"price":"8 300 DH"}</script> tel:</body></html>')
        self.assertIn("does not show it", copycheck.page(get(hidden), u, ["Dès 8 300 DH"])[0][0])
        self.assertIn("NOT CHECKED", copycheck.page(get((200, '<html><body><div id="root"></div></body></html>')), u, HEADS)[1][0])
        self.assertIn("not in the same language", copycheck.page(get(PAGE), u, ["رحلة إلى إسطنبول"])[0][0])


class Gate(unittest.TestCase):
    def test_spending_needs_a_brief_and_stopping_does_not(self):
        api, _ = make()
        for p in (core.HOME / "briefs" / "ad").glob("*.json"):
            p.unlink()
        for ch in ({"op": "budget", "campaign": 111, "daily": 390}, {"op": "target_cpa", "campaign": 111, "value": 60}, {"op": "status", "type": "campaign", "id": 222, "to": "ENABLED"},
                   {"op": "keyword", "ad_group": 10, "text": "sejour istanbul", "match": "exact"}, dict(GOOD_AD), {"op": "ad_group", "campaign": 111, "name": "N"}):
            with self.assertRaises(core.ApiError, msg=ch["op"]) as e:
                core.propose(api, [ch])
            self.assertIn("BRIEF_NEEDED", str(e.exception))
        for ch in ({"op": "budget", "campaign": 111, "daily": 100}, {"op": "status", "type": "campaign", "id": 111, "to": "PAUSED"},
                   {"op": "negative", "campaign": 111, "text": "emploi", "match": "phrase"}):
            self.assertIn("change_id", core.propose(api, [ch]))

    def test_budget_never_above_the_brief(self):
        api, _ = make()
        ready_brief(daily_budget=340)
        self.assertIn("REFUSED: the brief 'istanbul' allows 340 per day", core.propose(api, [{"op": "budget", "campaign": 111, "daily": 350}]))

    def test_stop_lines_block_apply_until_accepted(self):
        api, fake = make(max_daily_budget=340)
        ready_brief(daily_budget=340)
        fake.ads[(10, 501)]["text"] = "Istanbul dès 7 900 DH"
        fake.camps[111]["status"] = "PAUSED"
        out = core.propose(api, [{"op": "status", "type": "campaign", "id": 111, "to": "ENABLED"}])
        self.assertIn("STOP: ad 10~501 would go live", out)
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, change_id(out), "ok go")
        self.assertIn("BLOCKED", str(e.exception))
        self.assertEqual(fake.applied, [])
        core.apply(api, change_id(out), "I read it, go", accept_stop=True)
        self.assertEqual(fake.camps[111]["status"], "ENABLED")

    def test_wrong_ad_is_refused(self):
        api, _ = make()
        for over, why in (({"url": "https://example.com/en/x"}, None), ({"url": "https://other.com/x"}, "not the one in the brief"),
                          ({"headlines": ["Istanbul dès 7 900 DH"] + HEADS[1:]}, "price 7900"), ({"headlines": HEADS[:3], "descriptions": DESCS[:2]}, "weak ad")):
            out = core.propose(api, [dict(GOOD_AD, **over)])
            (self.assertIn if why else self.assertNotIn)(why or "not the one in the brief", out)

    def test_negatives_at_every_level(self):
        api, fake = make()
        fake.group_negs, fake.shared = {10: [("sejour", "BROAD")]}, [("circuit", "PHRASE")]
        out = core.propose(api, [{"op": "keyword", "ad_group": 10, "text": t, "match": "exact"} for t in ("sejour istanbul", "circuit istanbul", "pack istanbul")])
        self.assertEqual(out.count("REFUSED"), 2)

    def test_new_campaign_is_paused_and_closed(self):
        api, fake = make()
        good = {"op": "campaign", "name": "Istanbul - Test", "daily": 50, "languages": ["fr"], "locations": [2504], "max_cpc": 5}
        out = core.propose(api, [good, {"op": "ad_group", "campaign": "new:Istanbul - Test", "name": "Prix"}])
        self.assertNotIn("REFUSED", out)
        core.apply(api, change_id(out), "build it")
        body = next(o["campaignOperation"]["create"] for o in fake.applied if "campaignOperation" in o)
        self.assertEqual((body["status"], body["aiMaxSetting"]["enableAiMax"], body["networkSettings"]["targetContentNetwork"], body["geoTargetTypeSetting"]["positiveGeoTargetType"]),
                         ("PAUSED", False, False, "PRESENCE"))
        self.assertIn("languages: one or more", core.propose(api, [dict(good, languages=[])]))
        self.assertIn("allows 400 per day", core.propose(api, [dict(good, daily=500)]))

    def test_undo(self):
        api, fake = make()
        out = core.propose(api, [{"op": "budget", "campaign": 111, "daily": 200}, {"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}])
        cid = change_id(out)
        core.apply(api, cid, "yes")
        back = core.undo(api, cid)
        self.assertIn("200.00 -> 330.00", back)
        core.apply(api, change_id(back), "put it back")
        self.assertEqual((fake.budgets["customers/1234567890/campaignBudgets/9"], fake.ads[(10, 502)]["status"]), ("330000000", "ENABLED"))
        with self.assertRaises(core.ApiError):
            core.undo(api, "../../x")


class Insight(unittest.TestCase):
    def test_audit_ranks_real_problems(self):
        api, fake = make()
        fake.kws[(10, 72)] = {"text": "billet istanbul", "match": "PHRASE", "status": "ENABLED"}
        fake.ads[(10, 501)]["text"] = "Départ 1 janvier 2026"
        out = insight.audit(api)
        self.assertIn("can never show: blocked by the negative", out)
        self.assertIn("lines show a past date", out)
        self.assertIn("emploi istanbul (jobs)", out)
        self.assertIn("no primary conversion action", out)
        self.assertLess(out.index("FIX FIRST"), out.index("IMPROVE"))
        self.assertIn("NOT CHECKED", out)

    def test_winner_needs_enough_leads(self):
        self.assertIn("WINNER: a", insight.verdict([("a", [1000, 100, 0, 20]), ("b", [1000, 60, 0, 4])], 24))
        self.assertIn("NO WINNER YET", insight.verdict([("a", [1000, 50, 0, 6]), ("b", [1000, 50, 0, 6])], 12))
        self.assertIn("NO FAIR RIVAL", insight.verdict([("a", [900, 100, 0, 12]), ("b", [10, 3, 0, 1])], 13))
        self.assertNotIn("LEADING: b", insight.verdict([("b", [10, 3, 0, 1]), ("a", [636, 153, 0, 16.5]), ("c", [79, 28, 0, 1.5])], 19))
        self.assertIn("NOT ENOUGH DATA", insight.verdict([("a", [100, 5, 0, 1]), ("b", [100, 4, 0, 0])], 1))
        self.assertIn("ONE AD ONLY", insight.verdict([("a", [100, 5, 0, 1])], 1))

    def test_need_clicks(self):
        self.assertEqual([insight.need_clicks(p) for p in (.01, .02, .05, .1, .2)], [299, 149, 59, 29, 14])
        self.assertIsNone(insight.need_clicks(0))

    def test_keywords(self):
        api, _ = make()
        out = insight.keywords(api, candidates=["emploi istanbul", "billet istanbul", "voyage istanbul", "agence voyage istanbul", "que faire istanbul"], offer="istanbul")
        self.assertIn("[voyage istanbul prix]", out)
        self.assertIn('"emploi"', out)
        ideas = {r.split("\t")[0]: r.split("\t")[2] for r in out.split("YOUR IDEAS:")[1].splitlines() if r.count("\t") == 2}
        self.assertEqual(ideas["emploi istanbul"], "no")
        self.assertIn("blocked by", ideas["billet istanbul"])
        self.assertIn("already a keyword", ideas["voyage istanbul"])
        self.assertIn("yes", ideas["agence voyage istanbul"])
        self.assertIn("do not buy", ideas["que faire istanbul"])

    def test_winners_and_hours_run(self):
        api, _ = make()
        self.assertIn("WINNERS", insight.winners(api))
        self.assertIn("Last 30 days", core.report(api, "hours"))


if __name__ == "__main__":
    unittest.main()
