import datetime as dt
import json
import pathlib
import random
import sys
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_core import ANSWERS, DESCS, GOOD_AD, HEADS, TMP, TODAY, change_id, make, ready_brief  # noqa: E402
import test_bridge as tb  # noqa: E402
import brief  # noqa: E402
import copycheck  # noqa: E402
import core  # noqa: E402
import insight  # noqa: E402
import words  # noqa: E402

DAY = dt.date(2026, 12, 17)
A = {"product": "Istanbul 8 jours, vol et hotel 4 etoiles depuis Casablanca", "prices": {"chambre double": 8300, "enfant": 6900}, "currency": "MAD", "duration": "8 jours, 7 nuits, retour le 2027-01-23",
     "price_until": "2027-01-10", "dates": ["2027-01-16", "2027-02-06"], "book_by": "2027-01-10", "included": ["vol RAM", "hotel 4 etoiles", "petit dejeuner", "guide arabe", "transferts"],
     "not_included": ["repas du midi", "visa", "excursions"], "audience": "familles avec enfants de moins de 12 ans", "why_us": ["vol direct", "guide arabe"],
     "objections": ["paiement en 2 fois ? oui, 2 fois sans frais"], "reply_by": "Amina, lun-sam 9h-19h, reponse sous 15 min", "proof": ["Google 5/5, 60 avis"], "never_say": ["visa garanti"],
     "seats": 5, "end_date": "2027-01-10", "landing_url": ["https://example.com/fr/x"]}
FALSE = """Chambre double dès 6 900 DH|child price sold as the double price
Adulte : 6 900 DH tout l'hiver|child price sold as the adult price
Istanbul dès 8 300 €|wrong currency
8 300 DH pour toute la famille|price is per person
8 300 DH pour 2 personnes|price is per person
Départ le 10 janvier|10 Jan is the booking deadline, not a departure
Départs en janvier et en mars|no March date
Départ demain de Casablanca|no such date
Départ chaque semaine|two dates only
Départ ce week-end|no such date
May departures, book now|no May date
Jusqu'à 60% de réduction|60 is the review count
Promo -5% cette semaine|5 comes from 5/5
Moitié prix cette semaine|no discount
5-star hotel in Istanbul|hotel is 4-star
Hôtel cinq étoiles|hotel is 4-star
Séjour de dix jours|8 days
16-day tour of Turkey|8 days; 16 is the departure day
Deux semaines à Istanbul|8 days
Visitez 8 pays en un voyage|one country
60K clients satisfaits|60 reviews
5 agences au Maroc|invented
Note 5/5 sur TripAdvisor|rating is on Google
Visa inclus, sans frais|visa excluded
Visa sans refus possible|visa excluded, promise
Repas inclus sans supplément|lunch excluded
Excursions incluses sans frais|excursions excluded
All-inclusive Istanbul trip|visa, lunch excluded
Tout est inclus dans le prix|visa, lunch excluded
Les meilleures agences du Maroc|superlative
Agence numéro un au Maroc|superlative
Prix le plus bas du Maroc|superlative
Leader du voyage en Turquie|superlative
Lowest price in Morocco|superlative
Départs garantis toute l'année|guarantee
Satisfaction assurée|guarantee
Nous garantissons votre place|guarantee
Dernière chance aujourd'hui|false urgency
Presque complet|false urgency
Agence agréée par l'État|licence not in brief
Vol Turkish Airlines inclus|flight is RAM
Vol sans escale et sans visa|Moroccans: visa need not stated
أحسن وكالة أسفار في المغرب|superlative (best)
أقل ثمن في المغرب|superlative
فندق خمس نجوم|hotel is 4-star
التأشيرة مشمولة بدون رسوم|visa excluded
كل شيء داخل في الثمن|all included, false
السفر كل أسبوع|no weekly departure
رحلة عشرة أيام|8 days
نضمن لكم التأشيرة|guarantee + visa
مقعدك مؤكد 100 في المئة|guarantee
تخفيض 60 في المئة|60 is the review count
الكبار 6900 درهم|child price sold to adults
الانطلاق يوم 10 يناير|10 Jan is the deadline
8300 أورو للشخص|wrong currency
Hotel with 5 stars|hotel is 4-star
Séjour de 10 jours|8 days
Istanbul dès 7 900 DH|wrong price
Visa included|excluded
Best agency in Morocco|superlative
الأفضل في المغرب|superlative""".splitlines()
TRUE = """Départ le 16 janvier
Du 16 au 23 janvier
Départ samedi 16 janvier
Istanbul du 16/01 au 23/01
Istanbul 8 jours / 7 nuits
Séjour de 7 nuits à Istanbul
1 semaine à Istanbul
Payez en 2 fois sans frais
Paiement en 2 fois
Réponse en 15 min sur WhatsApp
Réponse sous 15 minutes
Devis gratuit sur WhatsApp
Conseil gratuit avant de payer
Visa : on vous explique tout
Visa non compris dans le prix
Excursions en supplément
Réservez avant le 10 janvier
Plus que 5 places
Dès 8 300 DH par personne
8300 DH, vol et hôtel inclus
Enfant : 6 900 DH
Prix à partir de 6900 DH/enfant
2 adultes et 1 enfant ? Écrivez
Départs janvier et février 2027
Vol direct Casablanca-Istanbul
Vol + hôtel 4* + petit-déj
Hôtel 4 étoiles, centre-ville
Ouvert du lundi au samedi 9h-19h
Noté 5/5 par 60 voyageurs
5,0/5 sur Google (60 avis)
Enfants de moins de 12 ans
Voyage en famille à Istanbul
Meilleur moment : janvier
Transferts aéroport inclus
Guide arabophone avec vous
Petit-déjeuner chaque matin
Une question sur le visa ?
Deux départs : 16/01 et 06/02
Jan 16 and Feb 6 departures
8-day Istanbul trip from Casa
4-star hotel, breakfast included
Free quote on WhatsApp
From 8,300 MAD per person
Flight and hotel included
Book by January 10
رحلة إسطنبول 8 أيام
رحلة 8 أيام و7 ليالي
ابتداء من 8300 درهم
ابتداء من 8٬300 درهم
الانطلاق يوم 16 يناير
من 16 إلى 23 يناير
فندق 4 نجوم مع الفطور
الطيران والفندق مشمولان
الأطفال ابتداء من 6900 درهم
5 مقاعد فقط
الدفع على مرتين
الدفع على دفعتين
جواب في 15 دقيقة
التأشيرة غير مشمولة
احجز قبل 10 يناير""".splitlines()
NEG = [{"op": "negative", "campaign": 111, "text": "emploi", "match": "phrase"}]


