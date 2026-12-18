#!/usr/bin/env python3
"""Test proposed negative keywords before adding them: what would each one block?

Usage:
  python3 check_negatives.py --plan plan.json [--terms report.csv] [--keywords file] [--negative SPEC ...]

  --plan      build_bulk.py plan: tests plan["negatives"] and protects plan["ad_groups"][].keywords
  --negative  one more negative: "broad:visa", "phrase:omra gratuit", "exact:billet avion",
              or Google's own symbols: visa   "omra gratuit"   [billet avion]   (repeatable)
  --campaign  campaign the --negative entries apply to (default: all campaigns)
  --terms     search terms report downloaded from Google Ads (.csv or Excel .csv). Use "All time".
  --keywords  active keywords: .txt (one per line) or a downloaded keyword report
  --column    name a column the script does not know: --column cost="Coût total"
              (fields: term, clicks, cost, conv, campaign, keyword, keyword_status)
  --problems-only  print only blocked and untested negatives plus a count (for long lists)
  --all       list every blocked and NEAR line (default: the first 10 of each kind, with a count of the rest)

Keywords marked Paused or Removed in a "Keyword status" column are not protected. Keywords in a paused campaign
or ad group still are. Searches Google groups as "Other search terms" are not listed, so they cannot be tested;
their clicks and conversions are printed when the report has that total row.

Needs: python3 (stdlib only). Reads files only; never connects to an account.

Matching follows Google Ads Help 2453972 (read 30 Nov 2026): broad = all words, any order; phrase = same words,
same order, together; exact = the search is only those words. No synonyms or plurals. Case is ignored, accents
are not. Google also blocks misspellings, which this test cannot predict. Google's page says nothing about Arabic,
so Arabic is matched letter for letter and close spellings are listed as NEAR for a person to judge. It also says
nothing about - ' / _ inside words, so a keyword or converting search hit only that way still counts as BLOCKED.
"Converting" means a value above 0 in the Conversions column (Primary actions only).
French column names: only "Terme de recherche du client" was seen on Google's French help; the others are
expected names, so a French report may need --column.

Result (last line) and exit code:
  OK       0  searches and keywords both checked, nothing converting or bid on is blocked
  PARTIAL  3  nothing found, but searches or keywords were not checked
  BLOCKED  1  a negative blocks a converting search or an active keyword, or is not valid
  (input problems exit 2 with the reason)
"""
import argparse, csv, io, json, re, sys, unicodedata

ALIASES = {
    "term": ["search term", "search terms", "terme de recherche", "terme de recherche du client", "termes de recherche"],
    "clicks": ["clicks", "clics"],
    "cost": ["cost", "coût", "cout"],
    "conv": ["conversions"],
    "campaign": ["campaign", "campagne"],
    "keyword": ["keyword", "search keyword", "mot clé", "mot-clé", "mot clé du réseau de recherche"],
    "keyword_status": ["keyword status"],
}
INVALID = ",!@%^()={};~`<>?\\|"
ARABIC = re.compile(r"[؀-ۿ]")


class Bad(Exception):
    pass


def tokens(text):
    """Words as Google compares them: casefolded, periods ignored, "+" kept only at the end of a word."""
    text = unicodedata.normalize("NFC", str(text)).casefold().replace("’", "'")
    # Invisible direction marks travel with copied Arabic text and would hide a match.
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = text.replace("site:", "").replace(".", "")
    # Symbols a negative may not contain, and Arabic punctuation, separate words in a search.
    text = "".join(" " if ch in INVALID + "\"،؛؟" else ch for ch in text)
    words = []
    for word in text.split():
        body, tail = re.match(r"^(.*?)(\++)?$", word).groups()
        parts = body.replace("+", " ").split()
        if parts:
            parts[-1] += tail or ""
            words += parts
    return words


def split_joiners(words):
    """Google does not say how it reads - ' / _, so a block that appears only when they split words still counts."""
    return [p for w in words for p in re.split(r"[-'_/]+", w) if p]


def loose(words):
    """Wider spelling fold, used only to point at searches a negative does NOT block but a person may want to."""
    out = []
    for word in words:
        w = "".join(c for c in unicodedata.normalize("NFKD", word) if not unicodedata.combining(c))
        w = w.replace("ـ", "").translate(str.maketrans({"ٱ": "ا", "ى": "ي", "ة": "ه"}))
        for part in re.split(r"[-'_/]+", w):
            if ARABIC.search(part):
                part = re.sub(r"^(?:وال|بال|فال|كال|ال|لل)(?=.{3,})", "", part)
            elif len(part) > 3:
                part = re.sub(r"[sx]$", "", part)
            if part:
                out.append(part)
    return out


