"""Build a voice fingerprint from the user's own samples.

The skill's biggest failure mode is a script the user cannot record because it
does not sound like them. This makes "write it in their voice" measurable: a
sentence-length envelope, contraction density, pronoun mix, hedging, fillers,
signature vocabulary, recurring openers, and the AI words they demonstrably
never use. `voice_lint.py` scores a drafted script against what this writes.

Reads .txt, .md, .srt and .vtt. For .md written by course_transcript_tool.py
the `## Full transcript` section is used when present. Markdown structure
(headings, tables, code fences, production markers) is stripped so the numbers
describe speech, not formatting.

Usage:
    python voice_profile.py <samples-file-or-folder> --out <folder> --name "Your Name"
    python voice_profile.py sample.txt --out build --raw
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

PROFILE_VERSION = 1
TEXT_EXTS = {".txt", ".md", ".srt", ".vtt"}
LOW_CONFIDENCE_WORDS = 300
MEDIUM_CONFIDENCE_WORDS = 800

# ---------------------------------------------------------------------------
# lexicons
# ---------------------------------------------------------------------------

STOPWORDS = set(
    """the a an and or but if then so to of in on at for for with from by is are was were be been
    being this that these those it its it's you your yours you're we our us we're i me my mine i'm
    he she they them their there here what which who whom how when where why do does did doing done
    have has had having will would can could should shall may might must not no nor as about into
    over under again once too very s t just don don't now d ll m o re ve y ain aren couldn didn
    doesn hadn hasn haven isn ma mightn mustn needn shan shouldn wasn weren won wouldn up out off
    than because while after before between both each few more most other some such only own same
    get got go goes going make makes made like okay ok right yeah know think see say says said
    thing things way ways lot lots really actually basically literally gonna wanna kind sort stuff
    one two three back down still even much many any all let lets also well yes""".split()
)

# (id, pattern, what to do instead) — the AI-writing catalogue.
SLOP: list[tuple[str, str, str]] = [
    ("delve", r"\bdelv(e|es|ed|ing)\b", "say 'dig into' or just start explaining"),
    ("leverage", r"\bleverag(e|es|ed|ing)\b", "'use'"),
    ("utilize", r"\butiliz(e|es|ed|ing)\b", "'use'"),
    ("robust", r"\brobust\b", "say what it survives: 'it doesn't break when X'"),
    ("seamless", r"\bseamless(ly)?\b", "say what you skip: 'no setup', 'one click'"),
    ("elevate", r"\belevat(e|es|ed|ing)\b", "cut it, or say the actual change"),
    ("unlock", r"\bunlock(s|ed|ing)?\b(?!\s+(the\s+)?(door|phone|account))", "'get', 'open up', or name the result"),
    ("harness", r"\bharness(es|ed|ing)?\b", "'use'"),
    ("empower", r"\bempower(s|ed|ing|ment)?\b", "'lets you' / 'helps you'"),
    ("streamline", r"\bstreamlin(e|es|ed|ing)\b", "'cut steps' — name which steps"),
    ("cutting_edge", r"\b(cutting[- ]edge|state[- ]of[- ]the[- ]art|bleeding[- ]edge)\b", "name the tool and its version"),
    ("game_changer", r"\bgame[- ]?chang(er|ing)\b", "say what changed and by how much"),
    ("todays_world", r"\bin (today'?s|the modern|the current)\s+(fast[- ]paced\s+)?(world|era|landscape|market|economy)\b", "cut it and open with the point"),
    ("important_to_note", r"\bit(\s+is|'s)\s+(important|worth|crucial|essential)\s+to\s+(note|remember|mention|understand)\b", "cut the preamble and say the thing"),
    ("not_only", r"\bnot only\b.{0,80}?\bbut also\b", "split it into two sentences"),
    ("whether_youre", r"\bwhether you'?re\b.{0,60}?\bor\b", "name one audience — the one you are actually talking to"),
    ("when_it_comes_to", r"\bwhen it comes to\b", "'for' or 'with'"),
    ("in_order_to", r"\bin order to\b", "'to'"),
    ("wide_range", r"\b(a\s+)?(wide range of|a variety of|a myriad of|a plethora of|an array of)\b", "give the number or the list"),
    ("deep_dive", r"\b(deep[- ]div(e|es|ing)|dive deep)\b", "'let's look at'"),
    ("landscape", r"\b(the\s+)?(landscape|realm|tapestry|ecosystem) of\b", "name the thing"),
    ("navigate_complexities", r"\bnavigat(e|ing) the (complexit|challeng|nuance|intricac)\w*\b", "say what is hard and why"),
    ("transformative", r"\b(transformative|revolutionary|groundbreaking|paradigm[- ]shift\w*)\b", "drop it — show the before and after"),
    ("crucial", r"\b(crucial|pivotal|vital|paramount|imperative)\b", "say what breaks without it"),
    ("foster", r"\b(foster(s|ed|ing)?|facilitat(e|es|ed|ing))\b", "'help', 'run', 'set up'"),
    ("ensure_that", r"\bensure(s|d)?\s+that\b", "'make sure'"),
    ("comprehensive", r"\bcomprehensive(ly)?\b", "cut it, or list what is covered"),
    ("holistic", r"\bholistic(ally)?\b", "cut it"),
    ("synergy", r"\bsynerg(y|ies|istic)\b", "say which two things help each other"),
    ("best_practices", r"\bbest practices?\b", "'what works' — then say for whom"),
    ("moreover", r"\b(moreover|furthermore|additionally|consequently|thus|hence)\b", "'and', 'so', or start a new sentence"),
    ("embark", r"\bembark(s|ed|ing)? on\b", "'start'"),
    ("testament", r"\b(a\s+)?testament to\b", "state the evidence instead"),
    ("resonate", r"\bresonat(e|es|ed|ing) with\b", "'lands with' — or say what they do about it"),
    ("meticulous", r"\bmeticulous(ly)?\b", "cut it"),
    ("underscore", r"\b(underscor|highlight|emphasiz|emphasis)\w*\s+the\s+(importance|significance|need)\b", "say the thing that matters"),
    ("isnt_just", r"\bis(n'?t| not) just\b.{0,60}?\bit'?s\b", "just say what it is"),
    ("more_than_just", r"\bmore than just\b", "say what it is"),
    ("unparalleled", r"\b(unparalleled|unwavering|invaluable|indispensable|unmatched)\b", "give the number or the comparison"),
    ("in_conclusion", r"\b(in conclusion|to sum up|in summary)\b", "'so' — or just recap"),
    ("lets_explore", r"\blet'?s (explore|dive into|unpack|delve into)\b", "'here's how it works'"),
    ("journey", r"\b(your|the|this) journey\b", "name the actual process"),
    ("supercharge", r"\b(supercharg|turbocharg)(e|es|ed|ing)\b", "say the mechanism"),
    ("at_its_core", r"\bat its core\b", "cut it"),
    ("world_of", r"\bthe world of\b", "cut it"),
    ("power_of", r"\bthe power of\b", "cut it"),
]
SLOP_COMPILED = [(sid, re.compile(pat, re.I), fix) for sid, pat, fix in SLOP]

HEDGES = [
    "maybe", "perhaps", "possibly", "potentially", "kind of", "kinda", "sort of", "sorta",
    "i think", "i guess", "i believe", "i would say", "i'd say", "arguably", "somewhat",
    "relatively", "fairly", "generally", "typically", "usually", "in general", "tends to",
    "tend to", "it seems", "seemingly", "more or less", "to some extent", "in my opinion",
    "might be", "could be", "may be", "one could argue", "presumably", "rather",
    "in most cases", "for the most part", "broadly speaking", "if anything",
]
HEDGE_COMPILED = [(h, re.compile(r"\b" + re.escape(h).replace(r"\ ", r"\s+") + r"\b", re.I)) for h in HEDGES]

FILLERS = [
    "um", "uh", "erm", "you know", "i mean", "right?", "okay so", "ok so", "so yeah",
    "basically", "actually", "literally", "honestly", "anyway", "obviously", "alright",
    "look", "listen", "here's the thing", "the thing is", "at the end of the day",
]
FILLER_COMPILED = [(f, re.compile(r"\b" + re.escape(f).replace(r"\ ", r"\s+") + r"\b", re.I)) for f in FILLERS]

PROFANITY_MILD = ["damn", "hell", "crap", "sucks", "suck", "screwed", "pissed", "bloody", "arse", "jerk"]
PROFANITY_STRONG = [
    "fuck", "fucking", "fucked", "shit", "shitty", "bullshit", "bastard", "bitch", "dick",
    "prick", "asshole", "goddamn", "motherfucker", "wank", "ass",
]
PROFANITY_COMPILED = (
    [(w, "mild", re.compile(r"\b" + w + r"\b", re.I)) for w in PROFANITY_MILD]
    + [(w, "strong", re.compile(r"\b" + w + r"\w*\b", re.I)) for w in PROFANITY_STRONG]
)

SLANG = [
    "gonna", "wanna", "gotta", "kinda", "sorta", "ain't", "yeah", "nah", "yep", "nope",
    "dude", "bro", "guys", "folks", "legit", "vibe", "vibes", "hustle", "grind", "flex",
    "banger", "mid", "based", "cooked", "janky", "sketchy", "bang out", "ship it", "nuke",
]
SLANG_COMPILED = [(s, re.compile(r"\b" + re.escape(s).replace(r"\ ", r"\s+") + r"\b", re.I)) for s in SLANG]

IMPERATIVE_VERBS = set(
    """go do stop start look listen take make write open close click run check pick use try keep
    put send build ship read watch think remember forget imagine consider note ask tell show call
    add remove cut drop skip avoid copy paste save delete install set pull push test measure count
    pay charge price sell buy hire fire launch post record film edit publish fix break change
    switch move name list draw sketch grab find search filter sort compare choose decide commit
    ignore assume treat give bring turn hold wait pause scroll scan draft rewrite delete pick
    double triple focus zoom follow steal borrow prove verify confirm""".split()
)
IMPERATIVE_OPENERS = {"don't", "dont", "never", "always", "let's", "lets", "just", "now"}

CONTRACTION_RE = re.compile(r"\b([A-Za-z]+)['’](s|t|re|ve|ll|d|m|em)\b", re.I)
# 's is a contraction only after these hosts; everywhere else it is a possessive.
S_HOSTS = {
    "it", "he", "she", "that", "there", "here", "what", "who", "how", "where", "when", "this",
    "let", "one", "everything", "everyone", "nothing", "something", "someone", "somebody", "why",
    "nobody", "life", "time",
}
EXPANSIONS = [
    "do not", "does not", "did not", "is not", "are not", "was not", "were not", "will not",
    "would not", "could not", "should not", "cannot", "can not", "have not", "has not", "had not",
    "it is", "that is", "there is", "there are", "you are", "you will", "you have", "we are",
    "we will", "we have", "they are", "they will", "they have", "i am", "i will", "i have",
    "let us", "he is", "she is", "who is", "what is", "here is", "must not",
]
EXPANSION_COMPILED = [(e, re.compile(r"\b" + e.replace(" ", r"\s+") + r"\b", re.I)) for e in EXPANSIONS]

LATINATE = re.compile(r"(tion|sion|ment|ance|ence|ity|ities|ization|isation|ological|ologies)s?$", re.I)
SPELLED_NUMBERS = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|"
    r"fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|half|double|triple)\b",
    re.I,
)

ABBREVIATIONS = ["e.g.", "i.e.", "etc.", "vs.", "mr.", "mrs.", "dr.", "st.", "a.m.", "p.m.", "u.s.", "u.k."]

# ---------------------------------------------------------------------------
# parsing — markdown / srt / vtt down to spoken lines
# ---------------------------------------------------------------------------

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*)$")
NON_SPOKEN_SECTION = re.compile(
    r"^(production sidebar|source ledger|gaps?|assets|b-?roll|prep|checklist|metadata|frontmatter|references|fact-?check|repurpose|slides)\b", re.I
)
TABLE_ROW = re.compile(r"^\s*\|")
HRULE = re.compile(r"^\s*([-*_=+])\1{2,}\s*$")
LIST_BULLET = re.compile(r"^\s*([-*+]|\d+[.)])\s+")
BLOCKQUOTE = re.compile(r"^\s*>\s?")
NON_SPOKEN_LABEL = re.compile(
    r"^\*\*\s*(show|on-?screen text|b-?roll|assets to prepare|links to mention|edit notes|"
    r"target runtime|word budget|actual|outcome|prereq\w*|source|status|duration|model)\s*:?\s*\*\*", re.I
)
LABEL_PREFIX = re.compile(r"^\*\*\s*[^*]{1,40}?\s*:\s*\*\*\s*")
MARKER = re.compile(r"`?\[\s*(show|pause|slow|cut|emphasis|gap|needs verify|b-roll)\b[^\]]*\]`?", re.I)
PLACEHOLDER = re.compile(r"\{[^}]{0,160}\}")
SRT_STAMP = re.compile(r"^\s*\d{1,2}:\d{2}(:\d{2})?[.,]\d+\s*-->")
SRT_INDEX = re.compile(r"^\s*\d+\s*$")
MD_SEGMENT = re.compile(r"^- `\d+\.\d+` → `\d+\.\d+`:\s*(.*)$")


@dataclass
class Sentence:
    """One spoken sentence with enough provenance to point a human at it."""

    file: str
    line: int
    text: str
    words: int


def strip_inline(text: str) -> str:
    text = MARKER.sub(" ", text)
    text = PLACEHOLDER.sub(" ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"~~([^~]*)~~", r"\1", text)
    text = re.sub(r"<[^>]{1,80}>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def emphasis_hits(raw: str) -> int:
    return len(re.findall(r"\*\*[^*]+\*\*", raw)) + len(re.findall(r"(?<!\*)\*[^*\n]+\*(?!\*)", raw))


def extract_blocks(path: Path, raw_mode: bool = False) -> tuple[list[list[tuple[int, str]]], int]:
    """Return (paragraph blocks of (line_number, clean_text), markdown emphasis count)."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    offset = 0
    suffix = path.suffix.lower()

    if suffix == ".md" and not raw_mode:
        m = re.search(r"^## Full transcript\s*$", text, flags=re.M)
        if m:
            offset = text[: m.end()].count("\n")
            lines = lines[offset:]

    emphasis = sum(emphasis_hits(l) for l in lines)

    blocks: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    in_fence = False
    skip_section = False

    def flush() -> None:
        nonlocal current
        if current:
            blocks.append(current)
            current = []

    for idx, raw_line in enumerate(lines, start=offset + 1):
        line = raw_line.rstrip()

        if FENCE.match(line):
            in_fence = not in_fence
            flush()
            continue
        if in_fence:
            continue
        if not line.strip():
            flush()
            continue

        if suffix in (".srt", ".vtt"):
            if SRT_STAMP.match(line) or SRT_INDEX.match(line) or line.strip().upper() == "WEBVTT":
                flush()
                continue

        seg = MD_SEGMENT.match(line)
        if seg:
            line = seg.group(1)

        if not raw_mode:
            head = HEADING.match(line)
            if head:
                skip_section = bool(NON_SPOKEN_SECTION.match(head.group(2).strip()))
                flush()
                continue
            if skip_section:
                continue
            if TABLE_ROW.match(line) or HRULE.match(line):
                flush()
                continue

        line = BLOCKQUOTE.sub("", line)
        bullet = bool(LIST_BULLET.match(line))
        line = LIST_BULLET.sub("", line)

        if not raw_mode:
            if NON_SPOKEN_LABEL.match(line.strip()):
                flush()
                continue
            line = LABEL_PREFIX.sub("", line.strip())

        clean = strip_inline(line)
        if not re.search(r"[A-Za-z]", clean):
            flush()
            continue

        # a bullet is its own unit; prose lines merge into the paragraph above
        if bullet:
            flush()
        current.append((idx, clean))

    flush()
    return blocks, emphasis


