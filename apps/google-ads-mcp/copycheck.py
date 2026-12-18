"""Checks on ad text: every fact against the brief, Google's text rules, the landing page, and how complete the ad is. Stdlib only."""
import datetime as dt
import html
import itertools
import re
import urllib.parse

import brief
import words

MIN_SCORE = 60
SUPERLATIVE = re.compile(r"(?<!\w)(?:meilleure?s?(?! (?:moment|periode|saison|date))|n ?° ?1(?!\d)|numero (?:1|un)(?!\w)|no 1(?!\d)|#1(?!\d)|number one|leaders?|"
                         r"(?:le|la|les) moins cher(?:e|s|es)?|moins chere?s? (?:du|au) maroc|(?:le|les) plus bas|plus bas prix|lowest|cheapest|best(?! (?:time|moment|season))|top agence|"
                         r"imbattables?|unbeatable|top rated|highest rated|mieux note\w*|les? plus note\w*|(?:le|la|les) plus grande?s?|biggest)(?!\w)|الافضل|افضل(?! وقت)|احسن(?! وقت)|الارخص|ارخص|اقل (?:ثمن|سعر|الاثمنة|الاسعار)|رقم (?:1|واحد)")
GUARANTEE = re.compile(r"(?<!\w)(?:garanti(?:e|s|es|r|t|ssons|ssez|ssent)?|guarantee(?:d|s)?|(?:lifetime )?warrant(?:y|ies|ed)|a vie|for life|lifetime|(?:satisfaction|place|visa|depart|qualite)s? (?:\w+ )?assuree?s?|100 ?%)(?!\w)|مضمون|ضمان|نضمن|مؤكد")
CREDENTIAL = re.compile(r"(?<!\w)(?:agreee?s?|certifiee?s?|officiel(?:le)?s?|licen[cs]\w*|certified|accredited|approved by|reconnue? par)(?!\w)|مرخص|معتمد|رسمي")
URGENCY = ["derniere place", "dernieres places", "derniers sieges", "places limitees", "places restantes", "last seats", "last places", "limited seats", "آخر المقاعد", "آخر الأماكن", "مقاعد محدودة", "أماكن محدودة", "باقي"]
PRESSURE = ["derniere chance", "last chance", "presque complet", "bientot complet", "almost full", "selling fast", "dernier jour", "last day", "last chance", "آخر فرصة", "فرصة أخيرة", "آخر يوم"]
ALL_IN = ["tout compris", "tout inclus", "tout est inclus", "tout est compris", "tout est dans le prix", "all inclusive", "all included", "everything included", "everything is included",
          "كل شيء مشمول", "كل شيء داخل", "كل شي داخل", "كلشي داخل", "كلشي مشمول", "شامل كل شيء", "الكل مشمول"]
DISCOUNT = ["reduction", "reductions", "remise", "remises", "rabais", "moitie prix", "demi tarif", "half price", "solde", "soldes", "discount", "promo", "promotion", "تخفيض", "خصم", "نصف الثمن"]
CUT = DISCOUNT + ["au lieu de", "avant", "ancien prix", "old price", "was", "بدل", "عوض"]
SOON = ["demain", "tomorrow", "ce week end", "this weekend", "cette semaine", "this week", "toute l'annee", "tout l'hiver", "tout l'ete", "all year", "chaque semaine", "every week", "weekly",
        "هذا الأسبوع", "كل أسبوع", "طوال السنة", "طول السنة"]
DAILY = ["chaque jour", "tous les jours", "every day", "daily", "كل يوم"]
DEPART = ["depart", "departs", "departure", "departures", "leaving", "leaves", "الانطلاق", "انطلاق", "السفر"]
BACK = ["retour", "return", "back", "العودة", "الرجوع"]
BEFORE = ["avant", "before", "by", "until", "till", "jusqu'au", "jusqu'a", "قبل", "حتى"]
CLOSING = BEFORE + ["dernier", "derniers", "derniere", "limite", "cloture", "last", "ends", "fin", "آخر", "ينتهي"]
BRANDS = ["tripadvisor", "trustpilot", "booking.com", "google", "facebook", "instagram", "iata", "turkish airlines", "pegasus", "saudia", "royal air maroc", "ram", "air arabia", "ryanair", "transavia",
          "easyjet", "emirates", "qatar airways", "الخطوط الملكية المغربية", "الخطوط التركية", "الخطوط السعودية"]
SAME_BRAND = [{"ram", "royal air maroc", "الخطوط الملكية المغربية"}, {"turkish airlines", "الخطوط التركية"}, {"saudia", "الخطوط السعودية"}]
INCLUDE = ["inclus", "incluse", "incluses", "compris", "comprise", "comprises", "offert", "offerte", "offerts", "offertes", "included", "includes", "including", "مشمول", "شامل", "داخل في", "فالثمن", "في الثمن", "داخلين"]
TOPIC = ["question", "questions", "explique", "expliquer", "explained", "info", "infos", "besoin", "faut-il", "need", "comment", "سؤال", "أسئلة", "نشرح", "هل"]
FREE_TALK = ["devis", "conseil", "conseils", "quote", "advice", "information", "informations", "renseignement", "renseignements", "appel", "call", "استشارة", "معلومات"]
NO_WORD = r"(?:(?!(?:inclus|compris|included|offert|مشمول|داخل|mais|but)\w*)[\w']+ ){0,3}?"
NOT_BEFORE = r"(?:sans|hors|without|no|not|pas de|pas d'|بدون|دون) (?:\w+ )?"
EXCLUDED = (r"(?:(?:n'est |ne sont |is |are )?(?:non|pas|not) (?:inclus|compris|included)\w*|isn't included|aren't included|not part|en option|optionnel\w*|optional|en supplement|supplement|en sus|en extra|extra|"
            r"a part|payante?s?|costs? extra|غير مشمول\w*|غير داخل\w*|اختياري\w*|ما ?داخل\w*|ماشي داخل\w*|بالفلوس|خلصو?ها بوحدها)")
