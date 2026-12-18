#!/usr/bin/env python3
"""
Learning ledger: one line per tested ad, kept forever, so the next round starts
from what already won or lost for this brand and this industry.

  python3 ledger.py add --brand "Brand X" --industry cosmetics --product "Serum" \
      --angle "before-after" --framework "Before and After" --format video --language darija-ar \
      --hook "شوفي الفرق ف 14 يوم" --destination cod --spend 412 --results 21 --cpr 19.6 \
      --confirm-rate 0.33 --delivery-rate 0.43 --verdict false_winner --note "cheap leads, low confirmation"
  python3 ledger.py query --industry cosmetics --verdict winner
  python3 ledger.py summary --by framework --industry cosmetics
  python3 ledger.py export --out ledger.csv

  python3 ledger.py import --file audits/2026-11-22/ledger_proposed.jsonl   (after the owner approved the lines)

File: ledger.jsonl in the client workspace (see workspace.py), or --workspace DIR, or --ledger PATH, or env META_ADS_LEDGER.
One ledger per client: clients never share a file.
Summaries show counts so that 1 win out of 1 test is not read as a 100% pattern.
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

FIELDS = ["date", "brand", "industry", "product", "angle", "framework", "format", "language", "hook",
          "audience", "destination", "placement", "customer", "idea", "move", "spend", "results", "cpr", "target_cpr",
          "confirm_rate", "delivery_rate", "cost_per_delivered", "verdict", "run_id", "note"]
VERDICTS = ["winner", "loser", "false_winner", "inconclusive", "fatigued"]
NUMERIC = {"spend", "results", "cpr", "target_cpr", "confirm_rate", "delivery_rate", "cost_per_delivered"}


def ledger_path(a):
    explicit = a.ledger or os.environ.get("META_ADS_LEDGER")
    if explicit:
        return Path(explicit)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import workspace
    return workspace.find(getattr(a, "workspace", None)) / "ledger.jsonl"


def read(path):
    if not path.exists():
        return []
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"warning: skipping unreadable ledger line {i}", file=sys.stderr)
    return out


def matches(e, a):
    for f in ("brand", "industry", "product", "framework", "format", "language", "destination", "verdict", "angle", "customer", "move"):
        v = getattr(a, f, None)
        if v and str(e.get(f, "")).lower() != v.lower():
            return False
    return True


def cmd_add(a):
    e = {f: getattr(a, f, None) for f in FIELDS}
    e["date"] = a.date or dt.date.today().isoformat()
    e = {k: v for k, v in e.items() if v not in (None, "")}
    path = ledger_path(a)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"added to {path}: {e['brand']} / {e.get('angle', '?')} / {e['verdict']}")


def cmd_query(a):
    rows = [e for e in read(ledger_path(a)) if matches(e, a)]
    rows = rows[-a.limit:]
    if a.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False)); return
    if not rows:
        print("no matching entries (the ledger is empty for this filter; nothing has been learned yet)"); return
    for e in rows:
        print(f"{e.get('date')}  {e.get('verdict', '?'):<12} {e.get('brand', '')} | {e.get('angle', '')} | "
              f"{e.get('framework', '')} | {e.get('format', '')} | {e.get('language', '')} | "
              f"cpr {e.get('cpr', 'n/a')} | {e.get('note', '')}")


def cmd_summary(a):
    rows = [e for e in read(ledger_path(a)) if matches(e, a)]
    if not rows:
        print("no matching entries"); return
    g = defaultdict(lambda: {"tests": 0, "winner": 0, "false_winner": 0, "spend": 0.0})
    for e in rows:
        k = str(e.get(a.by, "unknown"))
        g[k]["tests"] += 1
        g[k]["spend"] += float(e.get("spend") or 0)
        if e.get("verdict") in ("winner", "false_winner"):
            g[k][e["verdict"]] += 1
    table = sorted(g.items(), key=lambda kv: (-kv[1]["winner"], -kv[1]["tests"]))
    if a.json:
        print(json.dumps(dict(table), indent=2, ensure_ascii=False)); return
    print(f"\nBy {a.by}  ({len(rows)} tests)\n" + "-" * 66)
    print(f"  {'value':<28}{'tests':>6}{'wins':>6}{'false wins':>12}{'spend':>10}")
    for k, v in table:
        thin = "  (too few tests to trust)" if v["tests"] < 3 else ""
        print(f"  {k[:27]:<28}{v['tests']:>6}{v['winner']:>6}{v['false_winner']:>12}{v['spend']:>10.0f}{thin}")
    print()


def cmd_import(a):
    """Append lines from a proposed-ledger file (written by account_audit.py) after checking each one."""
    src = Path(a.file)
    if not src.exists():
        sys.exit(f"error: {src} not found")
    good, bad = [], 0
    for i, line in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            print(f"skipped line {i}: not JSON", file=sys.stderr); bad += 1; continue
        if not e.get("brand") or e.get("verdict") not in VERDICTS:
            print(f"skipped line {i}: needs brand and a verdict in {VERDICTS}", file=sys.stderr); bad += 1; continue
        good.append({k: v for k, v in e.items() if k in FIELDS and v not in (None, "")})
    path = ledger_path(a)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for e in good:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"imported {len(good)} line(s) into {path}; skipped {bad}")


def cmd_export(a):
    rows = read(ledger_path(a))
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} entries exported to {a.out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ledger", help="path to ledger.jsonl")
    p.add_argument("--workspace", help="client workspace folder; the ledger is ledger.jsonl inside it")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("add")
    for f in FIELDS:
        if f == "verdict":
            s.add_argument("--verdict", required=True, choices=VERDICTS)
        elif f in ("brand",):
            s.add_argument("--brand", required=True)
        else:
            s.add_argument("--" + f.replace("_", "-"), type=float if f in NUMERIC else str)
    s.set_defaults(fn=cmd_add)

    for name, fn in (("query", cmd_query), ("summary", cmd_summary)):
        s = sub.add_parser(name)
        for f in ("brand", "industry", "product", "framework", "format", "language", "destination", "verdict", "angle", "customer", "move"):
            s.add_argument("--" + f)
        s.add_argument("--json", action="store_true")
        if name == "query":
            s.add_argument("--limit", type=int, default=50)
        else:
            s.add_argument("--by", default="framework",
                           choices=["framework", "format", "language", "angle", "destination", "audience", "industry", "product", "customer", "idea", "move"])
        s.set_defaults(fn=fn)

    s = sub.add_parser("import"); s.add_argument("--file", required=True); s.set_defaults(fn=cmd_import)
    s = sub.add_parser("export"); s.add_argument("--out", required=True); s.set_defaults(fn=cmd_export)
    for s in sub.choices.values():          # --workspace and --ledger also work after the subcommand
        s.add_argument("--ledger", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        s.add_argument("--workspace", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a.fn(a)


if __name__ == "__main__":
    main()
