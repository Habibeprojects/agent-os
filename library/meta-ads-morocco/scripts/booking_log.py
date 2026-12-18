#!/usr/bin/env python3
"""
Booking log: turns the sheet the client's team fills (one row per WhatsApp chat)
into counts per ad, so ads are judged on bookings and not on Meta's count of chats.

  python3 booking_log.py template --out booking_log.csv
  python3 booking_log.py summarise --log booking_log.csv --by code --out orders.csv
  python3 booking_log.py summarise --log booking_log.csv --by trip --since 2026-11-01

The log has NO names and NO phone numbers. One row per chat:
  date        YYYY-MM-DD (or DD/MM/YYYY)
  ad_code     the short code in the ad's pre-filled message (blank if the person did not send one)
  trip        which trip they asked about
  stage       1 = chat only, 2 = real request (dates, people, price asked),
              3 = booked (deposit or full payment), 4 = travelled
  people      number of travellers in the booking (stage 3 and 4)
  amount_mad  what was paid or is due for the booking, in MAD (stage 3 and 4)
  note        free text, never a name or a number

orders.csv (for daily_brief.py and decision_engine.py --orders) gets one line per ad code:
  name, leads = chats, confirmed = real requests, shipped = bookings, delivered = travelled

Needs: python3 (standard library only).
"""
import argparse
import csv
import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

COLUMNS = ["date", "ad_code", "trip", "stage", "people", "amount_mad", "note"]
PHONE = re.compile(r"(?:\+?212|0)[\s.-]?[5-7](?:[\s.-]?\d){8}")


def parse_date(s):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def num(s):
    s = re.sub(r"[^\d.,]", "", str(s or "")).replace(",", ".")
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0


def cmd_template(a):
    p = Path(a.out)
    if p.exists():
        sys.exit(f"error: {p} already exists; not overwritten")
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerow(COLUMNS)
    print(f"empty log written to {p}. Columns: {', '.join(COLUMNS)}")


def cmd_summarise(a):
    p = Path(a.log)
    if not p.exists():
        sys.exit(f"error: {p} not found")
    text = p.read_text(encoding="utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text[:2000], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    since = parse_date(a.since) if a.since else None
    key = "ad_code" if a.by == "code" else "trip"
    g = defaultdict(lambda: {"leads": 0, "confirmed": 0, "shipped": 0, "delivered": 0, "people": 0.0, "amount": 0.0})
    problems, used = [], 0
    for i, r in enumerate(rows, 2):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if not any(r.values()):
            continue
        if PHONE.search(" ".join(r.values())):
            problems.append(f"line {i}: looks like a phone number. Remove it; the log holds no personal data")
        d = parse_date(r.get("date"))
        if d is None:
            problems.append(f"line {i}: date {r.get('date')!r} not understood (use YYYY-MM-DD)"); continue
        if since and d < since:
            continue
        try:
            stage = int(float(r.get("stage") or 0))
        except ValueError:
            stage = 0
        if stage not in (1, 2, 3, 4):
            problems.append(f"line {i}: stage {r.get('stage')!r} must be 1, 2, 3 or 4"); continue
        k = r.get(key) or ("(no code)" if key == "ad_code" else "(no trip)")
        x = g[k]
        used += 1
        x["leads"] += 1
        x["confirmed"] += stage >= 2
        x["shipped"] += stage >= 3
        x["delivered"] += stage == 4
        if stage >= 3:
            x["people"] += num(r.get("people"))
            x["amount"] += num(r.get("amount_mad"))
    if not used:
        sys.exit("error: no usable rows in the log" + ("\n" + "\n".join(problems) if problems else ""))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(f"\nBOOKINGS BY {key.upper()}  ({used} chats logged" + (f" since {since}" if since else "") + ")")
    print("-" * 84)
    print(f"  {key:<24}{'chats':>7}{'requests':>10}{'booked':>8}{'travelled':>11}{'chat>book':>11}{'MAD booked':>12}")
    for k, x in sorted(g.items(), key=lambda kv: -kv[1]["leads"]):
        rate = f"{100 * x['shipped'] / x['leads']:.0f}%" if x["leads"] else "-"
        thin = "  (too few chats to trust)" if x["leads"] < 30 else ""
        print(f"  {k[:23]:<24}{x['leads']:>7}{x['confirmed']:>10}{x['shipped']:>8}{x['delivered']:>11}{rate:>11}{x['amount']:>12.0f}{thin}")
    no_code = g.get("(no code)", {}).get("leads", 0) if key == "ad_code" else 0
    if no_code:
        print(f"\n  ! {no_code} of {used} chats have no ad code: those cannot be tied to an ad.")
    if problems:
        print("\n  Lines skipped or to fix:")
        for m in problems[:20]:
            print("   - " + m)
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["name", "leads", "confirmed", "shipped", "delivered"])
            for k, x in g.items():
                if not k.startswith("(no "):
                    w.writerow([k, x["leads"], x["confirmed"], x["shipped"], x["delivered"]])
        print(f"\n  counts written to {a.out} (name = {key}; it must equal the ad name in the export, or map it by hand)")
    print()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("template", help="write an empty log")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_template)
    s = sub.add_parser("summarise", help="count chats, requests, bookings per ad code or per trip")
    s.add_argument("--log", required=True)
    s.add_argument("--by", choices=["code", "trip"], default="code")
    s.add_argument("--since", help="only rows from this date on")
    s.add_argument("--out", help="write orders.csv (name,leads,confirmed,shipped,delivered)")
    s.set_defaults(fn=cmd_summarise)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