NOT_AFTER = " " + NO_WORD + EXCLUDED
BUYERS = {
    "child": r"enfants?|child|children|kids?|الاطفال|للاطفال|اطفال|طفل|للطفل|الطفل|الدراري|للدراري", "baby": r"bebes?|baby|babies|infants?|رضيع|الرضع", "adult": r"adultes?|adults?|الكبار|بالغ|البالغين|للكبار",
    "single": r"single|individuelle|فردية|مفردة", "double": r"double|doubles|twin|مزدوجة|ثنائية", "triple": r"triple|triples|ثلاثية", "quad": r"quadruple|quad|رباعية", "five": r"quintuple|quint|خماسية",
    "group": r"(?:toute )?la famille|toute une famille|le couple|par couple|per couple|pour deux|for two|per family|pour [2-9] personnes|for [2-9] people|للعائلة|لشخصين|للزوجين|للجوج|لجوج|ل جوج|للكوبل|for both|en duo|a deux"}
THINGS = {
    "visa": ["visa", "تأشيرة", "التأشيرة", "فيزا"],
    "flight": ["vol", "vols", "flight", "billet d'avion", "avion", "طيران", "الطيران", "طائرة", "تذكرة"],
    "hotel": ["hotel", "hotels", "hebergement", "فندق", "الفندق"],
    "breakfast": ["petit-dejeuner", "petit dejeuner", "petits dejeuners", "breakfast", "فطور", "الفطور"],
    "parking": ["parking", "stationnement", "garez", "park", "باركينغ", "باركينج", "الباركينغ", "موقف سيارات", "موقف السيارات"],
    "meals": ["repas", "demi-pension", "pension complete", "dejeuner", "diner", "lunch", "dinner", "meals", "وجبات", "الوجبات", "غداء", "عشاء", "عشا", "الغدا"],
    "transfer": ["transfert", "transferts", "transport", "transfer", "نقل", "النقل", "التنقل"],
    "guide": ["guide", "مرشد", "المرشد"],
    "excursions": ["excursion", "excursions", "visites", "tours", "جولات", "زيارات", "رحلات داخلية"],
    "cruise": ["croisiere", "cruise", "رحلة بحرية", "جولة بحرية"],
    "insurance": ["assurance", "insurance", "تأمين", "التأمين"],
    "free": ["gratuit", "gratuite", "offert", "offerte", "free", "gratis", "gratuitement", "gratuits", "gratuites", "offerts", "offertes", "مجاني", "مجانا", "هدية", "فابور", "باطل"],
    "refund": ["remboursable", "rembourse", "annulation gratuite", "refundable", "refund", "refunds", "refunded", "money back", "remboursement", "remboursements", "rembourses", "remboursee", "remboursees", "استرجاع", "استرداد"],
    "installments": ["facilites de paiement", "plusieurs fois", "2 fois", "3 fois", "4 fois", "deux fois", "trois fois", "على مرتين", "على دفعتين", "installments", "بالتقسيط", "تسهيلات"],
}
ANGLES = [
    ("urgency", URGENCY + PRESSURE + ["fin dans", "plus que", "avant le", "jusqu'au", "ends in", "ينتهي", "قبل"]),
    ("price", ["prix", "tarif", "tarifs", "promo", "offre", "offres", "reduction", "price", "ثمن", "الثمن", "سعر", "أسعار", "عرض", "عروض", "تخفيض"]),
    ("proof", ["avis", "google", "note", "agreee", "agree", "licence", "clients", "reviews", "rated", "ans d'experience", "تقييم", "آراء", "مرخصة", "معتمدة", "زبناء"]),
    ("action", ["reservez", "reserver", "reservation", "whatsapp", "appelez", "contactez", "demandez", "ecrivez", "devis", "book", "call", "message", "احجز", "الحجز", "اتصل", "واتساب", "راسلنا", "اطلب"]),
    ("who", ["famille", "familles", "enfant", "enfants", "couple", "couples", "amis", "groupe", "family", "kids", "عائلة", "عائلي", "العائلات", "أطفال", "الأطفال", "الأزواج"]),
    ("included", [w for k, v in THINGS.items() if k not in ("free", "refund", "installments") for w in v] + ["inclus", "compris", "included", "مشمول", "شامل"]),
    ("fear", ["sans", "paiement", "acompte", "annulation", "remboursable", "facile", "aide", "questions", "بدون", "الدفع", "تقسيط", "أسئلة"]),
]
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿←-⇿️]")
PHONE = re.compile(r"(?:\+|00)212[\d .-]{8,}|(?<!\d)0[5-8](?:[ .-]?\d{2}){4}(?!\d)")


def angle(text):
    t = words.COUNTDOWN.sub(" ", text)
    if t != text or words.has(t, dict(ANGLES)["urgency"]):
        return "urgency"
    if words.prices(t):
        return "price"
    if words.days(t) or words.months(t):
        return "date"
    for name, lex in ANGLES[1:]:
        if words.has(t, lex):
            return name
    return "fear" if t.rstrip().endswith(("?", "؟")) else "product"


UNITS = {"days": r"jours?|j|days?|ايام|يوما|يوم", "nights": r"nuits?|nights?|ليال|ليالي|ليلة", "weeks": r"semaines?|weeks?|اسابيع|اسبوع", "stars": r"etoiles?|stars?|\*|نجوم|نجمة",
         "reviews": r"avis|reviews?|تقييم|تقييما|تقييمات|راي|اراء", "months": r"mois|months?|شهر|شهور|اشهر", "places": r"places?|sieges?|seats?|spots?|بلايص|بلاصات|بلاصة|مقاعد|مقعد|اماكن|مكان", "years": r"ans d'experience|years of experience|سنوات خبرة",
         "clients": r"clients?|customers?|travell?ers|voyageurs|زبون|زبناء|عميل|عملاء|مسافر|مسافرين", "countries": r"pays|countries|دول|بلدان", "cities": r"villes|cities|مدن",
         "agencies": r"agences|agencies|وكالات|فروع", "departures": r"departs|departures|انطلاقات", "percent": r"%|pour cent|percent|في المئة|في المائة|بالمئة|بالمائة",
         "minutes": r"minutes?|min|mn|دقيقة|دقائق", "hours": r"heures?|hours?|h|ساعة|ساعات", "times": r"fois|times|x sans frais|instal?ments?|payments?|versements?|mensualites|paiements|echeances|دفعات|مرات|اقساط", "people": r"personnes|people|adultes?|adults?|enfants?|kids|children|اشخاص|اطفال"}
