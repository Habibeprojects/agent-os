#!/usr/bin/env python3
"""Check Google Ads copy limits and write bulk-upload CSVs.

Usage: python3 build_bulk.py plan.json OUT_DIR
Needs: python3 (stdlib only). See ../references/ui-recipes.md for the columns.

plan.json shape (see example-plan.json):
{
  "campaigns": {"Omra - Search - Maroc": {"suffix": "utm_source=google&utm_medium=cpc&utm_campaign=omra"}},
  "ad_groups": [{"campaign": "...", "name": "...", "url": "https://...", "path": ["omra", "prix"],
                 "keywords": [{"kw": "prix omra maroc", "match": "exact+phrase", "url": ""}],
                 "ads": [{"headlines": ["..."], "descriptions": ["..."]}],
                 "sitelinks": [{"text": "...", "url": "...", "d1": "...", "d2": "..."}]}],
  "campaign_sitelinks": [{"campaign": "...", "text": "...", "url": "...", "d1": "...", "d2": "..."}],
  "negatives": [{"campaign": "*", "keyword": "billet", "match": "phrase"}],
  "banned": ["places limitées", "garanti"],
  "strict": false
}
An ad group may give "headlines"/"descriptions" directly instead of "ads" (one ad).
Errors (exit 1): over-length text, banned claims, 3-15 headlines / 2-4 descriptions missing, more than 3 ads,
bad match type, non-https URL, unknown campaign. Warnings (printed as WARN, fatal when "strict": true):
fewer than 15 headlines or 4 descriptions, one ad only, no keyword word in any headline, group outside 5-15 keywords.
Prints OK and the files written when everything passes.
"""
import csv, json, os, re, sys

LIMITS = {"headline": 30, "description": 90, "path": 15, "sitelink": 25, "sitelink_desc": 35}
MATCH = {"exact": ["Exact match"], "phrase": ["Phrase match"], "exact+phrase": ["Exact match", "Phrase match"]}


def ads_of(ag):
    if ag.get("ads"):
        return ag["ads"]
    return [{"headlines": ag.get("headlines", []), "descriptions": ag.get("descriptions", [])}]