def protect_abbreviations(text: str) -> str:
    for i, abbr in enumerate(ABBREVIATIONS):
        text = re.sub(re.escape(abbr), f"\x00{i}\x00", text, flags=re.I)
    return text


def restore_abbreviations(text: str) -> str:
    for i, abbr in enumerate(ABBREVIATIONS):
        text = text.replace(f"\x00{i}\x00", abbr)
    return text


SENT_SPLIT = re.compile(r'(?<=[.!?…])["\'\)\]]*\s+')


def split_sentences(text: str) -> list[str]:
    guarded = protect_abbreviations(text)
    parts = [restore_abbreviations(p).strip() for p in SENT_SPLIT.split(guarded)]
    return [p for p in parts if re.search(r"[A-Za-z]", p)]


def sentences_from_file(path: Path, label: str, raw_mode: bool = False) -> tuple[list[Sentence], int]:
    blocks, emphasis = extract_blocks(path, raw_mode)
    out: list[Sentence] = []
    for block in blocks:
        joined = " ".join(t for _, t in block)
        cursor = 0
        for sent in split_sentences(joined):
            at = joined.find(sent[:40], cursor)
            if at < 0:
                at = cursor
            cursor = at + max(len(sent), 1)
            # map the character offset back to the source line it started on
            walked = 0
            line_no = block[0][0]
            for ln, t in block:
                if at <= walked + len(t):
                    line_no = ln
                    break
                walked += len(t) + 1
            out.append(Sentence(file=label, line=line_no, text=sent, words=len(sent.split())))
    return out, emphasis


