"""Shared helpers for the compact-keywords-seo scripts (standard library only).

Language patterns cover English, French and Spanish because the owner's client sites
publish in those three languages. Patterns are heuristics: they label a keyword's
funnel stage from its wording so a human can confirm it against the live SERP.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

# Windows consoles default to cp1252; accented FR/ES keywords would crash print().
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def norm(text: str) -> str:
    """Lowercase, accent-free, single-spaced, punctuation turned into spaces."""
    text = strip_accents((text or "").lower())
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def slugify(text: str) -> str:
    return norm(text).replace(" ", "-")


STOPWORDS = {
    # en
    "a", "an", "the", "for", "from", "in", "on", "of", "to", "with", "and", "or", "near", "me", "my",
    # fr
    "de", "du", "des", "la", "le", "les", "un", "une", "pour", "avec", "depuis", "en", "au", "aux", "et", "a",
    # es
    "el", "los", "las", "una", "uno", "para", "con", "desde", "por", "y", "del", "al",
}


def signature(keyword: str) -> str:
    """Order-free token signature used to spot near-duplicate keywords that belong on one page."""
    tokens = []
    for tok in norm(keyword).split():
        if tok in STOPWORDS or len(tok) < 2:  # drops elided "d'", "l'"
            continue
        if len(tok) > 3 and tok.endswith("s"):
            tok = tok[:-1]
        tokens.append(tok)
    return " ".join(sorted(set(tokens)))


# --- Funnel-stage wording patterns ------------------------------------------------------
# Top of funnel: learning / exploring.
TOP_PATTERNS = [
    r"^how\b", r"^what\b", r"^why\b", r"^when\b", r"^is\b", r"^are\b", r"^can\b", r"^do\b", r"^does\b",
    r"\bhow to\b", r"\bwhat is\b", r"\bthings to do\b", r"\bbest time\b", r"\bguide\b", r"\btips\b",
    r"\bideas\b", r"\bhistory\b", r"\bweather\b", r"\bvisa\b", r"\bsafe\b", r"\bmeaning\b", r"\bblog\b",
    r"^comment\b", r"^pourquoi\b", r"^quand\b", r"^quel", r"\bque faire\b", r"\bquoi faire\b",
    r"\bmeilleure? periode\b", r"\bconseils\b", r"\bhistoire\b", r"\bmeteo\b",
    r"^como\b", r"^que\b", r"^por que\b", r"^cuando\b", r"\bque hacer\b", r"\bmejor epoca\b",
    r"\bconsejos\b", r"\bguia\b", r"\bclima\b",
]
# Middle of funnel: comparing / shortlisting.
MIDDLE_PATTERNS = [
    r"\bbest\b", r"\btop \d+\b", r"\bvs\b", r"\bversus\b", r"\breviews?\b", r"\bcomparison\b",
    r"\bcompare\b", r"\bpros and cons\b", r"\balternatives?\b", r"\bitinerary\b", r"\bworth it\b",
    r"\bmeilleure?s?\b", r"\bcomparatif\b", r"\bavis\b", r"\bitineraire\b",
    r"\bmejor(es)?\b", r"\bopiniones\b", r"\bcomparativa\b", r"\bitinerario\b", r"\bvale la pena\b",
]
# Bottom of funnel: the searcher names the exact solution, often with qualifiers.
BOTTOM_PATTERNS = [
    r"\bbook(ing)?\b", r"\breserv", r"\bprice\b", r"\bprices\b", r"\bcost\b", r"\brates?\b", r"\bhire\b",
    r"\brent(al)?\b", r"\btickets?\b", r"\bprivate\b", r"\bpickup\b", r"\bpick up\b", r"\btransfer\b",
    r"\bday trip\b", r"\btour\b", r"\btours\b", r"\bexcursion", r"\bpackage\b", r"\bservices?\b",
    r"\bcompany\b", r"\bagency\b", r"\bnear me\b", r"\bfrom marrakech\b", r"\bin marrakech\b",
    r"\bprix\b", r"\btarifs?\b", r"\blocation\b", r"\bprivee?\b", r"\bdepuis\b", r"\bavec transfert\b",
    r"\bprise en charge\b", r"\bsejour\b", r"\bbillets?\b", r"\bagence\b",
    r"\bprecio\b", r"\btarifa\b", r"\balquiler\b", r"\bprivad[ao]\b", r"\bdesde\b", r"\bcon recogida\b",
    r"\btraslado\b", r"\bentradas\b", r"\bagencia\b", r"\breservar\b",
]
# Bookable products and qualifiers: a phrase naming one of these (without learning/comparison
# wording) describes something the searcher can buy, so it leans bottom-of-funnel.
PRODUCT_PATTERNS = [
    r"\bfor (groups?|families|family|couples?|kids|children|companies|teams?|students|seniors|beginners)\b",
    r"\bwith (lunch|dinner|breakfast|guide|driver|pickup|transfer|camel|show)\b",
    r"\bdinner\b", r"\bquad\b", r"\bbuggy\b", r"\bcamel ride\b", r"\bballoon\b", r"\bhorse riding\b",
    r"\bcooking class\b", r"\bhammam\b", r"\bmassage\b", r"\bspa\b", r"\briad\b", r"\bguesthouse\b",
    r"\bcamp\b", r"\btrek(king)?\b", r"\bhike\b", r"\bdriver\b", r"\btaxi\b", r"\bclass\b", r"\bworkshop\b",
    r"\bshow\b", r"\bsafari\b", r"\bsurf\b", r"\blessons?\b",
    r"\bdiner\b", r"\bbalade\b", r"\bchameau\b", r"\bmontgolfiere\b", r"\bcours de\b", r"\brandonnee\b",
    r"\bbivouac\b", r"\bchauffeur\b", r"\bpour (groupes?|familles?|enfants|entreprises)\b",
    r"\bcena\b", r"\bpaseo\b", r"\bcamello\b", r"\bglobo\b", r"\bclase de\b", r"\bsenderismo\b",
    r"\bconductor\b", r"\bpara (grupos|familias|ninos|empresas)\b",
]
# High-leverage qualifiers: one sale worth several (groups, events, decision makers).
LEVERAGE_PATTERNS = [
    r"\bgroups?\b", r"\bcorporate\b", r"\bcompany\b", r"\bteam\b", r"\bschool\b", r"\bstudents\b",
    r"\bfamil(y|ies)\b", r"\bwedding\b", r"\bhoneymoon\b", r"\bevent\b", r"\bincentive\b", r"\bagency\b",
    r"\bagencies\b", r"\bprivate\b", r"\bluxury\b", r"\bmulti day\b", r"\b\d+ days?\b",
    r"\bgroupe\b", r"\bentreprise\b", r"\bseminaire\b", r"\bfamille\b", r"\bmariage\b", r"\bluxe\b",
    r"\bgrupo\b", r"\bempresa\b", r"\bfamilia\b", r"\bboda\b", r"\blujo\b",
]

OTA_DOMAINS = {
    "tripadvisor", "getyourguide", "viator", "booking", "airbnb", "expedia", "klook", "civitatis",
    "musement", "headout", "hostelworld", "agoda", "trip.com", "tiqets", "lonelyplanet",
}


def _any(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text) for p in patterns)


def classify_stage(keyword: str) -> str:
    """Return 'top', 'middle', 'bottom' or 'unclear' from the keyword wording alone."""
    k = norm(keyword)
    if not k:
        return "unclear"
    if _any(TOP_PATTERNS, k):
        return "top"
    if _any(MIDDLE_PATTERNS, k):
        return "middle"
    if _any(BOTTOM_PATTERNS, k) or _any(PRODUCT_PATTERNS, k):
        return "bottom"
    return "unclear"


def is_leverage(keyword: str) -> bool:
    return _any(LEVERAGE_PATTERNS, norm(keyword))


def count_otas(domains: str) -> int:
    parts = [p.strip().lower() for p in re.split(r"[;,|\s]+", domains or "") if p.strip()]
    return sum(1 for p in parts if any(o in p for o in OTA_DOMAINS))


# --- CSV helpers --------------------------------------------------------------------------
def read_csv(path: str | Path) -> list[dict]:
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SystemExit(f"Cannot decode {path}")
    # Pick the delimiter from the header line only. csv.Sniffer guesses quote characters from the
    # body and breaks on apostrophes ("d'agafay") or semicolons inside notes.
    header = text.splitlines()[0] if text else ""
    delim = max([",", ";", "\t"], key=header.count)
    dialect = csv.excel_tab if delim == "\t" else csv.excel
    if delim == ";":
        class _Semi(csv.excel):
            delimiter = ";"
        dialect = _Semi
    return [
        {(k or "").strip(): (v or "").strip() for k, v in row.items()}
        for row in csv.DictReader(io.StringIO(text), dialect=dialect)
    ]


def write_csv(path: str | Path, rows: list[dict], fields: list[str]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def to_float(value, default=None):
    if value is None:
        return default
    s = str(value).strip().replace("%", "").replace(" ", "").replace(" ", "")
    if not s or s in {"-", "n/a", "na", "none"}:
        return default
    if s.count(",") == 1 and "." not in s:
        s = s.replace(",", ".")
    s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return default


def emit(obj: dict) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))