COUNT = {2: "deux two اثنان جوج", 3: "trois three ثلاثة ثلاث تلاتة", 4: "quatre four اربعة اربع", 5: "cinq five خمسة خمس", 6: "six ستة ست", 7: "sept seven سبعة سبع", 8: "huit eight ثمانية ثماني ثمان",
         9: "neuf nine تسعة تسع", 10: "dix ten عشرة عشر", 11: "onze eleven", 12: "douze twelve", 14: "quatorze fourteen", 15: "quinze fifteen خمسطاشر", 20: "vingt twenty عشرين عشرون", 30: "trente thirty"}
COUNT_OF = {w: n for n, ws in COUNT.items() for w in ws.split()}
PAIRS = {"بلاصة وحدة": (1, "places"), "بلاصة واحدة": (1, "places"), "مقعد واحد": (1, "places"), "une seule place": (1, "places"), "one seat": (1, "places"), "a une minute": (1, "minutes"),
         "one minute": (1, "minutes"), "دقيقة وحدة": (1, "minutes"), "يومين": (2, "days"), "يومان": (2, "days"), "ليلتين": (2, "nights"), "ليلتان": (2, "nights"), "اسبوعين": (2, "weeks"), "اسبوعان": (2, "weeks"), "مرتين": (2, "times"), "دفعتين": (2, "times")}
AMOUNT = rf"{words.NUMBER}(?: ?k\b)?|" + "|".join(sorted(COUNT_OF, key=len, reverse=True))
TALLY = {u: re.compile(rf"(?<![\w.,/])({AMOUNT})[ -]*(?:{p})(?![^\W\d_])") for u, p in UNITS.items()}


def amount(s):
    if s in COUNT_OF:
        return COUNT_OF[s]
    return words.value(s.rstrip("k ")) * 1000 if s.endswith("k") else words.value(s)


def measures(text):
    t = words.MONEY.sub(" ", words.undated(text))
    out = {(amount(m[1]), unit) for unit, pat in TALLY.items() for m in pat.finditer(t)}
    return out | {v for w, v in PAIRS.items() if w in t}


def answered(x):
    return re.split(r"[?؟]", str(x), maxsplit=1)[1] if re.search(r"[?؟]", str(x)) else ""


def sources(b, *keys):
    out = []
    for k in keys:
        v = brief.val(b, k)
        out += [str(x) for x in (v if isinstance(v, list) else [v] if v not in (None, "none") else [])]
    return out


def backing(b):
    return sources(b, "product", "duration", "included", "why_us", "proof") + [a for x in sources(b, "objections") if (a := answered(x).strip())]


def support(b):
    return " | ".join(backing(b))


WEEK = ["lundi lun monday mon الاثنين", "mardi tuesday tue الثلاثاء", "mercredi mer wednesday wed الاربعاء", "jeudi jeu thursday thu الخميس", "vendredi ven friday fri الجمعة",
        "samedi sam saturday sat السبت", "dimanche dim sunday sun الاحد الحد"]
DAY_OF = {w: n for n, ws in enumerate(WEEK) for w in ws.split()}
DAY_RE = "|".join(sorted(DAY_OF, key=len, reverse=True))
SPAN = re.compile(rf"(?<!\w)({DAY_RE})s? ?(?:au|to|a|until|jusqu'au|الى|حتى|حتى ل) ?({DAY_RE})s?(?!\w)")
OPEN = ["ouvert", "ouverte", "ouverts", "open", "opens", "horaires", "recoit", "recoivent", "repond", "repondons", "hours", "حالين", "حال", "مفتوح", "كنجاوبو"]
SHUT = ["ferme", "fermes", "fermee", "closed", "سادين", "ساد", "مسدود", "مغلق", "مغلقة"]
CLOCK = re.compile(r"(?<![\d.,/])(\d{1,2}) ?(?:h|heures?|:00)?\d{0,2} ?(?:pm|p\.m|du soir|مساء|د العشية|ديال العشية|العشية|ليلا)(?!\w)")


def week(text):
    t = re.sub(r"(\w)[-–](\w)", r"\1 a \2", words.fold(text))
    out = set()
    for a, z in SPAN.findall(t):
        n, end = DAY_OF[a], DAY_OF[z]
        out |= {(n + k) % 7 for k in range((end - n) % 7 + 1)}
    t = words.flat(t)
    sunday = re.search(r"(?:نهار|يوم|ايام) الحد(?!\w)", t) or words.has(t, OPEN + SHUT)
    return out | {DAY_OF[w] for w in re.findall(rf"(?<!\w)({DAY_RE})s?(?!\w)", t) if len(w) > 3 and w not in ("thu", "الحد") or (w == "الحد" and sunday)}


def open_days(b, *keys):
    on, off = set(), set()
    for x in sources(b, *(keys or ("reply_by", "why_us", "product", "included", "duration"))):
        for part in re.split(r"[,;.،؛]", words.fold(x)):
            (off if words.has(part, SHUT) and not words.has(part, OPEN) else on).update(week(part))
    return on - off


def open_hours(b):
    out = set()
    for x in sources(b, "reply_by", "why_us", "product", "included"):
        t = words.fold(x)
        out |= {int(h) for m in re.findall(r"(\d{1,2})(?:h|:\d\d)?\d{0,2} ?(?:-|–|a|to|until|jusqu'a|الى|حتى) ?(\d{1,2})(?!\d| ?min)", t) for h in m if int(h) <= 24}
    return out


