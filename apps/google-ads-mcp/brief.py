"""The brief: every question the person who wants ads must answer before money is spent. Stdlib only."""
import datetime as dt
import hashlib
import json
import math
import re

import words
from bridge import ApiError

NONE = ("none", "no", "aucun", "rien", "always", "no end", "no limit")
CONFIRM_DAYS = 30
BATCH = 4
Q = [
    ("product", "offer", "text", True, "What exactly are you selling, in one sentence?", "Every ad line starts from this.", "Istanbul, 8 days, flight and 4-star hotel from Casablanca"),
    ("goal", "goal", "text", True, "What result do you want, how many, and by when?", "It decides what we count as a win.", "Sell the 3 last seats before 14 December"),
    ("prices", "offer", "prices", True, "What does it cost, for each type of buyer or room?", "Only these prices may appear in ads.", {"double room": 8850, "child": 6900}),
    ("currency", "offer", "currency", True, "In which currency are these prices?", "An ad in the wrong currency is a false ad.", "MAD"),
    ("duration", "offer", "text", False, "How long does it last, and when does each trip come back?", "Nights and return dates may appear in ads only from this answer.", "8 days, 7 nights, back on 2027-01-23"),
    ("price_until", "offer", "date", True, "What is the last day these prices can still be booked?", "An ad with an expired price is a false ad.", "2026-12-14, or none"),
    ("dates", "offer", "dates", True, "Which dates can people buy now?", "Only these dates may appear in ads.", ["2027-01-16", "2027-01-25"]),
    ("book_by", "offer", "date", True, "What is the last day to book?", "Ads stop on that day, not on the departure day.", "2027-01-01, or none"),
    ("included", "offer", "list", True, "What is included in the price?", "Ads may promise only this.", ["flight", "4-star hotel", "breakfast"]),
    ("not_included", "offer", "list", True, "What is NOT included, that people often expect?", "It stops wrong promises like 'all inclusive'.", ["lunch", "visa"]),
    ("daily_budget", "money", "money", True, "How much per day, at most, in the account's currency?", "No change may go above it.", 150),
    ("total_budget", "money", "money", True, "How much can you lose in total with no sale before we stop?", "This is the stop rule, agreed before the first click.", 1500),
    ("sale_value", "money", "money", False, "How much profit do you keep from one sale, after costs?", "Without it nobody can say if an ad wins or loses money.", 1200),
    ("close_rate", "money", "rate", False, "Out of 10 people who write or call, how many buy?", "Profit x this = the most we can pay for one message.", 2),
    ("audience", "customer", "text", True, "Who buys this? Describe your best customer.", "The ad speaks to one person.", "Families from Casablanca with children under 12"),
    ("why_us", "customer", "list", True, "Why do people choose you and not another company? Give facts.", "This is the winning angle.", ["direct flight", "Arabic-speaking guide"]),
    ("objections", "customer", "list", False, "What do people ask or fear before they pay?", "The best headline often answers a fear.", ["Is the visa needed?", "Can I pay in two times?"]),
    ("languages", "customer", "list", True, "In which languages do your buyers search?", "Each language needs its own ads and page.", ["fr", "ar"]),
    ("places", "customer", "list", True, "Where are the buyers: which country, cities or distance?", "Money spent outside this area is lost.", ["Morocco"]),
    ("competitors", "customer", "list", False, "Who else do they compare you with?", "We check that our offer is stronger before spending.", ["agency A", "agency B"]),
    ("landing_url", "click", "urls", True, "Which page should the click open, for each language?", "The page must show the same price and date as the ad.", ["https://example.com/fr/istanbul"]),
    ("tracking", "click", "text", True, "Which action counts as a lead, and when was it last tested on the live site?", "No test, no spend.", "WhatsApp click, tested 17 Dec"),
    ("reply_by", "click", "text", True, "Who answers the messages, on which days and hours, and how fast?", "A late answer wastes the ad money.", "Amina, Mon-Sat 9-19, under 15 min"),
    ("proof", "trust", "list", True, "What proof do you have: reviews, licence, years, clients? Where can we check it?", "Claims without proof are refused.", ["Google 5/5, 60 reviews", "or none"]),
    ("never_say", "trust", "list", True, "What must the ads never say?", "Legal limits and promises you cannot keep.", ["visa guaranteed", "or none"]),
    ("images", "trust", "text", False, "Which photos or videos do you own, and where are they?", "No borrowed or invented scenes.", "Folder 'Istanbul Nov' on Drive"),
    ("seats", "offer", "number", False, "How many places or items are left?", "'Last seats' is allowed only with this number.", 3),
    ("start_date", "money", "date", True, "On which day should the ads start?", "Ads need 1 to 3 days for review.", "2026-12-20"),
    ("end_date", "money", "date", True, "On which day should they stop?", "Ads left running cost money for nothing.", "2027-01-01"),
    ("tried_before", "goal", "text", False, "What did you try before, and what happened?", "We do not pay twice for the same lesson.", "Meta reel in November: 12 messages, 1 sale"),
    ("approver", "goal", "text", True, "Who says yes before money is spent?", "Only this person's words count as approval.", "the owner"),
]
KEYS = {q[0]: dict(zip(("key", "group", "kind", "required", "ask", "why", "example"), q)) for q in Q}
OPEN_NONE = {"price_until", "book_by", "dates", "proof", "never_say", "not_included", "included"}