def main(plan_path, out_dir):
    plan = json.load(open(plan_path, encoding="utf-8"))
    camps = plan.get("campaigns", {})
    banned = [b.lower() for b in plan.get("banned", [])]
    errs, warns = [], []

    def check(kind, text, where):
        if len(text) > LIMITS[kind]:
            errs.append(f"{where}: {kind} is {len(text)} chars (max {LIMITS[kind]}): {text!r}")
        for b in banned:
            if b in text.lower():
                errs.append(f"{where}: banned claim {b!r} in {text!r} (only real, current facts)")

    for ag in plan.get("ad_groups", []):
        where = f"{ag.get('campaign')} > {ag.get('name')}"
        if ag.get("campaign") not in camps:
            errs.append(f"{where}: campaign not in 'campaigns' (have: {', '.join(camps) or 'none'})")
        ads = ads_of(ag)
        if len(ads) > 3:
            errs.append(f"{where}: {len(ads)} ads (Google allows at most 3 per ad group)")
        elif len(ads) == 1:
            warns.append(f"{where}: one ad only (aim for 2-3 per ad group)")
        kws = ag.get("keywords", [])
        if kws and not 5 <= len(kws) <= 15:
            warns.append(f"{where}: {len(kws)} keywords (aim for 5-15 related keywords per ad group)")
        kw_words = {w for k in kws for w in re.findall(r"\w{4,}", k.get("kw", "").lower())}
        for i, ad in enumerate(ads, 1):
            w = f"{where} ad {i}"
            hs, ds = ad.get("headlines", []), ad.get("descriptions", [])
            if not 3 <= len(hs) <= 15:
                errs.append(f"{w}: {len(hs)} headlines (need 3-15)")
            elif len(hs) < 15:
                warns.append(f"{w}: {len(hs)} headlines (aim for 15)")
            if not 2 <= len(ds) <= 4:
                errs.append(f"{w}: {len(ds)} descriptions (need 2-4)")
            elif len(ds) < 4:
                warns.append(f"{w}: {len(ds)} descriptions (aim for 4)")
            dup = {h for h in hs if hs.count(h) > 1}
            if dup:
                errs.append(f"{w}: duplicate headlines {sorted(dup)}")
            if kw_words and not any(kw_words & set(re.findall(r"\w{4,}", h.lower())) for h in hs):
                warns.append(f"{w}: no headline contains a keyword word ({', '.join(sorted(kw_words)[:5])}...)")
            for h in hs: check("headline", h, w)
            for d in ds: check("description", d, w)
        for p in ag.get("path", []): check("path", p, where)
        if not str(ag.get("url", "")).startswith("https://"):
            errs.append(f"{where}: final url must start with https:// (got {ag.get('url')!r})")
        for k in kws:
            if k.get("match") not in MATCH:
                errs.append(f"{where}: keyword {k.get('kw')!r} match {k.get('match')!r} (use exact, phrase or exact+phrase)")
        for s in ag.get("sitelinks", []):
            check("sitelink", s["text"], where + " sitelink"); check("sitelink_desc", s["d1"], where + " sitelink"); check("sitelink_desc", s["d2"], where + " sitelink")
    for s in plan.get("campaign_sitelinks", []):
        w = f"{s.get('campaign')} sitelink"
        check("sitelink", s["text"], w); check("sitelink_desc", s["d1"], w); check("sitelink_desc", s["d2"], w)
    for c in camps:
        n = sum(1 for s in plan.get("campaign_sitelinks", []) if s.get("campaign") == c)
        if n < 4:
            warns.append(f"{c}: {n} campaign sitelinks (aim for at least 4)")

    for wline in warns:
        print("WARN " + wline)
    if plan.get("strict") and warns:
        errs.append(f"strict mode: {len(warns)} warning(s) above must be fixed")
    if errs:
        print("\n".join(errs)); sys.exit(1)

    os.makedirs(out_dir, exist_ok=True)
    def write(name, header, rows):
        with open(os.path.join(out_dir, name), "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f); wr.writerow(header); wr.writerows(rows)
        print(f"wrote {name}: {len(rows)} rows")

    ags = plan.get("ad_groups", [])
    write("1-ad-groups.csv", ["Row Type", "Action", "Ad group status", "Campaign", "Ad group", "Ad group type", "Final URL suffix"],
          [["Ad group", "Add", "Enabled", a["campaign"], a["name"], "Standard", camps[a["campaign"]].get("suffix", "")] for a in ags])
    write("2-keywords.csv", ["Row Type", "Action", "Keyword status", "Campaign", "Ad group", "Keyword", "Type", "Final URL"],
          [["Keyword", "Add", "Enabled", a["campaign"], a["name"], k["kw"], t, k.get("url", "")] for a in ags for k in a.get("keywords", []) for t in MATCH[k["match"]]])
    hdr = ["Row Type", "Action", "Ad status", "Campaign", "Ad group", "Ad type"] + [f"Headline {i}" for i in range(1, 16)] + [f"Description {i}" for i in range(1, 5)] + ["Path 1", "Path 2", "Final URL"]
    write("3-ads.csv", hdr, [["Ad", "Add", "Enabled", a["campaign"], a["name"], "Responsive search ad"] + (ad["headlines"] + [""] * 15)[:15] + (ad["descriptions"] + [""] * 4)[:4] + (a.get("path", []) + ["", ""])[:2] + [a["url"]] for a in ags for ad in ads_of(a)])
    neg = []
    for n in plan.get("negatives", []):
        for c in (list(camps) if n.get("campaign") == "*" else [n["campaign"]]):
            neg.append(["Negative keyword", "Add", "Enabled", "Campaign", c, "", n["keyword"], MATCH[n.get("match", "phrase")][0]])
    write("4-negatives.csv", ["Row Type", "Action", "Keyword status", "Level", "Campaign", "Ad group", "Negative keyword", "Type"], neg)
    sl = [["Sitelink", "Add", "Create new", "Campaign", s["campaign"], "", s["text"], s["url"], s["d1"], s["d2"]] for s in plan.get("campaign_sitelinks", [])]
    sl += [["Sitelink", "Add", "Create new", "Ad group", a["campaign"], a["name"], s["text"], s["url"], s["d1"], s["d2"]] for a in ags for s in a.get("sitelinks", [])]
    write("5-sitelinks.csv", ["Row Type", "Action", "Asset action", "Level", "Campaign", "Ad group", "Sitelink text", "Final URL", "Description", "Description 2"], sl)
    print("OK")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(2)
    main(sys.argv[1], sys.argv[2])
