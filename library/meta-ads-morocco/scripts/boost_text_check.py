#!/usr/bin/env python3
"""
Text check before a post is boosted or an ad is published. It reads the caption the
way a stranger would and catches the mistakes that cost money on real accounts:
a phone number written twice or wrong, a leftover line from an AI assistant,
"this summer" in November, a date already past, no price or date in the lines
people see first, or a caption that is only a phone number.

  python3 boost_text_check.py --text "..." --phones 0611111111,0622222222
  python3 boost_text_check.py --file caption.txt --today 2026-11-22
  python3 boost_text_check.py --json captions.json      (a list of {"name": ..., "text": ...})

FAIL = do not boost until fixed.  WARN = read it and decide.  Exit code 2 when anything fails.
It checks wording, not truth: whether the price and the dates are the real ones is
checked by a person against the current offer. Policy wording is policy_scan.py's job.

Needs: python3 (standard library only).
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

MONTHS = {
    1: ["يناير", "janvier", "january", "jan"], 2: ["فبراير", "février", "fevrier", "february", "feb"],
    3: ["مارس", "مارش", "mars", "march"], 4: ["أبريل", "ابريل", "avril", "april"],
    5: ["ماي", "مايو", "mai", "may"], 6: ["يونيو", "juin", "june"],
    7: ["يوليوز", "يوليو", "juillet", "july"], 8: ["غشت", "أغسطس", "août", "aout", "august"],
    9: ["شتنبر", "سبتمبر", "septembre", "september"], 10: ["أكتوبر", "اكتوبر", "octobre", "october"],
    11: ["نونبر", "نوفمبر", "novembre", "november"], 12: ["دجنبر", "ديسمبر", "décembre", "decembre", "december"],
}
MONTH_RE = "|".join(sorted((re.escape(n) for names in MONTHS.values() for n in names), key=len, reverse=True))
DATE = re.compile(rf"(?<!\d)(\d{{1,2}})\s*({MONTH_RE})(?!\w)(?:\s*(20\d{{2}}))?", re.I)
PRICE = re.compile(r"\d[\d\s.,]*\s*(?:درهم|دراهم|dhs?\b|mad\b|€|eur\b|\$)|(?:درهم|dhs?|mad)\s*\d", re.I)
PHONE = re.compile(r"(?<!\d)(?:\+?212|0)[\s.-]?([5-7](?:[\s.-]?\d){8})(?!\d)")
# "صيف" followed by ط or ت is the Darija verb "to send" (صيفط, نصيفطو, صيفت), not the season.
# French "été" alone is usually the verb ("a été construit"); only "cet été", "l'été", "en été" mean summer.
SUMMER = re.compile(r"صيف(?![طت])|\b(?:cet|l'|en)\s?(?:été|ete)\b|\bsummer\b", re.I)
WINTER = re.compile(r"الشتاء|\bhiver\b|\bwinter\b", re.I)
LEFTOVER = re.compile(
    r"نقاد+ّ?ها ليك|إلى بغيتي[هي]?\s.{0,40}(أقصر|صيغة|نسخة)|بصيغة دعائية|هل تريد(ني)? أن|إذا أردت.{0,30}(نسخة|صيغة)|"
    r"si (vous voulez|tu veux).{0,40}version|voici (une|la) version|je peux (aussi )?(vous|te) (proposer|faire)|"
    r"here(?:'s| is) (a|an|the|your) |let me know if|would you like me to|as an ai|certainly[!,]|bien sûr\s?!|\[(your|votre|nom|name)[^\]]*\]",
    re.I)
FIRST = 125


def phones_in(text):
    return ["0" + re.sub(r"\D", "", m.group(1)) for m in PHONE.finditer(text)]


def check(text, today, expected_phones, long_at=1200):
    out = []  # (level, message)
    t = text.strip()
    letters = re.sub(r"[\d\s+().#\-–—/|:،,*]|[\U0001F000-\U0001FFFF☀-➿️‍]", "", PHONE.sub("", t))
    words = [w for w in re.split(r"\s+", PHONE.sub("", t)) if re.search(r"[A-Za-z؀-ۿ]{3,}", w)]

    # 1. phones
    found = phones_in(t)
    if not found:
        out.append(("WARN", "no phone number in the text"))
    if len(found) != len(set(found)):
        dup = sorted({p for p in found if found.count(p) > 1})
        out.append(("FAIL", f"the same phone number is written more than once ({', '.join(dup)}): a second number is probably missing"))
    if expected_phones:
        for p in sorted(set(found) - set(expected_phones)):
            out.append(("FAIL", f"phone number {p} is not one of the business numbers"))
        for p in sorted(set(expected_phones) - set(found)):
            out.append(("WARN", f"business number {p} is missing"))

    # 2. is there an offer at all
    has_price, dates = PRICE.search(t), list(DATE.finditer(t))
    if len(words) < 12 and not has_price and not dates:
        out.append(("FAIL", "the text is little more than a phone number: no trip or product, no price, no date"))
    else:
        head = t[:FIRST]
        if not has_price:
            out.append(("WARN", "no price anywhere in the text"))
        elif not PRICE.search(head):
            out.append(("WARN", f"the price first appears at character {has_price.start()}: people see only about the first {FIRST}. Move it up"))
        if dates and not DATE.search(head) and not re.search(r"\d{1,2}\s*(?:إلى|الى|حتى|ل|au|jusqu'au|to|until|-|–)\s*\d{1,2}", head):
            out.append(("WARN", f"the date first appears at character {dates[0].start()}: move it into the first two lines"))

    # 3. leftover assistant text
    m = LEFTOVER.search(t)
    if m:
        out.append(("FAIL", f"looks like a leftover line from an AI assistant or a template: \"{t[max(0, m.start() - 20):m.end() + 25].strip()}\""))

    # 4. season words against today's month
    if SUMMER.search(t) and today.month in (10, 11, 12, 1, 2, 3):
        out.append(("FAIL" if not re.search(r"صيف\s*20\d{2}|été\s*20\d{2}|summer\s*20\d{2}", t, re.I) else "WARN",
                    f"mentions summer, and today is {today:%d %B}: old text reused?"))
    if WINTER.search(t) and today.month in (5, 6, 7, 8, 9):
        out.append(("WARN", f"mentions winter, and today is {today:%d %B}: old text reused?"))

    # 5. dates already past
    for m in dates:
        day, name, year = int(m.group(1)), m.group(2).lower(), m.group(3)
        month = next(k for k, names in MONTHS.items() if name in [n.lower() for n in names])
        try:
            d = dt.date(int(year) if year else today.year, month, day)
        except ValueError:
            continue
        if year and d < today:
            out.append(("FAIL", f"the date {m.group(0).strip()} is already past"))
        elif not year and dt.timedelta(0) < today - d <= dt.timedelta(days=180):
            out.append(("WARN", f"the date {m.group(0).strip()} has no year and that day was {(today - d).days} days ago: past, or next year?"))

    # 6. noise
    tags = re.findall(r"#[\w؀-ۿ_]+", t)
    if len(tags) > 6:
        out.append(("WARN", f"{len(tags)} hashtags: keep the few that name the trip and the city"))
    if len(t) > long_at:
        out.append(("WARN", f"{len(t)} characters: a full programme belongs in the reply or a comment; the ad text sells the trip in a few lines"))
    seen, uniq = set(), []
    for lv, msg in out:
        if msg not in seen:
            seen.add(msg); uniq.append((lv, msg))
    return uniq


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--text")
    g.add_argument("--file")
    g.add_argument("--json", help='file with a list of {"name": ..., "text": ...}')
    p.add_argument("--phones", default="", help="the business's real numbers, comma separated (0XXXXXXXXX)")
    p.add_argument("--today", help="YYYY-MM-DD (default: today)")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    expected = [re.sub(r"\D", "", x) for x in a.phones.split(",") if x.strip()]
    if a.json:
        items = json.loads(Path(a.json).read_text(encoding="utf-8"))
    else:
        items = [{"name": "text", "text": a.text if a.text is not None else Path(a.file).read_text(encoding="utf-8")}]
    worst = 0
    for it in items:
        res = check(it["text"], today, expected)
        status = "FAIL" if any(l == "FAIL" for l, _ in res) else "WARN" if res else "OK"
        worst = max(worst, 2 if status == "FAIL" else 0)
        print(f"\n[{status}] {it.get('name', '')}")
        for lv, msg in res:
            print(f"   {lv}: {msg}")
        if not res:
            print("   nothing found. A person still checks the price and dates against the current offer.")
    print(f"\nChecked {len(items)} text(s) against {today}. FAIL = fix before boosting.")
    sys.exit(worst)


if __name__ == "__main__":
    main()
