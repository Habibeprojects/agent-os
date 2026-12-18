"""What to fix, what wins, which words to buy: audit, winners and keywords. Read-only. Stdlib only."""
import datetime as dt
import math
import re
import random

import brief
import copycheck
import core
import words
from bridge import ApiError, Pending

M, ALIVE, g, num, only, kw_fmt = core.M, core.ALIVE, core.g, core.num, core.only, core.kw_fmt
D30 = "segments.date DURING LAST_30_DAYS"
Q = {
    "camps": "SELECT campaign.id, campaign.name, campaign.status, campaign.advertising_channel_type, campaign.bidding_strategy_type, campaign_budget.amount_micros, "
             "campaign.target_cpa.target_cpa_micros, campaign.maximize_conversions.target_cpa_micros, campaign.target_spend.cpc_bid_ceiling_micros, "
             f"{M}, metrics.search_impression_share, metrics.search_budget_lost_impression_share, metrics.search_rank_lost_impression_share "
             f"FROM campaign WHERE {ALIVE} AND {D30}",
    "settings": "SELECT campaign.id, campaign.name, campaign.status, campaign.ai_max_setting.enable_ai_max, campaign.geo_target_type_setting.positive_geo_target_type, "
                "campaign.network_settings.target_search_network, campaign.network_settings.target_content_network, campaign_budget.explicitly_shared "
                f"FROM campaign WHERE {ALIVE}",
    "ends": f"SELECT campaign.id, campaign.name, campaign.status, campaign.end_date_time FROM campaign WHERE {ALIVE}",
    "ads": core.W["text"],
    "ads30": "SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group_ad.ad.id, ad_group_ad.status, "
             f"{M} FROM ad_group_ad WHERE ad_group_ad.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE} AND {D30}",
    "lines": "SELECT campaign.id, campaign.name, ad_group.id, ad_group_ad.ad.id, ad_group_ad_asset_view.field_type, asset.text_asset.text, "
             f"{M} FROM ad_group_ad_asset_view WHERE {ALIVE} AND {D30} AND metrics.impressions > 0",
    "kws": "SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, ad_group.status, ad_group_criterion.criterion_id, ad_group_criterion.keyword.text, "
           f"ad_group_criterion.keyword.match_type, ad_group_criterion.status, ad_group_criterion.quality_info.quality_score, {M} FROM keyword_view "
           f"WHERE ad_group_criterion.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND {ALIVE} AND {D30}",
    "terms": "SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, search_term_view.search_term, search_term_view.status, "
             f"{M} FROM search_term_view WHERE {ALIVE} AND {D30} AND metrics.clicks > 0",
    "actions": "SELECT conversion_action.id, conversion_action.name, conversion_action.type, conversion_action.category, conversion_action.primary_for_goal, "
               "conversion_action.counting_type FROM conversion_action WHERE conversion_action.status = 'ENABLED'",
    "auto": "SELECT recommendation_subscription.type, recommendation_subscription.status FROM recommendation_subscription",
    "c_assets": f"SELECT campaign.id, campaign.name, campaign.status, campaign_asset.field_type, campaign_asset.status, asset.sitelink_asset.end_date, asset.sitelink_asset.link_text FROM campaign_asset WHERE campaign_asset.status = 'ENABLED' AND {ALIVE}",
    "hours": "SELECT campaign.id, campaign.name, segments.day_of_week, segments.hour, "
             f"{M} FROM campaign WHERE {ALIVE} AND {D30} AND metrics.impressions > 0",
    "devices": f"SELECT campaign.id, campaign.name, segments.device, {M} FROM campaign WHERE {ALIVE} AND {D30} AND metrics.impressions > 0",
}
EXTRA = ("ends", "actions", "auto", "c_assets", "neg_ag", "neg_shared", "neg_links", "devices")
WRONG = {
    "jobs": ["emploi", "emplois", "recrutement", "travail", "salaire", "stage", "job", "jobs", "وظيفة", "وظائف", "عمل", "توظيف"],
    "studies": ["universite", "etudes", "etudier", "bourse", "دراسة", "جامعة", "جامعات", "منحة"],
    "medical": ["greffe", "cheveux", "dentaire", "dentiste", "clinique", "chirurgie", "dental", "dentist", "clinic", "teeth", "surgery", "hair transplant", "زراعة", "الشعر", "الأسنان", "عيادة"],
    "free info": ["meteo", "carte", "wikipedia", "pdf", "drapeau", "histoire", "photo", "photos", "wallpaper", "heure", "decalage", "طقس", "خريطة", "توقيت", "صور", "علم", "تاريخ"],
    "entertainment": ["film", "serie", "chanson", "match", "مسلسل", "فيلم", "أغنية", "مباراة"],
    "visa only": ["visa", "ambassade", "consulat", "تأشيرة", "فيزا", "سفارة", "قنصلية"],
    "free": ["gratuit", "gratuite", "مجانا", "مجاني"],
}
SCHOOL = ["formation", "formations", "cours", "atelier", "training", "course", "courses", "workshop", "ecole", "school", "تكوين", "دورة", "دورات", "ورشة"]
BUY = ["prix", "tarif", "tarifs", "offre", "offres", "promo", "promotion", "agence", "agences", "reserver", "reservation", "organise", "organises", "sejour", "pack", "forfait",
       "package", "pas cher", "devis", "acheter", "depart", "ثمن", "الثمن", "سعر", "أسعار", "عرض", "عروض", "وكالة", "وكالات", "حجز", "رحلة منظمة", "رحلات منظمة", "باقة", "price", "deal", "book", "agency"]