# ---------------------------------------------------------------------------
# measurement
# ---------------------------------------------------------------------------

@dataclass
class Metrics:
    words: int = 0
    sentences: int = 0
    mean_len: float = 0.0
    median_len: float = 0.0
    p90_len: float = 0.0
    max_len: int = 0
    stdev_len: float = 0.0
    cv_len: float = 0.0
    pct_under_8: float = 0.0
    pct_over_25: float = 0.0
    contractions_per_100w: float = 0.0
    contraction_density: float | None = None
    contraction_counts: dict = field(default_factory=dict)
    expansion_counts: dict = field(default_factory=dict)
    i_per_1000: float = 0.0
    you_per_1000: float = 0.0
    we_per_1000: float = 0.0
    pronouns_per_1000: float = 0.0
    pronoun_mix: dict = field(default_factory=dict)
    question_rate: float = 0.0
    imperative_open_rate: float = 0.0
    hedges_per_100s: float = 0.0
    hedge_counts: dict = field(default_factory=dict)
    fillers_per_100w: float = 0.0
    filler_counts: dict = field(default_factory=dict)
    profanity_per_1000w: float = 0.0
    profanity_level: str = "none"
    profanity_counts: dict = field(default_factory=dict)
    slang_per_1000w: float = 0.0
    slang_counts: dict = field(default_factory=dict)
    allcaps_per_1000w: float = 0.0
    emphasis_per_1000w: float = 0.0
    exclaim_per_100s: float = 0.0
    emdash_per_1000w: float = 0.0
    digits_per_1000w: float = 0.0
    spelled_numbers_per_1000w: float = 0.0
    numeral_preference: float | None = None
    mean_word_len: float = 0.0
    pct_long_words: float = 0.0
    type_token_ratio: float = 0.0
    slop_counts: dict = field(default_factory=dict)
    slop_per_100s: float = 0.0


