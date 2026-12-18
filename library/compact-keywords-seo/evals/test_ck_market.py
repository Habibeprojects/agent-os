#!/usr/bin/env python3
"""Contract test for scripts/ck_market.py on the fixtures in assets/market-example/.

Usage: python3 evals/test_ck_market.py   (paths are relative to this file)
Needs: python3 (stdlib only). Prints PASS/FAIL lines; exits 1 if anything fails.
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "scripts", "ck_market.py")
EX = os.path.join(ROOT, "assets", "market-example")
fails = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def run(*args):
    r = subprocess.run([sys.executable, S, *args], capture_output=True, text=True, encoding="utf-8")
    try:
        return r.returncode, json.loads(r.stdout)
    except json.JSONDecodeError:
        return r.returncode, {"raw": r.stdout + r.stderr}


with tempfile.TemporaryDirectory() as tmp:
    code, out = run("serp", os.path.join(EX, "serp.json"), "--site", "example-agency.ma", "--out", tmp)
    ok(code == 0 and out.get("ok"), "serp mode runs on the example")
    ok(out.get("client_wins") == ["voyage organisé depuis agadir (#1)"], "serp finds the client's #1")
    ok("competitor-a.ma" in out.get("competitor_shortlist", []), "serp shortlists the dominant agency")
    ok(not any(h in out.get("competitor_shortlist", []) for h in ("instagram.com", "facebook.com", "mtaess.gov.ma")),
       "serp keeps social and government hosts out of the shortlist")

    code, out = run("gsc", os.path.join(EX, "queries.csv"), "--topics", os.path.join(EX, "topics.json"),
                    "--pages", os.path.join(EX, "pages.csv"), "--out", tmp)
    ok(code == 0 and out.get("ok"), "gsc mode runs on the example")
    topics = {t["topic"]: t for t in out.get("topics", [])}
    ok("omra" in topics and topics["omra"]["queries"] == 5, "gsc matches Arabic and French Umrah queries to one topic")
    ok(any("omra" in g for g in out.get("authority_gaps", [])), "gsc reports the Umrah authority gap (many impressions past 30)")
    ok(any("agence omra agadir" in n for n in out.get("near_page1_top", [])), "gsc lists queries close to page 1")
    ok(out.get("cannibalisation_checks") == 1 and "prix-omra" in out.get("cannibalisation_top", [""])[0],
       "gsc flags one same-language cannibalisation pair, not the fr/ar siblings")

    code, out = run("gsc", os.path.join(EX, "pages.csv"), "--topics", os.path.join(EX, "topics.json"))
    ok(code == 2 and "missing column" in out.get("error", ""), "gsc names the missing column on a wrong file")
    bad = os.path.join(tmp, "bad.json")
    open(bad, "w").write("{bad")
    code, out = run("serp", bad)
    ok(code == 2 and "not valid JSON" in out.get("error", ""), "serp names the JSON problem")

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