WHOLE_WEEK = re.compile(r"(?<![\d/.,])(?:7 ?j?(?:ours?)? ?(?:/|sur) ?7|24 ?h?/ ?7)(?![\d/])")
ANSWERING = ["repond", "repondons", "reponse", "whatsapp", "appelez", "reply", "replies", "answer", "call", "كنجاوبو", "جواب", "واتساب"]


def open_facts(t, b):
    said, shut, opened = week(t), words.has(t, SHUT), words.has(t, OPEN)
    every = WHOLE_WEEK.search(words.fold(t)) or (opened and words.has(t, DAILY + ["كل أيام الأسبوع", "toute la semaine", "all week"]))
    said = set(range(7)) if every else said
    if words.days(t) or not said:
        return []
    work, reply = open_days(b, "why_us", "product", "included", "duration"), open_days(b, "reply_by")
    mine = work | reply if words.has(t, ANSWERING) or not work else work
    starts = brief.val(b, "dates")
    trips = {dt.date.fromisoformat(d).weekday() for d in starts} if isinstance(starts, list) else set()
    if not (shut or opened or every) and said <= trips:
        return []
    if not mine:
        return [f"the brief does not say on which days you are open: {t!r}"]
    if shut and not opened:
        return [f"the brief says you are open on a day this line calls closed: {t!r}"] if said & mine else []
    return [] if shut or said <= mine else [f"the brief does not name that day: {t!r}"]


def measure_facts(b):
    out = set()
    for x in backing(b) + sources(b, "audience", "reply_by", "not_included"):
        out |= measures(x) | {(float(n), "years") for n in re.findall(r"(?:depuis|since|for|منذ|من) (\d{1,2}) (?:ans|years|سنوات|سنة|عام)", words.fold(x))}
    out |= {(n, "hours") for x in sources(b, "reply_by") for n in words.numbers(x) if n <= 24}
    out |= {(n, "clients") for n, u in out if u == "reviews"} | {(len(open_days(b)), "days")}
    out |= {(n / 7, "weeks") for n, u in out if u == "days" and n % 7 == 0} | {((n - 1) / 7, "weeks") for n, u in out if u == "days" and n % 7 == 1}
    if brief.val(b, "seats"):
        out.add((brief.val(b, "seats"), "places"))
    if isinstance(brief.val(b, "dates"), list):
        out.add((len(brief.val(b, "dates")), "departures"))
    return out


def number_facts(b):
    out = {n for x in backing(b) + sources(b, "not_included", "audience") for n in words.numbers(x)}
    out |= {brief.val(b, "seats")} if brief.val(b, "seats") else set()
    labels = brief.val(b, "prices") or {}
    out |= {n for label in labels for n in words.numbers(label)}
    for k in ("dates", "book_by", "end_date", "price_until"):
        v = brief.val(b, k)
        out |= {int(d[:4]) for d in (v if isinstance(v, list) else [v]) if d and d != "none"}
    return out


def buyers(text):
    t = words.flat(text)
    return {k for k, p in BUYERS.items() if re.search(rf"(?<!\w)(?:{p})(?!\w)", t)}


def stems(text):
    return {w for w in words.loose(words.tokens(re.sub(r"[’'.:/،؛]", " ", words.COUNTDOWN.sub(" ", str(text))))) if not w[0].isdigit() and len(w) > 2}


def akin(a, b):
    return {x for x in a if any(x == y or (min(len(x), len(y)) >= 5 and x[:5] == y[:5]) for y in b)}


def price_facts(t, b):
    prices, coin, bad = brief.val(b, "prices") or {}, brief.val(b, "currency"), []
    t2, found = words.fold(t), words.money(t)
    for p, cur, at, _ in found:
        labels = [k for k, v in prices.items() if v == p]
        if not labels:
            bad.append(f"price {p:g} is not in the brief: {t!r}")
            continue
        if coin and cur and cur != coin:
            bad.append(f"the brief's prices are in {coin}, not {cur}: {t!r}")
        other = [k for k in prices if k not in labels and not buyers(k)]
        mine_words = {w for k in labels for w in stems(k)}
        cut = [m.end() for m in re.finditer(r"[,;|·+]\s|\s(?:et|and|و)\s|\s(?=و\d)", t2)] if len(found) > 1 or len(buyers(t)) > 1 else []
        start, end = max([c for c in cut if c <= at], default=0), min([c for c in cut if c > at], default=len(t2))
        said, mine, near = buyers(t2[start:end]), [buyers(k) for k in labels], stems(t2[start:end])
        rival = next((k for k in other if akin(stems(k) - mine_words, near)), None)
        if rival and not akin(mine_words, near) and not any(mine):
            bad.append(f"{p:g} is the price for {labels[0]!r}, the line says {rival!r}: {t!r}")
            continue
        if any(not (m & {"child", "baby", "group"}) or m & said for m in mine) and any(not (said - m - {"adult"}) or said & m for m in mine):
            continue
        bad.append(f"{p:g} is the price for {' or '.join(map(repr, labels))}, the line sells it as something else or does not say it: {t!r}")
    return bad


