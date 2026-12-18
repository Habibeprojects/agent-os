"""Accumulate every mined value bank into one persistent, searchable library.

A value bank dies with its build folder. This keeps it. Every run appends into a
single append-only JSONL under the user's Obsidian vault, with provenance
(course, source path, date, the goal it was mined for) and a stable content hash
so the same course can be added twice without duplicating.

The payoff is `check`: before mining a new course, it tells you that the
"framework" you just found is one you already banked a year ago, and from where.

Storage (all under --library):
    entries.jsonl   append-only, one JSON record per line, last record per id wins
    index.json      derived summary + id -> line map, safe to delete and rebuild
    *.md            generated Obsidian notes (only ones carrying our generator tag)

Usage:
    python value_library.py add <value_bank.json> --course "Name" [--goal "..."]
    python value_library.py check <value_bank.json> [--threshold 0.45]
    python value_library.py check --text "never charge hourly"
    python value_library.py search "retainer pricing" --type mechanic --since 90d
    python value_library.py stats
    python value_library.py export
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, asdict, field
from datetime import date, timedelta
from pathlib import Path

DEFAULT_LIBRARY = Path(r"C:\Users\you\Documents\Obsidian Vault\30 Resources\course-value-library")

ENTRIES_NAME = "entries.jsonl"
INDEX_NAME = "index.json"
INDEX_NOTE = "Course Value Library"
NOTE_PREFIX = "Course Value - "
GENERATOR = "course-value-library"

# story and hype never transfer (references/source-analysis.md) — banking them dilutes
# every later search. --include lets a deliberate user override.
NOISE_TYPES = ("hype", "story")

TYPE_ORDER = [
    "framework", "mechanic", "exact_input", "number", "conditional",
    "failure", "anti_pattern", "tool", "objection", "story", "hype",
]

TYPE_TITLES = {
    "framework": "Frameworks and named models",
    "mechanic": "Mechanics and procedures",
    "exact_input": "Exact inputs (prompts, templates, commands)",
    "number": "Numbers, prices and thresholds",
    "conditional": "Conditionals and exceptions",
    "failure": "Failure modes",
    "anti_pattern": "Anti-patterns (what not to do)",
    "tool": "Tools and platforms named",
    "objection": "Objections pre-empted",
    "story": "Stories (do NOT transfer)",
    "hype": "HYPE — unverified claims",
}

STOPWORDS = set(
    """the a an and or but if then so to of in on at for with from by is are was were be been being
    this that these those it its you your we our i me my he she they them there here what which who
    how when where why do does did doing done have has had having will would can could should may
    might just really very much more most some any all no not don't want going get got go goes make
    makes made like okay right yeah know think see say says said thing things way ways lot lots
    actually basically literally gonna wanna kind sort stuff""".split()
)

WORD_RE = re.compile(r"[a-z0-9][a-z0-9'\-]*")
INVALID_FS = re.compile(r'[<>:"/\\|?*\[\]#^\x00-\x1f]')


class LibraryError(Exception):
    """Anything that must stop the run with a readable reason."""


# ---------------------------------------------------------------------------
# normalization and similarity — standard library only, no vectors
# ---------------------------------------------------------------------------

def stem(word: str) -> str:
    """Crude suffix strip so 'charging', 'charges' and 'charge' land on one key."""
    w = word
    if w.endswith("'s"):
        w = w[:-2]
    if len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
    elif len(w) > 4 and w.endswith("ed"):
        w = w[:-2]
    elif len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    if len(w) > 4 and w.endswith("e"):
        w = w[:-1]
    return w


def tokenize(text: str) -> list[str]:
    """Content words in order, stemmed. Order is kept so shingles mean something."""
    out: list[str] = []
    for w in WORD_RE.findall(text.lower()):
        if w in STOPWORDS or len(w) < 2:
            continue
        s = stem(w)
        if s and s not in STOPWORDS:
            out.append(s)
    return out


def shingles(tokens: list[str], n: int = 3) -> set[str]:
    if len(tokens) < n:
        return set()
    return {" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def dice(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return 2 * len(a & b) / (len(a) + len(b))


def similarity(a_tokens: list[str], b_tokens: list[str]) -> float:
    """0..1. Token overlap carries it; shingles reward surviving word order."""
    ta, tb = set(a_tokens), set(b_tokens)
    tok = dice(ta, tb)
    sa, sb = shingles(a_tokens), shingles(b_tokens)
    if not sa or not sb:
        return round(tok, 4)
    return round(0.7 * tok + 0.3 * dice(sa, sb), 4)


def content_hash(course: str, kind: str, text: str) -> str:
    """Stable per (course, type, claim). Re-adding the same bank re-derives it."""
    key = "|".join([
        re.sub(r"\s+", " ", course.strip().lower()),
        kind.strip().lower(),
        " ".join(tokenize(text)) or re.sub(r"\W+", "", text.lower()),
    ])
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# storage
# ---------------------------------------------------------------------------

@dataclass
class Entry:
    id: str
    course: str
    type: str
    lesson: str
    timestamp: str
    text: str
    goal: str | None = None
    goal_hit: bool = False
    source: str = ""
    added: str = ""
    updated: str = ""
    rev: int = 1

    def citation(self) -> str:
        return f"{self.course} / {self.lesson} @ {self.timestamp or '--'}"

    def provenance(self) -> tuple:
        return (self.lesson, self.timestamp, self.goal, self.goal_hit, self.source)


@dataclass
class Library:
    root: Path
    entries: dict[str, Entry] = field(default_factory=dict)
    lines: int = 0

    @property
    def jsonl(self) -> Path:
        return self.root / ENTRIES_NAME

    @property
    def index(self) -> Path:
        return self.root / INDEX_NAME

    def ordered(self) -> list[Entry]:
        return list(self.entries.values())

    def courses(self) -> list[str]:
        seen: list[str] = []
        for e in self.entries.values():
            if e.course not in seen:
                seen.append(e.course)
        return sorted(seen)


def load_library(root: Path, create: bool = False) -> Library:
    if not root.exists():
        if not create:
            raise LibraryError(
                f"Library root does not exist: {root}. Run `add` first, or pass --library."
            )
        if not root.parent.exists():
            raise LibraryError(
                f"Cannot create library: parent folder is missing: {root.parent}"
            )
        try:
            root.mkdir(parents=True)
        except OSError as exc:
            raise LibraryError(f"Cannot create library root {root}: {exc}") from exc
    if not root.is_dir():
        raise LibraryError(f"Library root is not a folder: {root}")

    lib = Library(root=root)
    if not lib.jsonl.exists():
        if not create:
            raise LibraryError(
                f"No {ENTRIES_NAME} in {root}. Nothing has been added to this library yet."
            )
        return lib

    for n, line in enumerate(lib.jsonl.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            raise LibraryError(f"{lib.jsonl} line {n} is not valid JSON: {exc}") from exc
        if not isinstance(rec, dict) or "id" not in rec:
            raise LibraryError(f"{lib.jsonl} line {n} is not an entry record")
        known = {f for f in Entry.__dataclass_fields__}
        lib.entries[rec["id"]] = Entry(**{k: v for k, v in rec.items() if k in known})
        lib.lines = n
    return lib


def assert_writable(root: Path) -> None:
    probe = root / ".write-probe"
    try:
        probe.write_text("", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        raise LibraryError(f"Library root is not writable: {root} ({exc})") from exc


def append_entries(lib: Library, records: list[Entry]) -> None:
    if not records:
        return
    assert_writable(lib.root)
    payload = "".join(
        json.dumps(asdict(r), ensure_ascii=False, sort_keys=True) + "\n" for r in records
    )
    with lib.jsonl.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(payload)
    lib.lines += len(records)


def write_index(lib: Library) -> dict:
    by_course: dict[str, dict] = {}
    for e in lib.entries.values():
        c = by_course.setdefault(e.course, {
            "entries": 0, "by_type": {}, "goals": [], "sources": [],
            "first_added": e.added, "last_added": e.added,
        })
        c["entries"] += 1
        c["by_type"][e.type] = c["by_type"].get(e.type, 0) + 1
        if e.goal and e.goal not in c["goals"]:
            c["goals"].append(e.goal)
        if e.source and e.source not in c["sources"]:
            c["sources"].append(e.source)
        if e.added and e.added < c["first_added"]:
            c["first_added"] = e.added
        if e.added and e.added > c["last_added"]:
            c["last_added"] = e.added

    payload = {
        "version": 1,
        "generated": date.today().isoformat(),
        "entry_count": len(lib.entries),
        "line_count": lib.lines,
        "course_count": len(by_course),
        "by_type": {
            k: sum(1 for e in lib.entries.values() if e.type == k)
            for k in TYPE_ORDER
            if any(e.type == k for e in lib.entries.values())
        },
        "courses": dict(sorted(by_course.items())),
        "note": f"Derived from {ENTRIES_NAME}. Safe to delete; the next add rebuilds it.",
    }
    lib.index.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


# ---------------------------------------------------------------------------
# ingestion
# ---------------------------------------------------------------------------

def read_bank(path: Path) -> tuple[list[dict], dict]:
    if not path.exists():
        raise LibraryError(f"Value bank not found: {path}")
    raw = path.read_text(encoding="utf-8", errors="ignore").strip()
    if not raw:
        raise LibraryError(f"Value bank is empty: {path}")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LibraryError(f"Value bank is not valid JSON: {path} ({exc})") from exc

    if isinstance(data, list):
        cands, meta = data, {}
    elif isinstance(data, dict):
        cands, meta = data.get("candidates"), data
    else:
        raise LibraryError(f"Unexpected JSON shape in {path}: expected object or list")

    if not isinstance(cands, list):
        raise LibraryError(f"No 'candidates' list in {path} — is this a value_bank.json?")
    if not cands:
        raise LibraryError(f"Value bank has zero candidates: {path}")
    clean = [c for c in cands if isinstance(c, dict) and str(c.get("text", "")).strip()]
    if not clean:
        raise LibraryError(f"No candidate carries usable 'text': {path}")
    return clean, meta


def derive_course(bank_path: Path, meta: dict) -> str:
    source = meta.get("input") or str(bank_path)
    parts = [p for p in Path(source).parts if p not in ("\\", "/")]
    skip = {"transcripts", "build", "out", "output", "value_bank.json"}
    for part in reversed(parts):
        if part.lower() in skip or part.lower().endswith(".json"):
            continue
        if re.fullmatch(r"[a-z]:", part.lower()):
            break
        return part
    return bank_path.stem


def build_entries(cands: list[dict], course: str, goal: str | None, source: str,
                  when: str, include: set[str], min_words: int) -> tuple[list[Entry], dict]:
    """Filter noise, then hash. Returns (entries, filtered counts)."""
    filtered = {"noise_type": 0, "too_short": 0, "duplicate_in_bank": 0}
    seen: set[str] = set()
    out: list[Entry] = []
    for c in cands:
        kind = str(c.get("type") or "unclassified").strip().lower()
        text = re.sub(r"\s+", " ", str(c["text"])).strip()
        if kind in NOISE_TYPES and kind not in include:
            filtered["noise_type"] += 1
            continue
        if len(text.split()) < min_words:
            filtered["too_short"] += 1
            continue
        eid = content_hash(course, kind, text)
        if eid in seen:
            filtered["duplicate_in_bank"] += 1
            continue
        seen.add(eid)
        out.append(Entry(
            id=eid,
            course=course,
            type=kind,
            lesson=str(c.get("lesson") or "?"),
            timestamp=str(c.get("timestamp") or ""),
            text=text,
            goal=goal,
            goal_hit=bool(c.get("goal_hit")),
            source=source,
            added=when,
            updated=when,
        ))
    return out, filtered


# ---------------------------------------------------------------------------
# matching
# ---------------------------------------------------------------------------

def token_map(entries: list[Entry]) -> tuple[dict[str, list[Entry]], dict[str, list[str]]]:
    """Inverted index for blocking, plus each entry's token list."""
    postings: dict[str, list[Entry]] = {}
    toks: dict[str, list[str]] = {}
    for e in entries:
        t = tokenize(e.text)
        toks[e.id] = t
        for w in set(t):
            postings.setdefault(w, []).append(e)
    return postings, toks