INFO = ["que faire", "comment", "pourquoi", "quand", "blog", "avis", "forum", "guide", "itineraire", "كيف", "متى", "أين", "ماذا", "how", "what", "when", "best time"]
STOP = set("de du des la le les l d a au aux en et ou pour par sur avec un une the of to in for and من في الى على مع و ال عن".split())


def need_clicks(p, tests=1):
    return None if not 1e-6 < p < 1 else math.ceil(math.log(0.05 / max(tests, 1)) / math.log(1 - p))


def fair_need(p, clicks):
    base = need_clicks(p)
    return None if base is None else need_clicks(p, sum(1 for c in clicks if c >= base))


def luck(a, b, more=True):
    won = math.floor(a[0]) if more else math.ceil(a[0])
    leads, share = won + (math.ceil(b[0]) if more else math.floor(b[0])), a[1] / (a[1] + b[1])
    mine = range(won, leads + 1) if more else range(0, won + 1)
    return min(1.0, sum(math.comb(leads, k) * share ** k * (1 - share) ** (leads - k) for k in mine)) if leads <= 900 else 1 - beats(a, b) if more else beats(a, b)


def beats(a, b, draws=4000):
    rnd = random.Random(7)
    x = (a[0] + 0.5, max(a[1] - a[0], 0) + 0.5)
    y = (b[0] + 0.5, max(b[1] - b[0], 0) + 0.5)
    return sum(rnd.betavariate(*x) > rnd.betavariate(*y) for _ in range(draws)) / draws


def m4(r):
    return num(g(r, "metrics.impressions")), num(g(r, "metrics.clicks")), num(g(r, "metrics.cost_micros")) / 1e6, num(g(r, "metrics.conversions"))


def add(d, k, r):
    cur = d.setdefault(k, [0, 0, 0.0, 0.0])
    for n, x in enumerate(m4(r)):
        cur[n] += x
    return cur


class Data:
    def __init__(self, api, acct, campaign=None):
        self.api, self.acct, self.campaign, self.gaps, self.cache = api, acct, campaign, [], {}

    def get(self, *names):
        self.api.prefetch(self.acct, [Q[n] if n in Q else core.W[n] for n in ((*names, "camp") if self.campaign else names)])
        if self.campaign and not self.rows("camp") and self.cache["camp"] is not None:
            raise ApiError(f"NOT_FOUND: no campaign matches {self.campaign!r}. The account has: " + "; ".join(sorted(str(g(r, "campaign.name")) for r in self.cache["camp"])))
        for n in names:
            self.rows(n)

    def rows(self, name):
        if name not in self.cache:
            try:
                self.cache[name] = self.api.search(self.acct, Q[name] if name in Q else core.W[name])
            except Pending:
                if name not in EXTRA:
                    raise
                self.cache[name] = None
                self.gaps.append(f"{name}: waiting for the script's next run")
            except ApiError as e:
                self.cache[name] = None
                self.gaps.append(f"{name}: {str(e).splitlines()[0][:140]}")
        rows = self.cache[name]
        return [] if rows is None else rows if name in ("actions", "auto", "neg_shared", "neg_links") else only(rows, self.campaign)

    def missing(self, name):
        self.rows(name)
        return self.cache[name] is None


def group_name(r):
    return f"{g(r, 'campaign.name')} > {g(r, 'ad_group.name')}"


def ad_lines(r):
    rsa = "ad_group_ad.ad.responsive_search_ad."
    return [h.get("text", "") for h in g(r, rsa + "headlines", []) or []], [x.get("text", "") for x in g(r, rsa + "descriptions", []) or []]


def live_keywords(d):
    return [r for r in d.rows("kw") if g(r, "ad_group_criterion.status") == "ENABLED" and g(r, "ad_group.status") == "ENABLED"]


