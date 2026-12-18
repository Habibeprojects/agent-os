#!/usr/bin/env python3
"""
Account audit: the numbers side of auditing OLD ads. Reads an all-time ad-level
export from Ads Manager and says where the money went, what worked, what was
wasted and what cannot be known from the file. It reads; it changes nothing.

  python3 account_audit.py --ads ads_alltime.csv --target-cpr 25 --brand "Brand X" \
      --breakdown placement=placement.csv --breakdown age=age.csv \
      --tags tags.csv --ledger-out audits/2026-11-22/ledger_proposed.jsonl \
      --out audits/2026-11-22/audit_numbers.md

--ads        ad-level export (CSV or JSON list). English or French headers. Wanted columns:
             campaign name, ad set name, ad name, delivery, objective, result indicator,
             amount spent, results, impressions, reach, frequency, link clicks, CTR (link),
             3-second video plays, ThruPlays, reporting starts, reporting ends.
             Only a name, amount spent and results are required; each missing column
             turns one check into UNKNOWN instead of a guess.
--target-cpr target cost per result (from unit_economics.py). Without it, ads are
             compared with the account's own average, and the report says so.
--breakdown  LABEL=FILE (repeatable): the same export with one breakdown applied
             (placement, age, gender, region, country, day, platform).
             LABEL=FILE:Column Header names the breakdown column when it is not found.
--primary-result  part of the result indicator that counts as the business result
             (for example "messaging" or "lead"). Default: the non-attention type with the most spend.
--tags       CSV the agent fills after opening the top ads: name,angle,language,format,hook
--ledger-out proposed ledger lines for tagged winners and losers. The owner approves
             them, then: ledger.py import --file <that file>

Thresholds (--waste-warn and the others) are defaults, not law: change them per account.
Needs: python3 (standard library only).
"""
import argparse
import csv
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decision_engine as de  # noqa: E402

EXTRA = {
    "campaign": ["campaign name", "nom de la campagne"],
    "adset": ["ad set name", "nom de l'ensemble de publicites"],
    "ad": ["ad name", "nom de la publicite"],
    "delivery": ["ad delivery", "delivery status", "delivery", "diffusion de la publicite", "diffusion"],
    "objective": ["objective", "objectif"],
    "result_type": ["result indicator", "indicateur de resultat", "result type", "type de resultat"],
    "reach": ["reach", "couverture"],
    "starts": ["reporting starts", "debut des rapports"],
    "ends": ["reporting ends", "fin des rapports"],
}
METRICS = ["spend", "results", "impressions", "link_clicks", "ctr_link", "frequency", "video_3s", "thruplays"]
DIMS = {"placement": ["placement", "emplacement"], "age": ["age", "tranche d'age"], "gender": ["gender", "genre", "sexe"],
        "region": ["region"], "country": ["country", "pays"], "day": ["day", "jour"],
        "platform": ["platform", "plateforme"], "segment": ["audience segments", "segments d'audience"]}
# result types that are attention, not business results (substring match on the export's result indicator)
SOFT_RESULTS = ["link_click", "landing_page_view", "post_engagement", "page_engagement", "video_view", "thruplay",
                "reach", "impressions", "like", "clics sur un lien", "interactions", "vues"]
# objectives that never optimise for a lead or a sale. Engagement is left out on purpose:
# WhatsApp and Messenger campaigns sit under it, so it is judged by its result type instead.
SOFT_OBJECTIVES = ["traffic", "trafic", "awareness", "notoriete", "video views", "vues de video", "reach", "couverture"]
BOOST_NAME = re.compile(r"^\s*(post\s*:|publication\s*:|instagram post|publication instagram|\[?\d{1,2}/\d{1,2}/\d{2,4}\]?\s+promot)|boost", re.I)