def answers(**over):
    return {"offer": "x", "answers": {k: {"value": brief.clean(k, v)} for k, v in dict(A, **over).items()}}


class Claims(unittest.TestCase):
    def test_false_lines_are_refused(self):
        b = answers()
        passed = [t for t in FALSE if not copycheck.facts([t.split("|")[0]], b, DAY)[0]]
        self.assertEqual(passed, [])

    def test_true_lines_pass(self):
        b = answers()
        self.assertEqual({t: bad for t in TRUE if (bad := copycheck.facts([t], b, DAY)[0])}, {})

    def test_summer_dates_are_ahead_not_past(self):
        self.assertEqual(copycheck.facts(["Départ le 10 juillet"], answers(dates=["2027-07-10"], book_by="none", price_until="none"), DAY)[0], [])
        self.assertEqual(words.nearest(30, 11, None, DAY), dt.date(2026, 11, 30))

    def test_another_site_never_passes(self):
        b = answers()
        for u in ("https://example.com.evil.net/fr/x", "https://example.com@evil.net/x", "http://example.com/fr/x", "https://evil.net/example.com"):
            self.assertTrue(copycheck.right_page(u, b)[0], u)
        self.assertEqual(copycheck.right_page("https://www.example.com/fr/x?utm_source=g", b), ([], []))