def audit(api, alias=None, campaign=None, today=None):
    today = today or dt.date.today()
    acct = api.account(alias)
    d = Data(api, acct, campaign)
    d.get("camps", "settings", "ends", "ads", "ads30", "kws", "kw", "terms", "actions", "auto", "c_assets", *core.NEG)
    found, soon = [], brief_dates(acct, today)
    camps = d.rows("camps")
    stats = {str(g(r, "campaign.id")): m4(r) for r in camps}
    names = {str(g(r, "campaign.id")): g(r, "campaign.name") for r in d.rows("settings") or camps}
    status = {str(g(r, "campaign.id")): g(r, "campaign.status") for r in d.rows("settings") or camps}
    running = {i for i, x in status.items() if x == "ENABLED"}

    def hit(sev, where, problem, fix, cost=0.0, camp=None):
        off = camp is not None and str(camp) not in running
        found.append((min(3, sev + 1) if off and running else sev, cost, where, problem + (" (campaign is paused)" if off else ""), fix))

    search = {str(g(r, "campaign.id")) for r in camps if g(r, "campaign.advertising_channel_type") == "SEARCH"}
    for i, (impr, clicks, cost, conv) in stats.items():
        if clicks >= 30 and conv == 0:
            hit(1, names.get(i, i), f"{clicks:.0f} clicks, {cost:.0f} spent, 0 conversions", "test the WhatsApp tag on the live page first; if it fires, the offer or the page is wrong", cost, i)
    for r in camps:
        i = str(g(r, "campaign.id"))
        lost_b, lost_r = g(r, "metrics.search_budget_lost_impression_share"), g(r, "metrics.search_rank_lost_impression_share")
        if lost_b is not None and num(lost_b) >= 0.15 and stats[i][3] > 0:
            hit(3, names[i], f"the budget stops it on {num(lost_b) * 100:.0f}% of searches and it converts", "a raise can bring more leads, if one lead costs less than it earns", camp=i)
        elif lost_r is not None and num(lost_r) >= 0.4 and stats[i][0] >= 200:
            hit(3, names[i], f"low rank hides it on {num(lost_r) * 100:.0f}% of searches", "better match between keyword, ad and page, then the bid limit. More budget will not help", camp=i)
    for r in d.rows("settings"):
        i, n = str(g(r, "campaign.id")), g(r, "campaign.name")
        if g(r, "campaign.ai_max_setting.enable_ai_max") is True:
            hit(1, n, "AI Max is on: Google writes lines nobody checked", "turn it off in the campaign settings", camp=i)
        if i in search and g(r, "campaign.network_settings.target_content_network") is True:
            hit(2, n, "Display network is on in a Search campaign", "turn it off in the campaign settings", camp=i)
        if g(r, "campaign.geo_target_type_setting.positive_geo_target_type") == "PRESENCE_OR_INTEREST" and i in search:
            hit(2, n, "people outside the area can see the ads ('presence or interest')", "set location to 'Presence' in the campaign settings", camp=i)
        if g(r, "campaign_budget.explicitly_shared") is True:
            hit(3, n, "its budget is shared with other campaigns", "give it its own budget, or read all campaigns of the group together", camp=i)
    for r in d.rows("ends"):
        raw = str(g(r, "campaign.end_date_time") or "")[:10]
        if raw and raw < "2037" and g(r, "campaign.status") == "ENABLED":
            end = dt.date.fromisoformat(raw)
            if end < today + dt.timedelta(days=3):
                hit(1 if end < today else 2, g(r, "campaign.name"), f"end date {end}", "move the end date or plan the stop")
    ad30 = {}
    for r in d.rows("ads30"):
        add(ad30, (str(g(r, "ad_group.id")), str(g(r, "ad_group_ad.ad.id"))), r)
    groups, per_group_kw = {}, {}
    for r in live_keywords(d):
        per_group_kw.setdefault(str(g(r, "ad_group.id")), []).append(g(r, "ad_group_criterion.keyword.text", ""))
    for r in d.rows("ads"):
        if g(r, "ad_group.status") == "ENABLED":
            groups.setdefault(str(g(r, "ad_group.id")), []).append(r)
    for ag, rows in groups.items():
        on = [r for r in rows if g(r, "ad_group_ad.status") == "ENABLED"]
        where, camp = group_name(rows[0]), str(g(rows[0], "campaign.id"))
        if not on and ag in per_group_kw:
            hit(2, where, "no enabled ad: its keywords can show nothing", "enable the best ad or write a new one", camp=camp)
        elif len(on) == 1:
            hit(3, where, "one ad only, so nothing is compared", "add a second ad with a different reason to click", camp=camp)
        elif len(on) > 3:
            hit(3, where, f"{len(on)} enabled ads", "keep the 2 or 3 that serve, pause the rest", camp=camp)
        total = sum(ad30.get((ag, str(g(r, "ad_group_ad.ad.id"))), [0])[0] for r in on)
        for r in on:
            aid = str(g(r, "ad_group_ad.ad.id"))
            tag = f"{where}, ad {ag}~{aid}"
            appr = g(r, "ad_group_ad.policy_summary.approval_status", "")
            topics = ", ".join(sorted({t.get("topic", "") for t in g(r, "ad_group_ad.policy_summary.policy_topic_entries", []) or []}))
            if appr == "DISAPPROVED":
                hit(1, tag, f"refused by Google ({topics or 'no reason given'})", "fix the text, or appeal in the browser if the flag is wrong", camp=camp)
            elif appr == "APPROVED_LIMITED" and topics:
                hit(3, tag, f"limited by Google ({topics})", "read the reason and rewrite that line", camp=camp)
            if g(r, "ad_group_ad.ad_strength") == "POOR":
                hit(2, tag, "ad strength is Poor: Google shows it last", "unpin or add variants, fill 15 headlines and 4 descriptions", camp=camp)
            impr = ad30.get((ag, aid), [0])[0]
            if total >= 300 and impr < total * 0.03 and len(on) > 1 and appr.startswith("APPROVED"):
                hit(2, tag, f"approved but starved: {impr:.0f} of {total:.0f} impressions in 30 days", "approved is not served: make it stronger or pause it", camp=camp)
            hs, ds = ad_lines(r)
            gone = lambda t: any((w := words.nearest(*x, today, soon)) and w < today for x in words.days(t)) or any(c and c < today for c in words.countdowns(t))
            far = [t for t in hs + ds for x in words.days(t) if not x[2] and (w := words.nearest(*x, today, soon)) and (w - today).days > 200 and w not in soon]
            past = [t for t in hs + ds if gone(t)]
            if past:
                hit(1, tag, f"{len(past)} lines show a past date, like {past[0]!r}", "pause this ad and write the next date", camp=camp)
            elif far:
                hit(2, tag, f"a date with no year that is past or more than 6 months away: {far[0]!r}", "check if it is last season's date", camp=camp)
            url = (g(r, "ad_group_ad.ad.final_urls", []) or [""])[0]
            if hs and words.is_arabic(" ".join(hs)) and re.search(r"//[^/]+/(?:fr|en|es)(?:[/?#]|$)", url):
                hit(2, tag, f"Arabic ad, but the page is {url.split('?')[0]}", "send it to the Arabic page", camp=camp)
    negs, kws, stuck = core.negatives(d.rows), live_keywords(d), {}
    for r in kws:
        text = g(r, "ad_group_criterion.keyword.text", "")
        block = [kw_fmt(t, m) + (f" ({src})" if src != "campaign" else "") for t, m, src in negs.for_group(g(r, "campaign.id"), g(r, "ad_group.id")) if words.neg_blocks(t, m, text)]
        if block:
            stuck.setdefault((str(g(r, "campaign.id")), f"{names.get(str(g(r, 'campaign.id')), '')} > {g(r, 'ad_group.name')}", ", ".join(block[:3])), []).append(text)
        if g(r, "ad_group_criterion.keyword.match_type") == "BROAD":
            hit(2, g(r, "ad_group.name"), f"broad match keyword {text!r}", "use phrase or exact", camp=g(r, "campaign.id"))
    for (i, where, block), texts in stuck.items():
        hit(1, where, f"{len(texts)} keywords can never show: blocked by the negative {block}. {'; '.join(texts[:4])}", "remove that negative in the browser, or pause the keywords", camp=i)
    seen = {}
    for r in kws:
        seen.setdefault((str(g(r, "campaign.id")), words.fold(g(r, "ad_group_criterion.keyword.text", "")), g(r, "ad_group_criterion.keyword.match_type")), set()).add(g(r, "ad_group.name"))
    for (i, text, _), where in seen.items():
        if len(where) > 1:
            hit(3, names.get(i, i), f"keyword {text!r} lives in {len(where)} ad groups: {', '.join(sorted(where)[:3])}", "keep it in the group whose ad fits best", camp=i)
    clicks_of = {}
    for r in d.rows("kws"):
        clicks_of.setdefault(str(g(r, "campaign.id")), []).append(m4(r)[1])
    for r in d.rows("kws"):
        impr, clicks, cost, conv = m4(r)
        i = str(g(r, "campaign.id"))
        if g(r, "ad_group_criterion.status") != "ENABLED":
            continue
        qs = g(r, "ad_group_criterion.quality_info.quality_score")
        kw = f"{g(r, 'ad_group.name')}, {kw_fmt(g(r, 'ad_group_criterion.keyword.text', ''), g(r, 'ad_group_criterion.keyword.match_type'))} {g(r, 'ad_group.id')}~{g(r, 'ad_group_criterion.criterion_id')}"
        if qs and num(qs) <= 4 and cost >= 10:
            hit(2, kw, f"quality score {num(qs):.0f}: each click costs more", "put this keyword with an ad and a page that use its words", cost, i)
        s = stats.get(i)
        need = fair_need(s[3] / s[1], clicks_of[i]) if s and s[1] and s[3] >= 5 else None
        if need and conv == 0 and clicks >= need:
            hit(2, kw, f"{clicks:.0f} clicks, 0 conversions: past the {need} clicks where bad luck is under 5%", "check 90 days, then pause it", cost, i)
    sells = known_text(acct, kws)
    waste = [(words_why(g(r, "search_term_view.search_term", ""), sells), r) for r in d.rows("terms") if num(g(r, "metrics.conversions")) == 0]
    waste = [(w, r) for w, r in waste if w]
    if waste:
        cost = sum(m4(r)[2] for _, r in waste)
        top = sorted(waste, key=lambda x: -m4(x[1])[2])[:4]
        hit(2, "search terms", f"{len(waste)} searches with the wrong intent: " + ", ".join(f"{g(r, 'search_term_view.search_term')} ({w})" for w, r in top), "ads_keywords tests the negatives for you", cost)
    wins = [r for r in d.rows("terms") if num(g(r, "metrics.conversions")) > 0 and g(r, "search_term_view.status") == "NONE"]
    if wins:
        hit(3, "search terms", f"{len(wins)} searches brought leads and are not keywords yet", "ads_keywords lists them, ready to add")
    if not d.missing("actions"):
        main_ = [r for r in d.rows("actions") if g(r, "conversion_action.primary_for_goal") is True]
        if not main_:
            hit(1, "conversions", "no primary conversion action", "set the WhatsApp click as Primary in Goals")
        for r in main_:
            if g(r, "conversion_action.category") in ("PAGE_VIEW", "ENGAGEMENT", "DEFAULT"):
                hit(2, "conversions", f"{g(r, 'conversion_action.name')!r} ({g(r, 'conversion_action.category').lower()}) steers the bidding", "make it Secondary: only real leads should be Primary")
            if g(r, "conversion_action.counting_type") == "MANY_PER_CLICK":
                hit(3, "conversions", f"{g(r, 'conversion_action.name')!r} counts every click, not one per person", "set Count to One")
    for r in d.rows("auto"):
        if g(r, "recommendation_subscription.status") == "ENABLED":
            hit(1, "auto-apply", f"Google applies '{str(g(r, 'recommendation_subscription.type', '')).lower()}' by itself", "turn it off in Recommendations > Auto-apply")
    kinds = {}
    for r in d.rows("c_assets"):
        kinds.setdefault(str(g(r, "campaign.id")), []).append(g(r, "campaign_asset.field_type"))
        end = str(g(r, "asset.sitelink_asset.end_date") or "")[:10]
        if end and end < today.isoformat():
            hit(3, g(r, "campaign.name"), f"sitelink {g(r, 'asset.sitelink_asset.link_text')!r} ended on {end}", "replace it")
    if not d.missing("c_assets"):
        for i in search:
            have = kinds.get(i, [])
            short = [f"{have.count(k)} {label}" for k, label, want in (("SITELINK", "sitelinks", 4), ("CALLOUT", "callouts", 4), ("STRUCTURED_SNIPPET", "snippets", 1)) if have.count(k) < want]
            if short:
                hit(3, names.get(i, i), "campaign assets are thin: " + ", ".join(short) + " (want 4, 4 and 1)", "add them; they make the ad bigger for free")
    found.sort(key=lambda f: (f[0], -f[1]))
    label = {1: "FIX FIRST", 2: "SOON", 3: "IMPROVE"}
    n = {s: sum(1 for f in found if f[0] == s) for s in label}
    head = (f"AUDIT, {acct.get('name', acct['alias'])}, last 30 days: {n[1]} to fix first, {n[2]} soon, {n[3]} to improve. "
            + ("The campaign list could not be read, so nothing here says what is on." if not status else f"{len(running)} campaigns are on." if running else
               ("This campaign is" if len(status) == 1 else "Every campaign is" if not campaign else "These campaigns are") + " paused: this is what would go live again on a restart."))
    shown = found[:30]
    rows = [[label[s], w, p, f"{c:.0f}" if c else "", x] for s, c, w, p, x in shown]
    tail = []
    if len(found) > len(shown):
        tail.append(f"{len(found) - len(shown)} more: give one campaign to see them")
    tail.append("NOT CHECKED: " + ("; ".join(d.gaps) + "; " if d.gaps else "") + "funds left, automated rules, the live page and tag, answers in the lead sheet")
    return api.stamp(acct) + head + "\n" + core.tsv(["when", "where", "problem", "money", "fix"], rows) + "\n" + "\n".join(tail)