def read_table(path):
    p = Path(path)
    if not p.exists():
        sys.exit(f"error: {path} not found")
    if p.suffix.lower() == ".json":
        raw = json.loads(p.read_text(encoding="utf-8"))
    else:
        text = p.read_text(encoding="utf-8-sig")
        try:
            dialect = csv.Sniffer().sniff(text[:4000], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        raw = list(csv.DictReader(text.splitlines(), dialect=dialect))
    if not raw:
        sys.exit(f"error: no rows in {path}")
    return raw


def column_map(raw, wanted):
    headers = {de.norm(h): h for h in raw[0].keys() if h}
    out = {}
    for field, names in wanted.items():
        for n in names:
            n = de.norm(n)
            hit = next((orig for h, orig in headers.items() if h == n or h.startswith(n + " ")), None)
            if hit:
                out[field] = hit
                break
    return out


def load_ads(path):
    raw = read_table(path)
    wanted = dict(EXTRA)
    wanted.update({k: de.ALIASES[k] for k in METRICS})
    col = column_map(raw, wanted)
    name_field = next((f for f in ("ad", "adset", "campaign") if f in col), None)
    missing = [f for f in ("spend", "results") if f not in col] + ([] if name_field else ["a name column"])
    if missing:
        sys.exit(f"error: could not find {missing}. Columns seen: {list(raw[0])}")
    rows = []
    for r in raw:
        name = str(r.get(col[name_field], "")).strip()
        if not name or de.norm(name) in ("total", "totals", "results from"):
            continue
        row = {"name": name}
        for f in EXTRA:
            row[f] = str(r.get(col[f], "")).strip() if f in col else ""
        for f in METRICS:
            row[f] = de.num(r.get(col[f])) if f in col else None
        row["spend"] = row["spend"] or 0.0
        row["results"] = row["results"] or 0.0
        rows.append(row)
    return rows, col, name_field


def load_breakdown(spec):
    if "=" not in spec:
        sys.exit(f"error: --breakdown wants LABEL=FILE, got {spec!r}")
    label, rest = spec.split("=", 1)
    path, _, forced = rest.partition(":") if not re.match(r"^[A-Za-z]:[\\/]", rest) else (rest, "", "")
    raw = read_table(path)
    col = column_map(raw, {"spend": de.ALIASES["spend"], "results": de.ALIASES["results"]})
    if forced:
        if forced not in raw[0]:
            sys.exit(f"error: column {forced!r} not in {path}. Columns: {list(raw[0])}")
        dim = forced
    else:
        dim = column_map(raw, {"d": DIMS.get(label.lower(), []) + [label]}).get("d")
    if not dim or "spend" not in col:
        sys.exit(f"error: {path}: could not find the {label!r} column or amount spent. Columns: {list(raw[0])}. "
                 f"Use --breakdown {label}=FILE:\"Column Header\".")
    agg = defaultdict(lambda: [0.0, 0.0])
    for r in raw:
        v = str(r.get(dim, "")).strip() or "(blank)"
        if de.norm(v) in ("total", "totals"):
            continue
        agg[v][0] += de.num(r.get(col["spend"])) or 0.0
        agg[v][1] += (de.num(r.get(col["results"])) or 0.0) if "results" in col else 0.0
    return label, dict(agg)


def load_tags(path):
    if not path:
        return {}
    out = {}
    for r in read_table(path):
        k = {de.norm(a): (b or "").strip() for a, b in r.items() if a}
        if k.get("name"):
            out[k["name"]] = {f: k.get(f, "") for f in ("angle", "language", "format", "hook")}
    return out


def safe(s):
    return str(s).replace("|", "/")


def pct(a, b):
    return 0.0 if not b else 100.0 * a / b


def cpr(spend, n):
    return round(spend / n, 2) if n else None


def hindsight(row, T, J, min_results):
    s, n = row["spend"], row["results"]
    c = cpr(s, n)
    if n >= min_results and c is not None and c <= T:
        return "winner"
    if (n == 0 and s >= J) or (c is not None and c > 1.5 * T and s >= J):
        return "loser"
    return "inconclusive"


def audit(a):
    rows, col, name_field = load_ads(a.ads)
    tags = load_tags(a.tags)
    total_spend = sum(r["spend"] for r in rows)
    # which rows carry the business result (a lead, a chat, a sale) and which only bought attention
    primary = None
    if "result_type" in col:
        hard_spend = defaultdict(float)
        for r in rows:
            k = r["result_type"].lower()
            r["kind"] = "soft" if any(s in k for s in SOFT_RESULTS) else "hard"
            if r["kind"] == "hard":
                hard_spend[r["result_type"]] += r["spend"]
        if a.primary_result:
            primary = next((k for k in hard_spend if a.primary_result.lower() in k.lower()), None)
            if primary is None:
                sys.exit(f"error: --primary-result {a.primary_result!r} matches none of {sorted(hard_spend)}")
        elif hard_spend:
            primary = max(hard_spend, key=hard_spend.get)
        for r in rows:
            if r["kind"] == "hard" and r["result_type"] != primary:
                r["kind"] = "other"
    else:
        for r in rows:
            r["kind"] = "hard"
    core = [r for r in rows if r["kind"] == "hard"]
    core_spend = sum(r["spend"] for r in core)
    total_results = sum(r["results"] for r in core)
    blended = cpr(core_spend, total_results)
    own_target = a.target_cpr is not None
    T = a.target_cpr if own_target else blended
    missing, checks = [], []

    def check(code, title, status, evidence):
        checks.append({"code": code, "check": title, "status": status, "evidence": evidence})

    if not own_target:
        missing.append("Target cost per result (run unit_economics.py). Verdicts below compare ads with the "
                       "account's own average, which says nothing about profit.")
    if T is None:
        missing.append("No results anywhere in the file, so no cost per result can be computed.")
    J = (a.judge_multiple * T) if T else None

    for r in rows:
        r["cpr"] = cpr(r["spend"], r["results"])
        r["range"] = de.cpr_range(r["spend"], r["results"])
        r["verdict"] = ("attention only" if r["kind"] == "soft" else "other result type" if r["kind"] == "other"
                        else hindsight(r, T, J, a.min_results) if T else "unknown")
        if r["verdict"] in ("winner", "loser") and not own_target:
            r["verdict"] = "cheaper than average" if r["verdict"] == "winner" else "dearer than average"
        r["tag"] = tags.get(r["name"])

    # A1 tracking signal
    clicks = [r["link_clicks"] for r in core if r["link_clicks"] is not None]
    if not clicks:
        check("A1", "Tracking signal", "UNKNOWN", "No link-clicks column in the export.")
        missing.append("Link clicks column: needed to tell a tracking fault from a bad ad.")
    elif total_results == 0 and sum(clicks) > 0:
        check("A1", "Tracking signal", "FAIL", f"{sum(clicks):.0f} link clicks and 0 results in the whole file. "
              "Check the conversion event before judging any ad.")
    else:
        dead = [r for r in core if (r["link_clicks"] or 0) >= a.click_alarm and r["results"] == 0]
        check("A1", "Tracking signal", "WARN" if dead else "PASS",
              f"{len(dead)} ad(s) with {a.click_alarm}+ link clicks and 0 results" + (": " + "; ".join(safe(d["name"]) for d in dead[:5]) if dead else "."))

    # A2 result types, A3 objectives
    for code, field, label in (("A2", "result_type", "Result types"), ("A3", "objective", "Objectives")):
        if field not in col:
            check(code, label, "UNKNOWN", f"No '{EXTRA[field][0]}' column in the export.")
            missing.append(f"'{EXTRA[field][0]}' column: add it to the export to see what the money optimised for.")
            continue
        by = defaultdict(float)
        for r in rows:
            by[r[field] or "(blank)"] += r["spend"]
        words = SOFT_RESULTS if code == "A2" else SOFT_OBJECTIVES
        soft = sum(v for k, v in by.items() if any(s in de.norm(k) for s in words))
        mix = "; ".join(f"{k}: {pct(v, total_spend):.0f}% of spend" for k, v in sorted(by.items(), key=lambda kv: -kv[1]))
        share = pct(soft, total_spend)
        status = "FAIL" if share > a.soft_fail else "WARN" if (share > a.soft_warn or len(by) > 1 and code == "A2") else "PASS"
        note = (f" {share:.0f}% of spend bought clicks, views or engagement, not leads or sales." if share > 0 else "")
        if code == "A2" and len(by) > 1:
            note += (f" Several result types: verdicts below use '{primary}' only; the others are labelled, not judged."
                     if primary else " No business result type found: every row bought attention only.")
        if code == "A3" and any("engagement" in de.norm(k) or "interactions" in de.norm(k) for k in by):
            note += " Engagement holds both message campaigns and boosted posts: judge it by result type (A2)."
        check(code, label, status, mix + "." + note)

    # A4 waste, A5 over target, A7 thin tests
    if T:
        zero = [r for r in core if r["results"] == 0 and r["spend"] > 0]
        zero_spend = sum(r["spend"] for r in zero)
        w = pct(zero_spend, total_spend)
        check("A4", "Spend with zero results", "FAIL" if w > a.waste_fail else "WARN" if w > a.waste_warn else "PASS",
              f"{zero_spend:.0f} ({w:.0f}% of spend) across {len(zero)} ad(s); "
              f"{sum(1 for r in zero if r['spend'] >= J)} of them ran past the judging spend of {J:.0f}.")
        over = [r for r in core if r["cpr"] is not None and r["cpr"] > 1.5 * T and r["spend"] >= J]
        o = pct(sum(r["spend"] for r in over), total_spend)
        check("A5", "Spend far over target" if own_target else "Spend far over the account average (no target given, so not a verdict)",
              "INFO" if not own_target else "FAIL" if o > a.waste_fail else "WARN" if o > a.waste_warn else "PASS",
              f"{sum(r['spend'] for r in over):.0f} ({o:.0f}% of spend) on {len(over)} ad(s) above 1.5x "
              f"{'target' if own_target else 'the account average'} after the judging spend.")
        thin = [r for r in core if 0 < r["spend"] < J and r["results"] < a.min_results]
        t = pct(len(thin), len(core))
        check("A7", "Tests that never reached a verdict", "WARN" if t > a.thin_warn else "PASS",
              f"{len(thin)} of {len(core)} ads ({t:.0f}%) stopped under the judging spend of {J:.0f} with fewer than "
              f"{a.min_results} results; together {sum(r['spend'] for r in thin):.0f}. Many small unfinished tests teach nothing.")

    # A6 concentration
    by_spend = sorted(rows, key=lambda r: -r["spend"])
    run, n80 = 0.0, 0
    for r in by_spend:
        run += r["spend"]; n80 += 1
        if run >= 0.8 * total_spend:
            break
    top = by_spend[0]
    check("A6", "Concentration", "INFO",
          f"{n80} of {len(rows)} ads carry 80% of spend. Top ad: {pct(top['spend'], total_spend):.0f}% of spend, "
          f"{pct(top['results'], total_results) if top['kind'] == 'hard' else 0:.0f}% of business results.")

    # A8 fatigue
    if any(r["frequency"] is not None for r in rows):
        live = [r for r in rows if "delivery" not in col or de.norm(r["delivery"]).startswith(("active", "actif", "actives"))]
        tired = [r for r in live if (r["frequency"] or 0) > a.freq_cap]
        check("A8", "High frequency on ads still running", "INFO" if tired else "PASS",
              f"{len(tired)} running ad(s) above frequency {a.freq_cap:g}" + (": " + "; ".join(safe(x["name"]) for x in tired[:5]) if tired else "")
              + ". Frequency over a long range always climbs: read the last 7 days on screen before calling it fatigue.")
    else:
        check("A8", "High frequency", "UNKNOWN", "No frequency column.")
        missing.append("Frequency column.")

    # A9 naming
    good = [r for r in rows if len([p for p in r["name"].split(a.naming_sep) if p.strip()]) >= a.naming_parts]
    g = pct(len(good), len(rows))
    check("A9", "Naming convention", "PASS" if g >= 80 else "WARN",
          f"{g:.0f}% of ad names follow the naming convention ({a.naming_parts}+ parts with the separator). Unnamed ads cannot be "
          "grouped by angle, language or format without tagging them by hand.")

    # A10 creative mix, A11 boosted posts
    if tags:
        fmts = defaultdict(float)
        for r in rows:
            if r["tag"]:
                fmts[r["tag"]["format"] or "(blank)"] += r["spend"]
        tagged_spend = sum(fmts.values())
        check("A10", "Creative mix (tagged ads)", "WARN" if len(fmts) == 1 else "INFO",
              f"Tagged ads cover {pct(tagged_spend, total_spend):.0f}% of spend. By format: "
              + "; ".join(f"{k} {pct(v, tagged_spend):.0f}%" for k, v in sorted(fmts.items(), key=lambda kv: -kv[1]))
              + (". One format only: nothing was learned about the others." if len(fmts) == 1 else "."))
    else:
        check("A10", "Creative mix", "UNKNOWN", "No tags file. Open the top ads by spend and fill tags.csv.")
        missing.append("tags.csv (angle, language, format, hook for the top ads by spend).")
    boosted = [r for r in rows if BOOST_NAME.search(r["campaign"] or "") or BOOST_NAME.search(r["name"])]
    b = pct(sum(r["spend"] for r in boosted), total_spend)
    check("A11", "Boosted posts (guessed from names)", "WARN" if b > a.soft_warn else "PASS" if not boosted else "INFO",
          f"{len(boosted)} row(s), {b:.0f}% of spend, have names that look like the Boost button. Confirm on screen.")

    if not a.breakdown:
        missing.append("Breakdown exports (placement, age, region, day): none given.")
    missing.append("Delivered orders, confirmed leads or closed deals per ad: Meta's results are not money.")
    missing.append("Tracking, account quality and settings: checked on screen, not in this file.")

    breakdowns = [load_breakdown(s) for s in a.breakdown]
    return {"rows": rows, "checks": checks, "missing": missing, "breakdowns": breakdowns, "T": T, "J": J,
            "own_target": own_target, "total_spend": total_spend, "total_results": total_results,
            "core_spend": core_spend, "primary": primary,
            "blended": blended, "name_field": name_field, "tags": tags}


def table(head, lines):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in l) + " |" for l in lines]