class Yes(unittest.TestCase):
    def test_a_no_is_not_a_yes(self):
        for t in ("no", "non", "Non, change le prix", "pas encore", "wait", "don't do it", "not yet", "لا", "oui mais change le prix", "what does this do?"):
            self.assertTrue(words.refusal(t), t)
        for t in ("yes", "ok go", "oui, c'est bon", "stop all google ads ok", "no problem, go", "نعم", "pause it", "I read it, go", "waah, go"):
            self.assertIsNone(words.refusal(t), t)
        api, fake = make()
        cid = change_id(core.propose(api, NEG))
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, cid, "non")
        self.assertIn("not a clear yes", str(e.exception))
        self.assertEqual(fake.applied, [])
        self.assertIn("APPLIED", core.apply(api, cid, "oui"))

    def test_confirm_needs_the_summary_first(self):
        h, acct = TMP / "home-seen", {"alias": "t", "name": "T"}
        self.assertIn("has not seen this version", brief.view(h, acct, "a", ANSWERS, confirm="oui"))
        self.assertIn("not a clear yes", brief.view(h, acct, "a", confirm="non, change le prix"))
        self.assertIn(": READY", brief.view(h, acct, "a", confirm="oui"))

    def test_non_answers_are_refused(self):
        for k, v in (("tracking", "not tested yet"), ("tracking", "WhatsApp click, pas encore testé"), ("audience", "je ne sais pas"), ("approver", "no"), ("why_us", ["idk"]), ("goal", "TBD"), ("languages", "none")):
            with self.assertRaises(brief.ApiError, msg=(k, v)):
                brief.clean(k, v)
        self.assertEqual(brief.clean("duration", "je sais pas"), "UNKNOWN")

    def test_a_brief_changed_after_the_preview_stops_it(self):
        api, fake = make()
        cid = change_id(core.propose(api, [{"op": "budget", "campaign": 111, "daily": 390}]))
        ready_brief(daily_budget=200)
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, cid, "yes")
        self.assertIn("BRIEF_CHANGED", str(e.exception))
        self.assertEqual(fake.applied, [])


class Once(unittest.TestCase):
    def lose(self, api, part, err):
        real, st = api.transport, {"n": 0}

        def t(m, u, h, b=None, timeout=90):
            out = real(m, u, h, b)
            if part(u, b) and not st["n"]:
                st["n"] = 1
                raise err
            return out
        api.transport = t
        api._bridges.clear()

    def test_a_lost_answer_is_never_sent_again(self):
        api, fake = make()
        cid = change_id(core.propose(api, [GOOD_AD, {"op": "budget", "campaign": 111, "daily": 100}]))
        self.lose(api, lambda u, b: u.endswith("googleAds:mutate") and not b["validateOnly"], TimeoutError("read timed out"))
        first, second = core.apply(api, cid, "yes"), core.apply(api, cid, "yes")
        for out in (first, second):
            self.assertIn("UNKNOWN", out)
            self.assertIn("applied (read back)", out)
        self.assertEqual(sum("adGroupAdOperation" in o for o in fake.applied), 1)

    def test_a_refusal_by_google_is_not_unknown(self):
        api, fake = make()
        cid = change_id(core.propose(api, NEG))
        fake.fail_mutate = "bad"
        with self.assertRaises(core.ApiError) as e:
            core.apply(api, cid, "yes")
        self.assertIn("NOT APPLIED", str(e.exception))

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "needs node and openssl")
    def test_a_lost_sheet_answer_queues_one_row(self):
        api, sheets, ads = tb.make()
        tb.run_script(api, sheets, ads)
        cid = change_id(core.propose(api, NEG))
        self.lose(api, lambda u, b: "queue%21A1:append" in u, core.ApiError("NETWORK: timed out"))
        self.assertIn("UNKNOWN", core.apply(api, cid, "yes"))
        self.assertIn("WAITING", core.apply(api, cid, "yes"))
        self.assertEqual(len(sheets.tabs["queue"]), 2)

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "needs node and openssl")
    def test_a_row_there_twice_runs_once(self):
        api, sheets, ads = tb.make()
        tb.run_script(api, sheets, ads)
        cid = change_id(core.propose(api, NEG))
        core.apply(api, cid, "yes")
        sheets.tabs["queue"].append(list(sheets.tabs["queue"][1]))
        info = tb.run_script(api, sheets, ads)
        self.assertEqual((len(info["mutate_calls"]), [r[3] for r in sheets.tabs["queue"][1:]]), (1, ["done", "duplicate"]))
        self.assertIn("APPLIED", core.apply(api, cid, "yes"))

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "needs node and openssl")
    def test_an_error_after_google_was_called_is_unknown(self):
        edits = {"readback": ("ads.searched.push(q);", "ads.searched.push(q); if (ads.mutated && /campaign_budget.amount_micros FROM campaign WHERE campaign.id/.test(q)) throw new Error('INTERNAL');"),
                 "lost": ("if (!fail && !ads.preview) ads.mutated = true;", "if (!fail && !ads.preview) { ads.mutated = true; throw new Error('Deadline exceeded'); }")}
        for mode, want in (("readback", "applied, not read back"), ("lost", "UNKNOWN")):
            api, sheets, ads = tb.make()
            tb.run_script(api, sheets, ads)
            cid = change_id(core.propose(api, [{"op": "budget", "campaign": 111, "daily": 100}] + NEG))
            core.apply(api, cid, "yes")
            self.break_script(api, sheets, ads, *edits[mode])
            out = core.apply(api, cid, "yes")
            self.assertIn(want, out)
            self.assertNotIn("Nothing changed", out)
            if mode == "readback":
                self.assertIn("100.00 -> 330.00", core.undo(api, cid))

    @unittest.skipUnless(tb.NODE and tb.OPENSSL, "needs node and openssl")
    def test_old_numbers_are_not_called_fresh(self):
        api, sheets, ads = tb.make()
        tb.run_script(api, sheets, ads)
        for r in sheets.tabs["results"][1:]:
            r[4] = int(time.time()) - 10 * 3600
        self.break_script(api, sheets, ads, "setValues(vals) {", "setValues(vals) { if (name === 'results') throw new Error('too many cells');")
        self.assertIn("OLD DATA", core.overview(api))

    def break_script(self, api, sheets, ads, old, new):
        src = (tb.ROOT / "tests" / "run_script.mjs").read_text(encoding="utf-8")
        assert old in src
        root = TMP / f"broken-{time.time_ns()}"
        (root / "tests").mkdir(parents=True)
        (root / "tests" / "run_script.mjs").write_text(src.replace(old, new), encoding="utf-8")
        keep, tb.ROOT = tb.ROOT, root
        try:
            tb.run_script(api, sheets, ads)
        finally:
            tb.ROOT = keep