def rate(n: float, base: float, per: float) -> float:
    return round(n / base * per, 2) if base else 0.0


def percentile(values: list[int], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(q * (len(ordered) - 1)))))
    return float(ordered[idx])


def tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", text)


def content_words(text: str) -> list[str]:
    out = []
    for w in tokens(text.lower()):
        w = w.strip("'’-")
        if len(w) < 3 or w in STOPWORDS:
            continue
        out.append(w)
    return out


def count_contractions(text: str) -> Counter:
    found: Counter = Counter()
    for m in CONTRACTION_RE.finditer(text):
        host, suffix = m.group(1).lower(), m.group(2).lower()
        if suffix == "s" and host not in S_HOSTS:
            continue  # possessive
        found[m.group(0).lower().replace("’", "'")] += 1
    return found


def measure(sents: list[Sentence], emphasis: int = 0) -> Metrics:
    m = Metrics()
    if not sents:
        return m

    full = " ".join(s.text for s in sents)
    lengths = [s.words for s in sents]
    all_tokens = tokens(full)
    m.words = len(all_tokens)
    m.sentences = len(sents)
    if not m.words:
        return m

    m.mean_len = round(statistics.fmean(lengths), 2)
    m.median_len = round(statistics.median(lengths), 2)
    m.p90_len = percentile(lengths, 0.90)
    m.max_len = max(lengths)
    m.stdev_len = round(statistics.pstdev(lengths), 2) if len(lengths) > 1 else 0.0
    m.cv_len = round(m.stdev_len / m.mean_len, 3) if m.mean_len else 0.0
    m.pct_under_8 = rate(sum(1 for l in lengths if l < 8), m.sentences, 100)
    m.pct_over_25 = rate(sum(1 for l in lengths if l > 25), m.sentences, 100)

    contractions = count_contractions(full)
    m.contraction_counts = dict(contractions.most_common(15))
    n_contr = sum(contractions.values())
    m.contractions_per_100w = rate(n_contr, m.words, 100)
    expansions: Counter = Counter()
    for label, rx in EXPANSION_COMPILED:
        hits = len(rx.findall(full))
        if hits:
            expansions[label] += hits
    m.expansion_counts = dict(expansions.most_common(15))
    opportunities = n_contr + sum(expansions.values())
    m.contraction_density = round(n_contr / opportunities, 3) if opportunities >= 3 else None

    lower = full.lower()
    n_i = len(re.findall(r"\b(i|i'm|i've|i'll|i'd|me|my|mine|myself)\b", lower))
    n_you = len(re.findall(r"\b(you|you're|you've|you'll|you'd|your|yours|yourself)\b", lower))
    n_we = len(re.findall(r"\b(we|we're|we've|we'll|we'd|us|our|ours|ourselves)\b", lower))
    m.i_per_1000 = rate(n_i, m.words, 1000)
    m.you_per_1000 = rate(n_you, m.words, 1000)
    m.we_per_1000 = rate(n_we, m.words, 1000)
    total_pron = n_i + n_you + n_we
    m.pronouns_per_1000 = rate(total_pron, m.words, 1000)
    m.pronoun_mix = {
        "i": rate(n_i, total_pron, 1) if total_pron else 0.0,
        "you": rate(n_you, total_pron, 1) if total_pron else 0.0,
        "we": rate(n_we, total_pron, 1) if total_pron else 0.0,
    }

    questions = sum(1 for s in sents if s.text.rstrip().endswith("?"))
    m.question_rate = rate(questions, m.sentences, 100)

    imperatives = 0
    for s in sents:
        if s.text.rstrip().endswith("?"):
            continue
        first = re.sub(r"^[^A-Za-z']+", "", s.text).split(" ")[0].lower().strip(",.:;!—-")
        if first in IMPERATIVE_VERBS or first in IMPERATIVE_OPENERS:
            imperatives += 1
    m.imperative_open_rate = rate(imperatives, m.sentences, 100)

    hedges: Counter = Counter()
    for label, rx in HEDGE_COMPILED:
        hits = len(rx.findall(full))
        if hits:
            hedges[label] += hits
    m.hedge_counts = dict(hedges.most_common(12))
    m.hedges_per_100s = rate(sum(hedges.values()), m.sentences, 100)

    fillers: Counter = Counter()
    for label, rx in FILLER_COMPILED:
        hits = len(rx.findall(full))
        if hits:
            fillers[label] += hits
    m.filler_counts = dict(fillers.most_common(12))
    m.fillers_per_100w = rate(sum(fillers.values()), m.words, 100)

    prof: Counter = Counter()
    strong = 0
    for word, level, rx in PROFANITY_COMPILED:
        hits = len(rx.findall(full))
        if hits:
            prof[word] += hits
            if level == "strong":
                strong += hits
    m.profanity_counts = dict(prof.most_common(10))
    m.profanity_per_1000w = rate(sum(prof.values()), m.words, 1000)
    m.profanity_level = "none" if not prof else ("strong" if strong else "mild")

    slang: Counter = Counter()
    for label, rx in SLANG_COMPILED:
        hits = len(rx.findall(full))
        if hits:
            slang[label] += hits
    m.slang_counts = dict(slang.most_common(12))
    m.slang_per_1000w = rate(sum(slang.values()), m.words, 1000)

    caps = [w for w in all_tokens if len(w) >= 3 and w.isupper()]
    m.allcaps_per_1000w = rate(len(caps), m.words, 1000)
    m.emphasis_per_1000w = rate(emphasis, m.words, 1000)
    m.exclaim_per_100s = rate(sum(1 for s in sents if s.text.rstrip().endswith("!")), m.sentences, 100)
    m.emdash_per_1000w = rate(len(re.findall(r"—|--", full)), m.words, 1000)

    digits = len(re.findall(r"\b\d[\d,.]*\b", full))
    spelled = len(SPELLED_NUMBERS.findall(full))
    m.digits_per_1000w = rate(digits, m.words, 1000)
    m.spelled_numbers_per_1000w = rate(spelled, m.words, 1000)
    m.numeral_preference = round(digits / (digits + spelled), 3) if (digits + spelled) >= 3 else None

    m.mean_word_len = round(statistics.fmean(len(w) for w in all_tokens), 2)
    long_words = sum(1 for w in all_tokens if len(w) >= 9 or (len(w) >= 7 and LATINATE.search(w)))
    m.pct_long_words = rate(long_words, m.words, 100)

    cw = content_words(full)[:500]  # capped so the ratio is comparable across sample sizes
    m.type_token_ratio = round(len(set(cw)) / len(cw), 3) if cw else 0.0

    slop: Counter = Counter()
    for sid, rx, _fix in SLOP_COMPILED:
        hits = len(rx.findall(full))
        if hits:
            slop[sid] += hits
    m.slop_counts = dict(slop.most_common(20))
    m.slop_per_100s = rate(sum(slop.values()), m.sentences, 100)
    return m


