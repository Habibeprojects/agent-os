#!/usr/bin/env python3
"""
Keep / kill / scale PROPOSALS from an Ads Manager export. Never acts by itself:
every row comes back with requires_approval = true.

Why it differs from a flat "kill at 1x CPA" rule
  * An ad is judged only after it has spent a multiple of the target cost per
    result (default 3x; the course rule of thumb is 3-5x) and run 2 full days.
    Results are often attributed late, so early kills throw away winners.
  * An early kill is proposed only when there are zero results AND the click
    signals are also weak, and it is marked medium confidence.
  * With few results the cost per result is a wide range, not a number. The
    range is printed so a 2-result "winner" is not scaled by accident.
  * Established ad sets (long history) get a budget cut and a watch, not a kill.
  * Winners are never moved or duplicated ("graduated"). They stay where they are
    and are scaled in place: one larger step (default +50%) after 5-7 good days,
    then hands off for 3-5 days. The course rejects small daily +20% nudges.
  * COD overlay: with an orders file, verdicts use cost per DELIVERED order.
  * If the whole account has clicks but no results, it says "check tracking"
    instead of killing everything.

Input
  --file export.csv   Ads Manager export (English or French headers), or a JSON list.
  --orders orders.csv optional: name,leads,confirmed,shipped,delivered  (name = same ad/ad set name)
  --map spend="Montant dépensé (MAD)",results="Résultats"   override header detection

  python3 decision_engine.py --file export.csv --target-cpr 25
  python3 decision_engine.py --file export.csv --target-cpr 25 --orders orders.csv --breakeven-delivered 85 --json
"""
import argparse
import csv
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

ALIASES = {
    "name": ["ad name", "nom de la publicite", "ad set name", "nom de l'ensemble de publicites",
             "campaign name", "nom de la campagne", "name", "nom"],
    "spend": ["amount spent", "montant depense", "spend", "depenses", "cost"],
    "results": ["results", "resultats", "purchases", "achats", "leads", "prospects",
                "messaging conversations started", "conversations par message demarrees"],
    "impressions": ["impressions"],
    "link_clicks": ["link clicks", "clics sur un lien", "outbound clicks", "clics sortants"],
    "ctr_link": ["ctr (link click-through rate)", "ctr (taux de clics sur le lien)",
                 "outbound ctr", "unique outbound ctr", "ctr sortant", "ctr_link"],
    "frequency": ["frequency", "repetition", "frequence"],
    "video_3s": ["3-second video plays", "lectures de video de 3 secondes", "video_3s"],
    "thruplays": ["thruplays", "thruplay"],
    "days_running": ["days_running", "days running", "jours"],
    "budget": ["ad set budget", "budget de l'ensemble de publicites", "campaign budget",
               "budget de la campagne", "budget", "daily budget"],
    "hours_since_edit": ["hours_since_edit"],
    "lifetime_results": ["lifetime_results"],
    "prior_ctr_link": ["prior_ctr_link"],
    "phase": ["phase"],
}


def norm(s):
    s = str(s).replace("\u2019", "'").replace("\u2018", "'")   # French exports use curly apostrophes
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()
    s = re.sub(r"\((mad|usd|eur|dh|\$|€)\)", "", s)
    return re.sub(r"\s+", " ", s).strip()


