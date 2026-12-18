#!/usr/bin/env python3
"""Turn a Google Search Console export into Compact Keywords actions.

Course rule (lesson 7.5), applied to queries that look like buying searches:
  position 1-5     protect: already strong; if CTR is weak, test a benefit in the title
  position 6-13    strengthen: add a few sentences using the query to the page that ranks
  position 13-25   build: make a dedicated page and link to it from the page that ranks
  position 25+     watch: note it; revisit after the site gains authority

Accepts the "Queries.csv" from Performance > Export (English or French UI), or any CSV with
query/position columns. If the CSV also has a page column (API or Looker export), the page is
carried into the plan; otherwise the owner must look the ranking page up in GSC for each query.

Usage:
  ck_gsc_triage.py Queries.csv --brand "example" --min-impressions 5 --out build/
"""
from __future__ import annotations

import argparse
from pathlib import Path

from ck_common import classify_stage, emit, norm, read_csv, to_float, write_csv

COLS = {
    "query": ["top queries", "query", "queries", "requetes les plus frequentes", "requete", "requetes",
              "consultas principales", "consulta"],
    "page": ["page", "pages", "top pages", "pages les plus populaires", "paginas principales", "landing page"],
    "clicks": ["clicks", "clics", "clic"],
    "impressions": ["impressions", "impresiones"],
    "ctr": ["ctr"],
    "position": ["position", "posicion", "average position", "position moyenne"],
}


def find_col(headers: list[str], key: str) -> str | None:
    wanted = COLS[key]
    by_norm = {norm(h): h for h in headers}
    for w in wanted:
        if w in by_norm:
            return by_norm[w]
    for h in headers:
        if any(w in norm(h) for w in wanted):
            return h
    return None


def bucket(pos: float) -> str:
    if pos <= 5:
        return "protect"
    if pos <= 13:
        return "strengthen"
    if pos <= 25:
        return "build"
    return "watch"


ACTION = {
    "protect": "Keep the page stable. If CTR looks low for the position, test `Keyword | true benefit | Brand` in the title.",
    "strengthen": "Add 2-4 sentences using this exact query to the page that already ranks (a section or FAQ), then request indexing.",
    "build": "First check the site has no page already leading with this phrase (sitemap, site audit overlap flags). None: plan a dedicated compact page and link to it from the page that ranks now. One exists: retarget or strengthen that page instead.",
    "watch": "Log it in the keywords sheet with a note; revisit after the site gains authority.",
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--brand", action="append", default=[], help="brand fragment to separate branded queries (repeatable)")
    ap.add_argument("--min-impressions", type=float, default=1)
    ap.add_argument("--include-informational", action="store_true", help="keep top-of-funnel queries in the plan")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()

    rows = read_csv(args.csv)
    if not rows:
        raise SystemExit("Empty CSV")
    headers = list(rows[0].keys())
    qcol, pcol = find_col(headers, "query"), find_col(headers, "position")
    if not qcol or not pcol:
        raise SystemExit(f"Need query and position columns; found headers: {headers}")
    pagecol, ccol, icol, ctrcol = (find_col(headers, k) for k in ("page", "clicks", "impressions", "ctr"))
    brands = [norm(b) for b in args.brand if b.strip()]

    plan, skipped = [], {"branded": 0, "informational": 0, "low_impressions": 0}
    for r in rows:
        q = r.get(qcol, "")
        pos = to_float(r.get(pcol))
        if not q or pos is None:
            continue
        imps = to_float(r.get(icol), 0) if icol else 0
        if icol and imps < args.min_impressions:
            skipped["low_impressions"] += 1
            continue
        nq = norm(q)
        if any(b and b in nq for b in brands):
            skipped["branded"] += 1
            continue
        stage = classify_stage(q)
        if stage == "top" and not args.include_informational:
            skipped["informational"] += 1
            continue
        b = bucket(pos)
        plan.append({
            "query": q,
            "page": r.get(pagecol, "") if pagecol else "",
            "position": f"{pos:.1f}",
            "clicks": r.get(ccol, "") if ccol else "",
            "impressions": f"{imps:g}" if icol else "",
            "ctr": r.get(ctrcol, "") if ctrcol else "",
            "stage": stage,
            "bucket": b,
            "action": ACTION[b],
        })

    order = {"strengthen": 0, "build": 1, "protect": 2, "watch": 3}
    plan.sort(key=lambda p: (order[p["bucket"]], {"bottom": 0, "unclear": 1, "middle": 2, "top": 3}[p["stage"]],
                             -(to_float(p["impressions"], 0) or 0)))
    out = Path(args.out)
    fields = ["query", "page", "position", "clicks", "impressions", "ctr", "stage", "bucket", "action"]
    write_csv(out / "gsc-triage.csv", plan, fields)

    counts = {k: sum(1 for p in plan if p["bucket"] == k) for k in order}
    md = [
        "# Search Console triage",
        "",
        f"{len(plan)} queries kept ({counts['strengthen']} strengthen, {counts['build']} build, "
        f"{counts['protect']} protect, {counts['watch']} watch). Skipped: {skipped}.",
        "",
        "Thresholds are the course's heuristics (6-13 strengthen, 13-25 build). Stage is guessed from wording.",
        "",
    ]
    if not pagecol:
        md += ["> **Needs the owner:** this export has no page column. For each `strengthen`/`build` query, "
               "open GSC > Performance > filter Query = the query > Pages tab, and note the ranking URL in the CSV.", ""]
    for k in order:
        chunk = [p for p in plan if p["bucket"] == k]
        if not chunk:
            continue
        md += [f"## {k} ({len(chunk)})", "", f"_{ACTION[k]}_", "", "| Query | Pos | Impr. | Stage | Page |", "|---|---|---|---|---|"]
        md += [f"| {p['query']} | {p['position']} | {p['impressions']} | {p['stage']} | {p['page']} |" for p in chunk[:60]]
        if len(chunk) > 60:
            md.append(f"| ... {len(chunk) - 60} more in gsc-triage.csv | | | | |")
        md.append("")
    (out / "gsc-triage.md").write_text("\n".join(md), encoding="utf-8")
    emit({"kept": len(plan), "buckets": counts, "skipped": skipped, "has_page_column": bool(pagecol),
          "outputs": [str(out / "gsc-triage.csv"), str(out / "gsc-triage.md")]})


if __name__ == "__main__":
    main()
