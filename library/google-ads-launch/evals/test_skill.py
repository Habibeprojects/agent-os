#!/usr/bin/env python3
"""Contract test for the google-ads-launch skill folder.

Usage: python3 evals/test_skill.py   (from the skill folder, or any folder: paths are relative to this file)
Needs: python3 (stdlib only). Prints PASS lines and exits 1 with a named reason on the first failures.
"""
import json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


skill = open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()
fm = skill.split("---")[1]
body = skill.split("---", 2)[2]
desc = re.search(r"description: (.*)", fm).group(1)
ok(re.search(r"name: google-ads-launch", fm) is not None, "name matches folder")
ok(len(desc) <= 1024 and "<" not in desc and ">" not in desc, f"description {len(desc)} chars, no angle brackets")
ok(body.count("\n") < 500, f"SKILL.md body {body.count(chr(10))} lines (< 500)")
first = "\n".join([l for l in body.split("\n") if l.strip()][:5])
ok("Approval gate" in first, "approval gate in the first 5 body lines")
for must in ["conversion tracking fires", "AI Max", "Ad preview", "MISSING", "change-workflow.md"]:
    ok(must in body, f"must-hold rule present: {must}")

linked = sorted(set(re.findall(r"`((?:references|scripts|evals)/[^`]+)`", skill)))
for f in linked:
    ok(os.path.exists(os.path.join(ROOT, f)), f"linked file exists: {f}")
for d in ["references", "scripts", "evals"]:
    for f in os.listdir(os.path.join(ROOT, d)):
        rel = f"{d}/{f}"
        if rel.endswith((".md", ".py", ".json")):
            ok(rel in linked, f"file is linked from SKILL.md: {rel}")
for f in os.listdir(os.path.join(ROOT, "references")):
    t = open(os.path.join(ROOT, "references", f), encoding="utf-8").read()
    if t.count("\n") > 100:
        ok("## Contents" in t, f"{f} over 100 lines has a Contents list")
    ok(not re.search(r"/Users/\w+|C:\\\\", t), f"{f} has no machine-only paths")
    ok("think step by step" not in t.lower(), f"{f} has no reasoning echo")

# Script: example passes, broken plan fails with named errors.
script = os.path.join(ROOT, "scripts", "build_bulk.py")
example = os.path.join(ROOT, "scripts", "example-plan.json")
with tempfile.TemporaryDirectory() as tmp:
    r = subprocess.run([sys.executable, script, example, os.path.join(tmp, "out")], capture_output=True, text=True)
    ok(r.returncode == 0 and "OK" in r.stdout, "build_bulk passes the example plan")
    bad = json.load(open(example, encoding="utf-8"))
    ag = bad["ad_groups"][0]
    ag.setdefault("headlines", []).append("x" * 31)
    ag["keywords"].append({"kw": "y", "match": "broad"})
    bp = os.path.join(tmp, "bad.json"); json.dump(bad, open(bp, "w", encoding="utf-8"))
    r = subprocess.run([sys.executable, script, bp, os.path.join(tmp, "out2")], capture_output=True, text=True)
    ok(r.returncode == 1 and "headline is 31 chars" in r.stdout and "match 'broad'" in r.stdout, "build_bulk rejects an over-long headline and broad match")

# Script: negative keyword test. Matching follows Google Ads Help 2453972 ("running shoes" examples).
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check_negatives as cn

searches = ["running shoes", "blue running shoes", "shoes running", "blue tennis shoes", "running shoe"]
for kind, want in [("broad", [1, 1, 1, 0, 0]), ("phrase", [1, 1, 0, 0, 0]), ("exact", [1, 0, 0, 0, 0])]:
    got = [int(cn.matches(cn.tokens("running shoes"), kind, cn.tokens(s))) for s in searches]
    ok(got == want, f"{kind} negative matches Google's examples {got}")
for text, want in [("Fifth Ave.", ["fifth", "ave"]), ("blue+car", ["blue", "car"]), ("C++ course", ["c++", "course"]), ("café", ["café"]), ("omra, prix?", ["omra", "prix"]), ("‏عمرة‎ رخيصة", ["عمرة", "رخيصة"])]:
    ok(cn.tokens(text) == want, f"words of {text!r} are {cn.tokens(text)}")
for cell, want in [("3,451", 3451), ("28.50", 28.5), ("28,50", 28.5), ("1 234,50 DH", 1234.5), ("1.234,50", 1234.5), ("0,999", 0.999), (" --", 0)]:
    ok(cn.number(cell, "t", "cost") == want, f"number {cell!r} reads as {want}")

check = os.path.join(ROOT, "scripts", "check_negatives.py")
head = "Search term,Campaign,Clicks,Cost,Conversions\n"
report = ('Search terms report\n"November 1, 2026 - November 30, 2026"\n' + head +
          'visa omra,Omra,9,40.00,0.00\n"omra pas cher",Omra,"1,200",300.00,2.00\nl\'omra ramadan,Omra,4,12.00,1.00\n'
          'omra economique,Omra,3,9.00,0.00\nemploi istanbul,Turkey,5,20.00,0.00\nTotal: Account,,"1,221",381.00,3.00\n')
french = ('Rapport sur les termes de recherche\n"1 novembre 2026 - 30 novembre 2026"\n'
          "Terme de recherche\tCampagne\tClics\tCoût\tConversions\n"
          "عمرة رخيصة\tOmra\t7\t28,50\t1,00\nالعمرة مجانا\tOmra\t3\t9,00\t0,00\nTotal : Compte\t\t10\t37,50\t1,00\n")