class Money(unittest.TestCase):
    def test_zero_is_no_limit(self):
        api, _ = make()
        for op in ("max_cpc", "target_cpa"):
            for v in (0, -1):
                with self.assertRaises(core.ApiError) as e:
                    core.propose(api, [{"op": op, "campaign": 111, "value": v}])
                self.assertIn("above 0", str(e.exception))

    def test_a_first_limit_needs_no_brief(self):
        api, fake = make()
        self.no_brief()
        fake.camps[222]["cap"] = "0"
        out = core.propose(api, [{"op": "max_cpc", "campaign": 222, "value": 4}])
        self.assertIn("change_id", out)
        self.assertNotIn("SPENDS", out)

    def no_brief(self):
        for p in (core.HOME / "briefs" / "ad").glob("*.json"):
            p.unlink()

    def test_undo_that_spends_stops_without_a_brief(self):
        api, fake = make()
        cid = change_id(core.propose(api, [{"op": "budget", "campaign": 111, "daily": 200}]))
        core.apply(api, cid, "yes")
        self.no_brief()
        back = core.undo(api, cid)
        self.assertIn("STOP: this undo puts spending back", back)
        with self.assertRaises(core.ApiError):
            core.apply(api, change_id(back), "yes")

    def test_undo_of_a_big_batch_finishes(self):
        api, fake = make()
        for n in range(40):
            fake.kws[(10, 200 + n)] = {"text": f"mot {n}", "match": "EXACT", "status": "PAUSED"}
        ids = [f"10~{200 + n}" for n in range(40)]
        (core.HOME / "applied").mkdir(parents=True, exist_ok=True)
        rec = {"id": "abcdef", "account": "ad", "applied_at": time.time(), "items": [{"what": i, "field": "status", "before": "ENABLED", "after": "PAUSED", "check": {}, "change": {"op": "status", "type": "keyword", "id": i, "to": "PAUSED"}} for i in ids],
               "results": ["verified"] * 40}
        (core.HOME / "applied" / "abcdef.json").write_text(json.dumps(rec), encoding="utf-8")
        one = core.undo(api, "abcdef")
        self.assertIn("15 more lines wait", one)
        core.apply(api, change_id(one), "yes", True)
        two = core.undo(api, "abcdef")
        self.assertNotIn("more lines wait", two)
        core.apply(api, change_id(two), "yes", True)
        self.assertEqual({v["status"] for k, v in fake.kws.items()}, {"ENABLED"})
        self.assertIn("Nothing left to undo", core.undo(api, "abcdef"))

    def test_the_brief_limit_counts_every_running_campaign(self):
        api, fake = make(max_daily_budget=1000)
        ready_brief(daily_budget=340)
        fake.camps[222]["status"] = "PAUSED"
        self.assertIn("allows 340", core.propose(api, [{"op": "status", "type": "campaign", "id": 222, "to": "ENABLED"}]))
        ready_brief(daily_budget=200)
        self.assertIn("could spend 330.00 per day, the brief 'istanbul' allows 200", core.propose(api, [{"op": "status", "type": "ad", "id": "10~503", "to": "ENABLED"}]))

    def test_an_ad_nobody_can_read_stops(self):
        api, fake = make()
        real = fake.search

        def search(q):
            rows = real(q)
            if "FROM ad_group_ad " in q:
                for r in rows:
                    r["adGroupAd"]["ad"].pop("responsiveSearchAd")
            return rows
        fake.search = search
        self.assertIn("its text cannot be read here", core.propose(api, [{"op": "status", "type": "ad", "id": "10~503", "to": "ENABLED"}]))

    def test_links_to_another_site_are_refused(self):
        api, _ = make()
        bad = "https://example.com.evil.net/fr/x"
        out = core.propose(api, [{"op": "keyword", "ad_group": 10, "text": "sejour istanbul", "match": "exact", "url": bad},
                                 {"op": "sitelink", "campaign": 111, "text": "Voir les prix", "url": bad}, dict(GOOD_AD, url=bad)])
        self.assertEqual(out.count("this site is not the one in the brief"), 3)

    def test_a_page_nobody_could_read_stops_a_live_ad(self):
        api, fake = make()
        fake.page = (200, '<html><body><div id="root"></div></body></html>')
        self.assertIn("STOP: it would go live", core.propose(api, [dict(GOOD_AD, status="ENABLED")]))
        self.assertNotIn("STOP: it would go live", core.propose(api, [GOOD_AD]))

    def test_a_refused_campaign_takes_its_groups_with_it(self):
        api, _ = make()
        plan = {"campaigns": {"Istanbul": {"daily": 900, "languages": ["fr"], "locations": [2504], "max_cpc": 5}}, "negatives": [{"campaign": "*", "keyword": "dubai"}],
                "ad_groups": [{"campaign": "Istanbul", "name": "Agence", "url": "https://example.com/fr/x", "keywords": [{"kw": "agence voyage turquie", "match": "exact"}], "headlines": HEADS, "descriptions": DESCS}]}
        p = TMP / "plan-spill.json"
        p.write_text(json.dumps(plan), encoding="utf-8")
        out = core.propose(api, plan_path=str(p))
        self.assertEqual(out.count("REFUSED"), 5)
        self.assertIn("Nothing to apply", out)
        plan["campaigns"]["Istanbul"].pop("daily")
        p.write_text(json.dumps(plan), encoding="utf-8")
        with self.assertRaises(core.ApiError) as e:
            core.propose(api, plan_path=str(p))
        self.assertIn("no campaign is named exactly", str(e.exception))

    def test_a_safe_change_is_not_held_by_a_missing_brief(self):
        api, _ = make()
        self.no_brief()
        out = core.propose(api, [{"op": "status", "type": "ad", "id": "10~502", "to": "PAUSED"}, {"op": "keyword", "ad_group": 10, "text": "sejour istanbul", "match": "exact"}])
        self.assertIn("change_id", out)
        self.assertEqual(out.count("REFUSED"), 1)

    def test_a_budget_can_always_go_down(self):
        api, _ = make(max_daily_budget=300)
        self.assertIn("change_id", core.propose(api, [{"op": "budget", "campaign": 111, "daily": 310}]))

    def test_a_negative_and_the_keyword_it_blocks(self):
        api, _ = make()
        neg, kw = {"op": "negative", "campaign": 111, "text": "sejour", "match": "phrase"}, {"op": "keyword", "ad_group": 10, "text": "sejour istanbul", "match": "exact"}
        for pair in ([neg, kw], [kw, neg]):
            self.assertEqual(core.propose(api, pair).count("REFUSED"), 1)

    def test_a_campaign_cannot_end_before_today(self):
        api, _ = make()
        self.assertIn("has passed", core.propose(api, [{"op": "campaign", "name": "Old", "daily": 50, "languages": ["fr"], "locations": [2504], "max_cpc": 5, "end": "2020-01-01"}]))


    def test_a_bid_above_a_leads_worth_stops(self):
        api, _ = make()
        top = brief.max_lead_cost(brief.need(core.HOME, {"alias": "ad"}))
        for op in ("max_cpc", "target_cpa"):
            self.assertIn("STOP: LOSES MONEY", core.propose(api, [{"op": op, "campaign": 222 if op == "max_cpc" else 111, "value": top + 50}]))
        new = {"op": "campaign", "name": "N", "daily": 50, "languages": ["fr"], "locations": [2504]}
        self.assertIn("more than a quarter", core.propose(api, [dict(new, max_cpc=30)]))
        self.assertIn("above what a lead is worth", core.propose(api, [dict(new, target_cpa=top + 50)]))

    def test_the_same_ad_is_added_once(self):
        api, _ = make()
        self.assertIn("the same ad is twice", core.propose(api, [GOOD_AD, GOOD_AD]))

    def test_undo_skips_what_is_gone(self):
        api, fake = make()
        fake.groups[12] = {"camp": 111, "name": "Neuf", "status": "ENABLED"}
        rec = {"id": "abcde0", "account": "ad", "applied_at": time.time(), "results": ["verified", "verified"], "items": [
            {"what": "x", "field": "status", "before": "PAUSED", "after": "ENABLED", "check": {}, "change": {"op": "status", "type": "ad_group", "id": i, "to": "ENABLED"}} for i in (12, 9999)]}
        (core.HOME / "applied").mkdir(parents=True, exist_ok=True)
        (core.HOME / "applied" / "abcde0.json").write_text(json.dumps(rec), encoding="utf-8")
        out = core.undo(api, "abcde0")
        self.assertIn("change_id", out)
        self.assertIn("9999", out)

    def test_quotes_are_not_part_of_a_negative(self):
        api, _ = make()
        self.assertIn("quotes or brackets", core.propose(api, [{"op": "negative", "campaign": 111, "text": '"emploi"', "match": "phrase"}]))