NO_ANSWER = re.compile(r"^(?:unknown|i (?:do not|don'?t) know|idk|no idea|not sure|je (?:ne )?sais pas|j'en sais rien|aucune idee|tbd|todo|later|plus tard|a voir|a definir|to check|n/?a|\\?+|"
                       r"لا اعرف|لا ادري|ما عرفتش|معرفتش|ماعرفتش|من بعد)[ .!?]*$")
UNTESTED = re.compile(r"(?<!\w)(?:not (?:yet )?tested|never tested|untested|pas (?:encore )?teste|jamais teste|non teste|not tested yet|لم يجرب|ما تجربش)")


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", words.fold(name)).strip("-")[:60]
    if not s:
        raise ApiError("BAD_OFFER: give the offer a short name in Latin letters, like istanbul-jan-2027")
    return s


def path(home, alias, offer):
    return home / "briefs" / alias / f"{slug(offer)}.json"


def load(home, alias, offer):
    try:
        return json.loads(path(home, alias, offer).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def save(home, alias, b):
    p = path(home, alias, b["offer"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(b, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def all_briefs(home, alias):
    folder = home / "briefs" / alias
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))] if folder.exists() else []


def is_none(v):
    return isinstance(v, str) and words.fold(v) in NONE


def as_list(v):
    if isinstance(v, (list, tuple)):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in re.split(r"[\n;]+", str(v)) if x.strip()]


PERIOD = ["semaine", "week", "weekly", "mois", "month", "monthly", "total", "اسبوع", "الاسبوع", "شهر", "الشهر"]


def as_money(key, v):
    if isinstance(v, bool):
        raise ApiError(f"BAD_ANSWER {key}: give a number")
    if isinstance(v, str) and re.search(r"(?<!\w)[-−] ?\d", v):
        raise ApiError(f"BAD_ANSWER {key}: must be above 0, got {v!r}")
    if isinstance(v, str) and key == "daily_budget" and words.has(re.sub(r"[/]", " ", v), PERIOD):
        raise ApiError(f"BAD_ANSWER daily_budget: the amount for one day, got {v!r}")
    if isinstance(v, (int, float)):
        try:
            n = float(v)
        except OverflowError:
            n = math.inf
    else:
        found = words.prices(v) or words.numbers(v)
        if len(found) != 1:
            raise ApiError(f"BAD_ANSWER {key}: give one number, got {v!r}")
        n = found[0]
    if not math.isfinite(n) or n > 1e9:
        raise ApiError(f"BAD_ANSWER {key}: not a usable number")
    if n <= 0:
        raise ApiError(f"BAD_ANSWER {key}: must be above 0")
    return n


def as_date(key, v):
    try:
        return dt.date.fromisoformat(str(v).strip()).isoformat()
    except ValueError:
        raise ApiError(f"BAD_ANSWER {key}: write the date as YYYY-MM-DD, got {v!r}")