def candidates_for(tokens: list[str], postings: dict[str, list[Entry]], total: int) -> list[Entry]:
    cap = max(60, total // 5)
    found: dict[str, Entry] = {}
    for w in set(tokens):
        bucket = postings.get(w) or []
        if len(bucket) > cap:
            continue
        for e in bucket:
            found[e.id] = e
    return list(found.values())


def matches_against(tokens: list[str], pool: list[Entry], pool_tokens: dict[str, list[str]],
                    postings: dict[str, list[Entry]], threshold: float,
                    exclude_course: str | None = None, top: int = 5) -> list[tuple[float, Entry]]:
    hits: list[tuple[float, Entry]] = []
    for other in candidates_for(tokens, postings, len(pool)):
        if exclude_course and other.course == exclude_course:
            continue
        score = similarity(tokens, pool_tokens[other.id])
        if score >= threshold:
            hits.append((score, other))
    hits.sort(key=lambda kv: (-kv[0], kv[1].course, kv[1].lesson))
    return hits[:top]


def cross_course_clusters(lib: Library, threshold: float) -> list[dict]:
    """Group similar claims that come from different courses. Union-find, small n."""
    entries = lib.ordered()
    postings, toks = token_map(entries)
    parent: dict[str, str] = {e.id: e.id for e in entries}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    pairs: dict[tuple[str, str], float] = {}
    for e in entries:
        for other in candidates_for(toks[e.id], postings, len(entries)):
            if other.id == e.id or other.course == e.course:
                continue
            key = (e.id, other.id) if e.id < other.id else (other.id, e.id)
            if key in pairs:
                continue
            score = similarity(toks[e.id], toks[other.id])
            if score >= threshold:
                pairs[key] = score
                union(e.id, other.id)

    groups: dict[str, list[Entry]] = {}
    for e in entries:
        groups.setdefault(find(e.id), []).append(e)

    out: list[dict] = []
    for members in groups.values():
        courses = sorted({m.course for m in members})
        if len(courses) < 2:
            continue
        scores = [s for (a, b), s in pairs.items()
                  if any(m.id == a for m in members) and any(m.id == b for m in members)]
        members.sort(key=lambda m: (m.course, m.lesson))
        out.append({
            "courses": courses,
            "course_count": len(courses),
            "entry_count": len(members),
            "min_similarity": round(min(scores), 4) if scores else 0.0,
            "claim": max(members, key=lambda m: len(m.text)).text,
            "types": sorted({m.type for m in members}),
            "members": [{
                "id": m.id, "course": m.course, "type": m.type,
                "citation": m.citation(), "added": m.added, "text": m.text,
            } for m in members],
        })
    out.sort(key=lambda g: (-g["course_count"], -g["entry_count"]))
    return out


REPEAT_CAVEAT = (
    "A claim repeated across independent courses is convention or copying. "
    "It is not evidence that the claim is true — verify it yourself before teaching it."
)


# ---------------------------------------------------------------------------
# filters shared by search / stats
# ---------------------------------------------------------------------------

def parse_since(value: str | None) -> str | None:
    if not value:
        return None
    v = value.strip().lower()
    m = re.fullmatch(r"(\d+)\s*([dwmy])", v)
    if m:
        n = int(m.group(1))
        days = {"d": 1, "w": 7, "m": 30, "y": 365}[m.group(2)] * n
        return (date.today() - timedelta(days=days)).isoformat()
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError as exc:
        raise LibraryError(f"--since must be YYYY-MM-DD or like 30d / 6m / 1y, got {value!r}") from exc


def apply_filters(entries: list[Entry], types: list[str] | None, course: str | None,
                  since: str | None) -> list[Entry]:
    out = entries
    if types:
        wanted = {t.strip().lower() for t in types}
        out = [e for e in out if e.type in wanted]
    if course:
        needle = course.strip().lower()
        out = [e for e in out if needle in e.course.lower()]
    if since:
        out = [e for e in out if (e.added or "0000") >= since]
    return out


# ---------------------------------------------------------------------------
# subcommands
# ---------------------------------------------------------------------------

def cmd_add(args) -> int:
    bank = Path(args.bank).expanduser().resolve()
    cands, meta = read_bank(bank)
    course = (args.course or derive_course(bank, meta)).strip()
    if not course:
        raise LibraryError("Could not determine a course name — pass --course.")
    goal = args.goal or meta.get("goal")
    when = args.date or date.today().isoformat()
    try:
        date.fromisoformat(when)
    except ValueError as exc:
        raise LibraryError(f"--date must be YYYY-MM-DD, got {when!r}") from exc

    include = {t.strip().lower() for t in (args.include or "").split(",") if t.strip()}
    incoming, filtered = build_entries(
        cands, course, goal, str(bank), when, include, args.min_words
    )
    if not incoming:
        raise LibraryError(
            f"Every candidate in {bank} was filtered out "
            f"({filtered}). Lower --min-words or pass --include hype,story."
        )

    lib = load_library(library_root(args), create=True)
    prior = [e for e in lib.ordered() if e.course != course]
    postings, toks = token_map(prior)

    added, updated, skipped = [], [], []
    for e in incoming:
        old = lib.entries.get(e.id)
        if old is None:
            added.append(e)
        elif old.provenance() != e.provenance():
            e.added = old.added or when
            e.updated = when
            e.rev = old.rev + 1
            updated.append(e)
        else:
            skipped.append(e)

    written = added + updated
    if not args.dry_run:
        for e in written:
            lib.entries[e.id] = e
        append_entries(lib, written)
        write_index(lib)

    echoes = []
    if not args.no_check and prior:
        for e in incoming:
            for score, other in matches_against(
                tokenize(e.text), prior, toks, postings, args.threshold, top=2
            ):
                echoes.append({
                    "similarity": score,
                    "incoming": e.citation(),
                    "text": e.text,
                    "already_have": other.citation(),
                    "already_added": other.added,
                    "message": f"You already have this {other.type} from {other.course} ({other.added}).",
                })
        echoes.sort(key=lambda h: -h["similarity"])

    return emit({
        "status": "ok",
        "action": "add" + (" (dry run)" if args.dry_run else ""),
        "library": str(lib.root),
        "course": course,
        "goal": goal,
        "source": str(bank),
        "date": when,
        "incoming": len(incoming),
        "added": len(added),
        "updated": len(updated),
        "skipped_identical": len(skipped),
        "filtered": filtered,
        "library_entries": len(lib.entries),
        "library_courses": len(lib.courses()),
        "already_in_library": len(echoes),
        "echoes": echoes[:args.top],
        "next": "Run `check` before mining the next course, then `export` to refresh the Obsidian notes.",
    })


def cmd_check(args) -> int:
    lib = load_library(library_root(args))
    pool = lib.ordered()
    postings, toks = token_map(pool)

    if args.text:
        probes = [Entry(id="probe", course=args.course or "(incoming)", type="?",
                        lesson="(free text)", timestamp="", text=args.text)]
        course = args.course
    else:
        bank = Path(args.bank).expanduser().resolve()
        cands, meta = read_bank(bank)
        course = (args.course or derive_course(bank, meta)).strip()
        include = {t.strip().lower() for t in (args.include or "").split(",") if t.strip()}
        probes, _filtered = build_entries(
            cands, course, args.goal or meta.get("goal"), str(bank),
            date.today().isoformat(), include, args.min_words
        )

    hits = []
    for probe in probes:
        found = matches_against(
            tokenize(probe.text), pool, toks, postings, args.threshold,
            exclude_course=course if not args.include_same_course else None,
            top=args.per_entry,
        )
        for score, other in found:
            hits.append({
                "similarity": score,
                "incoming_type": probe.type,
                "incoming": probe.citation() if probe.id != "probe" else probe.text,
                "incoming_text": probe.text,
                "message": f"You already have this {other.type} from {other.course} ({other.added}).",
                "already_have": other.citation(),
                "already_have_type": other.type,
                "already_have_text": other.text,
                "goal_mined_for": other.goal,
                "source": other.source,
            })
    hits.sort(key=lambda h: -h["similarity"])

    matched_probes = len({h["incoming_text"] for h in hits})
    return emit({
        "status": "ok",
        "action": "check",
        "library": str(lib.root),
        "library_entries": len(pool),
        "threshold": args.threshold,
        "checked": len(probes),
        "with_matches": matched_probes,
        "novel": len(probes) - matched_probes,
        "match_count": len(hits),
        "matches": hits[:args.top],
        "note": REPEAT_CAVEAT,
    })


def cmd_search(args) -> int:
    lib = load_library(library_root(args))
    since = parse_since(args.since)
    pool = apply_filters(lib.ordered(), args.type, args.course, since)
    if not pool:
        return emit({
            "status": "ok", "action": "search", "library": str(lib.root),
            "query": args.query, "results": [], "result_count": 0,
            "note": "No entry survived the filters.",
        })

    q = tokenize(args.query)
    if not q:
        raise LibraryError(f"Query has no searchable words: {args.query!r}")

    docs = {e.id: tokenize(e.text) for e in pool}
    df: dict[str, int] = {}
    for toks in docs.values():
        for w in set(toks):
            df[w] = df.get(w, 0) + 1
    n = len(pool)

    results = []
    for e in pool:
        toks = docs[e.id]
        tset = set(toks)
        overlap = [w for w in set(q) if w in tset]
        if not overlap:
            continue
        # idf-weighted overlap, normalized by how much of the query was matched
        idf = sum(1.0 + (n / max(df.get(w, 1), 1)) ** 0.5 for w in overlap)
        coverage = len(overlap) / len(set(q))
        phrase = 0.0
        if len(q) > 1 and " ".join(q) in " ".join(toks):
            phrase = 2.0
        score = round(idf * (0.4 + 0.6 * coverage) + phrase + similarity(q, toks), 4)
        results.append((score, e, overlap))

    results.sort(key=lambda r: (-r[0], r[1].course, r[1].lesson))
    return emit({
        "status": "ok",
        "action": "search",
        "library": str(lib.root),
        "query": args.query,
        "filters": {"type": args.type, "course": args.course, "since": since},
        "searched": n,
        "result_count": len(results),
        "results": [{
            "score": s,
            "citation": e.citation(),
            "type": e.type,
            "text": e.text,
            "matched_terms": sorted(ov),
            "goal_mined_for": e.goal,
            "added": e.added,
            "source": e.source,
        } for s, e, ov in results[:args.limit]],
    })


def cmd_stats(args) -> int:
    lib = load_library(library_root(args))
    entries = lib.ordered()

    by_type = {k: sum(1 for e in entries if e.type == k) for k in TYPE_ORDER}
    by_type = {k: v for k, v in by_type.items() if v}
    for e in entries:
        if e.type not in by_type:
            by_type[e.type] = by_type.get(e.type, 0) + 1

    by_course: dict[str, dict] = {}
    for e in entries:
        c = by_course.setdefault(e.course, {"entries": 0, "goals": [], "first_added": e.added,
                                            "last_added": e.added, "by_type": {}})
        c["entries"] += 1
        c["by_type"][e.type] = c["by_type"].get(e.type, 0) + 1
        if e.goal and e.goal not in c["goals"]:
            c["goals"].append(e.goal)
        c["first_added"] = min(c["first_added"] or e.added, e.added or "9999")
        c["last_added"] = max(c["last_added"] or e.added, e.added or "0000")

    months: dict[str, int] = {}
    for e in entries:
        if e.added:
            months[e.added[:7]] = months.get(e.added[:7], 0) + 1
    growth = []
    running = 0
    for month in sorted(months):
        running += months[month]
        growth.append({"month": month, "added": months[month], "running_total": running})

    clusters = cross_course_clusters(lib, args.threshold)
    return emit({
        "status": "ok",
        "action": "stats",
        "library": str(lib.root),
        "entries": len(entries),
        "courses": len(by_course),
        "jsonl_lines": lib.lines,
        "by_type": dict(sorted(by_type.items(), key=lambda kv: -kv[1])),
        "by_course": dict(sorted(by_course.items())),
        "growth": growth,
        "repeat_threshold": args.threshold,
        "repeated_across_courses": len(clusters),
        "most_repeated": [{
            "courses": g["courses"],
            "course_count": g["course_count"],
            "types": g["types"],
            "min_similarity": g["min_similarity"],
            "claim": g["claim"],
            "citations": [m["citation"] for m in g["members"]],
        } for g in clusters[:args.top]],
        "how_to_read_repeats": REPEAT_CAVEAT,
    })


# ---------------------------------------------------------------------------
# export — generated Obsidian notes, and nothing else in the vault is touched
# ---------------------------------------------------------------------------

def yaml_str(value) -> str:
    """Single-quoted YAML scalar: no escape sequences, so Windows paths survive."""
    return "'" + str(value).replace("'", "''") + "'"


def note_name(course: str) -> str:
    clean = INVALID_FS.sub(" ", course)
    clean = re.sub(r"\s+", " ", clean).strip().strip(".")
    return f"{NOTE_PREFIX}{clean or 'untitled'}"


def is_ours(path: Path) -> bool:
    if not path.exists():
        return True
    head = path.read_text(encoding="utf-8", errors="ignore")[:600]
    return f"generator: {GENERATOR}" in head


def md_inline(text: str) -> str:
    """Neutralize markdown/wikilink syntax so quoted source text renders as text."""
    return text.replace("[[", "[ [").replace("]]", "] ]").replace("|", "\\|")


def course_note(course: str, entries: list[Entry], echoes: list[dict]) -> str:
    goals = sorted({e.goal for e in entries if e.goal})
    sources = sorted({e.source for e in entries if e.source})
    added = sorted({e.added for e in entries if e.added})
    counts: dict[str, int] = {}
    for e in entries:
        counts[e.type] = counts.get(e.type, 0) + 1

    lines = [
        "---",
        f"type: {GENERATOR}-course",
        f"generator: {GENERATOR}",
        f"course: {yaml_str(course)}",
        f"entries: {len(entries)}",
        f"first_added: {added[0] if added else ''}",
        f"last_added: {added[-1] if added else ''}",
    ]
    if goals:
        lines.append("mined_for:")
        lines += [f"  - {yaml_str(g)}" for g in goals]
    if sources:
        lines.append("sources:")
        lines += [f"  - {yaml_str(s)}" for s in sources]
    lines += [
        "tags:",
        "  - course-value-library",
        "  - courses",
        "---",
        "",
        f"# {note_name(course)}",
        "",
        f"Index: [[{INDEX_NOTE}]]",
        "",
        f"**{len(entries)} banked entries** from *{course}*"
        + (f", mined for {', '.join(goals)}" if goals else "")
        + f". Added {added[0] if added else 'unknown'}.",
        "",
        "Every line is source material with its citation. It is not the source's text to reuse —"
        " re-express it before it reaches a script.",
        "",
        "| Type | Entries |",
        "|---|---|",
    ]
    for kind in TYPE_ORDER + sorted(k for k in counts if k not in TYPE_ORDER):
        if counts.get(kind):
            lines.append(f"| {kind} | {counts[kind]} |")
    lines.append("")

    for kind in TYPE_ORDER + sorted(k for k in counts if k not in TYPE_ORDER):
        items = [e for e in entries if e.type == kind]
        if not items:
            continue
        lines += [f"## {TYPE_TITLES.get(kind, kind)}", ""]
        for e in sorted(items, key=lambda x: (x.lesson, x.timestamp)):
            star = " (on goal)" if e.goal_hit else ""
            lines.append(f"- `{e.lesson} @ {e.timestamp or '--'}`{star} — {md_inline(e.text)}")
        lines.append("")

    if echoes:
        lines += [
            "## Also seen in other courses",
            "",
            REPEAT_CAVEAT,
            "",
        ]
        for item in echoes:
            lines.append(f"- `{item['lesson']} @ {item['timestamp'] or '--'}` — {md_inline(item['text'])}")
            for other in item["others"]:
                lines.append(
                    f"    - {other['similarity']} similar to [[{note_name(other['course'])}]]"
                    f" `{other['lesson']} @ {other['timestamp'] or '--'}` ({other['added']})"
                )
        lines.append("")

    lines += ["---", "", f"Generated by `value_library.py export`. Edits here are overwritten.", ""]
    return "\n".join(lines)


def index_note(lib: Library, clusters: list[dict], growth: list[dict]) -> str:
    entries = lib.ordered()
    counts: dict[str, int] = {}
    for e in entries:
        counts[e.type] = counts.get(e.type, 0) + 1

    per_course: dict[str, list[Entry]] = {}
    for e in entries:
        per_course.setdefault(e.course, []).append(e)

    lines = [
        "---",
        f"type: {GENERATOR}-index",
        f"generator: {GENERATOR}",
        f"entries: {len(entries)}",
        f"courses: {len(per_course)}",
        f"updated: {date.today().isoformat()}",
        "tags:",
        "  - course-value-library",
        "  - courses",
        "---",
        "",
        f"# {INDEX_NOTE}",
        "",
        "Everything `course-script-builder` has ever mined, in one place. Search here"
        " before mining a new course — half of what a course teaches is usually already banked.",
        "",
        "## Courses",
        "",
        "| Course | Entries | Mined for | First added | Last added |",
        "|---|---|---|---|---|",
    ]
    for course in sorted(per_course):
        items = per_course[course]
        goals = sorted({e.goal for e in items if e.goal})
        added = sorted({e.added for e in items if e.added})
        lines.append(
            f"| [[{note_name(course)}]] | {len(items)} | {md_inline(', '.join(goals)) or '—'} "
            f"| {added[0] if added else '—'} | {added[-1] if added else '—'} |"
        )

    lines += ["", "## Entries by type", "", "| Type | Entries |", "|---|---|"]
    for kind in TYPE_ORDER + sorted(k for k in counts if k not in TYPE_ORDER):
        if counts.get(kind):
            lines.append(f"| {TYPE_TITLES.get(kind, kind)} | {counts[kind]} |")

    if growth:
        lines += ["", "## Growth", "", "| Month | Added | Running total |", "|---|---|---|"]
        for g in growth:
            lines.append(f"| {g['month']} | {g['added']} | {g['running_total']} |")

    lines += ["", "## Repeated across courses", ""]
    if clusters:
        lines += [REPEAT_CAVEAT, ""]
        for g in clusters:
            links = ", ".join(f"[[{note_name(c)}]]" for c in g["courses"])
            lines.append(f"- **{g['course_count']} courses** — {md_inline(g['claim'])}")
            lines.append(f"    - {links}")
            for m in g["members"]:
                lines.append(f"    - `{m['citation']}` ({m['type']}, added {m['added']})")
    else:
        lines.append("Nothing repeats across courses yet.")

    lines += [
        "",
        "## Using this library",
        "",
        "```text",
        "value_library.py check <new value_bank.json>    # what do I already have?",
        "value_library.py search \"pricing retainer\"      # before scripting a lesson",
        "value_library.py add <value_bank.json> --course \"Name\"",
        "value_library.py stats",
        "value_library.py export",
        "```",
        "",
        "Doctrine: `references/source-analysis.md` §9 in the `course-script-builder` skill.",
        "",
        "---",
        "",
        "Generated by `value_library.py export`. Edits here are overwritten.",
        "",
    ]
    return "\n".join(lines)


def cmd_export(args) -> int:
    lib = load_library(library_root(args))
    out_dir = Path(args.out).expanduser().resolve() if args.out else lib.root
    if not out_dir.exists():
        raise LibraryError(f"Export folder does not exist: {out_dir}")
    assert_writable(out_dir)

    entries = lib.ordered()
    clusters = cross_course_clusters(lib, args.threshold)

    # per-course echo lists, derived from the same clusters
    echo_by_course: dict[str, list[dict]] = {}
    for g in clusters:
        for m in g["members"]:
            others = [o for o in g["members"] if o["course"] != m["course"]]
            if not others:
                continue
            e = lib.entries[m["id"]]
            echo_by_course.setdefault(m["course"], []).append({
                "lesson": e.lesson, "timestamp": e.timestamp, "text": e.text,
                "others": [{
                    "course": o["course"],
                    "lesson": lib.entries[o["id"]].lesson,
                    "timestamp": lib.entries[o["id"]].timestamp,
                    "added": o["added"],
                    "similarity": g["min_similarity"],
                } for o in others],
            })

    months: dict[str, int] = {}
    for e in entries:
        if e.added:
            months[e.added[:7]] = months.get(e.added[:7], 0) + 1
    growth, running = [], 0
    for month in sorted(months):
        running += months[month]
        growth.append({"month": month, "added": months[month], "running_total": running})

    per_course: dict[str, list[Entry]] = {}
    for e in entries:
        per_course.setdefault(e.course, []).append(e)

    written, blocked = [], []
    for course, items in sorted(per_course.items()):
        path = out_dir / f"{note_name(course)}.md"
        if not is_ours(path):
            blocked.append(str(path))
            continue
        path.write_text(course_note(course, items, echo_by_course.get(course, [])), encoding="utf-8")
        written.append(str(path))

    idx = out_dir / f"{INDEX_NOTE}.md"
    if is_ours(idx):
        idx.write_text(index_note(lib, clusters, growth), encoding="utf-8")
        written.append(str(idx))
    else:
        blocked.append(str(idx))

    return emit({
        "status": "ok" if not blocked else "partial",
        "action": "export",
        "library": str(lib.root),
        "out": str(out_dir),
        "notes_written": len(written),
        "files": written,
        "blocked_not_generated_by_us": blocked,
        "courses": len(per_course),
        "entries": len(entries),
        "repeated_across_courses": len(clusters),
        "note": "Only files carrying `generator: course-value-library` are overwritten. "
                "Nothing is ever deleted.",
    }, 0 if not blocked else 5)


# ---------------------------------------------------------------------------
# cli
# ---------------------------------------------------------------------------

def emit(payload: dict, code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


def library_root(args) -> Path:
    return Path(args.library).expanduser().resolve()


def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--library", default=str(DEFAULT_LIBRARY),
                   help=f"Library root (default: {DEFAULT_LIBRARY})")


def main(argv) -> int:
    p = argparse.ArgumentParser(
        description="Persistent cross-course value library for course-script-builder."
    )
    subs = p.add_subparsers(dest="command", required=True)

    a = subs.add_parser("add", help="Ingest a value_bank.json into the library")
    add_common(a)
    a.add_argument("bank", help="Path to value_bank.json (or a merged bank)")
    a.add_argument("--course", help="Course name. Defaults to the source folder name")
    a.add_argument("--goal", help="What it was mined for. Defaults to the bank's own goal")
    a.add_argument("--date", help="Date added, YYYY-MM-DD (default: today). For backfills")
    a.add_argument("--include", help="Comma list of normally-filtered types to keep (hype,story)")
    a.add_argument("--min-words", type=int, default=6,
                   help="Drop candidates shorter than this many words (default: 6)")
    a.add_argument("--threshold", type=float, default=0.45,
                   help="Similarity threshold for the echo report (default: 0.45)")
    a.add_argument("--top", type=int, default=15, help="Echoes to print (default: 15)")
    a.add_argument("--no-check", action="store_true", help="Skip the already-have report")
    a.add_argument("--dry-run", action="store_true", help="Report only, write nothing")
    a.set_defaults(func=cmd_add)

    c = subs.add_parser("check", help="What does the library already hold like this?")
    add_common(c)
    c.add_argument("bank", nargs="?", help="value_bank.json to check (or use --text)")
    c.add_argument("--text", help="Check one free-text claim instead of a bank")
    c.add_argument("--course", help="Course name of the incoming bank (excluded from matches)")
    c.add_argument("--goal")
    c.add_argument("--include", help="Comma list of normally-filtered types to keep")
    c.add_argument("--min-words", type=int, default=6)
    c.add_argument("--threshold", type=float, default=0.45,
                   help="0..1 similarity floor (default: 0.45)")
    c.add_argument("--per-entry", type=int, default=3, help="Matches per incoming entry")
    c.add_argument("--top", type=int, default=25, help="Matches to print (default: 25)")
    c.add_argument("--include-same-course", action="store_true",
                   help="Also match entries from the same course name")
    c.set_defaults(func=cmd_check)

    s = subs.add_parser("search", help="Free-text search across the whole library")
    add_common(s)
    s.add_argument("query")
    s.add_argument("--type", action="append", help="Filter by type (repeatable)")
    s.add_argument("--course", help="Substring match on course name")
    s.add_argument("--since", help="YYYY-MM-DD, or 30d / 6m / 1y")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_search)

    st = subs.add_parser("stats", help="What the library holds, and what repeats")
    add_common(st)
    st.add_argument("--threshold", type=float, default=0.45,
                    help="Similarity floor for cross-course repeats (default: 0.45)")
    st.add_argument("--top", type=int, default=15)
    st.set_defaults(func=cmd_stats)

    ex = subs.add_parser("export", help="Write Obsidian notes (one per course + index)")
    add_common(ex)
    ex.add_argument("--out", help="Folder for the notes. Defaults to the library root")
    ex.add_argument("--threshold", type=float, default=0.45)
    ex.set_defaults(func=cmd_export)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except LibraryError as exc:
        return emit({"status": "error", "command": args.command, "error": str(exc)}, 2)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