# ---------------------------------------------------------------------------
# profile assembly
# ---------------------------------------------------------------------------

def ngram_phrases(sents: list[Sentence], top: int = 15) -> list[dict]:
    counts: Counter = Counter()
    for s in sents:
        words = [w.lower().strip("'’-") for w in tokens(s.text)]
        for n in (2, 3):
            for i in range(len(words) - n + 1):
                gram = words[i : i + n]
                if all(w in STOPWORDS for w in gram):
                    continue
                if any(len(w) < 2 for w in gram):
                    continue
                counts[" ".join(gram)] += 1
    return [
        {"phrase": p, "count": c}
        for p, c in sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0])))
        if c >= 2
    ][:top]


def signature_words(sents: list[Sentence], words_total: int, top: int = 30) -> list[dict]:
    counts = Counter(content_words(" ".join(s.text for s in sents)))
    return [
        {"word": w, "count": c, "per_1000": rate(c, words_total, 1000)}
        for w, c in counts.most_common(top * 2)
        if c >= 2
    ][:top]


def recurring_openers(sents: list[Sentence], top: int = 12) -> list[dict]:
    firsts: Counter = Counter()
    pairs: Counter = Counter()
    for s in sents:
        words = tokens(s.text)
        if not words:
            continue
        firsts[words[0].lower()] += 1
        if len(words) > 1:
            pairs[" ".join(w.lower() for w in words[:2])] += 1
    out = [{"opener": p, "count": c} for p, c in pairs.most_common(top * 2) if c >= 2][:top]
    if not out:
        out = [{"opener": w, "count": c} for w, c in firsts.most_common(top) if c >= 2]
    return out