def clean(key, v):
    q = KEYS.get(key)
    if not q:
        raise ApiError(f"BAD_ANSWER: no question named '{key}'. Keys: {', '.join(KEYS)}")
    if v in (None, "", [], {}):
        raise ApiError(f"BAD_ANSWER {key}: empty")
    parts = v if isinstance(v, (list, tuple)) else list(v.values()) if isinstance(v, dict) else [v]
    if any(isinstance(x, str) and NO_ANSWER.match(words.fold(x)) for x in parts):
        if q["required"]:
            raise ApiError(f"BAD_ANSWER {key}: this one is needed before any money is spent. {q['why']}")
        return "UNKNOWN"
    if key in OPEN_NONE and (is_none(v) or (isinstance(v, list) and len(v) == 1 and is_none(v[0]))):
        return "none"
    if key == "tracking" and UNTESTED.search(words.fold(v)):
        raise ApiError(f"BAD_ANSWER tracking: it has not been tested. {q['why']} Test it on the live page, then answer with the date")
    kind = q["kind"]
    if q["required"] and key not in OPEN_NONE and kind in ("text", "list") and all(is_none(x) for x in parts):
        raise ApiError(f"BAD_ANSWER {key}: this one is needed before any money is spent. {q['why']}")
    if kind == "currency":
        code = words.coin(str(v).strip()) or str(v).strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", code):
            raise ApiError(f"BAD_ANSWER currency: the three-letter code, like MAD or EUR, got {v!r}")
        return code
    if kind == "money":
        return as_money(key, v)
    if kind == "number":
        n = as_money(key, v)
        return int(n)
    if kind == "rate":
        n = 0.0 if v in (0, "0") else as_money(key, v)
        n = n / 10 if isinstance(v, str) and re.search(r"%|٪|pour cent|percent", words.fold(v)) else n
        if n > 10:
            raise ApiError("BAD_ANSWER close_rate: how many out of 10, so between 0 and 10")
        return n
    if kind == "date":
        return as_date(key, v)
    if kind == "dates":
        return sorted({as_date(key, x) for x in as_list(v)})
    if kind == "prices":
        if isinstance(v, dict):
            return {str(k).strip(): as_money(key, x) for k, x in v.items()}
        out = {}
        for x in as_list(v):
            m = re.match(r"(.+?)\s*[:=]\s*(.+)$", x)
            if not m:
                raise ApiError(f"BAD_ANSWER prices: write each one as 'who or which room: amount', got {x!r}")
            out[m[1].strip()] = as_money(key, m[2])
        return out
    if kind == "urls":
        urls = as_list(v)
        if any(not u.startswith("https://") for u in urls):
            raise ApiError("BAD_ANSWER landing_url: full addresses starting with https://")
        return urls
    if kind == "list":
        return as_list(v)
    text = str(v).strip()
    if len(text) < 3 and key != "approver":
        raise ApiError(f"BAD_ANSWER {key}: too short to be useful, got {text!r}")
    return text


def val(b, key, default=None):
    a = (b.get("answers") or {}).get(key)
    if a is None or a["value"] == "UNKNOWN":
        return default
    return a["value"]


def day(b, key):
    v = val(b, key)
    return dt.date.fromisoformat(v) if v and v != "none" else None


