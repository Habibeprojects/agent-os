#!/usr/bin/env python3
"""
Turn a daily budget and a target cost per result into a test structure.

The course rule this encodes: an ad set must be allowed to spend several times
the target cost per result before it is judged (rule of thumb 3-5x), and a small
budget must not be spread thin. So the number of things you can test at once is
a consequence of the budget, not a wish.

  python3 test_plan.py --daily-budget 1500 --target-cpr 25 --concepts 6
  python3 test_plan.py --daily-budget 200 --target-cpr 25 --concepts 6 --has-winners
Options: --judge-multiple 3  --max-days 4  --json
"""
import argparse
import json
import math
import sys

TIERS = [  # (upper bound MAD/day, name)
    (100, "S"), (300, "A"), (1000, "B"), (float("inf"), "C"),
]


def plan(daily, cpr, concepts, has_winners, judge_multiple, max_days):
    tier = next(n for ub, n in TIERS if daily <= ub)
    judge_spend = judge_multiple * cpr                 # spend needed before judging one cell
    cell_daily_min = max(judge_spend / max_days, cpr)  # reach judgement in max_days, >= 1 result/day pace

    if has_winners:
        split = {"S": (0.0, 1.0, 0.0), "A": (0.5, 0.5, 0.0),
                 "B": (0.6, 0.3, 0.1), "C": (0.6, 0.3, 0.1)}[tier]
    else:
        split = (0.0, 1.0, 0.0)                         # nothing proven yet: all budget tests
    scale_b, test_b, safety_b = (round(daily * s, 2) for s in split)

    if tier == "S":
        cells = 1                                       # never split a tiny budget
        # 2-3 ads: each one needs its own judging spend, so a fourth only delays every verdict.
        # A third ad joins only if all three can be judged within a week.
        ads_per_cell = 3 if concepts >= 3 and 3 * judge_spend <= 7 * daily else 2
    else:
        max_cells = 2 if tier == "A" else 6             # tier A: 1-2 ad sets; >6 parallel cells is noise
        cells = min(max(1, int(test_b // cell_daily_min)), concepts, max_cells)
        ads_per_cell = 3
    # Do not spend the whole budget just because it exists: a cell only needs enough
    # to reach its verdict in about 2 days. The rest is held back for winners.
    judged = ads_per_cell if tier == "S" else 1        # in tier S the ads themselves are judged
    cell_cap = max(judge_spend / 2, 2 * cpr) * judged
    cell_daily = round(min(test_b / cells, cell_cap), 2)
    held_back = round(test_b - cells * cell_daily, 2)
    days_to_judge = max(2, math.ceil(judge_spend * judged / cell_daily))
    if tier == "S":
        structure = ("ONE campaign, ONE ad set, broad. Put the control and the strongest idea in it "
                     "(a third ad only if the plan says 3) as separate ads. No parallel ad sets.")
    elif tier == "A":
        structure = ("ONE test campaign with ad-set budgets, 1-2 ad sets, one concept per ad set. "
                     "Next concept starts only when a cell is judged.")
    else:
        structure = ("Test campaign with ad-set budgets: one concept per ad set, equal budgets, "
                     f"{ads_per_cell} ads per concept (same angle, different hook or format). "
                     "A winner stays where it is and is scaled in place; each new test is a new ad set.")

    warnings = []
    if cell_daily < cpr:
        warnings.append(f"Each test cell gets {cell_daily} MAD/day, less than one result per day at "
                        f"target ({cpr}). Results will be slow and noisy; cut concepts or raise budget.")
    if days_to_judge > 7:
        warnings.append(f"Judging takes about {days_to_judge} days per cell. Consider a cheaper "
                        "result event (e.g. order form instead of confirmed order) for testing.")
    tested_now = min(concepts, ads_per_cell) if tier == "S" else cells
    if concepts > tested_now:
        warnings.append(f"{concepts} concepts ready but budget supports {tested_now} at a time. "
                        f"Queue the other {concepts - tested_now}; the critic's ranking decides the order.")
    if tier == "S":
        warnings.append("Delivery will not split the money evenly between ads in one ad set. An ad that never reached "
                        "its judging spend has no verdict, and control against idea is a hint, not a result.")
    if held_back > 0:
        warnings.append(f"{held_back:.0f} MAD/day is deliberately not spent during the test. "
                        "It goes to the scaling campaign once a winner exists.")
    if not has_winners and tier in ("B", "C"):
        warnings.append("No proven winner yet, so no scaling campaign. Do not start a bid-cap or "
                        "retargeting campaign before the first winner exists.")

    return {
        "tier": tier,
        "daily_budget_mad": daily,
        "target_cost_per_result": cpr,
        "judge_rule": f"judge {'an ad' if tier == 'S' else 'a cell'} after it spends {judge_multiple}x target = {judge_spend:.0f} MAD "
                      f"(and at least 2 full days)",
        "budget_split_mad": {"scaling": scale_b, "testing": test_b, "bidcap_or_retargeting": safety_b},
        "parallel_test_cells": cells,
        "budget_per_cell_per_day": cell_daily,
        "ads_per_cell": ads_per_cell,
        "held_back_per_day": held_back,
        "days_until_first_verdicts": days_to_judge,
        "max_spend_before_verdicts": round(cells * cell_daily * days_to_judge, 2),
        "queued_concepts": max(0, concepts - tested_now),
        "structure": structure,
        "warnings": warnings,
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--daily-budget", type=float, required=True, help="total MAD per day")
    p.add_argument("--target-cpr", type=float, required=True, help="target cost per result, MAD (from unit_economics.py)")
    p.add_argument("--concepts", type=int, default=4, help="concepts that passed the critic")
    p.add_argument("--has-winners", action="store_true", help="a proven ad already exists for this offer")
    p.add_argument("--judge-multiple", type=float, default=3.0, help="spend multiple of target before judging (3-5)")
    p.add_argument("--max-days", type=int, default=4)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.daily_budget <= 0 or a.target_cpr <= 0:
        sys.exit("error: budget and target must be positive")
    r = plan(a.daily_budget, a.target_cpr, max(1, a.concepts), a.has_winners, a.judge_multiple, a.max_days)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False)); return
    print(f"\nTEST PLAN  tier {r['tier']}  ({r['daily_budget_mad']:.0f} MAD/day, target {r['target_cost_per_result']} MAD per result)")
    print("-" * 70)
    for k in ("judge_rule", "budget_split_mad", "parallel_test_cells", "budget_per_cell_per_day",
              "ads_per_cell", "held_back_per_day", "days_until_first_verdicts", "max_spend_before_verdicts", "queued_concepts"):
        print(f"  {k.replace('_', ' '):30s} {r[k]}")
    print(f"\n  Structure: {r['structure']}")
    for w in r["warnings"]:
        print(f"\n  ! {w}")
    print()


if __name__ == "__main__":
    main()
