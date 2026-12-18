#!/usr/bin/env python3
"""Market ranking research: who owns the local results, and where the client really stands.

Two modes, both standard library only:

  serp  Reads the top-10 hosts per query (collected in a real local browser, see
        references/market-ranking-research.md) and prints which domains dominate the market,
        the client's position per query, and a competitor shortlist without OTAs, social, news
        and government hosts.

        ck_market.py serp serp.json --site example-tours.com --out build/

        serp.json, either form:
          {"voyage organisé maroc": ["competitor-a.ma", "competitor-d.ma", ...], ...}
          {"voyage organisé maroc": {"hosts": [...], "volume": 1900, "ai": true, "map": false}, ...}

  gsc   Reads Search Console query rows (Performance export, or the CSV the browser snippet builds)
        and groups them into topics, lists queries close to page 1, and, with --pages, flags topics
        where two or more pages share impressions with a wide position gap (possible cannibalisation).

        ck_market.py gsc queries.csv --topics topics.json [--pages pages.csv] --out build/

        topics.json: {"omra": "omra|umrah|عمر|ramadan|رمضان", "turquie": "turq|istanbul|تركيا"}
        Order matters: a query goes to the first topic whose regex matches (case-insensitive,
        Arabic-safe). Queries matching nothing go to "other".

Exit 0 with a JSON summary on stdout; exit 2 with a named reason on bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ck_common import emit, read_csv, to_float, write_csv  # noqa: E402
from ck_gsc_triage import find_col  # noqa: E402

# Hosts that are not agency competitors: they rank, but you can't take their slot with a page.
NON_COMPETITOR = re.compile(
    r"(facebook|instagram|tiktok|youtube|twitter|x\.com|linkedin|pinterest|reddit|"
    r"tripadvisor|getyourguide|booking\.com|expedia|airbnb|tourradar|viator|klook|musement|"
    r"wikipedia|wikivoyage|routard|petitfute|lonelyplanet|"
    r"hespress|medias24|lematin|le360|snrtnews|akhbarona|9rayti|"
    r"\.gov\.|gov\.ma|translate\.google|google\.)",
    re.I,
)


def fail(msg: str) -> None:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    sys.exit(2)


def host_of(h: str) -> str:
    h = (h or "").strip().lower()
    h = re.sub(r"^https?://", "", h).split("/")[0]
    return h[4:] if h.startswith("www.") else h


def load_serp(path: str) -> dict:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"serp file not found: {path}")
    except json.JSONDecodeError as e:
        fail(f"serp file is not valid JSON ({e}); expected {{query: [hosts]}} or {{query: {{hosts: [...]}}}}")
    if not isinstance(raw, dict) or not raw:
        fail("serp file must be a non-empty object keyed by query")
    out = {}
    for q, v in raw.items():
        if isinstance(v, list):
            v = {"hosts": v}
        if not isinstance(v, dict) or not isinstance(v.get("hosts"), list):
            fail(f"query '{q}': needs a list of hosts (got {type(v).__name__})")
        hosts, seen = [], set()
        for h in v["hosts"]:
            hh = host_of(h)
            if hh and hh not in seen:
                seen.add(hh)
                hosts.append(hh)
        out[q] = {**v, "hosts": hosts}
    return out


def cmd_serp(a) -> None:
    data = load_serp(a.file)
    site = host_of(a.site) if a.site else ""
    dom: dict[str, dict] = {}
    ours = []
    for q, v in data.items():
        rank = None
        for i, h in enumerate(v["hosts"], 1):
            d = dom.setdefault(h, {"domain": h, "appearances": 0, "ranks": [], "queries": []})
            d["appearances"] += 1
            d["ranks"].append(i)
            d["queries"].append(q)
            if site and (h == site or h.endswith("." + site)):
                rank = i
        ours.append({
            "query": q,
            "volume": v.get("volume", ""),
            "our_rank": rank if rank else "not in top 10",
            "ai_overview": "yes" if v.get("ai") else "",
            "map_pack": "yes" if v.get("map") else "",
            "top3": ", ".join(v["hosts"][:3]),
        })
    n = len(data)
    rows = []
    for d in dom.values():
        rows.append({
            "domain": d["domain"],
            "appearances": d["appearances"],
            "share": f"{d['appearances'] / n:.0%}",
            "avg_rank": round(sum(d["ranks"]) / len(d["ranks"]), 1),
            "best_rank": min(d["ranks"]),
            "type": "client" if site and d["domain"] == site else ("non-competitor" if NON_COMPETITOR.search(d["domain"]) else "competitor"),
            "queries": " | ".join(d["queries"]),
        })
    rows.sort(key=lambda r: (-r["appearances"], r["avg_rank"]))
    min_app = max(2, round(n * a.min_share))
    shortlist = [r["domain"] for r in rows if r["type"] == "competitor" and r["appearances"] >= min_app]
    out = Path(a.out)
    write_csv(out / "serp-matrix.csv", rows, ["domain", "appearances", "share", "avg_rank", "best_rank", "type", "queries"])
    write_csv(out / "our-positions.csv", ours, ["query", "volume", "our_rank", "ai_overview", "map_pack", "top3"])
    won = [o["query"] for o in ours if isinstance(o["our_rank"], int)]
    emit({
        "ok": True,
        "queries": n,
        "domains": len(rows),
        "client": site or None,
        "client_in_top10": len(won),
        "client_wins": [f"{o['query']} (#{o['our_rank']})" for o in ours if isinstance(o["our_rank"], int)],
        "competitor_shortlist": shortlist,
        "shortlist_rule": f"competitor domains in at least {min_app} of {n} queries",
        "files": [str(out / "serp-matrix.csv"), str(out / "our-positions.csv")],
    })


def load_topics(path: str | None) -> list[tuple[str, re.Pattern]]:
    if not path:
        return []
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"topics file not found: {path}")
    except json.JSONDecodeError as e:
        fail(f"topics file is not valid JSON ({e}); expected {{topic: regex}}")
    topics = []
    for name, rx in raw.items():
        try:
            topics.append((name, re.compile(rx, re.I)))
        except re.error as e:
            fail(f"topic '{name}': bad regex '{rx}' ({e})")
    return topics


def topic_of(text: str, topics) -> str:
    for name, rx in topics:
        if rx.search(text or ""):
            return name
    return "other"


def gsc_rows(path: str, key: str) -> list[dict]:
    rows = read_csv(path)
    if not rows:
        fail(f"{path} has no rows")
    headers = list(rows[0].keys())
    c = {k: find_col(headers, k) for k in (key, "clicks", "impressions", "position")}
    missing = [k for k, v in c.items() if not v]
    if missing:
        fail(f"{path}: missing column(s) {missing}; found {headers}")
    out = []
    for r in rows:
        name = (r.get(c[key]) or "").strip()
        if not name:
            continue
        out.append({
            key: name,
            "clicks": to_float(r.get(c["clicks"]), 0) or 0,
            "impressions": to_float(r.get(c["impressions"]), 0) or 0,
            "position": to_float(r.get(c["position"]), 0) or 0,
        })
    return out


def cmd_gsc(a) -> None:
    topics = load_topics(a.topics)
    qs = gsc_rows(a.file, "query")
    agg: dict[str, dict] = {}
    for q in qs:
        t = topic_of(q["query"], topics)
        g = agg.setdefault(t, {"topic": t, "queries": 0, "impressions": 0, "clicks": 0, "_wpos": 0.0})
        g["queries"] += 1
        g["impressions"] += q["impressions"]
        g["clicks"] += q["clicks"]
        g["_wpos"] += q["position"] * q["impressions"]
    trows = []
    for g in agg.values():
        imp = g["impressions"] or 1
        trows.append({
            "topic": g["topic"], "queries": g["queries"], "impressions": int(g["impressions"]),
            "clicks": int(g["clicks"]), "ctr": f"{g['clicks'] / imp:.1%}", "weighted_position": round(g["_wpos"] / imp, 1),
        })
    trows.sort(key=lambda r: -r["impressions"])
    lo, hi = a.near
    near = [
        {"query": q["query"], "topic": topic_of(q["query"], topics), "impressions": int(q["impressions"]),
         "clicks": int(q["clicks"]), "position": q["position"]}
        for q in qs if lo <= q["position"] <= hi and q["impressions"] >= a.min_impr
    ]
    near.sort(key=lambda r: -r["impressions"])
    # Big impressions, far from page 1: Google relates the site to the topic but doesn't trust it yet.
    deep = [r for r in trows if r["impressions"] >= a.deep_impr and r["weighted_position"] > 30]
    out = Path(a.out)
    write_csv(out / "gsc-topics.csv", trows, ["topic", "queries", "impressions", "clicks", "ctr", "weighted_position"])
    write_csv(out / "gsc-near-page1.csv", near, ["query", "topic", "impressions", "clicks", "position"])
    result = {
        "ok": True,
        "queries": len(qs),
        "topics": trows,
        "near_page1": len(near),
        "near_page1_top": [f"{n['query']} ({n['impressions']} impr, pos {n['position']})" for n in near[:10]],
        "authority_gaps": [f"{r['topic']}: {r['impressions']} impr at {r['weighted_position']}" for r in deep],
        "files": [str(out / "gsc-topics.csv"), str(out / "gsc-near-page1.csv")],
    }
    if a.pages:
        pages = gsc_rows(a.pages, "page")
        flags = []
        by_topic: dict[str, list] = {}
        for p in pages:
            by_topic.setdefault(topic_of(p["page"], topics), []).append(p)
        for t, ps in by_topic.items():
            ps = [p for p in ps if p["impressions"] >= a.min_impr]
            if t == "other" or len(ps) < 2:
                continue
            ps.sort(key=lambda p: -p["impressions"])
            # Same language only: /ar/ vs /fr/ pages are siblings, not rivals.
            for i, p1 in enumerate(ps):
                for p2 in ps[i + 1:]:
                    l1 = re.match(r"^(?:https?://[^/]+)?/(\w\w)/", p1["page"])
                    l2 = re.match(r"^(?:https?://[^/]+)?/(\w\w)/", p2["page"])
                    if (l1 and l2 and l1.group(1) != l2.group(1)) or abs(p1["position"] - p2["position"]) < a.gap:
                        continue
                    better, worse = (p1, p2) if p1["position"] < p2["position"] else (p2, p1)
                    flags.append({
                        "topic": t, "better_page": better["page"], "better_pos": better["position"],
                        "worse_page": worse["page"], "worse_pos": worse["position"],
                        "check": "In Search Console filter the top query of this topic, open the Pages tab: two pages listed = cannibalisation",
                    })
        write_csv(out / "gsc-cannibalisation-check.csv", flags,
                  ["topic", "better_page", "better_pos", "worse_page", "worse_pos", "check"])
        result["cannibalisation_checks"] = len(flags)
        result["cannibalisation_top"] = [f"{f['topic']}: {f['better_page']} ({f['better_pos']}) vs {f['worse_page']} ({f['worse_pos']})" for f in flags[:8]]
        result["files"].append(str(out / "gsc-cannibalisation-check.csv"))
    emit(result)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serp", help="who dominates the local results; client positions")
    s.add_argument("file")
    s.add_argument("--site", default="", help="client domain, e.g. example-tours.com")
    s.add_argument("--min-share", type=float, default=0.25, help="shortlist: share of queries a competitor appears in")
    s.add_argument("--out", default="build")
    s.set_defaults(func=cmd_serp)
    g = sub.add_parser("gsc", help="Search Console topics, near-page-1 queries, cannibalisation checks")
    g.add_argument("file", help="queries CSV (Performance export or browser snippet)")
    g.add_argument("--topics", help="JSON {topic: regex}")
    g.add_argument("--pages", help="pages CSV from the Pages tab, for cannibalisation checks")
    g.add_argument("--near", type=float, nargs=2, default=(3, 20), metavar=("FROM", "TO"))
    g.add_argument("--min-impr", type=int, default=8)
    g.add_argument("--deep-impr", type=int, default=500, help="topic impressions that count as an authority gap past position 30")
    g.add_argument("--gap", type=float, default=15, help="position gap that flags two same-topic pages")
    g.add_argument("--out", default="build")
    g.set_defaults(func=cmd_gsc)
    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
