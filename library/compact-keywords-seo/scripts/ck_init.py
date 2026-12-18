#!/usr/bin/env python3
"""Create (or refresh) a Compact Keywords project workspace for one site.

Layout:
  <root>/<domain>/
    project.json              site facts, languages, phase status, open action count
    ACTIONS-FOR-OWNER.md      hand-off cards for work Claude cannot do
    keywords.csv  site-layout.csv  site-audit.csv  change-log.csv  rank-log.csv
    directory-log.csv  video-seo.csv
    briefs/                   one landing-page brief per planned page
    inputs/gsc/  inputs/client/  inputs/photos/   files the owner drops in
    build/                    script outputs (audits, triage, decisions)

Existing files are never overwritten, so it is safe to re-run.

Usage:
  ck_init.py example-tours.com --languages en,fr,es --niche "excursions from Marrakech" \
      --repo "$HOME/Desktop/projects/example-tours" --root "$HOME/Documents/seo-work"
  ck_init.py example-tours.com --phase technical=done      (update a phase)
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import date
from pathlib import Path

from ck_common import emit

ASSETS = Path(__file__).resolve().parent.parent / "assets"
PHASES = ["baseline", "technical", "keywords", "structure", "pages", "tracking", "video", "links", "report"]
COPY = ["keywords.csv", "site-layout.csv", "site-audit.csv", "change-log.csv", "rank-log.csv",
        "directory-log.csv", "video-seo.csv", "ACTIONS-FOR-OWNER.md"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain")
    ap.add_argument("--root", default=str(Path.home() / "Documents" / "seo-work"))
    ap.add_argument("--languages", default="", help="comma list, e.g. en,fr,es (kept from project.json when omitted)")
    ap.add_argument("--niche", default="")
    ap.add_argument("--repo", default="", help="local code repo of the site, if Claude can edit it")
    ap.add_argument("--cms", default="", help="react-vite | nextjs | wordpress | wix | other")
    ap.add_argument("--site-da", default="")
    ap.add_argument("--owner", default="", help="client | me (new projects default to client)")
    ap.add_argument("--phase", action="append", default=[], help="phase=status, e.g. technical=done")
    args = ap.parse_args()

    domain = args.domain.replace("https://", "").replace("http://", "").strip("/")
    proj = Path(args.root) / domain
    for sub in ["briefs", "inputs/gsc", "inputs/client", "inputs/photos", "build"]:
        (proj / sub).mkdir(parents=True, exist_ok=True)
    created = []
    for name in COPY:
        dest = proj / name
        if not dest.exists():
            shutil.copy(ASSETS / name, dest)
            if name == "ACTIONS-FOR-OWNER.md":
                dest.write_text(dest.read_text(encoding="utf-8").replace("{{site}}", domain), encoding="utf-8")
            created.append(name)

    pj = proj / "project.json"
    data = json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else {
        "domain": domain,
        "created": date.today().isoformat(),
        "phases": {p: "todo" for p in PHASES},
        "owner": "client",
    }
    for key, val in {"languages": [l.strip() for l in args.languages.split(",") if l.strip()], "niche": args.niche, "repo": args.repo,
                     "cms": args.cms, "site_da": args.site_da, "owner": args.owner}.items():
        if val:
            data[key] = val
    for item in args.phase:
        k, _, v = item.partition("=")
        if k in data["phases"]:
            data["phases"][k] = v or "done"
    data["updated"] = date.today().isoformat()
    actions = (proj / "ACTIONS-FOR-OWNER.md").read_text(encoding="utf-8")
    data["open_actions"] = actions.count("· OPEN ·") - 1 if "{{short title}}" in actions else actions.count("· OPEN ·")
    pj.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    emit({"project": str(proj), "created_files": created, "phases": data["phases"],
          "open_actions": data["open_actions"], "languages": data.get("languages")})


if __name__ == "__main__":
    main()