def num(v):
    """Parse '1 234,56', '1,234.56', '12.5%', '' -> float or None."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "").replace("\xa0", "").replace(" ", "").replace("%", "")
    s = re.sub(r"[^\d,.\-]", "", s)
    if s in ("", "-", ".", ","):
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if re.search(r",\d{1,2}$", s) else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def load_rows(path, overrides):
    p = Path(path)
    if not p.exists():
        sys.exit(f"error: {path} not found")
    if p.suffix.lower() == ".json":
        raw = json.loads(p.read_text(encoding="utf-8"))
    else:
        text = p.read_text(encoding="utf-8-sig")
        dialect = csv.Sniffer().sniff(text[:4000], delimiters=",;\t") if text.strip() else csv.excel
        raw = list(csv.DictReader(text.splitlines(), dialect=dialect))
    if not raw:
        sys.exit("error: no rows in input")
    headers = {norm(h): h for h in raw[0].keys()}
    colmap = {}
    for field, names in ALIASES.items():
        if field in overrides:
            if overrides[field] not in raw[0]:
                sys.exit(f"error: --map {field}={overrides[field]!r} is not a column. Columns: {list(raw[0])}")
            colmap[field] = overrides[field]
            continue
        for n in names:
            hit = next((orig for h, orig in headers.items() if h == n or h.startswith(n + " ")), None)
            if hit:
                colmap[field] = hit
                break
    missing = [f for f in ("name", "spend", "results") if f not in colmap]
    if missing:
        sys.exit(f"error: could not find column(s) {missing}. Columns seen: {list(raw[0])}. "
                 f"Use --map field=\"Column Header\".")
    rows = []
    for r in raw:
        name = str(r.get(colmap["name"], "")).strip()
        if not name or norm(name) in ("total", "totals", "results from"):
            continue
        row = {"name": name}
        for f, col in colmap.items():
            if f in ("name", "phase"):
                continue
            row[f] = num(r.get(col))
        row["phase"] = str(r.get(colmap["phase"], "")).strip().lower() if "phase" in colmap else ""
        row["spend"] = row.get("spend") or 0.0
        row["results"] = row.get("results") or 0.0
        rows.append(row)
    return rows, colmap


def load_orders(path):
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        sys.exit(f"error: orders file {path} not found")
    out = {}
    for r in csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines()):
        k = {norm(a): b for a, b in r.items()}
        out[str(k.get("name", "")).strip()] = {
            "leads": num(k.get("leads")) or 0, "confirmed": num(k.get("confirmed")) or 0,
            "shipped": num(k.get("shipped")) or num(k.get("confirmed")) or 0,
            "delivered": num(k.get("delivered")) or 0}
    return out


def cpr_range(spend, n):
    """Plausible cost-per-result range given n results (normal approx to Poisson, 95%)."""
    if n <= 0:
        return None
    lo_n = max(n - 1.96 * math.sqrt(n), 0.0)
    hi_n = n + 1.96 * math.sqrt(n)
    best = spend / hi_n
    worst = spend / lo_n if lo_n > 0.5 else None      # None = could be far worse; too few results
    return [round(best, 2), round(worst, 2) if worst else None]


def evaluate(row, cfg, tracking_suspect, orders, avg_confirm):
    t = cfg["target"]
    spend, n = row["spend"], row["results"]
    cpr = spend / n if n > 0 else None
    judge_spend = cfg["judge_multiple"] * t
    days = row.get("days_running")
    age_ok = days is None or days >= 2
    ctr = row.get("ctr_link")
    if ctr is None and row.get("link_clicks") and row.get("impressions"):
        ctr = 100.0 * row["link_clicks"] / row["impressions"]
    hook = (100.0 * row["video_3s"] / row["impressions"]
            if row.get("video_3s") and row.get("impressions") else None)
    hold = (100.0 * row["thruplays"] / row["video_3s"]
            if row.get("thruplays") and row.get("video_3s") else None)
    phase = row.get("phase") or cfg["phase"]
    established = (row.get("lifetime_results") or 0) >= 50 or (days or 0) >= 30
    flags, verdict, action, conf, why = [], "HOLD", "NONE", "low", ""

    if tracking_suspect:
        verdict, action, conf = "HOLD_CHECK_TRACKING", "VERIFY_TRACKING", "high"
        why = "Account has clicks but zero results everywhere. Verify pixel/form/WhatsApp tracking before judging any ad."
    elif n == 0:
        weak = (ctr is not None and ctr < cfg["ctr_floor"]) or (hook is not None and hook < cfg["hook_floor"])
        if spend >= judge_spend and age_ok:
            verdict, action, conf = "KILL", "PROPOSE_PAUSE", "high"
            why = f"Spent {spend:.0f} MAD (>= {cfg['judge_multiple']:g}x target {t:g}) with no result."
        elif spend >= cfg["early_multiple"] * t and weak and age_ok:
            verdict, action, conf = "KILL_EARLY", "PROPOSE_PAUSE", "medium"
            why = (f"Spent {spend:.0f} MAD, no result, and click signals are weak "
                   f"(link CTR {ctr if ctr is None else round(ctr, 2)}%, hook rate {hook if hook is None else round(hook, 1)}%). "
                   "Late-attributed results are still possible.")
        else:
            why = f"Only {spend:.0f} MAD spent; needs {judge_spend:.0f} MAD and 2 full days before a verdict."
    else:
        ratio = cpr / t
        enough = spend >= judge_spend or n >= cfg["min_results"]
        if not enough or not age_ok:
            why = (f"{n:g} result(s) at {cpr:.1f} MAD ({'under' if ratio <= 1 else 'over'} target) "
                   f"but not enough data yet.")
            flags.append("PROMISING" if ratio <= 1 else "WATCH")
        elif ratio <= 1.0:
            if n >= cfg["min_results"]:
                verdict, conf = "WINNER", "high" if n >= 2 * cfg["min_results"] else "medium"
                hrs = row.get("hours_since_edit")
                step = cfg["scale_step"]
                if days is not None and days < 5:
                    action = "NONE"
                    why = (f"{n:g} results at {cpr:.1f} MAD vs target {t:g} after {days:g} day(s). Leave it running, "
                           "untouched. Scale only after 5-7 good days; put new ideas in a NEW ad set.")
                elif hrs is not None and hrs < 72:
                    action = "NONE"
                    why = f"Winner at {cpr:.1f} MAD, but edited {hrs:.0f}h ago. Leave it 3-5 days after any change."
                else:
                    b = row.get("budget")
                    newb = f" ({b:.0f} -> {b * (1 + step):.0f} MAD/day)" if b else ""
                    action = "PROPOSE_BUDGET_STEP_UP"
                    why = (f"{n:g} results at {cpr:.1f} MAD vs target {t:g}. Scale it in place: one step of "
                           f"+{step * 100:.0f}%{newb}, then no changes for 3-5 days. Do not move or duplicate it.")
            else:
                flags.append("PROMISING")
                why = f"{n:g} result(s) at {cpr:.1f} MAD; needs {cfg['min_results']} results before it counts as a winner."
        elif ratio <= 1.5:
            flags.append("WATCH")
            why = f"{n:g} results at {cpr:.1f} MAD, {ratio:.2f}x target. Hold; re-check after 2 more days."
        else:
            if established:
                verdict, action, conf = "UNDERPERFORMING_ESTABLISHED", "PROPOSE_BUDGET_CUT", "medium"
                why = (f"{cpr:.1f} MAD is {ratio:.2f}x target, but this has a long history and often "
                       f"returns to its average. Cut budget {cfg['cut_step'] * 100:.0f}% in one move and watch "
                       "3-5 days before pausing.")
            else:
                verdict, action, conf = "KILL", "PROPOSE_PAUSE", "high" if n >= 3 else "medium"
                why = f"{n:g} results at {cpr:.1f} MAD, {ratio:.2f}x target after {spend:.0f} MAD."

    freq = row.get("frequency")
    prior = row.get("prior_ctr_link")
    if freq and freq > cfg["freq_cap"] and ((prior and ctr is not None and ctr <= 0.7 * prior)
                                           or (ctr is not None and ctr < cfg["ctr_floor"])):
        flags.append("FATIGUE")
    if hook is not None and hook < cfg["hook_floor"]:
        flags.append("WEAK_HOOK")
    if hook is not None and hook >= cfg["hook_floor"] and hold is not None and hold < 10:
        flags.append("WEAK_BODY")

    out = {"name": row["name"], "phase": phase, "spend": round(spend, 2), "results": n,
           "cost_per_result": round(cpr, 2) if cpr else None,
           "cost_per_result_plausible_range": cpr_range(spend, n),
           "link_ctr_pct": round(ctr, 2) if ctr is not None else None,
           "hook_rate_pct": round(hook, 1) if hook is not None else None,
           "hold_rate_pct": round(hold, 1) if hold is not None else None,
           "frequency": freq}

    o = orders.get(row["name"])
    if o:
        cr = o["confirmed"] / o["leads"] if o["leads"] else None
        dr = o["delivered"] / o["shipped"] if o["shipped"] else None
        cpd = spend / o["delivered"] if o["delivered"] else None
        out.update({"confirm_rate": round(cr, 3) if cr is not None else None,
                    "delivery_rate": round(dr, 3) if dr is not None else None,
                    "cost_per_delivered": round(cpd, 2) if cpd else None})
        if cr is not None and avg_confirm and o["leads"] >= 15 and cr < 0.7 * avg_confirm:
            flags.append("LOW_QUALITY_LEADS")
        be = cfg.get("breakeven_delivered")
        mature = o["shipped"] >= 10
        if be and mature:
            if cpd is None or cpd > be:
                if verdict == "WINNER":
                    verdict, action, conf = "FALSE_WINNER", "PROPOSE_PAUSE", "medium"
                    why = (f"Cheap results ({cpr:.1f} MAD) but cost per delivered order is "
                           f"{'undefined (0 delivered)' if cpd is None else f'{cpd:.0f} MAD'} vs break-even {be:g}. "
                           "This ad attracts orders that do not get delivered.")
                else:
                    flags.append("UNPROFITABLE_ON_DELIVERED")
            elif verdict in ("KILL", "KILL_EARLY") and n > 0:
                verdict, action, conf = "KEEP_PROFITABLE_ON_DELIVERED", "NONE", "medium"
                why = (f"Cost per result looks high ({cpr:.1f} MAD) but cost per delivered order is "
                       f"{cpd:.0f} MAD, under break-even {be:g}. These buyers accept their parcels.")

    if verdict == "WINNER" and "LOW_QUALITY_LEADS" in flags:
        verdict, action, conf = "WINNER_UNVERIFIED", "NONE", "low"
        why += (" But its confirmation rate is far below the account average, so do not scale it "
                "until delivered-order numbers are in.")

    out.update({"verdict": verdict, "proposed_action": action, "confidence": conf,
                "flags": flags, "reason": why, "requires_approval": action != "NONE"})
    return out


def run(rows, cfg, orders):
    tot_spend = sum(r["spend"] for r in rows)
    tot_results = sum(r["results"] for r in rows)
    tot_clicks = sum(r.get("link_clicks") or 0 for r in rows)
    suspect = tot_results == 0 and (tot_clicks >= 300 or tot_spend >= 8 * cfg["target"]) and len(rows) >= 2
    leads = sum(o["leads"] for o in orders.values())
    avg_confirm = sum(o["confirmed"] for o in orders.values()) / leads if leads else None
    decisions = [evaluate(r, cfg, suspect, orders, avg_confirm) for r in rows]
    summary = {"rows": len(rows), "total_spend": round(tot_spend, 2), "total_results": tot_results,
               "blended_cost_per_result": round(tot_spend / tot_results, 2) if tot_results else None,
               "target_cost_per_result": cfg["target"], "tracking_suspect": suspect,
               "account_confirm_rate": round(avg_confirm, 3) if avg_confirm else None,
               "proposals": sum(1 for d in decisions if d["requires_approval"])}
    return {"summary": summary, "decisions": decisions}


def build_cfg(a):
    return {"target": a.target_cpr, "judge_multiple": a.judge_multiple, "early_multiple": a.early_multiple,
            "min_results": a.min_results, "ctr_floor": a.ctr_floor, "hook_floor": a.hook_floor,
            "freq_cap": a.freq_cap, "phase": a.phase, "breakeven_delivered": a.breakeven_delivered,
            "scale_step": a.scale_step, "cut_step": a.cut_step}


def add_args(p):
    p.add_argument("--file", required=True, help="Ads Manager export (.csv) or JSON list")
    p.add_argument("--target-cpr", type=float, required=True, help="target cost per result, MAD")
    p.add_argument("--orders", help="CSV: name,leads,confirmed,shipped,delivered")
    p.add_argument("--breakeven-delivered", type=float, help="break-even cost per delivered order, MAD")
    p.add_argument("--judge-multiple", type=float, default=3.0)
    p.add_argument("--early-multiple", type=float, default=1.5)
    p.add_argument("--min-results", type=int, default=5, help="results needed to call a winner")
    p.add_argument("--ctr-floor", type=float, default=0.8, help="link CTR %% under which clicks are 'weak'")
    p.add_argument("--hook-floor", type=float, default=20.0, help="3s plays / impressions %%")
    p.add_argument("--freq-cap", type=float, default=2.5)
    p.add_argument("--phase", choices=["test", "scale"], default="test", help="label only; the rules are the same")
    p.add_argument("--scale-step", type=float, default=0.5, help="one budget step up for a proven winner (0.25-1.0)")
    p.add_argument("--cut-step", type=float, default=0.5, help="one budget cut for an established underperformer")
    p.add_argument("--map", default="", help='header overrides: spend="Montant",results="Résultats"')


def parse_map(s):
    out = {}
    for m in re.finditer(r'(\w+)\s*=\s*(?:"([^"]*)"|([^,]+))', s or ""):
        out[m.group(1)] = (m.group(2) if m.group(2) is not None else m.group(3)).strip()
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_args(p)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.target_cpr <= 0:
        sys.exit("error: --target-cpr must be positive")
    rows, _ = load_rows(a.file, parse_map(a.map))
    res = run(rows, build_cfg(a), load_orders(a.orders))
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False)); return
    s = res["summary"]
    print(f"\nDECISION PROPOSALS  {s['rows']} rows, {s['total_spend']:.0f} MAD spent, "
          f"{s['total_results']:g} results, blended {s['blended_cost_per_result']} vs target {s['target_cost_per_result']:g}")
    if s["tracking_suspect"]:
        print("  !! Clicks but no results anywhere: check tracking before anything else.")
    print("-" * 100)
    for d in res["decisions"]:
        print(f"  [{d['verdict']:<28}] {d['name'][:44]:<44} -> {d['proposed_action']} ({d['confidence']})")
        print(f"      {d['reason']}")
        if d["cost_per_result_plausible_range"]:
            lo, hi = d["cost_per_result_plausible_range"]
            print(f"      plausible cost per result: {lo} to {hi if hi else 'much higher (too few results)'}")
        if d["flags"]:
            print(f"      flags: {', '.join(d['flags'])}")
    print("\n  Nothing above has been done. Each proposed action needs the owner's approval.\n")


if __name__ == "__main__":
    main()