def typifying_examples(sents: list[Sentence], m: Metrics, sig: list[dict], want: int = 8) -> list[str]:
    """Pick verbatim sentences that carry the voice, spread across the length range."""
    sig_words = {d["word"] for d in sig[:20]}
    scored: list[tuple[float, Sentence]] = []
    for s in sents:
        if s.words < 4 or s.words > max(45, m.p90_len * 1.6):
            continue
        if re.search(r"https?://|\b[A-Za-z]:\\\\|\.py\b", s.text):
            continue
        score = 0.0
        if count_contractions(s.text):
            score += 2.0
        score += min(3, sum(1 for w in content_words(s.text) if w in sig_words))
        if re.search(r"\b(you|your|i|we)\b", s.text, re.I):
            score += 1.0
        score -= abs(s.words - m.median_len) / max(m.median_len, 1)
        scored.append((score, s))
    scored.sort(key=lambda t: -t[0])
    pool = [s for _, s in scored[: want * 4]]

    picked: list[Sentence] = []
    buckets = [(0, 8), (8, 18), (18, 999)]
    for lo, hi in buckets:
        for s in pool:
            if lo <= s.words < hi and s.text not in [p.text for p in picked]:
                picked.append(s)
                break
    for s in pool:
        if len(picked) >= want:
            break
        if s.text not in [p.text for p in picked]:
            picked.append(s)
    return [s.text for s in picked[:want]]


def confidence_for(words: int, min_words: int) -> dict:
    if words < min_words:
        level, note = "low", (
            f"Only {words} words of sample. Every number below is indicative, not a measurement. "
            "Treat the profile as a starting hypothesis and get 300+ more words before trusting a lint score."
        )
    elif words < MEDIUM_CONFIDENCE_WORDS:
        level, note = "medium", (
            f"{words} words. The envelope and contraction rate are usable; signature vocabulary and "
            "the avoid list are still thin."
        )
    else:
        level, note = "high", f"{words} words across the sample. Enough for all dimensions."
    return {"level": level, "words": words, "threshold": min_words, "note": note}


def build_envelope(m: Metrics) -> dict:
    """The sentence-length band voice_lint.py enforces line by line."""
    p90 = m.p90_len or m.mean_len
    hard_max = int(max(18, round(max(p90 * 1.25, p90 + 6))))
    return {
        "mean": m.mean_len,
        "median": m.median_len,
        "p90": p90,
        "hard_max": hard_max,
        "pct_under_8": m.pct_under_8,
        "pct_over_25": m.pct_over_25,
        "note": f"Flag any sentence over {hard_max} words. It is the p90 plus headroom, not a style opinion.",
    }


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------