def fmt_row(r):
    rng = r["range"]
    return [r["name"].replace("|", "/"), (r["campaign"] or "-").replace("|", "/")[:40], f"{r['spend']:.0f}", f"{r['results']:g}",
            r["cpr"] if r["cpr"] is not None else "n/a",
            "n/a" if not rng else f"{rng[0]} to {rng[1] if rng[1] else 'much higher'}", r["verdict"]]


def render(res, a):
    rows, T = res["rows"], res["T"]
    dates = sorted({r["starts"] for r in rows if r["starts"]}), sorted({r["ends"] for r in rows if r["ends"]})
    span = f"{dates[0][0]} to {dates[1][-1]}" if dates[0] and dates[1] else "date range not in the file"
    L = [f"# Account audit, numbers: {a.brand or 'ad account'}",
         f"*Made {a.date} from `{Path(a.ads).name}` ({len(rows)} rows at {res['name_field']} level, {span}). "
         "Read-only: nothing in the account was changed.*", "",
         "## Totals",
         f"- Total spend **{res['total_spend']:.0f}**. Of that, **{res['core_spend']:.0f}** bought the business result"
         + (f" ({res['primary']})" if res["primary"] else "") + f": **{res['total_results']:g}** results, blended cost per result "
         f"**{res['blended'] if res['blended'] is not None else 'n/a'}**.",
         (f"- Target cost per result: **{T:g}** (given). Judging spend: {res['J']:.0f}." if res["own_target"] else
          f"- No target given. Ads are compared with the account average ({T if T else 'n/a'}); this is not a profit test."), "",
         "## Checks", ""]
    L += table(["#", "Check", "Status", "Evidence"], [[c["code"], c["check"], c["status"], safe(c["evidence"])] for c in sorted(res["checks"], key=lambda c: int(c["code"][1:]))])
    head = ["Ad", "Campaign", "Spend", "Results", "Cost/result", "Plausible range", "In hindsight"]
    L += ["", f"## Top {a.top} ads by spend", ""] + table(head, [fmt_row(r) for r in sorted(rows, key=lambda r: -r["spend"])[:a.top]])
    winners = sorted([r for r in rows if r["verdict"] in ("winner", "cheaper than average")], key=lambda r: r["cpr"])
    L += ["", "## What worked", ""]
    L += table(head, [fmt_row(r) for r in winners[:a.top]]) if winners else [f"No ad reached {a.min_results}+ results at or under the reference cost."]
    losers = sorted([r for r in rows if r["verdict"] in ("loser", "dearer than average")], key=lambda r: -r["spend"])
    L += ["", "## Where money was lost", ""]
    L += table(head, [fmt_row(r) for r in losers[:a.top]]) if losers else ["No ad ran past the judging spend with zero results or far over the reference cost."]

    camp = defaultdict(lambda: [0.0, 0.0, 0])
    for r in rows:
        c = camp[r["campaign"] or "(no campaign column)"]
        c[0] += r["spend"]; c[1] += r["results"]; c[2] += 1
    L += ["", "## By campaign", ""] + table(["Campaign", "Ads", "Spend", "Results", "Cost/result"],
        [[k.replace("|", "/"), v[2], f"{v[0]:.0f}", f"{v[1]:g}", cpr(v[0], v[1]) or "n/a"] for k, v in sorted(camp.items(), key=lambda kv: -kv[1][0])])

    for label, agg in res["breakdowns"]:
        ts, tr = sum(v[0] for v in agg.values()), sum(v[1] for v in agg.values())
        lines = []
        for k, v in sorted(agg.items(), key=lambda kv: -kv[1][0]):
            gap = pct(v[0], ts) - pct(v[1], tr)
            flag = "spends more than it returns" if gap >= a.gap_points and res["J"] and v[0] >= res["J"] else ""
            lines.append([k, f"{v[0]:.0f}", f"{pct(v[0], ts):.0f}%", f"{v[1]:g}", f"{pct(v[1], tr):.0f}%", cpr(v[0], v[1]) or "n/a", flag])
        L += ["", f"## Breakdown: {label}", ""] + table([label, "Spend", "Spend share", "Results", "Result share", "Cost/result", "Flag"], lines)

    if res["tags"]:
        for dim in ("angle", "language", "format"):
            g = defaultdict(lambda: [0, 0.0, 0.0, 0])
            for r in rows:
                if r["tag"]:
                    x = g[r["tag"][dim] or "(blank)"]
                    x[0] += 1; x[1] += r["spend"]; x[2] += r["results"]; x[3] += r["verdict"] in ("winner", "cheaper than average")
            L += ["", f"## Tagged ads by {dim}", ""] + table([dim, "Ads", "Spend", "Results", "Cost/result", "Winners", "Note"],
                [[k, v[0], f"{v[1]:.0f}", f"{v[2]:g}", cpr(v[1], v[2]) or "n/a", v[3], "too few ads to trust" if v[0] < 3 else ""]
                 for k, v in sorted(g.items(), key=lambda kv: -kv[1][1])])

    L += ["", "## Missing data", ""] + [f"- {m}" for m in res["missing"]]
    untagged = [r for r in rows if r["verdict"] in ("winner", "loser") and not r["tag"]]
    if untagged:
        L += ["", "## Needs tags before it can enter the ledger", ""] + [f"- {r['name']} ({r['verdict']}, spend {r['spend']:.0f})" for r in untagged[:30]]
    return "\n".join(L) + "\n"