def matches(neg, kind, words):
    if not neg:
        return False
    if kind == "exact":
        return words == neg
    if kind == "phrase":
        return any(words[i:i + len(neg)] == neg for i in range(len(words) - len(neg) + 1))
    return all(n in words for n in neg)


def parse_negative(spec, kind=None):
    text = spec.strip()
    if kind is None:
        m = re.match(r"^(broad|phrase|exact)\s*:\s*(.+)$", text, re.I)
        if m:
            kind, text = m.group(1).lower(), m.group(2).strip()
        elif text.startswith("[") and text.endswith("]"):
            kind, text = "exact", text[1:-1]
        elif len(text) > 1 and text.startswith('"') and text.endswith('"'):
            kind, text = "phrase", text[1:-1]
        else:
            kind = "broad"
    return kind, text.strip()


def problem_with(text):
    bad = sorted({c for c in text if c in INVALID})
    if bad:
        return f"contains {' '.join(bad)} (Google rejects these symbols)"
    if any(w.startswith("-") for w in text.split()):
        return "has a word starting with '-' (write the negative without the minus)"
    if not tokens(text):
        return "is empty"
    return None


def read_text(path):
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        raise Bad(f"cannot read {path}: {e.strerror}")
    if raw[:2] == b"PK":
        raise Bad(f"{path} is an .xlsx file: download the report as .csv or Excel .csv")
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        return raw.decode(enc)
    except UnicodeDecodeError:
        raise Bad(f"{path} is not UTF-8 or UTF-16 text: download the report again as .csv")


def clean(cell):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", cell)).strip().casefold()


def read_table(path, need, optional, overrides):
    text = read_text(path)
    names = {f: ([clean(overrides[f])] if f in overrides else [clean(a) for a in ALIASES[f]]) for f in need + optional}
    seen = []
    # Try each delimiter and keep the one that yields a header row with the needed columns.
    for delim in "\t;,":
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
        for n, row in enumerate(rows[:30]):
            head = [clean(c) for c in row]
            seen = max(seen, row, key=len)
            idx = {f: next((head.index(a) for a in al if a in head), None) for f, al in names.items()}
            if all(idx[f] is not None for f in need):
                preamble = " | ".join(" ".join(r).strip() for r in rows[:n] if any(r))
                out, totals = [], {}
                for r in rows[n + 1:]:
                    if not any(c.strip() for c in r):
                        continue
                    label = next((c for c in r[:3] if re.match(r"^\s*total\s*:", c, re.I)), None)
                    if label:
                        totals[clean(label)] = {f: (r[i].strip() if i is not None and i < len(r) else "")
                                                for f, i in idx.items()}
                        continue
                    if len(r) != len(row):
                        raise Bad(f"{path}: a row has {len(r)} cells but the header has {len(row)}: {delim.join(r)[:120]!r}")
                    out.append({f: (r[i].strip() if i is not None else "") for f, i in idx.items()})
                return out, preamble, totals
    raise Bad(f"{path}: no header row with {', '.join(need)}. Columns seen: {', '.join(c for c in seen if c) or 'none'}. "
              f"Add the column in Google Ads, or name it with --column {need[0]}=\"...\"")


