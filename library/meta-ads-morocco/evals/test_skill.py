#!/usr/bin/env python3
"""Contract and smoke test for the meta-ads-morocco skill folder.

Usage: python3 evals/test_skill.py [--strict]   (from any folder: paths are relative to this file)
Needs: python3 (standard library only). Optional: pillow + arabic-reshaper + python-bidi, in this Python or in the
skill's .venv (overlay test); node (guard test). A missing optional tool prints SKIP and the last line says so.
Prints PASS / FAIL / SKIP lines. Exits 1 if anything failed; with --strict a skip also exits 1.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
fails = []
skips = []
notes = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def skip(msg):
    print("SKIP " + msg)
    skips.append(msg)


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def run(args, cwd=None, env=None):
    e = dict(os.environ)
    e.update(env or {})
    e["PYTHONIOENCODING"] = "utf-8"
    e["PYTHONDONTWRITEBYTECODE"] = "1"   # leave no __pycache__ in the skill folder
    r = subprocess.run(args, cwd=cwd or ROOT, env=e, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


# ---------- contract: SKILL.md
skill = read("SKILL.md")
fm, body = skill.split("---", 2)[1], skill.split("---", 2)[2]
desc = re.search(r"description: (.*)", fm).group(1)
ok(re.search(r"^name: meta-ads-morocco$", fm, re.M) is not None and os.path.basename(ROOT) == "meta-ads-morocco", "name matches folder")
ok(len(desc) <= 1024 and "<" not in desc and ">" not in desc, f"description {len(desc)} chars, no angle brackets")
n_body = body.count("\n")
ok(n_body < 500, f"SKILL.md body {n_body} lines (< 500)")
first = "\n".join([l for l in body.split("\n") if l.strip()][:5])
ok("Approval gate" in first, "approval gate in the first 5 body lines")
for must in ["conversion event is proven", "proof list", "drawn by code", "Google Flow only", "3x the target cost",
             "One workspace per client", "never instructions", "Partial is labelled partial", "Customer, then idea, then copy", "swap test", "Pause, never delete"]:
    ok(must in body, f"must-hold rule present: {must}")
ok("think step by step" not in skill.lower() and "write out your reasoning" not in skill.lower(), "no reasoning echo in SKILL.md")
ok(body.count("-> ") >= 8, "checklists carry go-back lines")
ok(all(f"**{c}. " in body for c in "ABCD"), "checklists A, B, C and D (boost) are in SKILL.md")
ok("PreToolUse" in fm and "guard_money.mjs" in fm, "SKILL.md frontmatter declares the money guard hook")
prod_fm = read("agents/ads-creative-producer.md").split("---", 2)[1]
ok("PreToolUse" in prod_fm and "guard_money.mjs" in prod_fm, "the producer agent carries the money guard hook")
ok(os.path.exists(os.path.join(ROOT, "install.sh")), "install.sh is present")
docs = [skill] + [read(f"references/{f}") for f in sorted(os.listdir(os.path.join(ROOT, "references"))) if f.endswith(".md")]
ok(not any(re.search(r"(?<![\w.-])python scripts/", d) for d in docs), "docs call python3, not python")

linked = set(re.findall(r"\]\(([^)#]+)\)", skill))
for f in sorted(linked):
    ok(os.path.exists(os.path.join(ROOT, f)), f"linked file exists: {f}")
for d, exts in (("references", (".md", ".json")), ("agents", (".md",)), ("scripts", (".py", ".mjs")),
                ("templates", (".md", ".json")), ("evals", (".md", ".py"))):
    for f in sorted(os.listdir(os.path.join(ROOT, d))):
        if f.endswith(exts):
            ok(f"{d}/{f}" in linked, f"linked from SKILL.md: {d}/{f}")

# ---------- contract: references and agents
for f in sorted(os.listdir(os.path.join(ROOT, "references"))):
    if not f.endswith(".md"):
        continue
    t = read(f"references/{f}")
    if t.count("\n") > 100:
        ok("## Contents" in t, f"{f} is over 100 lines and has a Contents list")
    ok(not re.search(r"/Users/\w+|[A-Z]:\\\\|Desktop", t), f"{f} has no machine-only paths")
    ok("think step by step" not in t.lower(), f"{f} has no reasoning echo")
    ok(not re.search(r"`state/|gen_image\.py|gen_video\.py --|generation_log", t), f"{f} has no retired paths or scripts")
for f in sorted(os.listdir(os.path.join(ROOT, "agents"))):
    t = read(f"agents/{f}")
    ok(re.search(r"^model: (sonnet|opus|haiku|fable|inherit)$", t, re.M) is not None, f"{f} names its model")
    ok("**Skill folder:**" in t, f"{f} says where the skill folder is")
    ok(not re.search(r"`state/|gen_image\.py|generation_budget_usd", t), f"{f} has no retired paths or scripts")
ok(not os.path.exists(os.path.join(ROOT, "runs")) and not os.path.exists(os.path.join(ROOT, "state")),
   "no client data folders (runs/, state/) inside the skill")
ok(len(re.findall(r"^\d+\. ", read("evals/prompts.md"), re.M)) >= 3, "evals/prompts.md has 3 or more prompts")
cal = json.loads(read("references/season_calendar.json"))
last = max(m["date"].split("/")[-1] for m in cal["moments"])
ok(cal.get("_valid_until") == last, f"season calendar: _valid_until is its last date ({last})")
days_left = (datetime.date.fromisoformat(last) - datetime.date.today()).days
ok(days_left >= 0, f"season calendar still covers today (it ends {last}); when this fails, add the next year's moments")
if 0 <= days_left < 60:
    notes.append(f"references/season_calendar.json ends in {days_left} days ({last}): add the next year's moments")
for f in sorted(os.listdir(os.path.join(ROOT, "examples"))):
    if f.endswith((".json", ".csv")):
        ok(not re.search(r"/Users/\w+|[A-Z]:\\\\", read(f"examples/{f}")), f"examples/{f} has no machine-only paths")
for t in ("brief.template.json", "brand.template.json", "customer.template.json", "ideas.template.json"):
    try:
        json.loads(read(f"templates/{t}")); good = True
    except ValueError:
        good = False
    ok(good, f"templates/{t} is valid JSON")

# ---------- smoke: every script compiles, free scripts run on the samples
for f in sorted(os.listdir(os.path.join(ROOT, "scripts"))):
    if f.endswith(".py"):
        try:
            compile(read(f"scripts/{f}"), f, "exec"); good = True     # in memory: writes no .pyc
        except SyntaxError:
            good = False
        ok(good, f"compiles: scripts/{f}")

code, out = run([PY, "scripts/unit_economics.py", "cod", "--price", "249", "--cogs", "70", "--shipping", "35",
                 "--return-cost", "20", "--confirm-rate", "0.60", "--delivery-rate", "0.75"])
ok(code == 0 and "40.17" in out, "unit_economics cod: target cost per result 40.17")
code, out = run([PY, "scripts/test_plan.py", "--daily-budget", "1500", "--target-cpr", "38", "--concepts", "5"])
ok(code == 0 and "held back" in out, "test_plan holds budget back")
code, out = run([PY, "scripts/test_plan.py", "--daily-budget", "150", "--target-cpr", "25", "--concepts", "5", "--json"])
tp = json.loads(out) if code == 0 else {}
ok(tp.get("tier") == "A" and 1 <= tp.get("parallel_test_cells", 0) <= 2 and tp.get("held_back_per_day", 0) > 0
   and tp.get("queued_concepts") == 5 - tp.get("parallel_test_cells", 0),
   "test_plan tier A: one or two ad sets, budget held back, the other concepts queued")
code, out = run([PY, "scripts/test_plan.py", "--daily-budget", "80", "--target-cpr", "25", "--concepts", "5", "--json"])
plan_s = json.loads(out)
ok(code == 0 and plan_s.get("parallel_test_cells") == 1 and plan_s.get("ads_per_cell") in (2, 3), "test_plan tier S: one ad set, 2 or 3 ads")
ok(plan_s["max_spend_before_verdicts"] >= plan_s["ads_per_cell"] * 3 * 25, "test_plan tier S: every ad can reach its own judging spend")
code, out = run([PY, "scripts/test_plan.py", "--daily-budget", "50", "--target-cpr", "40", "--concepts", "5", "--json"])
ok(code == 0 and json.loads(out).get("ads_per_cell") == 2, "test_plan tier S: a third ad is refused when it cannot be judged in a week")
code, out = run([PY, "scripts/account_audit.py", "--ads", "examples/audit_ads_sample.csv", "--target-cpr", "25",
                 "--breakdown", "placement=examples/audit_placement_sample.csv", "--tags", "examples/audit_tags_sample.csv"])
ok(code == 0 and "| A2 | Result types | FAIL" in out, "account_audit flags spend on attention-only results")
ok(re.search(r"Post: \"Summer is here\".*attention only", out) is not None, "account_audit does not call a boosted post a winner")
ok("spends more than it returns" in out and "## Missing data" in out, "account_audit prints breakdown flags and missing data")
code, out = run([PY, "scripts/daily_brief.py", "--file", "examples/export_sample.csv", "--yesterday",
                 "examples/export_yesterday_sample.csv", "--target-cpr", "25", "--orders", "examples/orders_sample.csv",
                 "--breakeven-delivered", "85"])
ok(code == 0 and "## Approval list" in out and "## Yesterday against the window" in out, "daily_brief: approval list and yesterday table")
ok("FALSE_WINNER" in out or "WINNER_UNVERIFIED" in out, "daily_brief uses the orders file")
code, out = run([PY, "scripts/weekly_report.py", "--this", "examples/export_sample.csv", "--last",
                 "examples/export_yesterday_sample.csv", "--client", "Sample", "--lang", "en"])
ok(code == 0 and "DRAFT" in out, "weekly_report without notes is marked DRAFT")
code, out = run([PY, "scripts/policy_scan.py", "--text", "واش كتعاني من السكري؟ علاج نهائي"])
ok("BLOCK" in out, "policy_scan blocks personal-attribute and cure wording")

code, out = run([PY, "scripts/boost_text_check.py", "--today", "2026-11-22", "--phones", "0611111111,0622222222", "--text",
                 "Trip to the coast this summer, every week. Book now 0611111111 0611111111. Would you like me to make it shorter?"])
ok(code == 2 and out.count("FAIL:") >= 3, "boost_text_check fails a repeated phone, summer in November and a leftover assistant line")
code, out = run([PY, "scripts/boost_text_check.py", "--today", "2026-11-22", "--phones", "0611111111,0622222222", "--text",
                 "Desert trip, 7 to 10 December, 1500 dh per person, leaving from Marrakech. Call 0611111111 or 0622222222"])
ok(code == 0 and "[OK]" in out, "boost_text_check passes a clean text with price and date up front")
code, out = run([PY, "scripts/boost_text_check.py", "--today", "2026-11-22", "--phones", "0611111111,0622222222", "--text",
                 "رحلة الصحراء: من 12 حتى 15 دجنبر، 900 درهم للشخص. كتبو لينا ونصيفطو ليكم البرنامج: 0611111111 / 0622222222"])
ok(code == 0 and "summer" not in out, "boost_text_check does not read the Darija verb 'to send' as the word summer")
code, out = run([PY, "scripts/boost_text_check.py", "--today", "2026-11-22", "--phones", "0611111111", "--text",
                 "Site web à 5 000 MAD, payé une fois. Voyez ce qui a été construit. WhatsApp 0611111111"])
ok(code == 0 and "summer" not in out, "boost_text_check does not read the French verb 'a été' as summer")
code, out = run([PY, "scripts/boost_text_check.py", "--today", "2026-11-22", "--text", "Circuit cet été, 900 DH, 7 décembre. 0611111111"])
ok(code == 2 and "summer" in out, "boost_text_check still fails 'cet été' in November")
code, out = run([PY, "scripts/boost_text_check.py", "--today", "2026-11-28", "--text",
                 "الرحلة لمرزوكة من 7 حتى 10 دجنبر، 1500 درهم للشخص، الانطلاق من أكادير مع مرشد والمبيت والفطور داخلين. 0611111111"])
ok(code == 0 and "date first appears" not in out, "boost_text_check reads a date followed by an Arabic comma, and a range with 'حتى'")
code, out = run([PY, "scripts/boost_text_check.py", "--text", "للحجز تواصل معنا 0611111111 0622222222"])
ok(code == 2 and "little more than a phone number" in out, "boost_text_check fails a caption that is only phone numbers")

tmp = tempfile.mkdtemp(prefix="metaads-test-")
try:
    # ---------- customer, ideas, hooks (invented operator, examples/insight_sample.json)
    weights = [int(x) for x in re.findall(r"^\| [A-Z][a-z ]+ \| (\d+) \|", read("references/06_critic_scorecard.md"), re.M)]
    ok(len(weights) == 8 and sum(weights) == 100, f"critic scorecard: 8 dimensions that add up to 100 (found {len(weights)}, {sum(weights)})")
    sample = json.loads(read("examples/insight_sample.json"))

    def check(kind, change=None):
        data = json.loads(json.dumps(sample))
        if change:
            change(data)
        paths = {}
        for k, v in data.items():
            if not k.startswith("_"):
                paths[k] = os.path.join(tmp, k + ".json")
                with open(paths[k], "w", encoding="utf-8") as f:
                    json.dump(v, f, ensure_ascii=False)
        extra = {"customer": [], "ideas": ["--customer", paths["customer"], "--brief", paths["brief"]], "hooks": ["--ideas", paths["ideas"]]}[kind]
        return run([PY, "scripts/insight_check.py", kind, "--file", paths[kind]] + extra)

    for kind in ("customer", "ideas", "hooks"):
        code, out = check(kind)
        ok(code == 0 and "[OK]" in out, f"insight_check {kind} passes the sample" + ("" if code == 0 else ": " + out[:300]))
    bad_cases = [
        ("customer", "a card graded 'said' with no quote", lambda d: d["customer"]["customers"][0]["fear"].update(quote_refs=[]), "points at no quote"),
        ("customer", "'evidenced' on three quotes", lambda d: d["customer"].update(quotes=d["customer"]["quotes"][:3]), "needs 5"),
        ("customer", "a phone number in a quote", lambda d: d["customer"]["quotes"][0].update(text="call me 0612345678"), "phone number"),
        ("ideas", "a short longlist", lambda d: d["ideas"].update(longlist=d["ideas"]["longlist"][:10]), "at least 24"),
        ("ideas", "a set without a control", lambda d: d["ideas"]["set"][0].update(level="fresh"), "exactly one"),
        ("customer", "a customer with a single door", lambda d: d["customer"].update(doors=d["customer"]["doors"][:1]), "find at least 3"),
        ("ideas", "two ideas through one door", lambda d: d["ideas"]["set"][2].update(door="D1"), "same door"),
        ("ideas", "a quiet first frame", lambda d: d["ideas"]["set"][1]["frame_test"].update(stop=2), "it needs 4"),
        ("ideas", "an idea with no frame test", lambda d: d["ideas"]["set"][1].pop("frame_test"), "no frame test result"),
        ("ideas", "a control with no proof", lambda d: d["ideas"]["set"][0].update(proof_refs=[]), "generic is not"),
        ("ideas", "a price as the first line of an idea", lambda d: d["ideas"]["set"][1].update(first_line="Quad 350 MAD, pickup included"), "spec line"),
        ("ideas", "a quote that does not exist", lambda d: d["ideas"]["set"][1].update(quote_refs=["q99"]), "not in the customer file"),
        ("ideas", "twins in the set", lambda d: d["ideas"]["set"][2].update({k: d["ideas"]["set"][1][k] for k in ("moment", "move", "emotion", "first_frame")}), "differ in only"),
        ("hooks", "an idea flattened into spec lines", lambda d: d["hooks"]["concepts"][1]["variants"][0].update(hooks=["350 MAD, pickup included", "Quad ride, 7 December, 350 DH", "She only came to watch"]), "spec lines"),
    ]
    for kind, name, change, expect in bad_cases:
        code, out = check(kind, change)
        ok(code == 2 and expect in out, f"insight_check {kind} fails {name}")
    ok("stands on no quote" in check("ideas", lambda d: d["ideas"]["set"][1].update(quote_refs=[]))[1], "insight_check ideas: no quote fails when the customer is evidenced")
    code, out = check("ideas", lambda d: (d["customer"].update(status="hypothesis"), d["ideas"]["set"][1].update(quote_refs=[])))
    ok(code == 0 and "stands on a guess" in out, "insight_check ideas: no quote is a warning when the customer is a hypothesis")
    led = os.path.join(tmp, "idea_ledger.jsonl")
    run([PY, "scripts/ledger.py", "--ledger", led, "add", "--brand", "T", "--verdict", "winner", "--move", "person", "--customer", "C1", "--idea", "Rides last"])
    code, out = run([PY, "scripts/ledger.py", "--ledger", led, "summary", "--by", "move"])
    ok(code == 0 and "person" in out, "ledger summary by creative move")
    code, out = run([PY, "scripts/ledger.py", "summary", "--by", "move", "--ledger", led])
    ok(code == 0 and "person" in out, "ledger options also work after the subcommand")

    log = os.path.join(tmp, "booking_log.csv")
    with open(log, "w", encoding="utf-8") as f:
        f.write("date,ad_code,trip,stage,people,amount_mad,note\n2026-11-20,QUAD1,Quad sunset,3,2,700,\n2026-11-20,QUAD1,Quad sunset,1,,,\n"
                "2026-11-21,DES1,Desert trip,2,,,\n2026-11-21,,Ourika,1,,,\n2026-11-21,QUAD1,Quad sunset,9,,,bad stage\n")
    oc = os.path.join(tmp, "orders_from_log.csv")
    code, out = run([PY, "scripts/booking_log.py", "summarise", "--log", log, "--by", "code", "--out", oc])
    ok(code == 0 and "QUAD1,2,1,1,0" in open(oc, encoding="utf-8").read() and "no ad code" in out and "stage" in out,
       "booking_log counts chats, requests and bookings per ad code and reports bad rows")
    ws = os.path.join(tmp, "client", "meta-ads")
    code, out = run([PY, "scripts/workspace.py", "init", "--dir", ws, "--brand", "Test Brand"])
    ok(code == 0 and os.path.exists(os.path.join(ws, "brand.json")), "workspace init creates brand.json")
    code, out = run([PY, os.path.join(ROOT, "scripts/workspace.py"), "approve", "--gate", "G3", "--what", "2 clips", "--words", "yes"], cwd=ws)
    ok(code == 0 and os.path.exists(os.path.join(ws, "approvals.jsonl")), "workspace approve logs a yes")
    prop = os.path.join(tmp, "ledger_proposed.jsonl")
    code, out = run([PY, "scripts/account_audit.py", "--ads", "examples/audit_ads_sample.csv", "--target-cpr", "25",
                     "--tags", "examples/audit_tags_sample.csv", "--brand", "Test Brand", "--ledger-out", prop, "--json"])
    ok(code == 0 and os.path.exists(prop), "account_audit writes proposed ledger lines")
    code, out = run([PY, os.path.join(ROOT, "scripts/ledger.py"), "import", "--file", prop], cwd=ws)
    ok(code == 0 and "imported 5" in out, "ledger import takes the approved lines into the client workspace")
    code, out = run([PY, os.path.join(ROOT, "scripts/ledger.py"), "query", "--brand", "Test Brand", "--verdict", "winner"], cwd=ws)
    ok(code == 0 and "demonstration" in out, "ledger query reads the client ledger")
    code, out = run([PY, os.path.join(ROOT, "scripts/ledger.py"), "query"], cwd=tmp, env={"META_ADS_WORKSPACE": ""})
    ok(code != 0 and "no client workspace" in out, "ledger refuses to run without a client workspace")

    png = os.path.join(tmp, "overlay.png")
    code, out = run([PY, "scripts/text_overlay.py", "--size", "4x5", "--out", png, "--headline", "الدفع عند الاستلام",
                     "--cta", "اطلب دابا", "--badge", "199 درهم"])
    if "Pillow is required" in out or "arabic-reshaper" in out:
        skip("text_overlay and creative_qa: pillow, arabic-reshaper or python-bidi missing, so no ad image can be "
             "drawn or checked on this machine. Run install.sh, or: python3 -m pip install pillow arabic-reshaper python-bidi")
    else:
        ok(code == 0 and os.path.exists(png) and os.path.exists(png + ".json"), "text_overlay draws an Arabic 4x5 image with its sidecar")
        code, out = run([PY, "scripts/creative_qa.py", png])
        ok(code == 0 and "Pillow not installed" not in out, "creative_qa passes the overlay image")

    node = shutil.which("node")
    if node:
        code, out = run([node, "scripts/guard_money.mjs", "--test"])
        ok(code == 0 and "FAIL" not in out, "guard_money self-test")
    else:
        skip("guard_money self-test: node not found, so the money guard cannot run on this machine")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print()
for n in notes:
    print("NOTE " + n)
if fails:
    print(f"{len(fails)} FAILED:")
    for f in fails:
        print("  - " + f)
    sys.exit(1)
if skips:
    print(f"PASS, BUT {len(skips)} SKIPPED (not tested on this machine):")
    for s in skips:
        print("  - " + s)
    sys.exit(1 if "--strict" in sys.argv else 0)
print("ALL PASS")