def brief_dates(acct, today):
    out = set()
    for b in brief.all_briefs(core.HOME, acct["alias"]):
        v = brief.val(b, "dates")
        out |= {dt.date.fromisoformat(x) for x in v} if isinstance(v, list) else set()
        out |= {x for k in ("book_by", "price_until") if (x := brief.day(b, k))}
    return out


def known_text(acct, kws=(), b=None):
    briefs = [b] if b else brief.all_briefs(core.HOME, acct["alias"])
    return " | ".join([copycheck.support(x) for x in briefs] + [g(r, "ad_group_criterion.keyword.text", "") for r in kws])


def words_why(term, sells=""):
    sells = copycheck.support(sells) if isinstance(sells, dict) else sells or ""
    term = re.sub(r"cartes? (?:bancaires?|visa|bleue)", " ", words.fold(term))
    for why, lex in WRONG.items():
        w = words.has(term, lex)
        if why in ("jobs", "studies") and words.has(sells, SCHOOL):
            continue
        if w and not words.has(sells, [w] if why.startswith("free") else lex) and not words.has(term, BUY[:4] + ["وكالة", "ثمن"]):
            return why
    return None


def intent(term, sells=""):
    why = words_why(term, sells)
    if why:
        return "wrong: " + why
    if words.has(term, BUY):
        return "buy"
    return "info" if words.has(term, INFO) else "unclear"