def number(cell, path, field):
    if cell.strip() in ("", "--", "-", "—"):
        return 0.0
    s = re.sub(r"[^\d,.\-]", "", cell).strip(".,")
    if not re.search(r"\d", s):
        raise Bad(f"{path}: cannot read the {field} value {cell!r}")
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif re.fullmatch(r"-?[1-9]\d{0,2}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        raise Bad(f"{path}: cannot read the {field} value {cell!r}")


def load_terms(path, overrides):
    rows, preamble, totals = read_table(path, ["term", "clicks", "cost", "conv"], ["campaign"], overrides)
    out = []
    for r in rows:
        if not r["term"] or r["term"] == "--":
            continue
        out.append({"text": r["term"], "campaign": r["campaign"],
                    **{f: number(r[f], path, f) for f in ("clicks", "cost", "conv")}})
    if not out:
        raise Bad(f"{path}: the report has no search term rows")
    # Only the English label has been seen in a real export.
    row = totals.get("total: other search terms")
    hidden = {f: number(row[f], path, f) for f in ("clicks", "conv")} if row else None
    return out, preamble, hidden


def strip_match(kw):
    return kw.strip().strip('[]"').strip()


def load_keywords(path, overrides):
    skipped = 0
    if path.lower().endswith(".txt"):
        with open(path, encoding="utf-8-sig") as f:
            kws = [{"text": strip_match(x), "campaign": ""} for x in f if x.strip()]
    else:
        rows, _, _ = read_table(path, ["keyword"], ["campaign", "keyword_status"], overrides)
        rows = [r for r in rows if r["keyword"] and r["keyword"] != "--"]
        live = [r for r in rows if clean(r["keyword_status"]) not in ("paused", "removed")]
        skipped = len(rows) - len(live)
        kws = [{"text": strip_match(r["keyword"]), "campaign": r["campaign"]} for r in live]
    if not kws:
        raise Bad(f"{path}: no enabled keywords found")
    return kws, skipped


def in_scope(item, campaign):
    # A row with no campaign could belong to any campaign, so it is always tested.
    return campaign == "*" or not item["campaign"] or clean(item["campaign"]) == clean(campaign)


def evaluate(neg, terms, kws):
    kind, words = neg["match"], tokens(neg["text"])
    scoped_t = [t for t in terms if in_scope(t, neg["campaign"])]
    scoped_k = [k for k in kws if in_scope(k, neg["campaign"])]
    blocked = [t for t in scoped_t if matches(words, kind, tokens(t["text"]))]
    # Past 16 words Google may not apply the negative; listing it as blocked stays on the careful side.
    hit_kws = sorted({k["text"] for k in scoped_k if matches(words, kind, tokens(k["text"]))})

    def maybe(item):
        return matches(split_joiners(words), kind, split_joiners(tokens(item["text"])))

    maybe_t = [t for t in scoped_t if t not in blocked and maybe(t)]
    maybe_k = sorted({k["text"] for k in scoped_k if k["text"] not in hit_kws and maybe(k)})
    folded = loose(words)
    near_t = [t for t in scoped_t if t not in blocked and t not in maybe_t
              and matches(folded, kind, loose(tokens(t["text"])))]
    near_k = sorted({k["text"] for k in scoped_k if k["text"] not in hit_kws and k["text"] not in maybe_k
                     and matches(folded, kind, loose(tokens(k["text"])))})
    return blocked, hit_kws, maybe_t, maybe_k, near_t, near_k, len(scoped_t), len(scoped_k)


def show(items, line, every, limit=10):
    for item in items if every else items[:limit]:
        print(line(item))
    if not every and len(items) > limit:
        print(f"    ... and {len(items) - limit} more of these (use --all)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan"); ap.add_argument("--terms"); ap.add_argument("--keywords")
    ap.add_argument("--negative", action="append", default=[]); ap.add_argument("--campaign", default="*")
    ap.add_argument("--column", action="append", default=[])
    ap.add_argument("--problems-only", action="store_true"); ap.add_argument("--all", action="store_true")
    a = ap.parse_args(argv)

    overrides = {}
    for c in a.column:
        field, _, name = c.partition("=")
        if field not in ALIASES or not name:
            raise Bad(f"--column {c!r}: use field=\"Column name\" with field in {', '.join(ALIASES)}")
        overrides[field] = name

    negs, kws = [], []
    if a.plan:
        try:
            plan = json.load(open(a.plan, encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Bad(f"cannot read plan {a.plan}: {e}")
        for n in plan.get("negatives", []):
            kind = n.get("match", "phrase")
            # build_bulk.py uploads "exact+phrase" negatives as exact, so test what will be uploaded.
            kind = "exact" if kind == "exact+phrase" else kind
            if kind not in ("broad", "phrase", "exact"):
                raise Bad(f"plan negative {n.get('keyword')!r}: match {kind!r} (use broad, phrase or exact)")
            negs.append({"match": kind, "text": str(n.get("keyword", "")).strip(), "campaign": n.get("campaign", "*")})
        kws += [{"text": strip_match(k["kw"]), "campaign": g.get("campaign", "")}
                for g in plan.get("ad_groups", []) for k in g.get("keywords", [])]
    for spec in a.negative:
        kind, text = parse_negative(spec)
        negs.append({"match": kind, "text": text, "campaign": a.campaign})
    if not negs:
        raise Bad("no negatives to test: give --negative or a --plan with 'negatives'")
    skipped = 0
    if a.keywords:
        found, skipped = load_keywords(a.keywords, overrides)
        kws += found
    terms, preamble, hidden = load_terms(a.terms, overrides) if a.terms else ([], "", None)
    if not terms and not kws:
        raise Bad("nothing to test against: give --terms and --plan or --keywords")

    if a.terms:
        print(f"search terms: {len(terms)} rows from {a.terms}")
        print(f"report header: {preamble or 'none'}  (check the date range covers all time)")
    if hidden and (hidden["clicks"] or hidden["conv"]):
        print(f"not testable: {hidden['clicks']:g} clicks and {hidden['conv']:g} conversions are on searches "
              "Google does not list (Other search terms)")
    print(f"keywords: {len(kws)}" + (f"  ({skipped} paused or removed left out)" if skipped else ""))
    print("Google also blocks misspellings; this test cannot predict them.\n")

    blocked_any, unchecked, safe = False, [], 0
    for neg in negs:
        label = f"{neg['match']} \"{neg['text']}\" ({'all campaigns' if neg['campaign'] == '*' else neg['campaign']})"
        why = problem_with(neg["text"])
        if why:
            print(f"BLOCKED  {label}: {why}"); blocked_any = True
            continue
        blocked, hit_kws, maybe_t, maybe_k, near_t, near_k, n_t, n_k = evaluate(neg, terms, kws)
        converting = [t for t in blocked if t["conv"] > 0]
        maybe_conv = [t for t in maybe_t if t["conv"] > 0]
        verdict = "BLOCKED" if converting or hit_kws or maybe_conv or maybe_k else "safe"
        if a.terms and not n_t:
            unchecked.append(f"no search term rows for campaign {neg['campaign']!r}")
            verdict = verdict if verdict == "BLOCKED" else "UNTESTED"
        if kws and not n_k:
            unchecked.append(f"no keywords for campaign {neg['campaign']!r}")
            verdict = verdict if verdict == "BLOCKED" else "UNTESTED"
        blocked_any = blocked_any or verdict == "BLOCKED"
        safe += verdict == "safe"
        if a.problems_only and verdict == "safe":
            continue
        print(f"{verdict:8} {label}: blocks {len(blocked)} search term rows, {sum(t['clicks'] for t in blocked):g} clicks, "
              f"cost {sum(t['cost'] for t in blocked):.2f}, conversions {sum(t['conv'] for t in blocked):g}")
        for t in sorted(converting, key=lambda t: -t["conv"]):
            print(f"    converting search blocked: {t['text']!r} ({t['conv']:g} conversions)")
        for k in hit_kws:
            print(f"    active keyword blocked: {k!r}")
        for t in maybe_conv:
            print(f"    may block converting search (hyphen or apostrophe): {t['text']!r} ({t['conv']:g} conversions)")
        for k in maybe_k:
            print(f"    may block active keyword (hyphen or apostrophe): {k!r}")
        show(sorted((t for t in maybe_t if t["conv"] == 0), key=lambda t: -t["cost"]),
             lambda t: f"    may block (hyphen or apostrophe): {t['text']!r} (cost {t['cost']:.2f})", a.all)
        show(sorted((t for t in blocked if t["conv"] == 0), key=lambda t: -t["cost"]),
             lambda t: f"    blocks: {t['text']!r} (cost {t['cost']:.2f})", a.all)
        near = sorted(near_t, key=lambda t: (-t["conv"], -t["cost"]))
        # Converting near spellings are always listed; the cap applies to the rest.
        show(near, lambda t: f"    NEAR, not blocked: {t['text']!r} (cost {t['cost']:.2f}, conversions {t['conv']:g})",
             a.all, max(10, sum(t["conv"] > 0 for t in near)))
        show(near_k, lambda k: f"    NEAR, not blocked: keyword {k!r}", a.all)
        if a.terms and n_t and not blocked:
            print("    note: matches no search in this report")
        if len(tokens(neg["text"])) > 1 and neg["match"] == "broad":
            print("    note: broad blocks these words in any order; check that is intended")

    if a.problems_only:
        print(f"{safe} of {len(negs)} negatives are safe and not listed.")
    if any(ARABIC.search(n["text"]) for n in negs):
        print("\nArabic: Google does not document spelling variants. Add each spelling you want blocked as its own negative.")
    if not a.terms:
        unchecked.append("searches not checked (no --terms report)")
    if not kws:
        unchecked.append("keywords not checked (no --plan or --keywords)")
    print()
    if blocked_any:
        print("BLOCKED: narrow or drop the negatives marked above, then run again.")
        return 1
    if unchecked:
        print("PARTIAL: " + "; ".join(sorted(set(unchecked))))
        return 3
    print("OK")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Bad as e:
        print(f"INPUT ERROR: {e}", file=sys.stderr)
        sys.exit(2)