def date_facts(t, b, today):
    iso = lambda v: dt.date.fromisoformat(v)
    dates = brief.val(b, "dates")
    starts = {iso(d) for d in dates} if isinstance(dates, list) else set()
    limits = {d for k in ("book_by", "price_until") if (d := brief.day(b, k))}
    backs = {w for x in sources(b, "duration") for d, m, y in words.days(x) if (w := words.nearest(d, m, y, today))}
    known, bad = starts | limits | backs, []
    when = [(d, m, words.nearest(d, m, y, today, known)) for d, m, y in words.days(t)]
    has_start = any(w in starts for _, _, w in when)
    for d, m, w in when:
        if w is None:
            bad.append(f"{d}/{m} is not a real date: {t!r}")
        elif w < today:
            bad.append(f"{w} has passed: {t!r}")
        elif w in starts:
            if w not in limits and limits and words.has(t, BEFORE) and not words.has(t, DEPART):
                bad.append(f"{w} is a departure, the last day to book is {min(limits)}: {t!r}")
        elif w in backs:
            if not has_start and not words.has(t, BACK):
                bad.append(f"{w} is the return day, not a departure: {t!r}")
        elif w in limits:
            if not words.has(t, CLOSING) or (words.has(t, DEPART) and not has_start):
                bad.append(f"{w} is the last day to book, the line reads like a departure: {t!r}")
        else:
            bad.append(f"the date {w} is not in the brief: {t!r}" + ("" if brief.val(b, "duration") else " (a return date goes in the brief's 'duration')"))
    for m in words.months(t):
        if starts and m not in {d.month for d in starts if d >= today}:
            bad.append(f"no date in the brief falls in month {m}: {t!r}")
    said = " | ".join(backing(b) + sources(b, "reply_by"))
    w = words.has(t, SOON) or (words.has(t, DEPART) and words.has(t, DAILY)) or ("غدا" if re.search(r"(?<!\w)غدا(?!\w)", words.fold(t)) and not words.has(t, ["عشا", "فطور", "وجبات"]) else None)
    if w and not words.has(said, [w]):
        bad.append(f"{w!r} is not a date from the brief: {t!r}")
    return bad


def promise_facts(t, b):
    bad, notes, flat = [], [], words.flat(t)
    backed, excluded = words.flat(support(b)), brief.val(b, "not_included")
    excluded = excluded if isinstance(excluded, list) else []
    out_text = words.flat(" | ".join(excluded))
    sold = words.has(t, INCLUDE)
    no_breakfast = lambda x: re.sub(r"petits? dejeuners?", " ", x)
    clauses = [x for x in re.split(r"[,.;:|،؛]", flat) if x.strip()]
    for thing, lex in THINGS.items():
        line, base, out = (no_breakfast(x) for x in (flat, backed, out_text)) if thing == "meals" else (flat, backed, out_text)
        parts = [no_breakfast(x) if thing == "meals" else x for x in clauses]
        w = words.has(line, lex)
        if not w:
            continue
        f = words.flat(w)
        free_of = re.search(NOT_BEFORE + re.escape(f), line)
        yes, no = words.has(base, lex + [thing]), words.has(out, lex + [thing])
        if thing == "visa" and free_of and not re.search(NOT_BEFORE + re.escape(f), base):
            bad.append(f"it says no visa is needed, the brief does not: {t!r}")
            continue
        if any(re.search(re.escape(f) + r"\w{0,3}" + NOT_AFTER, x) or re.search(EXCLUDED + " " + NO_WORD + re.escape(f), x) for x in parts):
            if yes and not no:
                bad.append(f"the brief says {w!r} is included, the line says it is not: {t!r}")
            continue
        if free_of:
            continue
        if words.has(line, TOPIC) and not sold:
            continue
        if thing == "free":
            if words.has(line, FREE_TALK):
                continue
            gifts = [x for x in backing(b) if words.has(x, lex)]
            same = lambda x: akin(stems(x) - stems(" ".join(lex)), stems(line)) or any(words.has(x, o) and words.has(line, o) for k, o in THINGS.items() if k != "free")
            if any(same(x) for x in gifts):
                continue
            bad.append(f"{w!r}: the brief does not say that this is free" + (f" (free there: {'; '.join(gifts[:2])})" if gifts else "") + f": {t!r}")
            continue
        if thing == "installments":
            times = {n for n, u in measures(t) if u == "times"}
            if times and times <= {n for n, u in measure_facts(b) if u == "times"}:
                continue
        if yes:
            continue
        if no:
            bad.append(f"{w!r} is in the brief's 'not included' list: {t!r}")
        elif sold or thing in ("refund", "installments", "insurance", "visa"):
            bad.append(f"{w!r} is promised but the brief does not say it: {t!r}")
        else:
            notes.append(f"{w!r} is not in the brief's 'included' list, check it: {t!r}")
    for x in excluded:
        for part in clauses:
            if akin(stems(x) - PLAIN, stems(part)) and (words.has(part, INCLUDE) or words.has(part, THINGS["free"])) and not re.search(EXCLUDED, part) and not re.search(NOT_BEFORE, part):
                bad.append(f"{x!r} is in the brief's 'not included' list: {t!r}")
    if (w := words.has(t, ALL_IN)) and excluded:
        bad.append(f"{w!r} is false, the brief excludes {', '.join(excluded[:3])}: {t!r}")
    if words.has(flat, ["escale", "escales", "stopover", "layover", "correspondance", "توقف"]) and not re.search(r"(?:sans|no|without|بدون|بلا) (?:escales?|stopover|layover|correspondance|توقف)", flat) \
            and words.has(backed, ["direct", "directs", "sans escale", "non stop", "مباشر"]):
        bad.append(f"the brief says the flight is direct: {t!r}")
    return bad, notes


def claim_facts(t, b, today):
    bad, notes, flat = [], [], words.flat(t)
    proof, backed = " | ".join(sources(b, "proof", "why_us")), support(b)
    for pat, label in ((SUPERLATIVE, "a 'best / cheapest' claim"), (GUARANTEE, "a guarantee")):
        m = pat.search(flat)
        if m and not words.has(proof, [m[0]]):
            bad.append(f"{label} without proof in the brief ({m[0]!r}): {t!r}")
    m = CREDENTIAL.search(flat)
    if m and not CREDENTIAL.search(words.flat(proof)):
        bad.append(f"{m[0]!r} needs a licence or certificate in the brief's proof: {t!r}")
    for name in BRANDS:
        twins = next((s for s in SAME_BRAND if name in s), {name})
        if words.has(t, [name]) and not words.has(backed, list(twins)):
            bad.append(f"{name!r} is not in the brief: {t!r}")
    w = words.has(t, DISCOUNT)
    if w and not words.has(backed + " | " + " | ".join(brief.val(b, "prices") or {}), CUT):
        bad.append(f"{w!r} announces a price cut the brief does not have: {t!r}")
    w = words.has(re.sub(r"باقي (?:ال)?(?:ايام|يوم|اسبوع)", " ", words.fold(t)), URGENCY)
    if w and not brief.val(b, "seats"):
        bad.append(f"urgency without a real number of places in the brief ({w!r}): {t!r}")
    elif w:
        notes.append(f"{t!r} is true only while places are left: change it when one sells")
    limit, _ = brief.last_day(b)
    ends = {words.nearest(d, m, y, today, {limit} if limit else ()) for d, m, y in words.days(t)}
    if (w := words.has(t, PRESSURE)) and not (w in ("dernier jour", "last day", "آخر يوم") and limit in ends) and not (limit and 0 <= (limit - today).days <= 1 and w not in ("presque complet", "bientot complet", "almost full", "selling fast")):
        bad.append(f"{w!r} is pressure the brief cannot prove, write the number of places or the last day instead: {t!r}")
    never = brief.val(b, "never_say")
    if isinstance(never, list) and (w := words.has(t, never)):
        bad.append(f"the person said never to write {w!r}: {t!r}")
    return bad, notes