def winners(api, alias=None, campaign=None, today=None):
    acct = api.account(alias)
    d = Data(api, acct, campaign)
    d.get("ads", "ads30", "lines")
    text = {(str(g(r, "ad_group.id")), str(g(r, "ad_group_ad.ad.id"))): ad_lines(r)[0] for r in d.rows("ads")}
    on = {(str(g(r, "ad_group.id")), str(g(r, "ad_group_ad.ad.id"))) for r in d.rows("ads") if g(r, "ad_group_ad.status") == "ENABLED"}
    by = {}
    for r in d.rows("ads30"):
        ag, ad = str(g(r, "ad_group.id")), str(g(r, "ad_group_ad.ad.id"))
        s = add(by.setdefault((ag, group_name(r)), {}), ad, r)
        if not s[0]:
            by[(ag, group_name(r))].pop(ad)
    out, small, few = [], [], []
    for (ag, name), ads in sorted(by.items(), key=lambda x: -sum(a[2] for a in x[1].values())):
        if not ads or sum(a[1] for a in ads.values()) < 5:
            continue
        rank = sorted(ads.items(), key=lambda x: (-(x[1][3] / x[1][0]), -(x[1][1] / x[1][0])))
        conv = sum(a[3] for a in ads.values())
        said = verdict(rank, conv)
        if said.startswith("NOT ENOUGH") and conv < 5:
            small.append(f"{name} ({conv:.1f} leads, {len(ads)} ads)")
            continue
        out.append(f"\n{name}: {conv:.1f} leads from {sum(a[1] for a in ads.values()):.0f} clicks")
        for ad, (i, c, cost, cv) in rank[:4]:
            hs, price = text.get((ag, ad), []), (f"{cost / cv:.0f} each" if cv else f"{cost:.0f} spent") + (" [more leads than clicks: one person is counted several times, check the tag]" if cv > c else "")
            out.append(f"  {ag}~{ad} {'on ' if (ag, ad) in on else 'off'} {i:.0f} impr, {c:.0f} clicks ({c / i * 100:.1f}%), {cv:.1f} leads, {price}"
                       + (" | " + " / ".join(hs[:2]) if hs else ""))
        out.append("  " + said)
    if small:
        out.append("\nNOT ENOUGH DATA (under 5 leads, so no ad can be judged): " + "; ".join(small))
    if d.missing("ads30"):
        out = ["\nThe ad numbers could not be read, so nothing is judged here."]
    elif not out:
        out = ["\nNo ad group has 5 clicks in the last 30 days: nothing to compare yet."]
    camps = {}
    for r in d.rows("lines"):
        kind, t = g(r, "ad_group_ad_asset_view.field_type"), g(r, "asset.text_asset.text", "")
        if kind == "HEADLINE" and t:
            lines, angles, total = camps.setdefault(g(r, "campaign.name"), ({}, {}, [0, 0, 0.0, 0.0]))
            add(lines, t, r)
            add(angles, ("ar " if words.is_arabic(t) else "fr/en ") + copycheck.angle(t), r)
    leads = {}
    for r in d.rows("ads30"):
        add(leads, g(r, "campaign.name"), r)
    for name, (lines, angles, _) in sorted(camps.items(), key=lambda x: -leads.get(x[0], [0, 0, 0, 0])[3]):
        got = leads.get(name, [0, 0, 0, 0])[3]
        if got < 10:
            few.append(f"{name} ({got:.1f})")
            continue
        out.append(f"\n{name}, headlines by reason to click. Google credits a lead to every line of the ad that was shown, so this is a direction, not a proof:")
        rows = sorted(angles.items(), key=lambda x: -(x[1][3] / x[1][0]))
        out.append(core.tsv(["type", "impr", "ctr", "leads per 1000 impr"], [[k, int(v[0]), f"{v[1] / v[0] * 100:.1f}%", f"{v[3] / v[0] * 1000:.1f}"] for k, v in rows if v[0] >= 100]))
        big = {t: v for t, v in lines.items() if v[0] >= 100}
        whole = [sum(v[n] for v in lines.values()) for n in range(4)]
        rest = lambda t, n: (whole[n] - big[t][n], whole[0] - big[t][0])
        sure = 0.05 / max(len(big) * 2, 1)
        mine = lambda t: (big[t][3], big[t][0])
        good = [t for t in big if big[t][3] >= 3 and rest(t, 3)[1] > 0 and luck(mine(t), rest(t, 3)) < sure]
        bad = [t for t in big if big[t][1] >= 20 and rest(t, 3)[1] > 0 and luck(mine(t), rest(t, 3), False) < sure]
        one = lambda t: f"{t!r} ({big[t][0]:.0f} impr, {big[t][1]:.0f} clicks, {big[t][3]:.1f} leads)"
        pick = lambda ts, sign: "; ".join(map(one, sorted(ts, key=lambda t: sign * big[t][3] / big[t][0])[:6]))
        out.append("KEEP in the next ad: " + (pick(good, -1) or "no line is clearly better yet"))
        out.append("REPLACE first: " + (pick(bad, 1) or "no line is clearly worse yet"))
        thin = [a for a in ("price", "date", "proof", "included", "who", "fear") if sum(v[0] for k, v in angles.items() if k.split(" ", 1)[1] == a) < 100]
        out.append("NEXT TEST: one new ad per group that leads with " + (f"a reason with under 100 impressions so far: {', '.join(thin)}" if thin else "the second best type above, in new words"))
    if few:
        out.append("\nHeadlines not judged, fewer than 10 leads: " + "; ".join(few))
    tail = ["", "A lead is a counted conversion, not a sale: ask how many of them paid. Ads that ran on different days met different prices and seasons, so compare them with care."]
    if d.gaps:
        tail.append("NOT CHECKED: " + "; ".join(d.gaps))
    return api.stamp(acct) + f"WINNERS, {acct.get('name', acct['alias'])}, last 30 days" + "\n".join(out) + "\n".join(tail)