def fmt_counts(counts: dict, limit: int = 8) -> str:
    if not counts:
        return "—"
    return ", ".join(f"`{k}` ×{v}" for k, v in list(counts.items())[:limit])


def write_markdown(out_dir: Path, profile: dict) -> Path:
    m = profile["metrics"]
    env = profile["envelope"]
    conf = profile["confidence"]
    name = profile["name"]

    lines = [
        f"# Voice profile — {name}",
        "",
        f"Built {profile['generated']} from {len(profile['sources'])} sample file(s), "
        f"{m['words']} words, {m['sentences']} sentences.",
        "",
        f"**Confidence: {conf['level'].upper()}** — {conf['note']}",
        "",
    ]
    if conf["level"] == "low":
        lines += [
            "> Low-confidence profile. Do not let a lint score built on this override the user's ear.",
            "> Ask for a 200-word voice note or a long DM and rebuild before scripting a full course.",
            "",
        ]

    lines += [
        "## The envelope (what the linter enforces)",
        "",
        "| Measure | Value | Why it matters |",
        "|---|---|---|",
        f"| Mean sentence | {env['mean']} words | The target rhythm |",
        f"| Median sentence | {env['median']} words | Half their sentences are shorter than this |",
        f"| p90 sentence | {env['p90']} words | Their long sentence |",
        f"| **Hard max** | **{env['hard_max']} words** | Anything longer is unrecordable for them |",
        f"| Under 8 words | {env['pct_under_8']}% | Their punch rate |",
        f"| Over 25 words | {env['pct_over_25']}% | Their tolerance for a long line |",
        f"| Longest observed | {m['max_len']} words | |",
        f"| Lumpiness (stdev/mean) | {m['cv_len']} | Under 0.35 is machine-flat; real speech is lumpy |",
        "",
        "## Contractions",
        "",
        f"- {m['contractions_per_100w']} contractions per 100 words",
        f"- Density: {m['contraction_density'] if m['contraction_density'] is not None else 'n/a'} "
        "(contracted ÷ every chance to contract — 1.0 means they always contract)",
        f"- Theirs: {fmt_counts(m['contraction_counts'])}",
        f"- Left expanded: {fmt_counts(m['expansion_counts'])}",
        "",
        "## Pronoun mix",
        "",
        "| Pronoun | Per 1000 words | Share |",
        "|---|---|---|",
        f"| I / me / my | {m['i_per_1000']} | {round(m['pronoun_mix']['i'] * 100)}% |",
        f"| you / your | {m['you_per_1000']} | {round(m['pronoun_mix']['you'] * 100)}% |",
        f"| we / us / our | {m['we_per_1000']} | {round(m['pronoun_mix']['we'] * 100)}% |",
        "",
        "## Moves",
        "",
        f"- Questions: {m['question_rate']}% of sentences",
        f"- Sentences opening on a command (\"Do X\", \"Don't Y\"): {m['imperative_open_rate']}%",
        f"- Hedging: {m['hedges_per_100s']} per 100 sentences — {fmt_counts(m['hedge_counts'])}",
        f"- Fillers and tics: {m['fillers_per_100w']} per 100 words — {fmt_counts(m['filler_counts'])}",
        f"- Exclamations: {m['exclaim_per_100s']} per 100 sentences",
        "",
        "## Register",
        "",
        f"- Profanity: **{m['profanity_level']}** at {m['profanity_per_1000w']} per 1000 words — "
        f"{fmt_counts(m['profanity_counts'])}",
        f"- Slang: {m['slang_per_1000w']} per 1000 words — {fmt_counts(m['slang_counts'])}",
        f"- Mean word length {m['mean_word_len']} chars; {m['pct_long_words']}% long/latinate words",
        f"- Vocabulary spread (type/token over the first 500 content words): {m['type_token_ratio']}",
        f"- ALL-CAPS emphasis: {m['allcaps_per_1000w']} per 1000 words; markdown emphasis "
        f"{m['emphasis_per_1000w']} per 1000 words",
        f"- Numbers: digits {m['digits_per_1000w']}/1000, spelled out {m['spelled_numbers_per_1000w']}/1000 "
        f"(digit preference {m['numeral_preference'] if m['numeral_preference'] is not None else 'n/a'})",
        "",
        "Match the profanity and slang level exactly. Adding swearing they do not use is worse than",
        "removing swearing they do.",
        "",
        "## Signature vocabulary",
        "",
        "Use these words in the script. They are the cheapest way to make a line sound like them.",
        "",
    ]
    lines.append(
        ", ".join(f"**{d['word']}** ({d['count']})" for d in profile["signature_words"][:25]) or "— too few repeats to tell"
    )
    lines += ["", "### Phrases they repeat", ""]
    lines += [f"- `{d['phrase']}` ×{d['count']}" for d in profile["signature_phrases"]] or ["- —"]
    lines += ["", "### How their sentences start", ""]
    lines += [f"- `{d['opener']}` ×{d['count']}" for d in profile["openers"]] or ["- —"]

    lines += [
        "",
        "## Never uses (the avoid list)",
        "",
        f"{len(profile['avoid'])} AI-writing tells do not appear anywhere in the sample. "
        "The linter flags every one of them in a draft:",
        "",
        ", ".join(f"`{a}`" for a in profile["avoid"][:40]),
        "",
    ]
    if profile["slop_used"]:
        lines += [
            "These normally-suspect words **do** appear in their own writing, so the linter leaves them alone:",
            "",
            ", ".join(f"`{a}`" for a in profile["slop_used"]),
            "",
        ]
    lines += [
        "Also assume, regardless of sample: no triads of adjectives, no every-sentence-the-same-length,",
        "no compliments to the audience they would not say out loud.",
        "",
        "## Sentences that typify the voice",
        "",
        "Verbatim from the sample. When a drafted line does not belong next to these, it is drift.",
        "",
    ]
    lines += [f"{i}. \"{t}\"" for i, t in enumerate(profile["examples"], start=1)] or ["—"]
    lines += [
        "",
        "## How to use this",
        "",
        "1. Draft the script with the envelope in front of you — hard max "
        f"{env['hard_max']} words, aim for a mean near {env['mean']}.",
        "2. Run `voice_lint.py <script-folder> --profile voice_profile.json`.",
        "3. Fix the flagged lines, not the whole script. Re-run.",
        "4. Read the top-scoring lesson out loud. If it still is not theirs, the sample was too thin — get more.",
        "",
    ]
    path = out_dir / "voice_profile.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv) -> int:
    p = argparse.ArgumentParser(description="Build a voice fingerprint from the user's own samples.")
    p.add_argument("input", help="Sample file or folder of samples (.txt, .md, .srt, .vtt)")
    p.add_argument("--out", help="Output folder. Defaults to <input>/../build")
    p.add_argument("--name", default="the user", help="Whose voice this is — used in the report header")
    p.add_argument("--min-words", type=int, default=LOW_CONFIDENCE_WORDS,
                   help=f"Below this word count the profile is flagged low confidence (default {LOW_CONFIDENCE_WORDS})")
    p.add_argument("--raw", action="store_true",
                   help="Treat the input as plain prose — do not strip markdown structure or script markers")
    p.add_argument("--top", type=int, default=30, help="How many signature words to keep")
    args = p.parse_args(argv)

    root = Path(args.input).expanduser().resolve()
    if not root.exists():
        print(json.dumps({"status": "error", "error": f"Not found: {root}"}))
        return 2

    files = (
        [root]
        if root.is_file()
        else sorted(f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXTS)
    )
    files = [f for f in files if f.name not in ("voice_profile.md", "voice_lint.md", "value_bank.md")]
    if not files:
        print(json.dumps({"status": "error", "error": f"No .txt/.md/.srt/.vtt files under {root}"}))
        return 3

    out_dir = Path(args.out).expanduser().resolve() if args.out else (root.parent / "build")
    out_dir.mkdir(parents=True, exist_ok=True)

    search_root = root if root.is_dir() else root.parent
    all_sents: list[Sentence] = []
    emphasis_total = 0
    sources: list[dict] = []
    for f in files:
        label = str(f.relative_to(search_root)) if f.is_relative_to(search_root) else f.name
        sents, emphasis = sentences_from_file(f, label, args.raw)
        emphasis_total += emphasis
        sources.append({"file": label, "path": str(f), "sentences": len(sents),
                        "words": sum(s.words for s in sents)})
        all_sents.extend(sents)

    if not all_sents:
        print(json.dumps({
            "status": "error",
            "error": f"No readable sentences in {root}. Empty file, or everything was stripped as markdown structure.",
            "hint": "Pass --raw if the sample is prose that happens to use markdown characters.",
            "files_read": [s["file"] for s in sources],
        }, indent=2))
        return 4

    m = measure(all_sents, emphasis_total)
    sig = signature_words(all_sents, m.words, args.top)
    used = set(m.slop_counts)
    profile = {
        "status": "ok",
        "profile_version": PROFILE_VERSION,
        "name": args.name,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "input": str(root),
        "sources": sources,
        "confidence": confidence_for(m.words, args.min_words),
        "envelope": build_envelope(m),
        "metrics": asdict(m),
        "signature_words": sig,
        "signature_phrases": ngram_phrases(all_sents),
        "openers": recurring_openers(all_sents),
        "avoid": [sid for sid, _rx, _fix in SLOP_COMPILED if sid not in used],
        "slop_used": sorted(used),
        "examples": typifying_examples(all_sents, m, sig),
    }

    json_path = out_dir / "voice_profile.json"
    json_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path = write_markdown(out_dir, profile)

    print(json.dumps({
        "status": "ok",
        "json": str(json_path),
        "markdown": str(md_path),
        "files": len(files),
        "words": m.words,
        "sentences": m.sentences,
        "confidence": profile["confidence"]["level"],
        "envelope": profile["envelope"],
        "contraction_density": m.contraction_density,
        "pronoun_mix": m.pronoun_mix,
        "hedges_per_100s": m.hedges_per_100s,
        "profanity_level": m.profanity_level,
        "avoid_terms": len(profile["avoid"]),
        "next": "Draft the script, then run voice_lint.py against this profile",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
