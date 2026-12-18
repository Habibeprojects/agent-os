#!/usr/bin/env python3
"""
Client workspace: where one client's ad data lives, outside the skill folder,
so clients never mix and the skill can be updated or shared without their data.

  <client project folder>/meta-ads/
      brand.json         facts that outlive a campaign (from templates/brand.template.json)
      ledger.jsonl       what won and what lost
      approvals.jsonl    every yes the owner gave: gate, what, his words, when
      audits/<date>/     account audits
      tracking/          ad codes, booking log, boost register (counts only)
      runs/<date>_<offer>/   one campaign

  python3 workspace.py init --dir "/path/to/client/meta-ads" --brand "Atlas Quad"
  python3 workspace.py where
  python3 workspace.py approve --gate G3 --what "2 Flow clips, about 60 credits" --words "yes go ahead"
  python3 workspace.py approvals --gate G3

How the workspace is found (first hit wins): --workspace PATH, the environment
variable META_ADS_WORKSPACE, then the nearest folder at or above the current
folder that holds brand.json (or a meta-ads/brand.json).

Needs: python3 (standard library only).
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
GATES = ["G1", "G2", "G3", "G4", "G5", "G6"]


def find(explicit=None, must_exist=True):
    """Return the workspace folder as a Path, or exit with what to do."""
    for cand in (explicit, os.environ.get("META_ADS_WORKSPACE")):
        if cand:
            p = Path(cand).expanduser().resolve()
            if p.is_dir() or not must_exist:
                return p
            sys.exit(f"error: workspace {p} does not exist. Create it: workspace.py init --dir \"{p}\" --brand \"...\"")
    here = Path.cwd().resolve()
    for d in (here, *here.parents):
        if (d / "brand.json").exists():
            return d
        if (d / "meta-ads" / "brand.json").exists():
            return d / "meta-ads"
    if must_exist:
        sys.exit("error: no client workspace found. Pass --workspace PATH, set META_ADS_WORKSPACE, or run from "
                 "inside the client's meta-ads folder. New client: workspace.py init --dir PATH --brand NAME")
    return None


def cmd_init(a):
    ws = Path(a.dir).expanduser().resolve()
    for sub in ("runs", "audits", "tracking"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    brand = ws / "brand.json"
    if brand.exists():
        print(f"kept existing {brand}")
    else:
        data = json.loads((SKILL_DIR / "templates" / "brand.template.json").read_text(encoding="utf-8"))
        data["brand"] = a.brand
        brand.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"created {brand}")
    print(f"workspace ready: {ws}")
    print("Fill brand.json with facts from the owner. Unknown values stay null.")


def cmd_where(a):
    print(find(a.workspace))


def cmd_approve(a):
    ws = find(a.workspace)
    entry = {"ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "gate": a.gate,
             "what": a.what, "owner_words": a.words}
    with (ws / "approvals.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"logged {a.gate} approval in {ws / 'approvals.jsonl'}: {a.what}")


def read_approvals(ws):
    f = ws / "approvals.jsonl"
    out = []
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def cmd_approvals(a):
    rows = [r for r in read_approvals(find(a.workspace)) if not a.gate or r.get("gate") == a.gate]
    if not rows:
        print("no approvals logged")
    for r in rows[-a.limit:]:
        print(f"{r.get('ts')}  {r.get('gate')}  {r.get('what')}  | owner: \"{r.get('owner_words')}\"")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--workspace", help="client workspace folder (the meta-ads folder)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init", help="create a client workspace")
    s.add_argument("--dir", required=True, help="the client's meta-ads folder to create")
    s.add_argument("--brand", required=True)
    s.set_defaults(fn=cmd_init)
    s = sub.add_parser("where", help="print the workspace in use")
    s.set_defaults(fn=cmd_where)
    s = sub.add_parser("approve", help="log a yes the owner gave in the chat")
    s.add_argument("--gate", required=True, choices=GATES)
    s.add_argument("--what", required=True, help="exactly what was approved, with amounts")
    s.add_argument("--words", required=True, help="the owner's own words from the chat")
    s.set_defaults(fn=cmd_approve)
    s = sub.add_parser("approvals", help="list logged approvals")
    s.add_argument("--gate", choices=GATES)
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(fn=cmd_approvals)
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a.fn(a)


if __name__ == "__main__":
    main()
