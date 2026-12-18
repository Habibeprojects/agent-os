"""Cross-reference several value banks and find what the sources agree on.

Mining one course caps the user at "derivative of that course". Mining three to
five and cross-referencing them answers four different questions:

  consensus      — what the field treats as settled. Cover it or lose credibility.
  unique-to-one  — one creator's edge, or one creator's unverified opinion.
  contradictions — where sources disagree. This is the user's teaching moment.
  gaps           — what nobody covers. This is the user's differentiation.

Consumes value_bank.json files written by extract_value.py. Standard library
only: similarity is lexical (lemmatized token sets, word bigrams, character
shingles), not semantic — see references/source-analysis.md §7 for what that misses.

Usage:
    python merge_sources.py <bank-or-folder> <bank-or-folder> [more...] --out <folder>
    python merge_sources.py a\\build b\\build c\\build --out merged --label alpha --label beta --label gamma
    python merge_sources.py a b c --out merged --must-cover "client onboarding, refund policy"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# vocabulary
# ---------------------------------------------------------------------------

STOPWORDS = set(
    """the a an and or but if then so to of in on at for with from by is are was were be been being
    this that these those it its you your we our i me my he she they them there here what which who
    how when where why do does did doing done have has had having will would can could should may
    might just really very much more most some any all want going get got go goes make makes made
    like okay right yeah know think see say says said thing things way ways lot lots actually
    basically literally gonna wanna kind sort stuff im ive youre thats theres lets one two also
    because about into out up down over under again still even own same than too as""".split()
)

# Filler that carries no claim. Dropped before anything is compared.
FILLER = set(
    """um uh er ah hmm mmm okay ok alright well anyway obviously honestly literally seriously
    basically frankly essentially simply clearly guys folks everybody everyone listen look see
    remember now today here again""".split()
)

# Negation is stripped from the similarity tokens ON PURPOSE: "never charge
# hourly" and "charge hourly" must land in the SAME cluster so the contradiction
# detector can see them side by side. Polarity is tracked separately.
NEGATIONS = set(
    """no not never none nobody nothing neither nor dont doesnt didnt cant cannot wont wouldnt
    shouldnt isnt arent wasnt werent avoid avoids avoiding stop stops stopping without ban
    banned forget skip skipping refuse refuses quit""".split()
)

TYPE_ORDER = [
    "framework", "mechanic", "exact_input", "number", "conditional",
    "failure", "anti_pattern", "tool", "objection", "story", "hype",
]

# Which types are worth more when ranking what the user must cover.
TYPE_VALUE = {
    "mechanic": 10, "framework": 9, "exact_input": 8, "number": 8,
    "conditional": 7, "failure": 6, "anti_pattern": 6,
    "tool": 4, "objection": 4, "story": 2, "hype": 1,
}

TYPE_FAMILY = {
    "framework": "method", "mechanic": "method", "exact_input": "method",
    "conditional": "method",
    "number": "fact", "tool": "fact",
    "failure": "caution", "anti_pattern": "caution",
    "objection": "audience", "story": "audience",
    "hype": "claim",
}

# Clustering stays inside compatible families. method/fact/caution talk about the
# same subject matter from different angles (a caution is usually a negated
# method), so they may cluster together. Stories and objections stay apart —
# two anecdotes that share vocabulary are not the same claim.
FAMILY_COMPAT = {
    "method": {"method", "fact", "caution"},
    "fact": {"fact", "method", "caution", "claim"},
    "caution": {"caution", "method", "fact"},
    "audience": {"audience"},
    "claim": {"claim", "fact"},
}

# A shared tool name is agreement even when the sentences around it share nothing.
# Clustering cannot see that, so tools get counted separately.
PROPER = re.compile(r"\b([A-Z][A-Za-z0-9]*(?:\.[a-z]{2,4})?)\b")
NOT_A_TOOL = set(
    """i the a an this that these those you your we our they he she it if so but and or for
    monday tuesday wednesday thursday friday saturday sunday january february march april may
    june july august september october november december always never step first second third
    do dont don use using put get send take make price charge client course lesson module
    what when where why how here there now ok okay yes no every one two three""".split()
)

MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s?(k|m|million|billion)?\b", re.I)
PERCENT = re.compile(r"\b(\d+(?:\.\d+)?)\s?(?:%|percent)\b", re.I)
MULTIPLE = re.compile(r"\b(\d+(?:\.\d+)?)\s?(?:x|times)\b", re.I)
DURATION = re.compile(
    r"\b(\d+(?:\.\d+)?)\s?(hours?|minutes?|days?|weeks?|months?|years?)\b", re.I
)
SCALE = {"k": 1_000, "m": 1_000_000, "million": 1_000_000, "billion": 1_000_000_000}


# ---------------------------------------------------------------------------
# normalization
# ---------------------------------------------------------------------------

def lemma(word: str) -> str:
    """Crude suffix stripping. Enough to make charge/charges/charging collide."""
    w = word
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
    elif len(w) > 4 and w.endswith("ed"):
        w = w[:-2]
    elif len(w) > 4 and w.endswith("es"):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    if len(w) > 4 and w.endswith("e"):
        w = w[:-1]
    return w


def normalize(text: str) -> str:
    t = text.lower()
    t = re.sub(r"`+", " ", t)
    t = re.sub(r"[’']", "", t)
    t = re.sub(r"[^a-z0-9$%.\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def content_tokens(norm: str) -> list[str]:
    out: list[str] = []
    for raw in norm.split():
        w = raw.strip(".")
        if not w or w in FILLER or w in STOPWORDS or w in NEGATIONS:
            continue
        if len(w) < 2 and not w.isdigit():
            continue
        out.append(lemma(w))
    return out


def shingles(tokens: list[str], size: int = 4) -> set[str]:
    joined = " ".join(tokens)
    if len(joined) <= size:
        return {joined} if joined else set()
    return {joined[i:i + size] for i in range(len(joined) - size + 1)}


def bigrams(tokens: list[str]) -> set[str]:
    return {f"{a}~{b}" for a, b in zip(tokens, tokens[1:])}


def polarity_of(norm: str) -> int:
    words = {w.strip(".") for w in norm.split()}
    return -1 if words & NEGATIONS else 1


def numbers_in(text: str) -> dict[str, set[float]]:
    """Numeric facts keyed by kind, so $250 and $900 are comparable but 3 days is not."""
    found: dict[str, set[float]] = {}
    for value, scale in MONEY.findall(text):
        amount = float(value.replace(",", "")) * SCALE.get(scale.lower(), 1) if scale else float(value.replace(",", ""))
        found.setdefault("money", set()).add(amount)
    for value in PERCENT.findall(text):
        found.setdefault("percent", set()).add(float(value))
    for value in MULTIPLE.findall(text):
        found.setdefault("multiple", set()).add(float(value))
    for value, unit in DURATION.findall(text):
        unit = unit.lower().rstrip("s")
        found.setdefault(f"duration_{unit}", set()).add(float(value))
    return found


# ---------------------------------------------------------------------------
# model
# ---------------------------------------------------------------------------

@dataclass
class SourceMeta:
    label: str
    path: str
    goal: str | None
    lesson_count: int
    candidate_count: int
    claim_count: int = 0


@dataclass
class Claim:
    source: str
    lesson: str
    timestamp: str
    text: str
    types: list[str]
    goal_hit: bool
    tokens: set[str] = field(default_factory=set, repr=False)
    bigrams: set[str] = field(default_factory=set, repr=False)
    shingles: set[str] = field(default_factory=set, repr=False)
    numbers: dict = field(default_factory=dict, repr=False)
    polarity: int = 1
    families: set[str] = field(default_factory=set, repr=False)

    @property
    def top_type(self) -> str:
        return max(self.types, key=lambda t: TYPE_VALUE.get(t, 0))

    @property
    def citation(self) -> str:
        return f"{self.source} / {self.lesson} @ {self.timestamp or '--'}"

    def record(self) -> dict:
        return {
            "source": self.source,
            "lesson": self.lesson,
            "timestamp": self.timestamp,
            "type": self.top_type,
            "types": sorted(self.types, key=lambda t: -TYPE_VALUE.get(t, 0)),
            "text": self.text,
            "goal_hit": self.goal_hit,
            "citation": self.citation,
        }


def make_claim(source: str, lesson: str, timestamp: str, text: str,
               types: list[str], goal_hit: bool) -> Claim:
    norm = normalize(text)
    toks = content_tokens(norm)
    return Claim(
        source=source,
        lesson=lesson,
        timestamp=timestamp,
        text=text,
        types=sorted(set(types)),
        goal_hit=goal_hit,
        tokens=set(toks),
        bigrams=bigrams(toks),
        shingles=shingles(toks),
        numbers=numbers_in(text),
        polarity=polarity_of(norm),
        families={TYPE_FAMILY.get(t, "method") for t in types},
    )


# ---------------------------------------------------------------------------
# similarity
# ---------------------------------------------------------------------------

def _jaccard(a: set, b: set) -> float | None:
    if not a or not b:
        return None
    return len(a & b) / len(a | b)


def _overlap(a: set, b: set) -> float | None:
    if not a or not b:
        return None
    return len(a & b) / min(len(a), len(b))


def similarity(a: Claim, b: Claim) -> float:
    """Weighted blend. Components that cannot be computed drop out of the mean."""
    parts = [
        (0.40, _jaccard(a.tokens, b.tokens)),
        (0.20, _overlap(a.tokens, b.tokens)),
        (0.15, _jaccard(a.bigrams, b.bigrams)),
        (0.25, _jaccard(a.shingles, b.shingles)),
    ]
    num = sum(w * v for w, v in parts if v is not None)
    den = sum(w for w, v in parts if v is not None)
    return round(num / den, 4) if den else 0.0


def compatible(a: Claim, b: Claim) -> bool:
    for fam in a.families:
        if b.families & FAMILY_COMPAT.get(fam, {fam}):
            return True
    return False


# ---------------------------------------------------------------------------
# clustering
# ---------------------------------------------------------------------------

def cluster_claims(claims: list[Claim], threshold: float) -> list[list[Claim]]:
    """Greedy agglomeration with a token inverted index, then one merge pass."""
    clusters: list[list[Claim]] = []
    index: dict[str, set[int]] = {}

    for claim in claims:
        nearby: set[int] = set()
        for token in claim.tokens:
            nearby |= index.get(token, set())
        best_idx, best_score = None, 0.0
        for ci in nearby:
            members = clusters[ci]
            if not any(compatible(claim, m) for m in members):
                continue
            score = max(similarity(claim, m) for m in members)
            if score > best_score:
                best_idx, best_score = ci, score
        if best_idx is not None and best_score >= threshold:
            target = best_idx
            clusters[target].append(claim)
        else:
            clusters.append([claim])
            target = len(clusters) - 1
        for token in claim.tokens:
            index.setdefault(token, set()).add(target)

    return merge_pass(clusters, threshold)


def merge_pass(clusters: list[list[Claim]], threshold: float) -> list[list[Claim]]:
    """Single-pass clustering splits claims that arrive in an awkward order."""
    merged: list[list[Claim]] = []
    index: dict[str, set[int]] = {}
    for members in clusters:
        tokens: set[str] = set()
        for m in members:
            tokens |= m.tokens
        nearby: set[int] = set()
        for token in tokens:
            nearby |= index.get(token, set())
        best_idx, best_score = None, 0.0
        for ci in nearby:
            if not any(compatible(a, b) for a in members for b in merged[ci]):
                continue
            score = max(similarity(a, b) for a in members for b in merged[ci])
            if score > best_score:
                best_idx, best_score = ci, score
        if best_idx is not None and best_score >= threshold:
            target = best_idx
            merged[target].extend(members)
        else:
            merged.append(list(members))
            target = len(merged) - 1
        for token in tokens:
            index.setdefault(token, set()).add(target)
    return merged


def distinct_sources(members: list[Claim]) -> list[str]:
    seen: list[str] = []
    for m in members:
        if m.source not in seen:
            seen.append(m.source)
    return seen


def representative(members: list[Claim]) -> Claim:
    """The most specific wording wins: most numbers, then most content tokens."""
    return max(members, key=lambda c: (sum(len(v) for v in c.numbers.values()), len(c.tokens), len(c.text)))


def cluster_type(members: list[Claim]) -> str:
    counts: dict[str, int] = {}
    for m in members:
        for t in m.types:
            counts[t] = counts.get(t, 0) + 1
    return max(counts, key=lambda t: (TYPE_VALUE.get(t, 0), counts[t]))


# ---------------------------------------------------------------------------
# contradictions
# ---------------------------------------------------------------------------

@dataclass
class Contradiction:
    kind: str
    detail: str
    members: list[Claim]


def numeric_conflicts(members: list[Claim], tolerance: float) -> list[Contradiction]:
    out: list[Contradiction] = []
    kinds: set[str] = set()
    for m in members:
        kinds |= set(m.numbers)
    for kind in sorted(kinds):
        by_source: dict[str, set[float]] = {}
        for m in members:
            if kind in m.numbers:
                by_source.setdefault(m.source, set()).update(m.numbers[kind])
        if len(by_source) < 2:
            continue
        labels = sorted(by_source)
        conflict = False
        for i, a in enumerate(labels):
            for b in labels[i + 1:]:
                if by_source[a] & by_source[b]:
                    continue
                lo = min(min(by_source[a]), min(by_source[b]))
                hi = max(max(by_source[a]), max(by_source[b]))
                if lo > 0 and hi / lo >= tolerance:
                    conflict = True
        if not conflict:
            continue
        spread = ", ".join(
            f"{lab}: {'/'.join(fmt_number(v, kind) for v in sorted(by_source[lab]))}"
            for lab in labels
        )
        out.append(Contradiction(
            kind="numeric",
            detail=f"{kind.replace('_', ' ')} — {spread}",
            members=[m for m in members if kind in m.numbers],
        ))
    return out


def negation_conflict(members: list[Claim]) -> Contradiction | None:
    positive = [m for m in members if m.polarity > 0 and len(m.tokens) >= 2]
    negative = [m for m in members if m.polarity < 0 and len(m.tokens) >= 2]
    if not positive or not negative:
        return None
    if len({m.source for m in positive} | {m.source for m in negative}) < 2:
        return None
    if {m.source for m in positive} == {m.source for m in negative}:
        return None
    pos_labels = ", ".join(sorted({m.source for m in positive}))
    neg_labels = ", ".join(sorted({m.source for m in negative}))
    return Contradiction(
        kind="negation",
        detail=f"asserted by {pos_labels}; negated by {neg_labels}",
        members=positive[:3] + negative[:3],
    )


def fmt_number(value: float, kind: str = "") -> str:
    body = str(int(value)) if float(value).is_integer() else f"{value:g}"
    if kind == "money":
        return f"${body}"
    if kind == "percent":
        return f"{body}%"
    if kind == "multiple":
        return f"{body}x"
    if kind.startswith("duration_"):
        return f"{body} {kind.split('_', 1)[1]}s"
    return body


# ---------------------------------------------------------------------------
# named tools
# ---------------------------------------------------------------------------

def proper_nouns(text: str) -> set[str]:
    """Capitalized words and domains, minus the sentence-initial one."""
    found = PROPER.findall(text)
    out = {w for w in found if w.lower() not in NOT_A_TOOL and len(w) > 1}
    first = text.strip().split(" ")[0].strip(".,:;") if text.strip() else ""
    if first in out and "." not in first:
        out.discard(first)
    return out


def tool_tally(claims: list[Claim]) -> list[dict]:
    """How many distinct sources name each tool. Restricted to tool/exact_input claims."""
    tally: dict[str, dict] = {}
    for c in claims:
        if not ({"tool", "exact_input"} & set(c.types)):
            continue
        for name in proper_nouns(c.text):
            entry = tally.setdefault(name, {"name": name, "sources": set(), "citations": []})
            entry["sources"].add(c.source)
            entry["citations"].append(c.citation)
    rows = [
        {"name": v["name"], "sources": sorted(v["sources"]), "agreement": len(v["sources"]),
         "citations": v["citations"]}
        for v in tally.values()
    ]
    rows.sort(key=lambda r: (-r["agreement"], r["name"].lower()))
    return rows


# ---------------------------------------------------------------------------
# gaps
# ---------------------------------------------------------------------------

@dataclass
class Gap:
    topic: str
    kind: str
    tokens: list[str]
    mentions: int
    sources_covering: int
    status: str


def topic_tokens(topic: str) -> list[str]:
    return content_tokens(normalize(topic))


def find_gaps(claims: list[Claim], goals: list[str], must_cover: list[str],
              min_hits: int) -> tuple[list[Gap], list[Gap]]:
    topics: list[tuple[str, str, list[str]]] = []
    seen: set[tuple[str, ...]] = set()

    for topic in must_cover:
        toks = topic_tokens(topic)
        if toks and tuple(toks) not in seen:
            seen.add(tuple(toks))
            topics.append((topic.strip(), "must-cover", toks))

    # Goal terms keep their original spelling as the label; the lemma does the matching.
    for goal in goals:
        for surface in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", goal or ""):
            toks = topic_tokens(surface)
            if not toks or tuple(toks) in seen:
                continue
            seen.add(tuple(toks))
            topics.append((surface.lower(), "goal-term", toks))

    gaps: list[Gap] = []
    covered: list[Gap] = []
    for label, kind, toks in topics:
        need = set(toks)
        hits = [c for c in claims if need <= c.tokens]
        srcs = {c.source for c in hits}
        if not hits:
            status = "missing"
        elif len(srcs) < 2 or len(hits) < min_hits:
            status = "thin"
        else:
            status = "covered"
        gap = Gap(label, kind, toks, len(hits), len(srcs), status)
        (covered if status == "covered" else gaps).append(gap)

    order = {"missing": 0, "thin": 1}
    gaps.sort(key=lambda g: (order.get(g.status, 2), g.kind != "must-cover", g.mentions, g.topic))
    return gaps, covered


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------

def resolve_bank(raw: str) -> Path:
    p = Path(raw).expanduser().resolve()
    if p.is_file():
        return p
    for candidate in (p / "value_bank.json", p / "build" / "value_bank.json"):
        if candidate.is_file():
            return candidate
    matches = sorted(p.rglob("value_bank.json")) if p.is_dir() else []
    if matches:
        return matches[0]
    raise FileNotFoundError(f"No value_bank.json at or under {p}")


def infer_label(bank: Path) -> str:
    for parent in bank.parents:
        name = parent.name.lower()
        if name in ("build", "transcripts", "out", "output", ""):
            continue
        return parent.name
    return bank.stem


def load_source(bank: Path, label: str) -> tuple[SourceMeta, list[Claim], list[dict]]:
    data = json.loads(bank.read_text(encoding="utf-8"))
    grouped: dict[tuple[str, str, str], dict] = {}
    for c in data.get("candidates", []):
        key = (c.get("lesson", ""), c.get("timestamp", ""), c.get("text", ""))
        entry = grouped.setdefault(key, {"types": set(), "goal_hit": False})
        entry["types"].add(c.get("type", "mechanic"))
        entry["goal_hit"] = entry["goal_hit"] or bool(c.get("goal_hit"))

    claims = [
        make_claim(label, lesson, timestamp, text, sorted(v["types"]), v["goal_hit"])
        for (lesson, timestamp, text), v in grouped.items()
        if text.strip()
    ]
    ledger = [{**row, "source": label} for row in data.get("coverage_ledger", [])]
    meta = SourceMeta(
        label=label,
        path=str(bank),
        goal=data.get("goal"),
        lesson_count=int(data.get("lesson_count") or 0),
        candidate_count=int(data.get("candidate_count") or 0),
        claim_count=len(claims),
    )
    return meta, claims, ledger


# ---------------------------------------------------------------------------
# markdown
# ---------------------------------------------------------------------------

def write_markdown(out_dir: Path, payload: dict, consensus: list[dict], unique: list[dict],
                   contradictions: list[dict], gaps: list[Gap], covered: list[Gap],
                   sources: list[SourceMeta], tools: list[dict], max_list: int) -> Path:
    totals = payload["totals"]
    lines = [
        "# Multi-source consensus",
        "",
        f"**{len(sources)} sources · {totals['claims']} claims · {totals['consensus']} consensus clusters · "
        f"{totals['contradictions']} contradictions · {totals['gaps']} gaps**",
        "",
        "Read it in this order. The consensus table is the price of entry — cover it or",
        "the audience notices what is missing. The gap list is the only section that makes",
        "the user's course *different*. Everything after that is supporting context.",
        "",
        "⭐ marks a cluster that matched the stated course goal.",
        "",
        "| Source | Lessons | Claims | Stated goal |",
        "|---|---|---|---|",
    ]
    for s in sources:
        lines.append(f"| `{s.label}` | {s.lesson_count} | {s.claim_count} | {s.goal or '—'} |")
    lines += [""]

    # 1 — consensus
    lines += [
        "## 1. Consensus — taught by two or more sources",
        "",
        "Agreement is evidence of **convention**, not of truth. Five courses can copy one",
        "wrong original. Treat this as the map of what the audience already expects to hear;",
        "verify anything load-bearing before repeating it as fact.",
        "",
    ]
    if consensus:
        lines += ["| # | Agree | Type | Claim |", "|---|---|---|---|"]
        for item in consensus:
            short = one_line(item["representative"], 110)
            star = " ⭐" if item["goal_hit"] else ""
            lines.append(
                f"| {item['id']}{star} | {item['agreement']}/{len(sources)} | `{item['type']}` | {short} |"
            )
        lines += ["", "### Citations", ""]
        for item in consensus:
            lines.append(f"**{item['id']} — {item['agreement']}/{len(sources)} sources — `{item['type']}`**")
            lines.append("")
            lines.append(f"> {one_line(item['representative'], 400)}")
            lines.append("")
            for cite in item["citations"]:
                lines.append(f"- `{cite['citation']}` — {one_line(cite['text'], 160)}")
            lines.append("")
    else:
        lines += ["_No claim was taught by two sources at the current threshold. Either the sources_",
                  "_really do not overlap, or the threshold is too high — try `--threshold 0.35`._", ""]

    shared_tools = [t for t in tools if t["agreement"] >= 2]
    if shared_tools:
        lines += [
            "### Tools named by more than one source",
            "",
            "Counted separately, because two sources can recommend the same tool in sentences",
            "that share no other wording — the clustering above cannot see that.",
            "",
            "| Tool | Sources |",
            "|---|---|",
        ]
        for t in shared_tools[:25]:
            lines.append(f"| {t['name']} | {t['agreement']} — {', '.join(t['sources'])} |")
        lines.append("")

    # 2 — gaps
    lines += [
        "## 2. Gaps — what no source covers well",
        "",
        "This is the differentiation. A gap is either a genuine hole in the field (build the",
        "lesson nobody else has) or a topic that does not belong in this course (drop it and",
        "say why). Decide which, per row — do not leave them undecided.",
        "",
    ]
    if gaps:
        lines += ["| Topic | From | Mentions | Sources | Verdict |", "|---|---|---|---|---|"]
        for g in gaps:
            verdict = "**nobody covers this**" if g.status == "missing" else "thin — one source, or barely mentioned"
            lines.append(f"| {g.topic} | {g.kind} | {g.mentions} | {g.sources_covering} | {verdict} |")
        lines.append("")
    else:
        lines += ["_Every tracked topic is covered by at least two sources. Supply `--must-cover`_",
                  "_with the angles the user actually wants to own — that is where gaps show up._", ""]
    if covered:
        lines += [
            "Already well covered (no differentiation available here): "
            + ", ".join(f"`{g.topic}`" for g in covered[:40]),
            "",
        ]

    # 3 — contradictions
    lines += [
        "## 3. Contradictions — where the sources disagree",
        "",
        "Each one is a lesson. \"Three courses told me X, one told me the opposite, here is",
        "how to tell which situation you are in\" is more valuable than either answer alone.",
        "These clusters are deliberately kept **out** of the consensus table.",
        "",
    ]
    if contradictions:
        for item in contradictions:
            lines.append(f"**{item['id']} — {item['kind']} conflict — `{item['type']}`**")
            lines.append("")
            lines.append(f"{item['detail']}")
            lines.append("")
            for cite in item["citations"]:
                lines.append(f"- `{cite['citation']}` — {one_line(cite['text'], 200)}")
            lines.append("")
    else:
        lines += ["_None detected. That is weak evidence of agreement — see the limits below._", ""]

    # 4 — unique
    lines += [
        "## 4. Unique to one source — the risk bucket",
        "",
        "Taught by exactly one source and no other. This is **either that creator's genuine",
        "edge or their unverified opinion, and this tool cannot tell the difference.** Before",
        "any of it enters the user's script: find a second source, or test it, or teach it",
        "explicitly as one person's opinion. Rows marked HYPE are income/market/urgency",
        "claims — those never transfer as fact.",
        "",
    ]
    shown = unique[:max_list]
    if shown:
        for item in shown:
            flag = " **[HYPE]**" if item["hype"] else ""
            lines.append(
                f"- `{item['citation']}` — **{item['type']}**{flag} — {one_line(item['text'], 220)}"
            )
        if len(unique) > len(shown):
            lines.append(f"- _… {len(unique) - len(shown)} more in `consensus.json`._")
        lines.append("")
    else:
        lines += ["_Nothing unique — suspicious. Either the sources are copies of each other,_",
                  "_or the threshold is low enough to be over-clustering._", ""]

    # method
    lines += [
        "## How this was computed, and what it cannot see",
        "",
        f"- Similarity is **lexical**, threshold `{payload['threshold']}`: lemmatized token-set Jaccard,",
        "  token overlap, word bigrams, and 4-character shingles. Two claims that teach the same",
        "  thing with entirely different vocabulary **will not cluster** and will both show up as",
        "  unique-to-one. Re-read section 4 with that in mind.",
        "- Numeric conflicts compare like units only ($ vs $, % vs %, days vs days) inside one",
        f"  cluster, flagged when the values differ by {int((payload['numeric_tolerance'] - 1) * 100)}% or more.",
        "  Two different prices for two different things, clustered by accident, look like a",
        "  conflict and are not one. Check the citations before teaching a conflict.",
        "- Negation conflicts fire when one source's wording is negated and another's is not.",
        "  Misses: \"charge hourly\" vs \"charge per project\" (opposite advice, no negation word),",
        "  sarcasm, conditional advice (\"never do X *when you are starting out*\"), and any",
        "  disagreement carried by a word this tool treats as filler.",
        "- Silence is not disagreement. A source that never mentions a topic is not a source",
        "  that rejects it — that is what the gap list is for.",
        "",
        "Doctrine for acting on all of this: `references/source-analysis.md` §7.",
        "",
    ]

    path = out_dir / "consensus.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def one_line(text: str, limit: int) -> str:
    t = re.sub(r"\s+", " ", text).replace("|", "\\|").strip()
    return t if len(t) <= limit else t[: limit - 1].rstrip() + "…"


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def build_merged_bank(clusters: list[list[Claim]], sources: list[SourceMeta],
                      ledger: list[dict], goals: list[str], gaps: list[Gap],
                      contradicted: set[int]) -> dict:
    candidates: list[dict] = []
    for idx, members in enumerate(clusters):
        rep = representative(members)
        srcs = distinct_sources(members)
        cites = [m.record() for m in members]
        for kind in sorted({t for m in members for t in m.types},
                           key=lambda t: -TYPE_VALUE.get(t, 0)):
            candidates.append({
                "lesson": rep.lesson,
                "timestamp": rep.timestamp,
                "type": kind,
                "text": rep.text,
                "goal_hit": any(m.goal_hit for m in members),
                "source": rep.source,
                "sources": srcs,
                "agreement": len(srcs),
                "cluster": f"K{idx + 1}",
                "contradicted": idx in contradicted,
                "citations": [c["citation"] for c in cites],
            })
    return {
        "status": "ok",
        "input": [s.path for s in sources],
        "sources": [s.label for s in sources],
        "goal": "; ".join(dict.fromkeys(g for g in goals if g)) or None,
        "lesson_count": sum(s.lesson_count for s in sources),
        "candidate_count": len(candidates),
        "by_type": {k: sum(1 for c in candidates if c["type"] == k) for k in TYPE_ORDER},
        "coverage_ledger": ledger,
        "gaps": [g.topic for g in gaps if g.status == "missing"],
        "candidates": candidates,
    }


def main(argv) -> int:
    p = argparse.ArgumentParser(
        description="Cross-reference value banks from several sources: consensus, gaps, contradictions."
    )
    p.add_argument("sources", nargs="+", help="value_bank.json files, or folders containing one (2 or more)")
    p.add_argument("--out", help="Output folder. Defaults to <first source>/../merged")
    p.add_argument("--label", action="append", default=[],
                   help="Source name, repeatable, matched to the positional sources in order")
    p.add_argument("--goal", help="Extra topic to test for coverage, on top of each bank's own goal")
    p.add_argument("--must-cover", action="append", default=[],
                   help="Topics the user's course must cover, comma-separated, repeatable")
    p.add_argument("--threshold", type=float, default=0.42,
                   help="Similarity to call two claims the same, 0-1 (default 0.42)")
    p.add_argument("--min-agreement", type=int, default=2,
                   help="Sources needed before a cluster counts as consensus (default 2)")
    p.add_argument("--numeric-tolerance", type=float, default=1.10,
                   help="Ratio between two numbers before they count as a conflict (default 1.10)")
    p.add_argument("--gap-min-hits", type=int, default=3,
                   help="Mentions below which a covered topic is still called thin (default 3)")
    p.add_argument("--max-list", type=int, default=80,
                   help="Cap on unique-to-one rows written to the markdown (default 80)")
    args = p.parse_args(argv)

    if len(args.sources) < 2:
        print(json.dumps({"status": "error", "error": "Need at least two value banks to cross-reference"}))
        return 2

    banks: list[Path] = []
    for raw in args.sources:
        try:
            banks.append(resolve_bank(raw))
        except FileNotFoundError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}))
            return 3

    labels: list[str] = []
    for i, bank in enumerate(banks):
        label = args.label[i] if i < len(args.label) else infer_label(bank)
        while label in labels:
            label = f"{label}-{i + 1}"
        labels.append(label)

    sources: list[SourceMeta] = []
    claims: list[Claim] = []
    ledger: list[dict] = []
    for bank, label in zip(banks, labels):
        meta, found, rows = load_source(bank, label)
        sources.append(meta)
        claims.extend(found)
        ledger.extend(rows)

    if not claims:
        print(json.dumps({"status": "error", "error": "No candidates found in any value bank"}))
        return 4

    out_dir = Path(args.out).expanduser().resolve() if args.out else (banks[0].parent.parent / "merged")
    out_dir.mkdir(parents=True, exist_ok=True)

    clusters = cluster_claims(claims, args.threshold)

    must_cover: list[str] = []
    for chunk in args.must_cover:
        must_cover.extend(t.strip() for t in chunk.split(",") if t.strip())
    goals = [s.goal for s in sources if s.goal]
    if args.goal:
        goals.append(args.goal)
    gaps, covered = find_gaps(claims, goals, must_cover, args.gap_min_hits)

    contradictions: list[dict] = []
    contradicted: set[int] = set()
    for idx, members in enumerate(clusters):
        if len(distinct_sources(members)) < 2:
            continue
        found = numeric_conflicts(members, args.numeric_tolerance)
        neg = negation_conflict(members)
        if neg:
            found.append(neg)
        for conflict in found:
            contradicted.add(idx)
            contradictions.append({
                "id": f"X{len(contradictions) + 1}",
                "cluster": f"K{idx + 1}",
                "kind": conflict.kind,
                "type": cluster_type(members),
                "detail": conflict.detail,
                "sources": distinct_sources(conflict.members),
                "citations": [m.record() for m in conflict.members],
            })

    consensus: list[dict] = []
    unique: list[dict] = []
    for idx, members in enumerate(clusters):
        srcs = distinct_sources(members)
        ctype = cluster_type(members)
        if len(srcs) >= args.min_agreement and idx not in contradicted:
            consensus.append({
                "id": "",
                "cluster": f"K{idx + 1}",
                "agreement": len(srcs),
                "sources": srcs,
                "type": ctype,
                "types": sorted({t for m in members for t in m.types}, key=lambda t: -TYPE_VALUE.get(t, 0)),
                "representative": representative(members).text,
                "goal_hit": any(m.goal_hit for m in members),
                "citations": [m.record() for m in members],
            })
        elif len(srcs) == 1:
            rep = representative(members)
            unique.append({
                "id": "",
                "cluster": f"K{idx + 1}",
                "source": srcs[0],
                "type": ctype,
                "types": sorted({t for m in members for t in m.types}, key=lambda t: -TYPE_VALUE.get(t, 0)),
                "hype": "hype" in {t for m in members for t in m.types},
                "text": rep.text,
                "citation": rep.citation,
                "citations": [m.record() for m in members],
            })

    consensus.sort(key=lambda c: (-c["agreement"], -TYPE_VALUE.get(c["type"], 0), -len(c["citations"])))
    for i, item in enumerate(consensus):
        item["id"] = f"C{i + 1}"
    unique.sort(key=lambda u: (u["hype"], -TYPE_VALUE.get(u["type"], 0), u["source"]))
    for i, item in enumerate(unique):
        item["id"] = f"U{i + 1}"

    tools = tool_tally(claims)

    payload = {
        "status": "ok",
        "out": str(out_dir),
        "threshold": args.threshold,
        "numeric_tolerance": args.numeric_tolerance,
        "min_agreement": args.min_agreement,
        "sources": [vars(s) for s in sources],
        "totals": {
            "claims": len(claims),
            "clusters": len(clusters),
            "consensus": len(consensus),
            "unique": len(unique),
            "contradictions": len(contradictions),
            "gaps": len([g for g in gaps if g.status in ("missing", "thin")]),
        },
        "consensus": consensus,
        "unique_to_one": unique,
        "contradictions": contradictions,
        "gaps": [vars(g) for g in gaps],
        "covered": [vars(g) for g in covered],
        "tools": tools,
    }

    json_path = out_dir / "consensus.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md_path = write_markdown(out_dir, payload, consensus, unique, contradictions,
                             gaps, covered, sources, tools, args.max_list)

    merged = build_merged_bank(clusters, sources, ledger, goals, gaps, contradicted)
    bank_path = out_dir / "merged_value_bank.json"
    bank_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "consensus_json": str(json_path),
        "consensus_markdown": str(md_path),
        "merged_value_bank": str(bank_path),
        "sources": labels,
        "claims": len(claims),
        "clusters": len(clusters),
        "consensus": len(consensus),
        "unique_to_one": len(unique),
        "contradictions": len(contradictions),
        "shared_tools": [t["name"] for t in tools if t["agreement"] >= 2],
        "gaps_missing": [g.topic for g in gaps if g.status == "missing"],
        "gaps_thin": [g.topic for g in gaps if g.status == "thin"],
        "top_consensus": [one_line(c["representative"], 90) for c in consensus[:5]],
        "next": "Read consensus.md top to bottom. Cover section 1, build the course around section 2.",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