def verdict(rank, conv):
    if len(rank) < 2:
        return "ONE AD ONLY: add a second one with a different reason to click."
    strong = [r for r in rank if r[1][3] >= 5 and r[1][0] >= 100]
    if conv >= 10 and strong:
        a, x = max(strong, key=lambda r: r[1][3] / r[1][0])
        if x[3] > x[1]:
            return f"COUNT PROBLEM: {a} shows {x[3]:g} leads from {x[1]:g} clicks. One person is counted several times or the tag fires too often: fix that before judging any ad."
        rivals = [r for r in rank if r[0] != a and r[1][0] >= 100]
        if not rivals:
            return f"NO FAIR RIVAL: {a} brings the leads, but no other ad has 100 impressions, so it has beaten nothing yet."
        b, p = max(((r[0], luck((x[3], x[0]), (r[1][3], r[1][0]))) for r in rivals), key=lambda v: v[1])
        against = f"all {len(rivals)} other ads with 100 impressions" if len(rivals) > 1 else b
        need = 0.05 / max(len(rivals), 2)
        if p < need:
            return f"WINNER: {a} brings more leads per view than {against} (under 5% chance that it is luck). Keep it, write the next challenger against it."
        if p < 0.2:
            return f"LEADING: {a}, closest rival {b} ({p * 100:.0f}% chance that it is luck, under {need * 100:.2g}% needed). Not proven yet."
        return f"NO WINNER YET: {a} and {b} are too close. Change nothing on this alone."
    fair = [r for r in rank if r[1][0] >= 100]
    if len(fair) > 1:
        top = max(fair, key=lambda r: r[1][1] / r[1][0])
        other = max((r for r in fair if r[0] != top[0]), key=lambda r: r[1][0])
        p = max(luck((top[1][1], top[1][0]), (r[1][1], r[1][0])) for r in fair if r[0] != top[0])
        if p < 0.05 / max(len(fair) - 1, 2) and top[1][1] >= 20:
            return f"MORE CLICKS: {top[0]} (clearly more than {'every other ad' if len(fair) > 2 else other[0]}), but {conv:.1f} leads are too few to say it sells. Needs 10."
    return f"NOT ENOUGH DATA: {conv:.1f} leads, 10 needed with 5 on one ad. Pausing one now is a guess."