PLAIN = set(w for x in """
votre notre vous nous votres notres avec pour sans dans chez depuis entre vers sous cette ceux leur leurs mais plus moins tres tout tous toute toutes chaque autre autres comme ainsi aussi deja encore quand quel quelle
etre avoir est sont etes avez nos vos son ses mes ton aux des une les par sur que qui
reservez reserver reservation reserve contactez contact appelez appeler ecrivez ecrire demandez demander parlez parlons parler posez envoyez message messages whatsapp telephone maintenant rapide rapidement reponse repondons
decouvrez decouvrir decouverte voyagez voyage voyages voyager partez partir profitez choisissez choisir trouvez preparez preparer organisez regardez consultez voir savoir vivez visitez offrez retrouvez
prix tarif tarifs offre offres date dates place places seat seats programme detail details question questions info infos information informations devis aide conseil conseils
jour jours nuit nuits semaine semaines mois annee heure heures minute minutes avant apres pendant jusqu'a jusqu'au des fin debut dernier premiere fois seul seule seulement
clair claire clairs claires simple simples facile facilement tranquille serein sereine esprit envie besoin ensemble personne personnes famille familles couple couples amis groupe inclus incluse compris comprise
avis note notee google client clients voyageurs depart departs retour arrivee chambre chambres double triple
your you our with from for the and into this that these who what when where how why all any more less each every today now book booking call write ask message trip trips travel price prices offer offers see find plan
get have has are can will room rooms person people family families couple couples friends day days night nights week weeks before after until reviews rated rating clear simple easy first included leave leaves leaving
left only just need know want help quick reply answer questions
انت انتم نحن هذا هذه هذي مع من الى على عن في كل او ثم هل كيف متى قبل بعد حتى منذ بين عند لدينا معنا لكم لينا معانا ديال ديالك ديالكم ديالنا دابا الان اليوم باش غير كلشي واضح واضحة سهل بسيط
احجز احجزوا احجزي الحجز حجز حجزك تحجز سجل التسجيل اتصل اتصلوا تواصل راسلنا راسلونا اكتب صيفط سيفط ميساج رسالة واتساب الواتساب اسال سؤال اسئلة اطلب اكتشف سافر سافروا السفر رحلة رحلات رحلتك
ثمن الثمن سعر اسعار الاسعار عرض عروض موعد موعدك تاريخ تواريخ برنامج تفاصيل معلومات يوم ايام يوما ليلة ليال ليالي اسبوع شهر مكان مكانك مقعد مقاعد بلايص بلاصة عائلة عائلتك العائلات ازواج شخص للشخص اشخاص
ابتداء ابتداءا انطلاق الانطلاق العودة غرفة الغرفة مزدوجة ثنائية ثلاثية تقييم جوجل زبناء مسافرين مشمول مشمولة مشمولان شامل داخل داخلة داخلين جواب سريع باقي بقاو نهار
""".split() for w in words.loose([x]))
HEAVY = {"dernier", "seul", "seule", "premiere", "first"}


def odd_words(t, b):
    known = set(PLAIN)
    for k in b.get("answers") or {}:
        v = brief.val(b, k)
        if k == "not_included" and not re.search(EXCLUDED, words.flat(t)) and not re.search(NOT_BEFORE, words.flat(t)):
            continue
        known |= stems(" ".join(v) if isinstance(v, (list, dict)) else v) if isinstance(v, (str, list, dict)) and k not in ("never_say", "tried_before", "competitors", "approver", "goal") else set()
    for lex in THINGS.values():
        known |= {s for w in lex for s in stems(w)}
    known |= {s for w in INCLUDE + DEPART + BACK + CLOSING + OPEN + SHUT + BRANDS + list(words.MONTH_OF) + list(COUNT_OF) + list(PAIRS) + list(DAY_OF) for s in stems(w)}
    units = re.compile("(?:" + "|".join(list(UNITS.values()) + [words.CURRENCY] + list(BUYERS.values())) + r")")
    raw = re.sub(r"[’'.:/،؛…]", " ", words.COUNTDOWN.sub(" ", t))
    out = []
    for w in words.tokens(raw):
        s = [x for x in words.loose([w]) if len(x) > 2 and not x[0].isdigit()]
        if s and not all(x in known or units.fullmatch(x) or words.fold(w) in known or units.fullmatch(words.fold(w)) or (len(x) >= 5 and any(len(y) >= 5 and x[:5] == y[:5] for y in known)) for x in s):
            out.append(w)
    rated = words.ratings(t) or words.has(t, ["avis", "note", "notee", "notes", "reviews", "rated", "rating", "stars", "etoiles", "تقييم", "تقييمات", "اراء", "نجوم"])
    out += [x for x in ("google", "tripadvisor", "trustpilot", "جوجل") if words.has(t, [x]) and not rated]
    return list(dict.fromkeys(out))


