"""Words, numbers, prices and dates as they appear in ads: French, Arabic and English. Stdlib only."""
import datetime as dt
import re
import unicodedata

JUST_GONE = 120
INVALID = ",!@%^()={};~`<>?\\|"
ARABIC = re.compile(r"[؀-ۿ]")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬٫", "01234567890123456789,.")
SPACES = re.compile(r"[   \s]+")
NUMBER = r"\d{1,3}(?:[ .,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?"
COINS = {"MAD": r"dhs?|mad|dirhams?|درهم|دراهم|د\.?م", "EUR": r"€|eur(?:os?)?|اورو|يورو", "USD": r"\$|usd|dollars?|دولار", "GBP": r"£|gbp", "SAR": r"sar|ريال"}
CURRENCY = "(?:" + "|".join(COINS.values()) + ")"
MONEY = re.compile(rf"({NUMBER}) ?({CURRENCY})(?![a-z])|(?<!\w)({CURRENCY}) ?({NUMBER})", re.I)
MONTHS = {
    1: "janvier janv jan january يناير جانفي", 2: "fevrier fevr fev february feb فبراير", 3: "mars march mar مارس",
    4: "avril avr april apr ابريل", 5: "mai may ماي مايو", 6: "juin june jun يونيو", 7: "juillet juil july jul يوليوز يوليو",
    8: "aout august aug غشت اغسطس", 9: "septembre sept september sep شتنبر سبتمبر", 10: "octobre oct october اكتوبر",
    11: "novembre nov november نونبر نوفمبر", 12: "decembre dec december دجنبر ديسمبر"}
MONTH_OF = {w: n for n, ws in MONTHS.items() for w in ws.split()}
MONTH_RE = "|".join(sorted(MONTH_OF, key=len, reverse=True))
AND = r"(?:et|and|&|,|/|-|–|au|to|ou|و|الى)"
DAY_MONTH = re.compile(rf"(?<![\d.,])(\d{{1,2}})(?:er|st|nd|rd|th)?((?: ?{AND} ?\d{{1,2}})*) ?({MONTH_RE})\b\.?(?: (20\d\d))?")
MONTH_DAY = re.compile(rf"\b({MONTH_RE}) (\d{{1,2}})(?:st|nd|rd|th)?\b(?![ .,]\d{{3}})(?! ?(?:{CURRENCY}|jours|nuits|days|nights))(?:,? (20\d\d))?")
SLASHED = re.compile(r"(?<![\d/.,])(?!24/7(?!\d))(\d{1,2})/(\d{1,2})(?:/(20\d\d))?(?![\d/])")
ISO = re.compile(r"(20\d\d)-(\d{2})-(\d{2})")
RATING = re.compile(r"(?<![\d/.,])(\d{1,2}(?:[.,]\d)?) ?(?:/|sur|من|out of) ?(5|10)(?![\d/]|[.,]\d| ?(?:jours|days|nuits|nights|ايام))")
COUNTDOWN = re.compile(r"\{COUNTDOWN\(([^)]*)\)\}", re.I)


