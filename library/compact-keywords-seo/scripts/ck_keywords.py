#!/usr/bin/env python3
"""Score a keywords sheet with the Compact Keywords selection rules.

Input: a CSV shaped like assets/keywords.csv. Only `keyword` is required; every other
column improves the decision. Output: a sorted CSV with stage, decision, priority and the
reasons behind each decision, plus a markdown summary and merge suggestions for
near-duplicate keywords (course rule: close variants share one page).

Decisions:
  build          bottom-of-funnel, relevant, SERP looks open -> plan a page now
  later          rankable only with more authority, or intent is mixed -> park with notes
  skip           off-topic or informational -> do not build a page
  needs-serp     looks promising but nobody has checked the live results page yet

Relevance follows the course template: 1 = perfect fit for the business, 10 = poor fit.

Usage:
  ck_keywords.py keywords.csv --site-da 12 --out build/
"""
from __future__ import annotations

import argparse
import math
from collections import defaultdict
from pathlib import Path

from ck_common import classify_stage, count_otas, emit, is_leverage, read_csv, signature, to_float, write_csv

SERP_TYPES = {"products", "services", "listicle", "informational", "ota", "mixed", "different-product", ""}


def decide(row: dict, site_da: float | None) -> dict:
    kw = row.get("keyword", "")
    reasons: list[str] = []

    stage = (row.get("funnel_stage") or "").lower() or classify_stage(kw)
    if not row.get("funnel_stage"):
        reasons.append(f"stage '{stage}' guessed from wording; confirm on the SERP")

    relevance = to_float(row.get("relevance"))
    volume = to_float(row.get("volume"))
    if volume is None:
        vmin, vmax = to_float(row.get("volume_min")), to_float(row.get("volume_max"))
        volume = (vmin + vmax) / 2 if vmin is not None and vmax is not None else None
    if volume is None or volume == 0:
        volume = 1.0  # course rule: blank or "no data" volume counts as 1, not as worthless
    top_da = to_float(row.get("top_da"))
    exact = to_float(row.get("exact_match_count"))
    serp_type = (row.get("serp_type") or "").strip().lower()
    if serp_type not in SERP_TYPES:
        reasons.append(f"unknown serp_type '{serp_type}' ignored")
        serp_type = ""
    otas = count_otas(row.get("top_domains", ""))
    if otas >= 3 and serp_type in {"", "mixed"}:
        serp_type = "ota"
        reasons.append(f"{otas} OTA/marketplace domains in top results")
    leverage = (row.get("leverage") or "").lower() in {"yes", "y", "1", "true"} or is_leverage(kw)

    serp_checked = top_da is not None or exact is not None or serp_type != ""

    # --- decision --------------------------------------------------------------------------
    decision = "build"
    if relevance is not None and relevance >= 8:
        decision = "skip"
        reasons.append(f"relevance {relevance:g}/10 is a poor fit (1 = best)")
    elif serp_type == "different-product":
        decision = "skip"
        reasons.append("results are a different product or service than the business sells")
    elif stage == "top" and not leverage:
        decision = "skip"
        reasons.append("top-of-funnel wording: learning intent converts poorly; not a compact keyword")
    elif stage == "top" and leverage:
        decision = "later"
        reasons.append("informational but high-leverage; consider only as an authority play")
    elif serp_type in {"listicle", "informational"}:
        decision = "later"
        reasons.append(f"SERP is {serp_type}: searchers compare or learn, and list pages are long to build")
    elif serp_type == "ota":
        decision = "later"
        reasons.append("OTAs dominate: a small site rarely wins; try a narrower variant, a GBP/OTA listing title, or video")
    elif stage == "middle":
        decision = "later"
        reasons.append("comparison wording (best/vs/reviews): middle of funnel")
    elif top_da is not None and top_da >= 70 and (exact or 0) >= 1 and (site_da is None or site_da < 30):
        decision = "later"
        reasons.append(f"top results DA {top_da:g} and targeted exactly: wait until site DA is about 30, or target with YouTube/Shorts first")
    elif (exact or 0) >= 3 and (top_da or 0) >= 50:
        decision = "later"
        reasons.append(f"{exact:g} strong pages already target it exactly")
    elif serp_type == "mixed" and volume >= 500:
        decision = "later"
        reasons.append("high volume with mixed intent: lower expected conversions")
    elif relevance is not None and relevance > 4:
        decision = "later"
        reasons.append(f"relevance {relevance:g}/10: build tighter-fit keywords first")
    elif not serp_checked:
        decision = "needs-serp"
        reasons.append("no SERP data yet: check top result authority, exact-match targeting and result type")

    if stage == "unclear" and decision == "build":
        decision = "needs-serp"
        reasons.append("wording does not reveal intent; read the SERP before building")

    # --- priority (only meaningful for build / needs-serp) ---------------------------------
    score = 0.0
    score += (11 - (relevance if relevance is not None else 4)) * 3
    if exact is not None:
        score += 6 if exact == 0 else 3 if exact == 1 else 0
        if exact == 0:
            reasons.append("nobody targets the exact phrase: open SERP")
    if top_da is not None:
        if site_da is not None and top_da <= site_da + 10:
            score += 5
            reasons.append(f"top results DA {top_da:g} within reach of site DA {site_da:g}")
        elif top_da <= 35:
            score += 3
    if leverage:
        score += 4
        reasons.append("high-leverage qualifier (groups, private, family, corporate, events...)")
    if stage == "bottom":
        score += 4
    score += math.log10(volume + 1) * 2
    if decision in {"skip", "later"}:
        score -= 50

    return {
        **row,
        "funnel_stage": stage,
        "serp_type": serp_type,
        "volume": f"{volume:g}",
        "leverage": "yes" if leverage else "no",
        "decision": decision,
        "priority": f"{score:.1f}",
        "reasons": "; ".join(reasons),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="keywords CSV (see assets/keywords.csv)")
    ap.add_argument("--site-da", type=float, default=None, help="the client site's own authority score, if known")
    ap.add_argument("--out", default=".", help="output folder")
    args = ap.parse_args()

    rows = [r for r in read_csv(args.csv) if r.get("keyword")]
    if not rows:
        raise SystemExit("No rows with a 'keyword' column found.")
    scored = [decide(r, args.site_da) for r in rows]
    order = {"build": 0, "needs-serp": 1, "later": 2, "skip": 3}
    scored.sort(key=lambda r: (order[r["decision"]], -float(r["priority"])))

    # near-duplicates -> one page
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in scored:
        groups[(r.get("language", ""), signature(r["keyword"]))].append(r)
    merges = [g for g in groups.values() if len(g) > 1]
    for g in merges:
        lead = g[0]["keyword"]
        for r in g[1:]:
            r["reasons"] = (r["reasons"] + "; " if r["reasons"] else "") + f"merge onto the page for '{lead}'"

    out = Path(args.out)
    base_fields = list(rows[0].keys())
    extra = ["funnel_stage", "serp_type", "volume", "leverage", "decision", "priority", "reasons"]
    fields = base_fields + [f for f in extra if f not in base_fields]
    write_csv(out / "keywords-scored.csv", scored, fields)

    counts = {d: sum(1 for r in scored if r["decision"] == d) for d in order}
    lines = [
        "# Keyword decisions",
        "",
        f"{len(scored)} keywords: **{counts['build']} build**, {counts['needs-serp']} need a SERP check, "
        f"{counts['later']} later, {counts['skip']} skip.",
        "",
        "Heuristics from the Compact Keywords course; confirm every `build` against the live results page.",
        "",
    ]
    for label in order:
        chunk = [r for r in scored if r["decision"] == label]
        if not chunk:
            continue
        lines += [f"## {label} ({len(chunk)})", "", "| Keyword | Lang | Stage | Priority | Why |", "|---|---|---|---|---|"]
        for r in chunk:
            lines.append(f"| {r['keyword']} | {r.get('language', '')} | {r['funnel_stage']} | {r['priority']} | {r['reasons']} |")
        lines.append("")
    if merges:
        lines += ["## Merge candidates (one page each)", ""]
        for g in merges:
            lines.append("- " + " + ".join(f"`{r['keyword']}`" for r in g))
        lines.append("")
    (out / "keywords-decisions.md").write_text("\n".join(lines), encoding="utf-8")

    emit({
        "keywords": len(scored),
        "decisions": counts,
        "merge_groups": len(merges),
        "top_build": [r["keyword"] for r in scored if r["decision"] == "build"][:10],
        "outputs": [str(out / "keywords-scored.csv"), str(out / "keywords-decisions.md")],
    })


if __name__ == "__main__":
    main()