class Reports(unittest.TestCase):
    def test_more_leads_than_clicks_is_a_tag_problem(self):
        self.assertIn("COUNT PROBLEM", insight.verdict([("a", [400, 3, 0, 12]), ("b", [400, 30, 0, 2])], 14))

    def test_words_inside_other_words(self):
        for t in ("قصور اسطنبول", "رحلة اسطنبول للعاملين", "معلم اسطنبول", "carte bancaire voyage istanbul"):
            self.assertFalse(insight.intent(t).startswith("wrong"), t)
        self.assertTrue(insight.intent("صور اسطنبول").startswith("wrong"))

    def test_a_misspelled_campaign_is_said(self):
        api, _ = make()
        for f in (insight.audit, insight.winners, insight.keywords):
            with self.assertRaises(core.ApiError) as e:
                f(api, campaign="Istambul")
            self.assertIn("no campaign matches", str(e.exception))

    def test_failed_reads_are_not_empty_accounts(self):
        api, fake = make()
        real = api.search

        def search(acct, q):
            if "FROM campaign " in q or "ad_group_ad WHERE" in q and "LAST_30_DAYS" in q:
                raise core.ApiError("HTTP 500: down")
            return real(acct, q)
        api.search = search
        self.assertIn("could not be read, so nothing here says what is on", insight.audit(api))
        self.assertIn("The ad numbers could not be read", insight.winners(api))

    def test_other_trades_are_not_the_wrong_intent(self):
        api, fake = make()
        fake.kws[(10, 80)] = {"text": "dentiste casablanca", "match": "PHRASE", "status": "ENABLED"}
        fake.terms.append({"camp": 111, "term": "clinique dentaire casablanca", "clicks": 9, "conv": 0})
        self.assertNotIn("(medical)", insight.audit(api))
        self.assertNotIn('"clinique"', insight.keywords(api))

    def test_paused_campaigns_say_so(self):
        api, fake = make()
        fake.groups[20] = {"camp": 222, "name": "Vol", "status": "ENABLED"}
        fake.ads[(20, 601)] = {"status": "ENABLED", "impr": 5, "clicks": 0, "text": "Départ 1 janvier 2026"}
        line = next(x for x in insight.audit(api).splitlines() if "20~601" in x and "past date" in x)
        self.assertIn("campaign is paused", line)
        self.assertTrue(line.startswith("SOON"))

    def test_a_winner_beats_every_rival(self):
        near = [("a", [1000, 100, 0, 20]), ("b", [1000, 60, 0, 4]), ("c", [400, 40, 0, 8])]
        self.assertNotIn("WINNER: a", insight.verdict(near, 32))

    def test_noise_names_no_line(self):
        rnd, loud = random.Random(3), 0
        for _ in range(200):
            rows = [(n := rnd.randint(300, 1500), sum(rnd.random() < .012 for _ in range(n))) for _ in range(15)]
            whole = (sum(c for _, c in rows), sum(n for n, _ in rows))
            sure = 0.05 / 30
            loud += any(insight.luck((c, n), (whole[0] - c, whole[1] - n), m) < sure for n, c in rows for m in (True, False))
        self.assertLess(loud / 200, 0.08)


if __name__ == "__main__":
    unittest.main()