def facts(texts, b, today=None):
    today = today or dt.date.today()
    bad, notes = [], []
    nums, tallies, hours, unsure = number_facts(b), measure_facts(b), open_hours(b), []
    everything = backing(b) + sources(b, "not_included", "audience", "reply_by") + list(brief.val(b, "prices") or {})
    limit, _ = brief.last_day(b)
    end, until = brief.day(b, "end_date"), brief.day(b, "price_until")
    amounts = [f"{v:g}" for v in (brief.val(b, "prices") or {}).values()]
    for whole in texts:
        t = whole
        if words.prices(t):
            for a in amounts:
                t = re.sub(rf"(?<![\d.,])({a})(?![\d.,%]| ?{words.CURRENCY}|[ .]\d)", r"\1 " + next(m for m in re.findall(words.CURRENCY, words.fold(t), re.I)), t, flags=re.I) if not re.search(rf"{words.CURRENCY} ?{a}", words.fold(t), re.I) else t
        money = words.prices(t)
        bad += price_facts(t, b) + date_facts(t, b, today) + open_facts(t, b)
        scores = {(n, top) for n, top, _, _ in words.ratings(t)}
        mine_scores = {(n, top) for x in sources(b, "proof", "why_us") for n, top, _, _ in words.ratings(x)}
        if scores - mine_scores:
            bad.append(f"the rating {sorted(scores - mine_scores)[0][0]:g} is not the one in the brief's proof: {t!r}")
        if re.search(r"(?<!\w)(?:mille|thousand|الف|الاف|آلاف)(?!\w).{0,12}(?:" + words.CURRENCY + ")", words.fold(t)) and not money:
            bad.append(f"write the price in digits, so it can be checked: {t!r}")
        if money and until and end and until < end:
            bad.append(f"the price can be booked until {until} but the ads run until {end}: {t!r}")
        for c in words.countdowns(t):
            if c is None:
                notes.append(f"countdown date not readable: {t!r}")
            elif c < today or (limit and c > limit):
                bad.append(f"the countdown ends on {c}, outside the bookable days: {t!r}")
        mine = {(n, "reviews" if u == "clients" and words.has(t, ["avis", "note", "notee", "rated", "reviews", "تقييم"]) else u) for n, u in measures(t)}
        wrong = sorted((n, u) for n, u in mine if (n, u) not in tallies and not (u == "people" and n <= 6))
        bad += [f"'{n:g} {unit}' is not in the brief: {t!r}" for n, unit in wrong]
        dated = {x for d, m, y in words.days(t) for x in (d, m, y)}
        late = {int(h) for h in CLOCK.findall(words.fold(t))}
        clock = {h for h in hours} | {h - 12 for h in hours if h > 12 and h - 12 in late}
        telling = late or words.has(t, OPEN + ["until", "jusqu'a", "من", "حتى", "de", "from"])
        tied = {n for n, _ in mine} | {x for s in scores for x in s} | dated | set(money) | (clock if telling else set())
        for n in words.numbers(t):
            if n in nums and n not in tied and n * 1000 not in tied and 1900 > n and not any(re.search(rf"(?<!\d){n:g} ?{re.escape(w)}", words.fold(" | ".join(everything))) for w in re.findall(rf"(?<!\d){n:g} ?(\w+)", words.fold(t))[:1]):
                notes.append(f"the number {n:g} is in the brief, check that it is about the same thing: {t!r}")
            if telling and n in clock:
                continue
            if n not in money and n not in dated and n not in nums and n not in tied and n * 1000 not in {x for x, _ in mine}:
                bad.append(f"the number {n:g} is not in the brief: {t!r}")
        for a, c in (promise_facts(t, b), claim_facts(t, b, today)):
            bad, notes = bad + a, notes + c
        if odd := odd_words(t, b):
            unsure.append(f"{whole!r} ({', '.join(odd[:4])})")
    if unsure:
        notes.append(f"READ BY EYE, {len(unsure)} lines use words the brief does not have, so no rule could prove them: " + " | ".join(dict.fromkeys(unsure)))
    return list(dict.fromkeys(bad)), list(dict.fromkeys(notes))


def style(headlines, descriptions):
    bad, notes = [], []
    for kind, group in (("headline", headlines), ("description", descriptions)):
        for t in group:
            if kind == "headline" and "!" in t:
                bad.append(f"Google refuses '!' in a headline: {t!r}")
            if re.search(r"!!|\?\?|\.\.\.|…|\*\*|--|~", t):
                bad.append(f"repeated or decorative punctuation: {t!r}")
            if EMOJI.search(t):
                bad.append(f"emoji, arrow or symbol, which Google limits: {t!r}")
            if PHONE.search(t.translate(words.DIGITS)):
                bad.append(f"a phone number in ad text is not allowed, use a call or WhatsApp asset: {t!r}")
            shout = [w for w in re.findall(r"[A-ZÀ-Þ]{5,}", t)]
            if shout:
                notes.append(f"capitals {', '.join(shout)} can be refused: {t!r}")
            if re.search(r"\s{2,}", t) or t != t.strip():
                bad.append(f"extra spaces: {t!r}")
    arabic = {words.is_arabic(t) for t in headlines + descriptions if any(c.isalpha() for c in t)}
    if len(arabic) == 2:
        notes.append("Arabic and Latin lines are mixed in one ad: they can appear in any combination")
    return bad, notes


def similar(a, b):
    x, y = set(words.loose(words.tokens(a))), set(words.loose(words.tokens(b)))
    return bool(x and y) and len(x & y) / len(x | y) >= 0.75