def keywords(api, alias=None, campaign=None, candidates=None, offer=None, today=None):
    acct = api.account(alias)
    d = Data(api, acct, campaign)
    d.get("terms", "kw", "camps", *core.NEG)
    b = brief.load(core.HOME, acct["alias"], offer) if offer else None
    if offer and not b:
        raise ApiError(f"NOT_FOUND: no brief named '{brief.slug(offer)}'")
    kws, negs = live_keywords(d), core.negatives(d.rows)
    sells = known_text(acct, kws, b)
    have = {}
    for r in d.rows("kw"):
        have.setdefault((str(g(r, "campaign.id")), words.fold(g(r, "ad_group_criterion.keyword.text", ""))), []).append(r)
    out = []
    per_camp = {}
    names = {str(g(r, "campaign.id")): g(r, "campaign.name") for r in d.rows("kw")}
    terms = d.rows("terms")
    for r in terms:
        add(per_camp, str(g(r, "campaign.id")), r)
    new, thin = [], 0
    for r in sorted(terms, key=lambda r: -num(g(r, "metrics.conversions"))):
        impr, clicks, cost, conv = m4(r)
        t, i = g(r, "search_term_view.search_term", ""), str(g(r, "campaign.id"))
        if conv <= 0 or (i, words.fold(t)) in have:
            continue
        if any(words.neg_blocks(n, m, t) for n, m, _ in negs.for_group(i, g(r, "ad_group.id"))):
            continue
        if clicks < 3 and conv < 2 or clicks < 2:
            thin += 1
            continue
        new.append([g(r, "ad_group.id"), f"[{t}]", g(r, "ad_group.name"), int(clicks), f"{conv:.1f}", f"{cost / conv:.0f}", intent(t, sells)])
    out.append("ADD, searches that brought leads and are not keywords:\n" + (core.tsv(["ad_group", "keyword", "group", "clicks", "leads", "cost/lead", "intent"], new[:20]) if new else "NOT READ" if d.missing("terms") else "none") +
               (f"\n{thin} more had 1 or 2 clicks: your phrase keywords already catch them, no need to add them" if thin else ""))
    grams = {}
    for r in terms:
        toks = words.joined(words.tokens(g(r, "search_term_view.search_term", "")))
        single = {t for t in toks if t not in STOP and len(t) > 2}
        for w in single | {f"{x} {y}" for x, y in zip(toks, toks[1:]) if x not in STOP and y not in STOP}:
            add(grams, (str(g(r, "campaign.id")), w), r)
    neg_rows, tested = [], {}
    for (i, w), v in grams.items():
        tested.setdefault(i, []).append(v[1])
    for (i, w), (impr, clicks, cost, conv) in sorted(grams.items(), key=lambda x: -x[1][2]):
        if conv > 0:
            continue
        s = per_camp[i]
        need = fair_need(s[3] / s[1], tested[i]) if s[3] >= 5 else None
        why = words_why(w, sells)
        proven = need and clicks >= need
        if not why and not proven:
            continue
        mine = [r for r in kws if str(g(r, "campaign.id")) == i]
        hits = [g(r, "ad_group_criterion.keyword.text", "") for r in mine if words.neg_blocks(w, "PHRASE", g(r, "ad_group_criterion.keyword.text", ""))]
        if hits or any(words.neg_blocks(n, m, w) for n, m, _ in negs.for_group(i, None)):
            continue
        near = sorted({g(r, "search_term_view.search_term", "") for r in terms if str(g(r, "campaign.id")) == i and words.neg_near(w, "PHRASE", g(r, "search_term_view.search_term", ""))})
        neg_rows.append([i, f'"{w}"', int(clicks), f"{cost:.0f}", why or f"0 leads in {clicks:.0f} clicks ({need} needed)", "; ".join(near[:3]) or "-"])
    out.append("BLOCK, tested: no active keyword and no search that converted in 30 days is touched:\n" +
               (core.tsv(["campaign", "negative", "clicks", "cost", "why", "spellings it does NOT block"], neg_rows[:20]) if neg_rows else "NOT READ" if d.missing("terms") else "none proven"))
    if candidates:
        rows = []
        for c in candidates:
            t = str(c).strip().strip('[]"').strip()
            by = {n: [kw_fmt(x, m) for x, m, _ in negs.for_group(i, None) if words.neg_blocks(x, m, t)] for i, n in names.items()}
            shut, free = {n: v for n, v in by.items() if v}, [n for n, v in by.items() if not v]
            note = f" (blocked in: {', '.join(shut)})" if shut and free else ""
            dup = [g(r, "ad_group.name") for (i, f), rr in have.items() if f == words.fold(t) for r in rr]
            kind = intent(t, sells)
            say = "already a keyword in " + ", ".join(sorted(set(dup))[:2]) if dup else "blocked by " + ", ".join(sorted({x for v in shut.values() for x in v})[:2]) if shut and not free else \
                "no" if kind.startswith("wrong") else "yes, exact and phrase" if kind == "buy" else "exact only, small test" if kind == "unclear" else "no, they read, they do not buy"
            rows.append([t, kind, say + (note if say[:3] in ("yes", "exa") else "")])
        out.append("YOUR IDEAS:\n" + core.tsv(["keyword", "intent", "use it?"], rows))
    tail = "Intent is read from words in a list, so a person checks it. Volumes and bids come from Keyword Planner (browser)."
    if d.gaps:
        tail += "\nNOT CHECKED: " + "; ".join(d.gaps)
    return api.stamp(acct) + f"KEYWORDS, {acct.get('name', acct['alias'])}, last 30 days\n\n" + "\n\n".join(out) + "\n\n" + tail


DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]


def hours(api, acct, campaign):
    d = Data(api, acct, campaign)
    d.get("hours", "devices")
    blocks, days, dev = {}, {}, {}
    for r in d.rows("hours"):
        h = int(num(g(r, "segments.hour", 0)))
        add(blocks, h // 3 * 3, r)
        add(days, g(r, "segments.day_of_week"), r)
    for r in d.rows("devices"):
        add(dev, str(g(r, "segments.device", "")).lower(), r)
    row = lambda k, v: [k, int(v[0]), int(v[1]), f"{v[2]:.2f}", f"{v[3]:g}", f"{v[2] / v[3]:.2f}" if v[3] else "-"]
    head = ["when", "impr", "clicks", "cost", "conv", "cost/conv"]
    out = [core.tsv(head, [row(f"{h:02d}-{h + 3:02d}h", v) for h, v in sorted(blocks.items())]),
           core.tsv(head, [row(x.title(), days[x]) for x in DAYS if x in days]), core.tsv(["device"] + head[1:], [row(k, v) for k, v in sorted(dev.items())])]
    tail = "Last 30 days, account time. Do not cut an hour or a device on a few clicks: the minimum is in low-volume.md."
    return "\n\n".join(out) + "\n" + tail + ("\nNOT CHECKED: " + "; ".join(d.gaps) if d.gaps else "")


def core_queries():
    return list(Q.values())
