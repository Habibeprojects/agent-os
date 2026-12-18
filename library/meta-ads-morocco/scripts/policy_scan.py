#!/usr/bin/env python3
"""
First-pass ad policy scan for Moroccan ad copy: English, French, Arabic, and
Darija in Arabic or Latin letters.

This is a keyword filter. It catches the obvious cases cheaply before the Critic
agent reads the ad properly; a clean scan is NOT a guarantee of approval, and a
hit is a prompt to rewrite, not a verdict. Meta's rules change: when in doubt the
Critic checks the live policy page.

  python3 policy_scan.py --text "واش كتعاني من السكري؟ علاج نهائي ف 7 أيام"
  python3 policy_scan.py --file 03_copy.json --json
Exit code 0 = no blocking hit, 2 = at least one blocking hit.
"""
import argparse
import json
import re
import sys
import unicodedata

AR_DIACRITICS = re.compile(r"[ً-ٰٟـ]")


def normalize(text):
    t = unicodedata.normalize("NFKC", text)
    t = AR_DIACRITICS.sub("", t)
    t = re.sub(r"[إأآٱ]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    t = t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return t.lower()


# Health/finance/identity words reused across rules (already normalized: ة->ه, أ->ا)
COND_AR = r"(السكري|السكر|الضغط|السمنه|الاكتئاب|القلق|الصدفيه|الاكزيما|حب الشباب|تساقط الشعر|الصلع|العقم|البواسير|الروماتيزم|القولون)"
COND_FR = r"(diab[eè]te|ob[eé]sit[eé]|surpoids|d[eé]pression|anxi[eé]t[eé]|acn[eé]|calvitie|chute de cheveux|eczema|ecz[eé]ma|psoriasis|infertilit[eé]|hypertension|h[eé]morro[iï]des)"
COND_EN = r"(diabetes|obesity|depression|anxiety|acne|hair loss|baldness|eczema|psoriasis|infertility|hypertension)"
MONEY_AR = r"(مديون|الديون|الكريدي|الفقر|مفلس|ما عندكش الفلوس|بلا خدمه|شومور)"
MONEY_FR = r"(endett[eé]e?s?|fauch[eé]e?s?|au ch[oô]mage|sans emploi|ruin[eé]e?s?)"

RULES = [
    {"id": "PERSONAL_ATTRIBUTES", "severity": "block",
     "why": "The ad speaks to the viewer as someone who has a health condition, money trouble, a religion, "
            "an ethnicity or another personal trait. Meta rejects ads that assert or imply this.",
     "fix": "Talk about the product or tell a third-person story. 'A serum made for acne-prone skin', "
            "not 'Do you have acne?'.",
     "patterns": [
         rf"\b(do you (have|suffer from)|are you (suffering from|struggling with)|struggling with your)\b.{{0,25}}{COND_EN}",
         r"\bare you (broke|fat|overweight|depressed|in debt|lonely|single|divorced|unemployed)\b",
         rf"\b(souffrez[- ]vous|vous souffrez|tu souffres|avez[- ]vous|vous avez|tu as)\b.{{0,25}}{COND_FR}",
         rf"\b([eê]tes[- ]vous|vous [eê]tes|tu es|t'es)\b.{{0,15}}({MONEY_FR}|ob[eè]se|gros(se)?|d[eé]prim[eé]e?|c[eé]libataire|divorc[eé]e?)",
         rf"(واش|هل|علاش|ايلا)\s*(كتعاني|كتعانين|تعاني|تعانين|عندك|عندكم|فيك)\s*(من\s*)?(مشكل\s*)?(ديال\s*)?{COND_AR}",
         rf"(كتعاني|تعاني|تعانين)\s*من\s*{COND_AR}",
         rf"(واش|هل)\s*(انت|انتي|نتا|نتي)\s*.{{0,12}}({MONEY_AR}|سمين|سمينه|مطلق|مطلقه|عازب|عازبه)",
         rf"(واش|هل)\s*(عندك|غارق)\s*.{{0,10}}{MONEY_AR}",
         r"\b(wach|wash)\s+(kat3ani|kat3anii|3ndek|3andek|fik)\b.{0,25}(sokar|sukar|diabete|tension|acne|hbob|cheveux|kilo|credit|kridi|dyon)",
         r"\b(other|fellow)\s+(muslims|christians|jews|moroccans|amazigh|arabs)\b",
         r"(كمسلم|كمسلمه|بصفتك مسلم|انت كمغربي امازيغي)",
     ]},
    {"id": "HEALTH_CLAIMS", "severity": "block",
     "why": "Cure claims, guaranteed medical results, or fast weight loss with numbers. These are rejected "
            "and can restrict the ad account.",
     "fix": "Describe what the product is and how it is used. 'Helps keep skin hydrated', with real proof. "
            "No cure, no guaranteed result, no kilos-in-days.",
     "patterns": [
         rf"\b(cures?|heals?|treats?|eliminates?|reverses?)\b.{{0,20}}{COND_EN}",
         r"\blose \d+\s?(kg|kilos?|lbs?|pounds?) in \d+\s?(days?|weeks?)\b",
         r"\b(miracle (cure|pill|cream)|no diet or exercise|permanent(ly)? (cure|results?))\b",
         rf"\b(gu[eé]rit|soigne|[eé]limine|traite d[eé]finitivement)\b.{{0,25}}{COND_FR}",
         r"\b(perdez|perdre|maigrir de|moins)\s*\d+\s?(kg|kilos?)\s*(en|dans)\s*\d+\s?(jours?|semaines?)\b",
         r"\b(sans r[eé]gime|sans sport|r[eé]sultats? garantis?|traitement d[eé]finitif|rem[eè]de miracle)\b",
         rf"(علاج|دوا|دواء)\s*(نهائي|مضمون|فعال 100|سحري)",
         rf"(كيعالج|يعالج|كيداوي|يشفي|كيشفي|كيحيد|القضاء علي)\s*.{{0,12}}{COND_AR}",
         r"(نقص|نقصي|تنقص|خسر|خسري|انقص|انقصي)\s*\d+\s*(كيلو|كغ|kg)\s*(ف|في|خلال)\s*\d+\s*(يوم|ايام|سيمانه|اسبوع|اسابيع)",
         r"(بلا ريجيم|بدون ريجيم|بلا رياضه|بدون رياضه|نتيجه مضمونه|نتائج مضمونه)",
         r"\b(n9es|n9ss|n9si)\s*\d+\s*(kilo|kg)\s*(f|fi)\s*\d+\s*(yom|ayam|simana)",
     ]},
    {"id": "INCOME_CLAIMS", "severity": "block",
     "why": "Promises of specific earnings or guaranteed profit.",
     "fix": "Describe the skill, tool or service. No amount-per-day, no guarantee.",
     "patterns": [
         r"\b(make|earn)\s*\$?\d[\d,.]*\s?(k|dh|mad|usd|dollars?)?\s*(a|per|in|within)\s*(day|week|month|\d+\s?(days?|hours?|weeks?))\b",
         r"\b(guaranteed (income|profit|returns?|roi)|get rich quick|passive income with(out)? (no )?(work|effort))\b",
         r"\b(gagnez|gagner|gagne)\s*\d[\d\s.,]*\s?(dh|dhs|mad|dirhams?|euros?|€)\s*(par|en|chaque)\s*(jour|semaine|mois)\b",
         r"\b(revenus? garantis?|gains? garantis?|devenez riche|sans effort)\b",
         r"(ربح|تربح|غتربح|غادي تربح|ادخل|دخل)\s*\d[\d\s.,]*\s*(درهم|دراهم|dh|ريال|دولار)\s*(ف|في|كل)\s*(النهار|اليوم|السيمانه|الاسبوع|الشهر)",
         r"(ربح مضمون|ارباح مضمونه|دخل مضمون|بلا مجهود|بدون مجهود)",
         r"\b(rbe7|rbah|trbe7)\s*\d+\s*(dh|drhm|dirham)\s*(f|fi|kol)\s*(nhar|simana|chher)",
     ]},
    {"id": "UNSUBSTANTIATED", "severity": "review",
     "why": "Superlatives and absolute guarantees need evidence that exists in the brief's proof list.",
     "fix": "Keep the claim only if the proof list backs it; otherwise say the plain true thing.",
     "patterns": [
         r"\b(#1|number one|n[°o]\s?1|num[eé]ro 1|best in morocco|le meilleur (du|au) maroc|la meilleure (du|au) maroc)\b",
         r"\b(100\s?% (guaranteed|garanti|efficace|effective)|clinically proven|cliniquement prouv[eé])\b",
         r"(رقم 1|الاول ف المغرب|الاول في المغرب|احسن .{0,12} ف المغرب|مضمون 100|مجرب ومضمون|100 ?% ?مضمون)",
     ]},
    {"id": "FAKE_URGENCY", "severity": "review",
     "why": "Deadlines and stock limits must be real. Invented scarcity also raises refusals at the door.",
     "fix": "State the real end date or the real stock, or drop the line.",
     "patterns": [
         r"\b(last chance|only today|aujourd'hui seulement|derni[eè]res? pi[eè]ces?|stock limit[eé])\b",
         r"(اخر فرصه|اليوم فقط|غير اليوم|الكميه محدوده|بقاو غير)",
     ]},
    {"id": "CLICKBAIT", "severity": "review",
     "why": "Sensational bait lowers ad quality ranking and raises cost.",
     "fix": "Say what the viewer gets.",
     "patterns": [
         r"[!?؟]{3,}",
         r"\b(you won't believe|doctors hate|one weird trick|vous n'allez pas croire|les m[eé]decins d[eé]testent)\b",
         r"(ما غاديش تصدق|مستحيل تصدق|السر اللي ما بغاوكش تعرفو)",
     ]},
    {"id": "RESTRICTED_CATEGORY", "severity": "review",
     "why": "This category has extra Meta rules (authorisation, age limits or a ban depending on the product).",
     "fix": "Stop and check the current Meta policy for this exact category before producing creatives.",
     "patterns": [
         r"\b(crypto|bitcoin|forex|trading signals?|casino|betting|paris sportifs?|pr[eê]t (rapide|personnel)|cr[eé]dit (rapide|conso)|loan|vape|e-?cigarette|tobacco|tabac|alcohol|alcool|weapon|arme)\b",
         r"(كريبتو|بيتكوين|فوركس|تداول|كازينو|رهان|قرض سريع|سلف|شيشه الكترونيه|سيجاره الكترونيه)",
         r"\b(supplement|compl[eé]ment alimentaire|br[uû]leur de graisse|fat burner|aphrodisiac|aphrodisiaque)\b",
         r"(مكمل غذائي|حارق الدهون|منشط جنسي|تكبير|تصغير)",
     ]},
]


def scan(text):
    t = normalize(text)
    hits = []
    for rule in RULES:
        found = []
        for pat in rule["patterns"]:
            for m in re.finditer(pat, t, re.IGNORECASE):
                s = m.group(0).strip()
                if s and s not in found:
                    found.append(s)
        if found:
            hits.append({"rule": rule["id"], "severity": rule["severity"], "matched": found[:6],
                         "why": rule["why"], "fix": rule["fix"]})
    letters = [w for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", text) if w.isupper()]
    if len(letters) >= 3:
        hits.append({"rule": "ALL_CAPS", "severity": "review", "matched": letters[:6],
                     "why": "Several words in capitals read as spam.", "fix": "Use sentence case."})
    blocking = [h for h in hits if h["severity"] == "block"]
    return {"blocking": len(blocking), "review": len(hits) - len(blocking), "hits": hits,
            "status": "BLOCK" if blocking else ("REVIEW" if hits else "CLEAN_FIRST_PASS")}


def texts_from_file(path):
    raw = open(path, encoding="utf-8").read()
    if not path.lower().endswith(".json"):
        return [("file", raw)]
    out = []

    def walk(node, trail):
        if isinstance(node, str):
            if len(node.strip()) > 2:
                out.append((trail, node))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{trail}[{i}]")
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{trail}.{k}" if trail else k)
    walk(json.loads(raw), "")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--text")
    p.add_argument("--file", help=".txt/.md, or .json (every string value is scanned)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not a.text and not a.file:
        sys.exit("error: provide --text or --file")
    items = [("text", a.text)] if a.text else texts_from_file(a.file)
    results, worst = [], "CLEAN_FIRST_PASS"
    for where, text in items:
        r = scan(text)
        if r["hits"]:
            results.append({"where": where, "excerpt": text[:120], **r})
        if r["status"] == "BLOCK":
            worst = "BLOCK"
        elif r["status"] == "REVIEW" and worst != "BLOCK":
            worst = "REVIEW"
    report = {"status": worst, "strings_scanned": len(items), "findings": results,
              "note": "Keyword first pass only. The Critic still reads every ad against current Meta policy."}
    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"\nPOLICY FIRST PASS: {worst}  ({len(items)} string(s) scanned)")
        for f in results:
            print(f"\n  in {f['where']}: \"{f['excerpt']}\"")
            for h in f["hits"]:
                print(f"    [{h['severity'].upper()}] {h['rule']}: {h['matched']}")
                print(f"      why: {h['why']}")
                print(f"      fix: {h['fix']}")
        print(f"\n  {report['note']}\n")
    sys.exit(2 if worst == "BLOCK" else 0)


if __name__ == "__main__":
    main()