def score(headlines, descriptions, pins, keywords, b=None):
    pts, fix = 0, []
    hn, dn = min(len(headlines), 15), min(len(descriptions), 4)
    pts += round(hn / 15 * 12 + dn / 4 * 8)
    if hn < 15 or dn < 4:
        fix.append(f"write {15 - hn} more headlines and {4 - dn} more descriptions")
    if keywords:
        kw = [set(words.loose(words.tokens(k))) for k in keywords]
        n = sum(1 for h in headlines if any(len(k & set(words.loose(words.tokens(h)))) >= min(2, len(k)) for k in kw if k))
        pts += min(n, 3) * 7 - (1 if n >= 3 else 0)
        if n < 3:
            fix.append(f"only {n} headlines use the words people search (aim for 3): {', '.join(list(keywords)[:3])}")
    else:
        pts += 10
        fix.append("no keyword known for this ad group, so the match with the search was not checked")
    kinds = {}
    for h in headlines:
        kinds.setdefault(angle(h), []).append(h)
    pts += min(len(kinds), 5) * 4
    if len(kinds) < 5:
        fix.append(f"only {len(kinds)} different reasons to click ({', '.join(sorted(kinds))}); missing: "
                   + ", ".join(a for a in ("price", "date", "proof", "included", "who", "fear", "action") if a not in kinds))
    twins = [(x, y) for x, y in itertools.combinations(headlines, 2) if similar(x, y)]
    pts += max(0, 10 - 5 * len(twins))
    if twins:
        fix.append("nearly the same line twice: " + "; ".join(f"{x!r} / {y!r}" for x, y in twins[:2]))
    act = [any(angle(t) == "action" or words.has(t, dict(ANGLES)["action"]) for t in g) for g in (headlines, descriptions)]
    pts += 5 * sum(act)
    if not all(act):
        fix.append("say what to do next (write on WhatsApp, book) in " + " and ".join(n for n, a in zip(("a headline", "a description"), act) if not a))
    everything = headlines + descriptions
    has_proof = any(words.has(t, dict(ANGLES)["proof"]) for t in everything)
    can_prove = b is None or isinstance(brief.val(b, "proof"), list)
    pts += 10 if has_proof or not can_prove else 0
    if not has_proof and can_prove:
        fix.append("no proof line (reviews, licence, years)")
    has_price = any(words.prices(t) for t in headlines)
    pts += 10 if has_price else 0
    if not has_price:
        fix.append("no price in the headlines: people who cannot pay will click and cost money")
    lonely = [p for p in set(pins) if pins.count(p) == 1]
    pts += 10 if not lonely else 5 if len(lonely) == 1 else 0
    if lonely:
        fix.append(f"position {', '.join(map(str, sorted(lonely)))} has one pinned line: pin 2 or 3 variants there or none, a single pin lowers ad strength")
    return min(pts, 100 if hn >= 10 and dn >= 3 else MIN_SCORE - 1), fix


def page_text(raw):
    t = re.sub(r"<!--.*?-->|<(style|noscript|script|template|head)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    return words.fold(html.unescape(re.sub(r"<[^>]+>", " ", t)))


def site(url):
    try:
        u = urllib.parse.urlsplit(str(url).strip())
        return "" if u.scheme != "https" or "@" in u.netloc or "\\" in str(url) or u.port not in (None, 443) else re.sub(r"^www\.", "", (u.hostname or "").lower())
    except ValueError:
        return ""


def right_page(url, b):
    want = brief.val(b, "landing_url") or []
    key = lambda u: (site(u), urllib.parse.urlsplit(u).path.rstrip("/").lower())
    if not site(url):
        return [f"not a plain https address: {url}"], []
    if want and site(url) not in {site(u) for u in want}:
        return [f"this site is not the one in the brief: {url}"], []
    if not want or key(url) in {key(u) for u in want}:
        return [], []
    return [], [f"the brief names another page ({want[0]}), check that {url} is right"]


def page(transport, url, texts, cache=None):
    cache = cache if cache is not None else {}
    base = url.split("#")[0]
    if base not in cache:
        try:
            cache[base] = transport("GET", base, {"User-Agent": "Mozilla/5.0 (compatible; page-check)", "Accept": "text/html", "Accept-Language": "fr,ar,en"}, None, 25)
        except Exception as e:
            cache[base] = (0, f"{type(e).__name__}: {e}"[:160])
    code, raw = cache[base][:2]
    if len(cache[base]) > 2 and site(cache[base][2]) != site(base):
        return [f"the page sends people to another site: {base} opens {cache[base][2]}"], []
    if code == 0:
        return [], [f"page NOT CHECKED ({raw}): open {base} before the ads start"]
    if code != 200:
        return [f"the page answers {code}: {base}"], []
    text, bad, notes = page_text(raw), [], []
    if len(text.split()) < 8:
        return [], [f"page NOT CHECKED (its text is written by JavaScript): open {base} and compare prices and dates before the ads start"]
    shown = set(words.prices(text)) | set(words.numbers(text))
    lost = sorted({m for t in texts for m in measures(t) if m[1] in ("days", "nights", "stars", "reviews", "percent", "places") and m[0] not in shown})
    bad += [f"the ad says '{n:g}%' but the page does not show it: {base}" for n, u in lost if u == "percent"]
    notes += [f"the ad says '{n:g} {u}' but {base} does not show {n:g}" for n, u in lost if u != "percent"]
    for pat in (SUPERLATIVE, GUARANTEE, CREDENTIAL):
        notes += [f"the ad says {m[0]!r} but {base} does not" for t in texts if (m := pat.search(words.flat(t))) and not pat.search(words.flat(text))]
    for p in sorted({p for t in texts for p in words.prices(t)}):
        if p not in shown:
            bad.append(f"the ad says {p:g} but the page does not show it: {base}")
    on_page = {(d, m) for d, m, _ in words.days(text)}
    for d, m in sorted({(d, m) for t in texts for d, m, _ in words.days(t)}):
        if (d, m) not in on_page:
            bad.append(f"the ad says {d}/{m} but the page does not show that date: {base}")
    if not re.search(r"wa\.me|whatsapp|tel:|<form", raw, re.I):
        notes.append(f"no WhatsApp link, phone link or form found on {base}")
    lang = re.search(r"<html[^>]*\blang=[\"']?([a-z]{2})", raw, re.I)
    if lang and texts and (lang[1].lower() == "ar") != words.is_arabic(" ".join(texts)):
        bad.append(f"the ad and the page are not in the same language (page: {lang[1].lower()}): {base}")
    return bad, notes
