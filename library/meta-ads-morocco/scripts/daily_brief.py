#!/usr/bin/env python3
"""
Morning brief from real account data. No sample data: without an export it stops.

  python3 daily_brief.py --file export.csv --target-cpr 25 --account "Brand X"
  python3 daily_brief.py --file export.csv --target-cpr 25 --orders orders.csv \
      --breakeven-delivered 85 --out runs/2026-11-21_brand/08_daily/2026-11-22.md

--file is the judging window (since launch, or the last 7 days): verdicts come from it.
--yesterday is optional: the same export for yesterday only. It adds a "yesterday against
the window" table so a bad day is seen as a day, not as a verdict.

Takes every option of decision_engine.py. Writes a markdown brief with an approval
list at the bottom. It proposes; the owner decides.
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decision_engine as de  # noqa: E402

ORDER = ["HOLD_CHECK_TRACKING", "FALSE_WINNER", "KILL", "KILL_EARLY", "UNDERPERFORMING_ESTABLISHED",
         "WINNER", "WINNER_UNVERIFIED", "KEEP_PROFITABLE_ON_DELIVERED", "HOLD"]
ACTION_TEXT = {
    "PROPOSE_PAUSE": "Pause",
    "PROPOSE_BUDGET_STEP_UP": "Raise budget in one step, then leave 3-5 days",
    "PROPOSE_BUDGET_CUT": "Cut budget in one move",
    "VERIFY_TRACKING": "Verify tracking (no account change)",
}


def yesterday_table(ds, yrows):
    y = {r["name"]: r for r in yrows}
    L = ["## Yesterday against the window", "",
         "One day is noise. Verdicts above come from the window, not from this table.", "",
         "| Name | Window cost/result | Yesterday spend | Yesterday results | Yesterday cost/result | Read |", "|---|---|---|---|---|---|"]
    for d in ds:
        r = y.get(d["name"])
        if not r:
            L.append(f"| {d['name'].replace('|', '/')} | {d['cost_per_result'] or 'n/a'} | - | - | - | did not run yesterday |")
            continue
        yc = round(r["spend"] / r["results"], 2) if r["results"] else None
        w = d["cost_per_result"]
        read = ("no spend" if not r["spend"] else "no result yesterday" if yc is None else "no window cost to compare" if not w
                else "worse than the window" if yc > 1.3 * w else "better than the window" if yc < 0.77 * w else "in line")
        L.append(f"| {d['name'].replace('|', '/')} | {w or 'n/a'} | {r['spend']:.0f} | {r['results']:g} | {yc or 'n/a'} | {read} |")
    ys, yr = sum(r["spend"] for r in yrows), sum(r["results"] for r in yrows)
    L += ["", f"Account yesterday: spent {ys:.0f}, {yr:g} results, cost per result {round(ys / yr, 2) if yr else 'n/a'}.", ""]
    return L


def render(res, account, date, yrows=None):
    s, ds = res["summary"], res["decisions"]
    L = [f"# Daily brief: {account}", f"*{date}. Amounts in MAD. Proposals only; nothing has been changed.*", ""]
    blended = s["blended_cost_per_result"]
    state = ("no results yet" if blended is None else
             "on target" if blended <= s["target_cost_per_result"] else
             f"{blended / s['target_cost_per_result']:.2f}x over target")
    L += ["## Bottom line",
          f"- Spent **{s['total_spend']:.0f}**, **{s['total_results']:g}** results, blended cost per result "
          f"**{blended if blended is not None else 'n/a'}** against a target of {s['target_cost_per_result']:g} ({state}).",
          f"- {s['proposals']} change(s) proposed below."]
    if s.get("account_confirm_rate"):
        L.append(f"- Account confirmation rate: {s['account_confirm_rate'] * 100:.0f}%.")
    if s["tracking_suspect"]:
        L.append("- **Tracking looks broken: clicks but no results anywhere. Fix this before any other decision.**")
    L.append("")

    L += ["## Ad by ad", "", "| Verdict | Name | Spend | Results | Cost/result | Plausible range | Link CTR | Flags |",
          "|---|---|---|---|---|---|---|---|"]
    for d in sorted(ds, key=lambda d: ORDER.index(d["verdict"]) if d["verdict"] in ORDER else 99):
        rng = d["cost_per_result_plausible_range"]
        rng_t = "n/a" if not rng else f"{rng[0]} to {rng[1] if rng[1] else 'much higher'}"
        safe_name = d["name"].replace("|", "/")
        L.append(f"| {d['verdict']} | {safe_name} | {d['spend']:.0f} | {d['results']:g} | "
                 f"{d['cost_per_result'] if d['cost_per_result'] else 'n/a'} | {rng_t} | "
                 f"{d['link_ctr_pct'] if d['link_ctr_pct'] is not None else 'n/a'} | {', '.join(d['flags']) or '-'} |")
    L.append("")

    flagged = [d for d in ds if d["flags"]]
    if flagged:
        L += ["## What the flags mean here", ""]
        seen = set()
        notes = {
            "FATIGUE": "Frequency is high and clicks are falling: make new hooks on the same body before making a new ad.",
            "WEAK_HOOK": "Few people watch past 3 seconds: the opening is the problem, not the offer.",
            "WEAK_BODY": "People stop early after a good opening: the middle is slow or off-topic.",
            "LOW_QUALITY_LEADS": "Orders from this ad are confirmed far less often than the account average.",
            "UNPROFITABLE_ON_DELIVERED": "Cost per delivered order is above break-even even though results arrive.",
            "PROMISING": "Under target so far but too few results to trust.",
            "WATCH": "Over target but inside the tolerance band; re-check in 2 days.",
        }
        for d in flagged:
            for f in d["flags"]:
                if f not in seen and f in notes:
                    seen.add(f)
                    L.append(f"- **{f}**: {notes[f]}")
        L.append("")

    if yrows:
        L += yesterday_table(ds, yrows)

    props = [d for d in ds if d["requires_approval"]]
    L += ["## Approval list", ""]
    if not props:
        L.append("No changes proposed today. Leave everything running.")
    for i, d in enumerate(props, 1):
        L.append(f"{i}. **{ACTION_TEXT.get(d['proposed_action'], d['proposed_action'])}**: {d['name']} "
                 f"(confidence {d['confidence']}). {d['reason']}")
    L += ["", "Reply with the numbers you approve. Unapproved items stay untouched."]
    return "\n".join(L) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    de.add_args(p)
    p.add_argument("--account", default="Ad account")
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.add_argument("--out", help="write the brief to this markdown file")
    p.add_argument("--yesterday", help="optional export for yesterday only (same columns as --file)")
    a = p.parse_args()
    rows, _ = de.load_rows(a.file, de.parse_map(a.map))
    res = de.run(rows, de.build_cfg(a), de.load_orders(a.orders))
    yrows = de.load_rows(a.yesterday, de.parse_map(a.map))[0] if a.yesterday else None
    md = render(res, a.account, a.date, yrows)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        print(f"brief written to {a.out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)


if __name__ == "__main__":
    main()