def digest(b):
    return hashlib.sha1(json.dumps({k: a["value"] for k, a in sorted(b.get("answers", {}).items())}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def missing(b):
    return [k for k in KEYS if k not in b.get("answers", {})]


def last_day(b):
    ends = [(d, k) for k in ("book_by", "price_until") if (d := day(b, k))]
    return min(ends) if ends else (None, None)


def conflicts(b, today, acct=None):
    out, start, end = [], day(b, "start_date"), day(b, "end_date")
    limit, why = last_day(b)
    if start and end and end < start:
        out.append("the ads would stop before they start")
    if end and end < today:
        out.append(f"the end date {end} has passed")
    if end and limit and end > limit:
        out.append(f"the ads would run until {end}, after {'the last day to book' if why == 'book_by' else 'the prices expire'} ({limit})")
    dates = val(b, "dates")
    if isinstance(dates, list):
        past = [d for d in dates if d < today.isoformat()]
        if past:
            out.append("these dates have passed: " + ", ".join(past))
    daily, total = val(b, "daily_budget"), val(b, "total_budget")
    if daily and total and daily > total:
        out.append(f"one day ({daily:g}) costs more than the total you accept to lose ({total:g})")
    cap = (acct or {}).get("max_daily_budget")
    if daily and cap and daily > float(cap):
        out.append(f"the daily budget {daily:g} is above this account's limit ({cap:g})")
    inc, exc = val(b, "included"), val(b, "not_included")
    if isinstance(inc, list) and isinstance(exc, list):
        both = {words.fold(x) for x in inc} & {words.fold(x) for x in exc}
        if both:
            out.append("in both 'included' and 'not included': " + ", ".join(sorted(both)))
    return out


def money_lines(b):
    out = []
    daily, total, start, end = val(b, "daily_budget"), val(b, "total_budget"), day(b, "start_date"), day(b, "end_date")
    if daily and start and end and end >= start:
        n = (end - start).days + 1
        out.append(f"{n} days x {daily:g} = {n * daily:g} at most" + (f"; stop at {total:g} with no sale (about day {max(1, int(total // daily))})" if total and total < n * daily else ""))
    profit, rate = val(b, "sale_value"), val(b, "close_rate")
    if profit and rate:
        top = profit * rate / 10
        out.append(f"the most one message may cost: {profit:g} profit x {rate:g} in 10 = {top:.0f}. Above that the ads lose money")
        if total:
            out.append(f"the total budget must bring at least {-(-total // top):.0f} messages to pay for itself")
    elif rate == 0:
        out.append("nobody who writes buys: fix the sale before paying for ads")
    else:
        out.append("MISSING: profit per sale or buyers out of 10, so nobody can say yet what a message is worth")
    return out


def max_lead_cost(b):
    p, r = val(b, "sale_value"), val(b, "close_rate")
    return p * r / 10 if p and r else None


def state(b, today, acct=None):
    if missing(b):
        return "OPEN"
    if conflicts(b, today, acct):
        return "CONFLICT"
    c = b.get("confirmed")
    if not c or c.get("digest") != digest(b):
        return "UNCONFIRMED"
    if (today - dt.date.fromisoformat(c["on"])).days > CONFIRM_DAYS:
        return "TOO_OLD"
    return "READY"


def shown(v):
    if isinstance(v, dict):
        return "; ".join(f"{k} {x:g}" for k, x in v.items())
    if isinstance(v, list):
        return "; ".join(v)
    return f"{v:g}" if isinstance(v, float) else str(v)


def summary(b):
    out = []
    for k in KEYS:
        a = b["answers"].get(k)
        if a:
            out.append(f"{k}: {shown(a['value'])}" + (f"   [found: {a['found']}]" if a.get("found") else ""))
    return "\n".join(out)


def question(k):
    q = KEYS[k]
    ex = json.dumps(q["example"], ensure_ascii=False) if not isinstance(q["example"], str) else q["example"]
    return f"- {k}: {q['ask']} {q['why']} (example: {ex}){'' if q['required'] else ' UNKNOWN is allowed.'}"


def view(home, acct, offer=None, answers=None, found=None, source="", confirm="", show_all=False, today=None):
    today, alias = today or dt.date.today(), acct["alias"]
    if not offer:
        have = all_briefs(home, alias)
        lines = [f"{b['offer']}: {state(b, today, acct)}, {len(KEYS) - len(missing(b))} of {len(KEYS)} answered" for b in have]
        return "\n".join(["Briefs for " + acct.get("name", alias) + ":"] + (lines or ["none yet"]) +
                         ["Give offer (a short name like istanbul-jan-2027) to open or start one."])
    b = load(home, alias, offer) or {"offer": slug(offer), "created": today.isoformat(), "answers": {}}
    bad, touched = [], False
    for group, label in ((found, source or "source not given"), (answers, None)):
        for k, v in (group or {}).items():
            try:
                value = clean(k, v)
                cur = (answers or {}).get("currency") or (found or {}).get("currency") or val(b, "currency")
                cur = clean("currency", cur) if cur else None
                spoken = {words.coin(m[0].strip()) for x in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else [v]) if isinstance(x, str)
                          for m in re.finditer(rf"(?<![^\W\d_])(?:{words.CURRENCY})(?![^\W\d_])", words.fold(x))} if KEYS[k]["kind"] in ("money", "prices") else set()
                if spoken - {cur, None} and cur:
                    raise ApiError(f"BAD_ANSWER {k}: {v!r} is not in {cur}, the brief's currency. Ask for the amount in {cur}")
                b["answers"][k] = {"value": value, "on": today.isoformat(), **({"found": label} if label else {})}
                touched = True
            except ApiError as e:
                bad.append(str(e))
    if found and not source:
        bad.append("NOTE: give source with found answers (page address, flyer, report), so the person can check them")
    if confirm:
        st = state(b, today, acct)
        if bad or st in ("OPEN", "CONFLICT"):
            bad.append("NOT CONFIRMED: finish the open points first")
        elif answers or found or b.get("shown") != digest(b):
            bad.append("NOT CONFIRMED: the person has not seen this version. Show the summary below, then call again with only offer and confirm")
        elif len(confirm.strip()) < 2 or (no := words.refusal(confirm, known=set(words.numbers(summary(b))))):
            bad.append("NOT CONFIRMED: " + (f"{confirm.strip()[:60]!r} is not a clear yes ({no}). Change the answers, or ask again" if len(confirm.strip()) > 1 else "confirm must quote the person's own words after they read the summary"))
        else:
            b["confirmed"] = {"words": confirm.strip(), "on": today.isoformat(), "digest": digest(b)}
            touched = True
    if touched:
        save(home, alias, b)
    st, gaps, clash = state(b, today, acct), missing(b), conflicts(b, today, acct)
    if not gaps and b.get("shown") != digest(b):
        b["shown"] = digest(b)
        save(home, alias, b)
    out = [f"BRIEF {b['offer']}: {st}, {len(KEYS) - len(gaps)} of {len(KEYS)} answered"] + bad
    out += ["CONFLICT: " + c for c in clash]
    if gaps:
        pick = gaps if show_all else gaps[:BATCH]
        out.append(f"Ask the person now ({len(pick)} of {len(gaps)} open). First fill what the site, flyer or account already says with found + source:")
        out += [question(k) for k in pick]
        out.append("No ad, keyword, raise or restart can be proposed for this offer until the brief is READY.")
    else:
        out += ["", summary(b), "", "Money:"] + ["- " + x for x in money_lines(b)]
        if st == "UNCONFIRMED":
            out.append("\nShow this summary to the person. When they agree, call ads_brief again with confirm = their own words.")
        elif st == "TOO_OLD":
            out.append(f"\nConfirmed more than {CONFIRM_DAYS} days ago. Ask what changed, then confirm again.")
        elif st == "READY":
            out.append(f"\nREADY, confirmed on {b['confirmed']['on']}: \"{b['confirmed']['words']}\"")
    return "\n".join(out)


def need(home, acct, offer=None, today=None):
    today, alias = today or dt.date.today(), acct["alias"]
    if offer:
        b = load(home, alias, offer)
        if not b:
            raise ApiError(f"BRIEF_NEEDED: no brief named '{slug(offer)}'. Start it with ads_brief and ask the person its questions.")
        st = state(b, today, acct)
        if st != "READY":
            why = {"OPEN": f"{len(missing(b))} questions are open", "CONFLICT": "; ".join(conflicts(b, today, acct)),
                   "UNCONFIRMED": "the person has not confirmed the summary", "TOO_OLD": "it was confirmed more than 30 days ago"}[st]
            raise ApiError(f"BRIEF_NOT_READY: {b['offer']}: {why}. Finish it with ads_brief before any ad, keyword, raise or restart.")
        return b
    ready = [b for b in all_briefs(home, alias) if state(b, today, acct) == "READY"]
    if len(ready) == 1:
        return ready[0]
    raise ApiError("BRIEF_NEEDED: this change can spend money. " + (
        "Say which brief it belongs to with offer: " + ", ".join(b["offer"] for b in ready) if ready else
        "No brief is ready for this account. Call ads_brief with an offer name, ask the person its questions, then propose again.")
        + " Pauses, lower budgets, lower bids and negatives need no brief.")


def ready(home, acct, today=None):
    today = today or dt.date.today()
    return sum(1 for b in all_briefs(home, acct["alias"]) if state(b, today, acct) == "READY")


def allowance(home, acct, today=None):
    today = today or dt.date.today()
    return sum(val(b, "daily_budget", 0) for b in all_briefs(home, acct["alias"]) if state(b, today, acct) == "READY")


def still(home, acct, stamp, today=None):
    if not stamp:
        return None
    b = load(home, acct["alias"], stamp["offer"])
    if not b or digest(b) != stamp["digest"]:
        return f"the brief '{stamp['offer']}' changed after this preview"
    st = state(b, today or dt.date.today(), acct)
    return None if st == "READY" else f"the brief '{stamp['offer']}' is {st} now"