with tempfile.TemporaryDirectory() as tmp:
    def put(name, text, enc="utf-8"):
        p = os.path.join(tmp, name)
        with open(p, "w", encoding=enc) as f:
            f.write(text)
        return p

    en, fr = put("en.csv", report), put("fr.csv", french, "utf-16")
    kw = put("kw.txt", "[prix omra maroc]\n\"omra ramadan\"\n")

    def run(*args):
        r = subprocess.run([sys.executable, "-B", check, *args], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def expect(name, args, code, *texts, absent=()):
        got, out = run(*args)
        good = got == code and all(t in out for t in texts) and not any(t in out for t in absent)
        ok(good, f"check_negatives: {name} (exit {got})")
        if not good:
            print(out)

    expect("safe negative passes", ["--negative", "broad:visa", "--terms", en, "--keywords", kw], 0, "blocks 1 search term rows", "\nOK")
    expect("converting search is protected", ["--negative", 'phrase:pas cher', "--terms", en, "--keywords", kw], 1, "converting search blocked: 'omra pas cher'", "1200 clicks")
    expect("active keyword is protected", ["--negative", "broad:maroc prix", "--terms", en, "--keywords", kw], 1, "active keyword blocked: 'prix omra maroc'")
    expect("apostrophe block counts", ["--negative", "exact:l omra ramadan", "--terms", en, "--keywords", kw], 1, "may block converting search")
    expect("accent variant is only NEAR", ["--negative", "[omra économique]", "--terms", en, "--keywords", kw], 0, "NEAR, not blocked: 'omra economique'", "matches no search")
    expect("total row ignored", ["--negative", "broad:total", "--terms", en, "--keywords", kw], 0, "blocks 0 search term rows")
    expect("campaign scope respected", ["--negative", "broad:emploi", "--campaign", "Omra", "--terms", en, "--keywords", kw], 0, "blocks 0 search term rows")
    expect("unknown campaign is not OK", ["--negative", "broad:emploi", "--campaign", "Omrah", "--terms", en, "--keywords", kw], 3, "UNTESTED", "PARTIAL")
    expect("no keywords is PARTIAL", ["--negative", "broad:visa", "--terms", en], 3, "keywords not checked", absent=("\nOK",))
    expect("no report is PARTIAL", ["--negative", "broad:visa", "--keywords", kw], 3, "searches not checked")
    expect("invalid symbol rejected", ["--negative", "broad:omra!", "--terms", en, "--keywords", kw], 1, "Google rejects")
    expect("French UTF-16 report with Arabic", ["--negative", "broad:عمرة", "--terms", fr, "--keywords", kw], 1, "cost 28.50, conversions 1", "NEAR, not blocked: 'العمرة مجانا'")
    expect("unknown column is named", ["--negative", "broad:x", "--terms", put("bad.csv", "Query,Clicks,Cost,Conversions\na,1,1,0\n")], 2, "Columns seen: Query")
    expect("--column maps a new name", ["--negative", "broad:x", "--terms", os.path.join(tmp, "bad.csv"), "--column", "term=Query", "--keywords", kw], 0, "\nOK")
    expect("unreadable number stops", ["--negative", "broad:x", "--terms", put("nan.csv", head + "a,Omra,1,1,n/a\n")], 2, "cannot read the conv value")
    expect("broken row stops", ["--negative", "broad:x", "--terms", put("short.csv", head + "a,Omra,1\n")], 2, "cells but the header")
    expect("empty report stops", ["--negative", "broad:x", "--terms", put("empty.csv", head)], 2, "no search term rows")
    expect("example plan runs", ["--plan", example, "--terms", en], 0, "\nOK")

    # Layout seen in real exports (30 Nov 2026): total rows in the first column, a "Keyword status" column.
    real = put("real.csv", 'Search terms report\n"All time"\n' + head + "".join(f"omra {i},Omra,1,2.00,0.00\n" for i in range(14))
               + "Total: Search terms,,14,28.00,0.00\nTotal: Other search terms,,226,641.86,9.00\nTotal: Account,,240,669.86,9.00\n")
    status = put("status.csv", 'Search keyword report\n"All time"\nKeyword status\tKeyword\tCampaign\n'
                 "Paused\t[omra agadir]\tOmra\nEnabled\t[omra ramadan]\tOmra\nTotal: Account\t\t\n", "utf-16")
    expect("paused keyword is not protected", ["--negative", "broad:agadir", "--terms", real, "--keywords", status], 0, "1 paused or removed left out", "\nOK")
    expect("enabled keyword is protected", ["--negative", "broad:ramadan", "--terms", real, "--keywords", status], 1, "active keyword blocked: 'omra ramadan'")
    expect("hidden searches are reported", ["--negative", "broad:x", "--terms", real, "--keywords", status], 0, "226 clicks and 9 conversions are on searches")
    expect("long lists say what is cut", ["--negative", "broad:omra", "--campaign", "Omra", "--terms", real], 3, "... and 4 more of these")
    expect("--all lists everything", ["--negative", "broad:omra", "--terms", real, "--all"], 3, "'omra 13'", absent=("more of these",))
    expect("--problems-only hides safe ones", ["--negative", "broad:x", "--negative", "broad:ramadan", "--terms", real, "--keywords", status, "--problems-only"], 1, "1 of 2 negatives are safe", "ramadan", absent=('safe     broad "x"',))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