def ledger_lines(res, a):
    out = []
    for r in res["rows"]:
        if r["verdict"] in ("winner", "loser") and r["tag"]:
            e = {"date": a.date, "brand": a.brand, "industry": a.industry, "angle": r["tag"]["angle"],
                 "format": r["tag"]["format"], "language": r["tag"]["language"], "hook": r["tag"]["hook"],
                 "spend": round(r["spend"], 2), "results": r["results"], "cpr": r["cpr"],
                 "target_cpr": a.target_cpr, "verdict": r["verdict"], "run_id": f"audit-{a.date}",
                 "note": f"hindsight verdict from the account audit; ad '{r['name']}'; delivered orders not known"}
            out.append({k: v for k, v in e.items() if v not in (None, "")})
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ads", required=True)
    p.add_argument("--target-cpr", type=float)
    p.add_argument("--breakdown", action="append", default=[])
    p.add_argument("--primary-result")
    p.add_argument("--tags")
    p.add_argument("--brand", default="")
    p.add_argument("--industry", default="")
    p.add_argument("--ledger-out")
    p.add_argument("--out")
    p.add_argument("--json", action="store_true")
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--judge-multiple", type=float, default=3.0)
    p.add_argument("--min-results", type=int, default=5)
    p.add_argument("--freq-cap", type=float, default=2.5)
    p.add_argument("--click-alarm", type=int, default=100, help="link clicks with 0 results that point at tracking")
    p.add_argument("--waste-warn", type=float, default=10.0, help="%% of spend")
    p.add_argument("--waste-fail", type=float, default=25.0, help="%% of spend")
    p.add_argument("--soft-warn", type=float, default=10.0, help="%% of spend on clicks, views or engagement")
    p.add_argument("--soft-fail", type=float, default=30.0)
    p.add_argument("--thin-warn", type=float, default=50.0, help="%% of ads that never reached a verdict")
    p.add_argument("--gap-points", type=float, default=10.0, help="spend share minus result share, in points")
    p.add_argument("--naming-sep", default="|")
    p.add_argument("--naming-parts", type=int, default=4)
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    res = audit(a)
    if a.ledger_out and not res["own_target"]:
        print("no ledger lines written: without --target-cpr a 'winner' only means cheaper than this account's "
              "average, which is not a verdict. Run unit_economics.py first.", file=sys.stderr)
        a.ledger_out = None
    if a.ledger_out:
        if not a.brand:
            sys.exit("error: --ledger-out needs --brand")
        lines = ledger_lines(res, a)
        Path(a.ledger_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.ledger_out).write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in lines), encoding="utf-8")
        print(f"{len(lines)} proposed ledger line(s) written to {a.ledger_out} (not imported; the owner approves first)")
    if a.json:
        slim = {k: res[k] for k in ("checks", "missing", "total_spend", "total_results", "blended", "T", "J", "own_target")}
        slim["ads"] = [{k: r[k] for k in ("name", "campaign", "spend", "results", "cpr", "range", "verdict")} for r in res["rows"]]
        print(json.dumps(slim, indent=2, ensure_ascii=False))
        return
    md = render(res, a)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        print(f"audit numbers written to {a.out}")
    else:
        print(md)


if __name__ == "__main__":
    main()