def fold(text):
    t = unicodedata.normalize("NFKD", str(text)).translate(DIGITS)
    t = "".join(c for c in t if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")
    t = t.replace("ـ", "").translate(str.maketrans({"ٱ": "ا", "’": "'"}))
    return SPACES.sub(" ", t).casefold().strip()


def flat(text):
    return SPACES.sub(" ", re.sub(r"[-‐-―]", " ", fold(text))).strip()


def has(text, needles):
    t = " " + flat(text) + " "
    for n in needles:
        f = flat(n)
        if ARABIC.search(f):
            tail = r"(?:ة|ه|ات|ين|ون|ها|نا|كم|ية)?" if len(f) > 3 else ""
            if re.search(rf"(?<!\w)(?:[وفبك]?ال|[وف]?لل|[وفبكل])?{re.escape(f)}{tail}(?!\w)", t):
                return n
        elif re.search(rf"(?<!\w){re.escape(f)}(?!\w)", t):
            return n
    return None


def tokens(text):
    text = unicodedata.normalize("NFC", str(text)).casefold().replace("’", "'")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = text.replace("site:", "").replace(".", "")
    text = "".join(" " if ch in INVALID + "\"،؛؟[]" else ch for ch in text)
    words = []
    for word in text.split():
        body, tail = re.match(r"^(.*?)(\++)?$", word).groups()
        parts = body.replace("+", " ").split()
        if parts:
            parts[-1] += tail or ""
            words += parts
    return words


def joined(words):
    return [p for w in words for p in re.split(r"[-'_/]+", w) if p]


def loose(words):
    out = []
    for word in words:
        for part in re.split(r"[-'_/]+", fold(word).replace("ى", "ي").replace("ة", "ه")):
            if ARABIC.search(part):
                part = re.sub(r"^(?:وال|بال|فال|كال|ال|لل)(?=.{3,})", "", part)
            elif len(part) > 3:
                part = re.sub(r"[sx]$", "", part)
            if part:
                out.append(part)
    return out


def matches(neg, kind, words):
    if not neg:
        return False
    if kind == "EXACT":
        return words == neg
    if kind == "PHRASE":
        return any(words[i:i + len(neg)] == neg for i in range(len(words) - len(neg) + 1))
    return all(n in words for n in neg)


def neg_blocks(neg, kind, phrase):
    a, b = tokens(neg), tokens(phrase)
    return matches(a, kind, b) or matches(joined(a), kind, joined(b))


def neg_near(neg, kind, phrase):
    return not neg_blocks(neg, kind, phrase) and matches(loose(tokens(neg)), kind, loose(tokens(phrase)))


def bad_negative(text):
    if re.search(r'["\[\]«»“”]', text):
        return "it has quotes or brackets: write the words only, the match type is its own field"
    bad = sorted({c for c in text if c in INVALID})
    if bad:
        return f"it contains {' '.join(bad)}, which Google rejects"
    if any(w.startswith("-") for w in text.split()):
        return "a word starts with '-': write it without the minus"
    if not tokens(text):
        return "it is empty"
    if len(text) > 80 or len(text.split()) > 10:
        return "Google allows 80 characters and 10 words"
    return None


def value(s):
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(?:[ .,]\d{3})+", s):
        return float(re.sub(r"[ .,]", "", s))
    return float(s.replace(",", ".").replace(" ", ""))


def coin(sign):
    return next((c for c, p in COINS.items() if re.fullmatch(p, sign, re.I)), None)


def money(text):
    return [(value(m[1] or m[4]), coin(m[2] or m[3]), m.start(), m.end()) for m in MONEY.finditer(fold(text))]


def prices(text):
    return [m[0] for m in money(text)]


def numbers(text):
    t = fold(ISO.sub(" ", COUNTDOWN.sub(" ", str(text))))
    return [value(n) for n in re.findall(rf"(?<!\d)(?:{NUMBER})", t)]


def ratings(text):
    t, out = fold(text), set()
    scored = re.search(r"(?<!\w)(?:avis|notee?s?|note|google|rated|rating|score|reviews?|tripadvisor|booking)(?!\w)|تقييم|جوجل|غوغل|اراء", t)
    for m in RATING.finditer(t):
        n, top = value(m[1]), int(m[2])
        if n <= top and (m[0].find("/") < 0 or scored or "." in m[1] or "," in m[1] or n == top):
            out.add((n, top, m.start(), m.end()))
    return out


def unrated(t):
    for _, _, a, z in sorted(ratings(t), key=lambda x: -x[2]):
        t = t[:a] + " | " + t[z:]
    return t


def days(text):
    t, out = unrated(fold(COUNTDOWN.sub(" ", str(text)))), []
    for d, more, month, year in DAY_MONTH.findall(t):
        for x in [d] + re.findall(r"\d{1,2}", more):
            out.append((int(x), MONTH_OF[month], int(year) if year else None))
    rest = DAY_MONTH.sub(" ", t)
    for month, d, year in MONTH_DAY.findall(rest):
        out.append((int(d), MONTH_OF[month], int(year) if year else None))
    for d, m, year in SLASHED.findall(rest):
        if 1 <= int(d) <= 31 and 1 <= int(m) <= 12 and not (int(d) == int(m) and not year):
            out.append((int(d), int(m), int(year) if year else None))
    out += [(int(d), int(m), int(y)) for y, m, d in ISO.findall(t)]
    return [x for x in out if 1 <= x[0] <= 31]


def months(text):
    t = DAY_MONTH.sub(" ", fold(COUNTDOWN.sub(" ", str(text))))
    skip = {"mar", "may", "sep", "jan", "dec"}
    out = {MONTH_OF[w] for w in re.findall(rf"(?<!\w)({MONTH_RE})(?!\w)", t) if w not in skip}
    if re.search(r"\bMay (?:departures?|trips?|tours?|dates?|20\d\d)|\b(?:in|for|this|from) May\b", str(text)):
        out.add(5)
    return sorted(out)


def undated(text):
    t = unrated(fold(COUNTDOWN.sub(" ", str(text))))
    for pat in (ISO, DAY_MONTH, MONTH_DAY, SLASHED):
        t = pat.sub(" | ", t)
    return t


GO = """yes yep yeah yup ok okay oke okey go sure perfect great good fine agreed apply approve approved confirm confirmed super top nice nickel parfait oui ouais valide validee valider
applique appliquer appliquez confirme impeccable genial entendu marche roule wakha waxa waah iyeh ah safi zid mezyan mzyan yallah yalah dirha dirhom
نعم نعام واخا اه ايه اييه ايوا صافي زيد موافق موافقه مزيان ديرها ديرهم ديرهوم دير ديرو اوك اوكي تمام اجل طبعا يالاه يلاه سير بركه"""
PHRASE = re.compile(r"(?<!\w)(?:d'accord|daccord|vas[ -]y|allez[ -]y|allons[ -]y|c'est bon|bien sur|fais[ -]le|faites[ -]le|do (?:it|all|both|them|this|that)|ship it)(?!\w)")
FILL = """it them all both three this that these those everything ahead now right away please just the a an and to with for on my me i you we is are its looks look sounds read saw seen checked understood understand accept accepted got
let lets s do google ads ad campaign campaigns keyword keywords budget budgets group groups thanks thank bro man test recommended changes ship works work proposal preview table lines
d accord c est ce cet cette ces bon bien sur pour moi je j ai y vas allez allons le la les l tout tous toute toutes ca t te il plait stp svp s merci maintenant suite de du des un une et a accepte lu vu compris fais faites campagne campagnes pub pubs annonce annonces
mot mots cle cles groupe groupes on peut changement changements khoya afak daba kolchi dir had hadchi sir l per day jour par dh dhs mad eur euros
كلشي كلها كلهم على الله هاد هادشي هذا هذه الحمله الحملات الاعلان الاعلانات الميزانيه عفاك شكرا قريت قريتها شفتها دابا الان درهم و"""
DO = {"pause": "pause paused pausing stop stopped arrete arretez arreter coupe coupez stoppe وقف وقفها وقفهم حبس حبسهم", "down": "lower reduce decrease cut baisse baissez baisser نقص نقصها",
      "up": "raise increase augmente augmentez augmenter monte زيد زيدها", "on": "enable resume restart start run launch turn lance lancez lancer active reactive relance شغل شغلها شغلهم طلق طلقها",
      "back": "undo revert restore remets remettez remettre رجع رجعها رجعهم", "new": "add create build ajoute ajoutez ajouter cree"}
plain = lambda x: fold(x).replace("ة", "ه")
GO, FILL, DO = set(plain(GO).split()), set(plain(FILL).split()), {k: set(plain(v).split()) for k, v in DO.items()}
STOPPING = re.compile(r"^(?:stop|stop it|stop them|stoppe|arrete|حبس|وقف)(?: (?:all|everything|tout|كلشي))?[ .!]*$")
HARMLESS = re.compile(r"(?<!\w)(?:no problem|pas de probleme|pas de souci|no worries|why not|pourquoi pas|not bad|pas mal|don'?t worry|don'?t wait|no need to (?:ask|wait)|no changes?|nothing else|"
                      r"(?:don'?t|do not) (?:touch|change) (?:the )?(?:others?|rest|anything else)|ne (?:touche|change)[sz]? (?:pas|rien)(?: d'autre)?(?: (?:le|aux?|les) (?:restes?|autres))?|"
                      r"ne t'inquiete pas|t'inquiete(?: pas)?|non rien a (?:re)?dire|rien a (?:re)?dire|n'attends pas|"
                      r"لا مشكله?|لا مشكلة|لا باس|ما كاين مشكل|ماشي مشكل|بلا مشكل|حتى مشكل)(?!\w)")


HEDGE = set(fold("""si if when quand once after apres before avant mais but sans without sauf except pas no non not only seulement next demain tomorrow plus moins less more unless until instead plutot
لا ما غير الا بلا بدون حتى بعد قبل اذا الي لكن ولكن غدا من""").split())


def refusal(text, stopping=False, known=None, doing=None, shown=""):
    named = set(re.findall(r"[^\W\d_]+", plain(shown))) - HEDGE
    t = re.sub(r"(?<!\w)turn (?:(?:it|them|all|this) )?off(?!\w)", "pause", fold(text))
    t = HARMLESS.sub(" yes ", t).strip(" ,.!")
    if re.search(r"[?؟]", t):
        return "it asks something"
    if stopping and STOPPING.match(t):
        return None
    said = re.findall(r"[^\W\d_]+", plain(t))
    t = re.sub(r"(?<!\w)put (?:it|them|that|this|everything|all) back(?!\w)", "undo", t)
    said = re.findall(r"[^\W\d_]+", plain(t))
    deeds = {k for k, ws in DO.items() for w in said if w in ws and w not in GO}
    strange = [w for w in said if w not in GO and w not in FILL and w not in named and not any(w in ws for ws in DO.values())]
    if strange:
        return f"it also says {' '.join(strange[:4])!r}, so it may be a change or a condition"
    if doing is not None and deeds - set(doing):
        return f"it asks to {sorted(deeds - set(doing))[0]!r}, which is not this preview"
    if not (set(said) & GO or PHRASE.search(t) or (said and any(said[0] in ws for k, ws in DO.items()) and t != "stop")):
        return "there is no yes in it"
    odd = [n for n in numbers(text) if n not in known] if known is not None else []
    return f"{odd[0]:g} is not in what he was shown" if odd else None


def countdowns(text):
    out = []
    for inner in COUNTDOWN.findall(str(text)):
        m = ISO.search(inner.replace("/", "-"))
        out.append(dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None)
    return out


def nearest(day, month, year, today, known=()):
    for k in sorted(known):
        if (k.day, k.month) == (day, month) and (not year or k.year == year):
            return k
    years = [year] if year else [today.year - 1, today.year, today.year + 1]
    real = [d for y in years if (d := _date(y, month, day))]
    if not real or year:
        return real[0] if real else None
    just_gone = [d for d in real if 0 < (today - d).days <= JUST_GONE]
    ahead = [d for d in real if d >= today]
    return just_gone[-1] if just_gone else ahead[0] if ahead else real[-1]


def _date(y, month, day):
    try:
        return dt.date(y, month, day)
    except ValueError:
        return None


def is_arabic(text):
    letters = [c for c in str(text) if c.isalpha()]
    return bool(letters) and sum(1 for c in letters if ARABIC.match(c)) / len(letters) > 0.4
