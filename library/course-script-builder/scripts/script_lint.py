"""Deterministic QA over recording scripts written from templates/script-lesson.md.

Spoken sections: HOOK, FRAME, OBJECTIVES, CONTEXT, BEAT n, FRAMEWORK, CASE, NUANCES,
MISTAKES, SAFETY, EXERCISE, DEMO, RECAP + BRIDGE, CTA. Not spoken: PRODUCTION SIDEBAR,
REPURPOSE CLIPS, REFERENCES + FACT-CHECK, GAPS, SOURCE LEDGER.

Mechanizes the parts of the scriptcraft Quality bar that do not need judgement:
runtime vs word count at 140 wpm, sentences nobody can say in one breath, hooks
that open with a greeting, numbers stated without a citation, AI-slop phrasing,
structural holes, and every [GAP] / [NEEDS VERIFY] marker in the whole script
folder pulled into one pre-shoot checklist.

It flags; the human judges. Nothing here reads for meaning.

Severity: high (blocks a shoot) / medium (fix before recording) / low (tidy) /
info (not a defect — the GAP and VERIFY markers, which are the checklist).
Exit codes: 0 clean at the fail threshold, 1 findings at or above it
(default: any high), 2 bad input.

Usage:
    python script_lint.py <script-file-or-folder> --out <folder>
    python script_lint.py <folder> --wpm 140 --tolerance 0.15 --fail-on high
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path

WPM = 140.0
DEMO_DENSITY = 0.5           # scriptcraft: demos run ~2x real time
BREATH_WORDS = 30            # one comfortable spoken breath
LONG_SENTENCE_WORDS = 45     # past this it is a retake, not a stumble
HOOK_MAX_WORDS = 45
HOOK_MIN_WORDS = 8

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}

OWN_OUTPUTS = {"script_lint.md", "prep-checklist.md", "similarity.md", "value_bank.md", "course_digest.md"}

SPOKEN_KINDS = {"hook", "frame", "beat", "demo", "other"}
NON_SPOKEN_KINDS = {"sidebar", "gaps", "ledger", "references", "clips"}

# ---------------------------------------------------------------------------
# parsing — the shape templates/script-lesson.md produces
# ---------------------------------------------------------------------------

DELIVERY_MARKERS = ("show", "pause", "emphasis", "slow", "cut", "b-roll", "broll", "beat")

MARKER_GAP = re.compile(r"\[GAP:\s*([^\]]*)\]", re.I)
MARKER_VERIFY = re.compile(r"\[NEEDS VERIFY:\s*([^\]]*)\]", re.I)
PLACEHOLDER = re.compile(r"\{[^{}]{3,}\}")
BRACKET_SPAN = re.compile(r"\[[^\]]*\]")
LABEL_PREFIX = re.compile(r"^\*\*[^*]{1,48}?:\*\*\s*")
LIST_MARKER = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)")
RUNTIME_RE = re.compile(r"target\s+runtime\s*:?\s*\**\s*([\d.]+)\s*(?:min|minutes?)", re.I)
BUDGET_RE = re.compile(r"word\s+budget\s*:?\s*\**\s*([\d,]+)", re.I)


@dataclass
class Section:
    kind: str
    title: str
    start_line: int
    lines: list = field(default_factory=list)      # [(lineno, raw text)]


@dataclass
class Lesson:
    file: str
    title: str
    start_line: int
    target_runtime: float | None
    word_budget: int | None
    head: list = field(default_factory=list)
    sections: list = field(default_factory=list)

    def of_kind(self, kind: str) -> list:
        return [s for s in self.sections if s.kind == kind]

    def raw_lines(self) -> list:
        out = list(self.head)
        for s in self.sections:
            out.append((s.start_line, "## " + s.title))
            out.extend(s.lines)
        return out


def section_kind(title: str) -> str:
    t = title.strip().upper()
    if t.startswith("HOOK"):
        return "hook"
    if t.startswith("FRAME"):
        return "frame"
    if t.startswith("BEAT"):
        return "beat"
    if t.startswith("DEMO") or "WALKTHROUGH" in t:
        return "demo"
    if t.startswith("RECAP") or "BRIDGE" in t:
        return "recap"
    if "PRODUCTION" in t or "SIDEBAR" in t:
        return "sidebar"
    if t.startswith("GAPS"):
        return "gaps"
    if "SOURCE LEDGER" in t or t.startswith("LEDGER"):
        return "ledger"
    if t.startswith("REFERENCES") or "FACT-CHECK" in t or "FACT CHECK" in t:
        return "references"
    if t.startswith("REPURPOSE") or t.startswith("CLIPS") or t.startswith("SLIDES"):
        return "clips"
    return "other"


def parse_script_file(path: Path) -> list[Lesson]:
    """Split one markdown file into lessons and their sections, keeping line numbers."""
    raw = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    lessons: list[Lesson] = []
    current: Lesson | None = None
    section: Section | None = None
    fenced = False

    def new_lesson(title: str, lineno: int) -> Lesson:
        return Lesson(file=str(path), title=title, start_line=lineno,
                      target_runtime=None, word_budget=None)

    for i, line in enumerate(raw, start=1):
        if line.lstrip().startswith("```"):
            fenced = not fenced

        if not fenced and re.match(r"^#\s+\S", line):
            current = new_lesson(line.lstrip("# ").strip(), i)
            lessons.append(current)
            section = None
            continue

        if current is None:
            current = new_lesson(path.stem, 1)
            lessons.append(current)

        if not fenced and re.match(r"^##\s+\S", line):
            title = line.lstrip("# ").strip()
            section = Section(kind=section_kind(title), title=title, start_line=i)
            current.sections.append(section)
            continue

        if section is None:
            current.head.append((i, line))
        else:
            section.lines.append((i, line))

    for lesson in lessons:
        head_text = "\n".join(t for _, t in lesson.head)
        m = RUNTIME_RE.search(head_text)
        if m:
            lesson.target_runtime = float(m.group(1))
        m = BUDGET_RE.search(head_text)
        if m:
            lesson.word_budget = int(m.group(1).replace(",", ""))

    return lessons


# ---------------------------------------------------------------------------
# spoken text
# ---------------------------------------------------------------------------

@dataclass
class Spoken:
    lineno: int
    kind: str
    text: str


def strip_to_speech(line: str) -> str:
    """What the mouth actually says: no markdown, no markers, no stage directions."""
    text = line.strip()
    if text.startswith(">"):
        text = text.lstrip("> ").strip()
    text = LIST_MARKER.sub("", text)
    text = LABEL_PREFIX.sub("", text)
    text = BRACKET_SPAN.sub(" ", text)          # delivery markers, GAPs, VERIFYs
    text = text.replace("`", "")
    text = re.sub(r"\*{1,3}|_{2}", "", text)
    text = re.sub(r"^#+\s*", "", text)
    text = re.sub(r"^\|.*\|$", "", text)        # tables are never spoken
    text = re.sub(r"\s+", " ", text).strip()
    return text


def section_sentences(section: Section) -> list[Spoken]:
    """Sentences of a section, each tagged with the line it starts on."""
    out: list[Spoken] = []
    fenced = False
    buffer = ""
    buf_line = 0
    for lineno, raw in section.lines:
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        text = strip_to_speech(raw)
        if not text:
            if buffer:
                out.append(Spoken(buf_line, section.kind, buffer.strip()))
                buffer = ""
            continue
        if not buffer:
            buf_line = lineno
        buffer = (buffer + " " + text).strip()
        while True:
            m = re.search(r"[.!?]+[\"')]*(\s+|$)", buffer)
            if not m:
                break
            sentence = buffer[:m.end()].strip()
            if sentence:
                out.append(Spoken(buf_line, section.kind, sentence))
            buffer = buffer[m.end():].strip()
            buf_line = lineno
        if not buffer:
            continue
    if buffer:
        out.append(Spoken(buf_line, section.kind, buffer.strip()))
    return [s for s in out if word_count(s.text) > 0]


def word_count(text: str) -> int:
    # Arabic-script letters count as words too (Darija, Arabic scripts).
    return len(re.findall(r"[A-Za-z0-9$%؀-ۿ][\w'$%./,-]*", text))


def lesson_spoken(lesson: Lesson) -> list[Spoken]:
    out: list[Spoken] = []
    for s in lesson.sections:
        if s.kind in NON_SPOKEN_KINDS:
            continue
        out.extend(section_sentences(s))
    return out


# ---------------------------------------------------------------------------
# findings
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    severity: str
    check: str
    file: str
    line: int
    lesson: str
    text: str
    message: str
    fix: str


def add(findings: list, severity: str, check: str, lesson: Lesson, line: int,
        text: str, message: str, fix: str) -> None:
    findings.append(Finding(severity=severity, check=check, file=lesson.file, line=line,
                            lesson=lesson.title, text=text.strip()[:300],
                            message=message, fix=fix))


# --- runtime ---------------------------------------------------------------

def check_runtime(lesson: Lesson, spoken: list[Spoken], findings: list, wpm: float,
                  tolerance: float) -> dict:
    demo_words = sum(word_count(s.text) for s in spoken if s.kind == "demo")
    plain_words = sum(word_count(s.text) for s in spoken if s.kind != "demo")
    # demos run ~2x real time, so their words buy half the minutes
    effective = plain_words + demo_words / DEMO_DENSITY
    minutes = round(effective / wpm, 2)

    stats = {
        "spoken_words": plain_words + demo_words,
        "demo_words": demo_words,
        "effective_words": round(effective),
        "estimated_minutes": minutes,
        "target_runtime": lesson.target_runtime,
        "word_budget": lesson.word_budget,
        "drift_pct": None,
    }

    if lesson.target_runtime is None:
        add(findings, "medium", "runtime.no-target", lesson, lesson.start_line,
            lesson.title,
            "No 'Target runtime: N min' in the lesson metadata, so runtime cannot be checked.",
            "Add the metadata line from templates/script-lesson.md: "
            "`- **Target runtime:** 10 min · **Word budget:** 1400 words`.")
        return stats

    budget = lesson.target_runtime * wpm
    drift = (effective - budget) / budget
    stats["drift_pct"] = round(drift * 100, 1)

    if abs(drift) > tolerance:
        over = drift > 0
        severity = "high" if abs(drift) > tolerance * 2 else "medium"
        delta = abs(round(effective - budget))
        fix = (
            f"Cut ~{delta} spoken words (about {round(delta / wpm, 1)} min) or split the lesson."
            if over else
            f"Add ~{delta} spoken words, or drop the target runtime to "
            f"{max(1, round(minutes))} min."
        )
        add(findings, severity, "runtime.drift", lesson, lesson.start_line,
            f"{stats['spoken_words']} spoken words ({demo_words} in demo) vs a "
            f"{lesson.target_runtime:g}-min target",
            f"Runtime is {stats['drift_pct']:+.1f}% off target: reads as ~{minutes:g} min at "
            f"{wpm:g} wpm, target {lesson.target_runtime:g} min "
            f"(demo words counted at half density).",
            fix)

    if lesson.word_budget and abs(lesson.word_budget - budget) > wpm * 0.5:
        add(findings, "low", "runtime.budget-mismatch", lesson, lesson.start_line,
            f"Word budget {lesson.word_budget} vs {round(budget)} implied by the target runtime",
            "The declared word budget does not match the target runtime at "
            f"{wpm:g} wpm.",
            f"Set the word budget to {round(budget)} or correct the target runtime.")
    return stats


# --- speakability ----------------------------------------------------------

SUBORDINATORS = re.compile(
    r"\b(which|that|because|although|though|while|whereas|since|unless|until|"
    r"whenever|wherever|so that|in order to|given that|provided that|even though|"
    r"as well as|rather than|before|after)\b", re.I)

QUALIFIERS = re.compile(
    r"\b(generally|usually|typically|normally|often|frequently|sometimes|basically|"
    r"essentially|arguably|somewhat|relatively|fairly|probably|possibly|perhaps|maybe|"
    r"more or less|kind of|sort of|in most cases|for the most part|as a rule|tends? to|"
    r"in general|by and large|to some extent)\b", re.I)


def check_speakable(lesson: Lesson, spoken: list[Spoken], findings: list,
                    breath: int, long_words: int) -> list:
    offenders = []
    for s in spoken:
        n = word_count(s.text)
        if n > breath:
            offenders.append((n, s))
    offenders.sort(key=lambda pair: -pair[0])

    for n, s in offenders:
        severity = "high" if n > long_words else "medium"
        add(findings, severity, "speech.long-sentence", lesson, s.lineno, s.text,
            f"{n}-word sentence in {s.kind.upper()} — past the {breath}-word breath line; "
            "it needs a second breath to say.",
            "Split it at the first conjunction. One idea per sentence.")

    for s in spoken:
        subs = len(set(m.group(0).lower() for m in SUBORDINATORS.finditer(s.text)))
        if subs >= 3 and word_count(s.text) >= 18:
            add(findings, "medium", "speech.stacked-clauses", lesson, s.lineno, s.text,
                f"{subs} stacked subordinate clauses — subordinate clauses collapse when spoken.",
                "Break into separate sentences; put the condition in its own sentence.")
        quals = [m.group(0) for m in QUALIFIERS.finditer(s.text)]
        if len(quals) >= 2:
            add(findings, "medium", "speech.stacked-qualifiers", lesson, s.lineno, s.text,
                f"Stacked qualifiers ({', '.join(quals[:4])}) — hedging reads as weakness on camera.",
                "State the rule, then the exception: 'Do X. The exception is Y.'")

    lengths = [word_count(s.text) for s in spoken if word_count(s.text) >= 3]
    if len(lengths) >= 10:
        stdev = statistics.pstdev(lengths)
        mean = statistics.fmean(lengths)
        if mean >= 6 and stdev < 2.5:
            add(findings, "medium", "slop.uniform-rhythm", lesson, lesson.start_line,
                f"{len(lengths)} sentences, mean {mean:.1f} words, stdev {stdev:.2f}",
                "Sentence lengths are near-identical — the metronome rhythm that marks "
                "generated prose. Spoken English varies.",
                "Break up three or four sentences: one of four words, one that runs long.")
    return [{"line": s.lineno, "words": n, "section": s.kind, "text": s.text}
            for n, s in offenders[:25]]


# --- hook ------------------------------------------------------------------

GREETING_OPENERS = [
    (re.compile(r"^\s*(hey|hi|hello|yo|what'?s up)\b", re.I), "greeting"),
    (re.compile(r"\b(hey|hi|hello)\s+(guys|everyone|everybody|folks|all|there|team)\b", re.I), "greeting"),
    (re.compile(r"\bwelcome (back|to (this|the|my))\b", re.I), "welcome-back"),
    (re.compile(r"\bin this (video|lesson|module)\b.{0,40}\b(we'?re going to|we will|i'?m going to|we'?ll)\b", re.I), "in-this-video"),
    (re.compile(r"\b(before we (start|begin|get started|dive in))\b", re.I), "housekeeping"),
    (re.compile(r"^\s*(so|alright|okay|ok)\b[, ]", re.I), "throat-clearing"),
    (re.compile(r"\b(my name is|i'?m \w+ and i('ve| have)? )\b", re.I), "credentials-first"),
    (re.compile(r"\b(don'?t forget to|make sure to) (like|subscribe|smash)\b", re.I), "housekeeping"),
]


def check_hook(lesson: Lesson, findings: list, max_words: int) -> dict:
    hooks = lesson.of_kind("hook")
    info = {"present": bool(hooks), "words": 0, "text": ""}
    if not hooks:
        add(findings, "high", "hook.missing", lesson, lesson.start_line, lesson.title,
            "No `## HOOK` section. The first 15 seconds are where the viewer leaves.",
            "Add a word-for-word hook: result-first, cost-of-not-knowing, or contradiction.")
        return info

    hook = hooks[0]
    sentences = section_sentences(hook)
    text = " ".join(s.text for s in sentences).strip()
    words = word_count(text)
    info["words"] = words
    info["text"] = text

    if not text:
        add(findings, "high", "hook.empty", lesson, hook.start_line, hook.title,
            "The HOOK section is empty.",
            "Write the first sentence out of your mouth, word-for-word.")
        return info

    for lineno, raw in hook.lines:
        if PLACEHOLDER.search(raw):
            add(findings, "high", "hook.placeholder", lesson, lineno, raw,
                "The hook still carries an unfilled `{...}` template placeholder.",
                "Replace the placeholder with the actual words you will say.")

    first = sentences[0].text
    for pattern, label in GREETING_OPENERS:
        if pattern.search(first):
            add(findings, "high", "hook.greeting", lesson, sentences[0].lineno, first,
                f"Hook opens with a {label} — scriptcraft forbids greetings, housekeeping "
                "and 'in this video we're going to'.",
                "Open on the result ('By the end of this you'll have X — here's mine'), "
                "the cost of not knowing, or a contradiction. Credentials go after, in one sentence.")
            break

    if words > max_words:
        add(findings, "medium", "hook.too-long", lesson, hook.start_line, text,
            f"Hook is {words} words (~{words / WPM * 60:.0f} sec) — over the {max_words}-word "
            "/ 15-second budget.",
            f"Cut to {max_words} words. Everything after the promise belongs in FRAME.")
    elif words < HOOK_MIN_WORDS:
        add(findings, "medium", "hook.too-short", lesson, hook.start_line, text,
            f"Hook is only {words} words — too thin to hold anyone.",
            "Name the result and show it. 20-45 words.")

    bullets = [ln for _, ln in hook.lines if LIST_MARKER.match(ln) and strip_to_speech(ln)]
    if bullets and len(bullets) >= max(1, len([1 for _, ln in hook.lines if strip_to_speech(ln)]) // 2):
        add(findings, "high", "hook.not-word-for-word", lesson, hook.start_line,
            bullets[0].strip(),
            "Hook is written as beats/bullets, not word-for-word. The hook is the one "
            "section that is never improvised.",
            "Rewrite as the exact sentences you will say, in a blockquote.")
    return info


# --- numbers ---------------------------------------------------------------

NUMBER_PATTERNS = [
    (re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s?(?:k|m|bn|billion|million|thousand)?", re.I), "money"),
    (re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?(?:%|percent|percentage points?)", re.I), "percent"),
    (re.compile(r"\b\d+(?:\.\d+)?\s?x\b", re.I), "multiple"),
    (re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?(?:dollars?|euros?|pounds?|usd|eur|gbp)\b", re.I), "money"),
    (re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?(?:hours?|minutes?|seconds?|days?|weeks?|months?|years?|"
                r"clients?|customers?|leads?|users?|subscribers?|students?|emails?|calls?|"
                r"words?|pages?|posts?|videos?|sales?|orders?)\b", re.I), "quantity"),
]

DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numeric_tokens(text: str) -> set:
    out = set()
    for m in DIGITS.finditer(text):
        value = m.group(0).replace(",", "")
        out.add(value.rstrip("0").rstrip(".") if "." in value else value)
    return out


def check_numbers(lesson: Lesson, spoken: list[Spoken], findings: list) -> list:
    cited: set = set()
    for section in lesson.of_kind("ledger") + lesson.of_kind("references"):
        for _, raw in section.lines:
            cited |= numeric_tokens(raw)
    for _, raw in lesson.raw_lines():
        for m in MARKER_VERIFY.finditer(raw):
            cited |= numeric_tokens(m.group(1))

    line_has_citation = {}
    for lineno, raw in lesson.raw_lines():
        line_has_citation[lineno] = bool(
            re.search(r"@\s?\d{1,2}:\d{2}", raw) or MARKER_VERIFY.search(raw)
        )

    uncited = []
    for s in spoken:
        if s.kind == "demo":
            continue                       # demo step values are settings, not claims
        for pattern, kind in NUMBER_PATTERNS:
            for m in pattern.finditer(s.text):
                token = next(iter(numeric_tokens(m.group(0))), None)
                if token is None or token in cited or line_has_citation.get(s.lineno):
                    continue
                uncited.append({"line": s.lineno, "figure": m.group(0).strip(),
                                "kind": kind, "sentence": s.text})
                add(findings, "high", "numbers.uncited", lesson, s.lineno, s.text,
                    f"'{m.group(0).strip()}' ({kind}) has no entry in this lesson's SOURCE LEDGER "
                    "and is not marked [NEEDS VERIFY: ...].",
                    f"Add a ledger line citing where {m.group(0).strip()} came from "
                    "(`lesson-file @ 00:00`), mark it `[NEEDS VERIFY: ...]`, or cut the figure "
                    "and teach the method.")
                break
    return uncited


# --- AI slop ---------------------------------------------------------------

SLOP_PATTERNS = [
    (re.compile(r"\bdelv(e|ing|es|ed)\b", re.I), "delve", "Say 'go into' or just do it."),
    (re.compile(r"(?<!the )(?<!a )(?<!more )(?<!financial )\bleverag(e|es|ing|ed)\b(?!\s*(?:ratio|point))", re.I),
     "leverage (verb)", "Say 'use'."),
    (re.compile(r"\brobust\b", re.I), "robust", "Say what it actually survives."),
    (re.compile(r"\bseamless(ly)?\b", re.I), "seamless", "Say 'it doesn't break' or name the step that disappears."),
    (re.compile(r"\belevat(e|es|ing|ed)\b", re.I), "elevate", "Say what improves and by how much."),
    (re.compile(r"\bunlock the (power|potential)\b", re.I), "unlock the power of", "Name the outcome."),
    (re.compile(r"\bin today'?s fast[- ]paced world\b", re.I), "in today's fast-paced world", "Cut the whole clause."),
    (re.compile(r"\bit'?s (important|worth) (to note|noting)\b", re.I), "it's important to note", "If it matters, just say it."),
    (re.compile(r"\bnot only\b[^.!?]{0,90}?\bbut also\b", re.I), "not only ... but also", "Two sentences. Or one, without the scaffold."),
    (re.compile(r"\bgame[- ]?changer\b", re.I), "game-changer", "Say what changed."),
    (re.compile(r"\b(supercharge|revolutioniz(e|ing)|harness the power)\b", re.I), "hype verb", "Use a plain verb."),
    (re.compile(r"\b(cutting[- ]edge|state[- ]of[- ]the[- ]art|best[- ]in[- ]class)\b", re.I), "brochure adjective", "Cut it or name the benchmark."),
    (re.compile(r"\b(plethora|myriad|tapestry|realm of)\b", re.I), "thesaurus word", "Use the ordinary word."),
    (re.compile(r"\b(navigat(e|ing) the (complexit|landscape|world))\b", re.I), "navigate the complexities", "Say what the actual difficulty is."),
    (re.compile(r"\bat the end of the day\b", re.I), "at the end of the day", "Cut it."),
    (re.compile(r"\b(paradigm shift|synerg(y|ies)|holistic approach)\b", re.I), "consultant noun", "Say the plain thing."),
]


def check_slop(lesson: Lesson, spoken: list[Spoken], findings: list) -> list:
    hits = []
    for s in spoken:
        for pattern, label, fix in SLOP_PATTERNS:
            m = pattern.search(s.text)
            if not m:
                continue
            hits.append({"line": s.lineno, "phrase": m.group(0).strip(), "label": label})
            add(findings, "medium", "slop.phrase", lesson, s.lineno, s.text,
                f"AI-slop phrase: '{m.group(0).strip()}' ({label}). It is not how the user talks.",
                fix)
    return hits


# --- structure -------------------------------------------------------------

STEP_VERBS = set("""open click type paste run install go navigate select upload download export
import copy create set choose drag drop press enter save scroll hit add remove delete rename
duplicate connect log login sign switch toggle check uncheck fill name pick find search replace
apply publish deploy record start stop pause resume zoom highlight point read write build make
generate refresh reload confirm accept close cancel expand collapse right-click double-click
paste-in tick untick grab pull push commit""".split())


def check_structure(lesson: Lesson, spoken: list[Spoken], findings: list) -> dict:
    beats = lesson.of_kind("beat")
    recap = lesson.of_kind("recap")
    demos = lesson.of_kind("demo")
    runtime = lesson.target_runtime or 10.0
    max_beats = max(3, round(6 * runtime / 10))
    min_beats = 3 if runtime >= 6 else 2

    if not recap or not any(strip_to_speech(l) for _, l in recap[0].lines):
        add(findings, "high", "structure.no-recap", lesson,
            lesson.sections[-1].start_line if lesson.sections else lesson.start_line,
            lesson.title,
            "No `## RECAP + BRIDGE` content. The lesson ends without telling them what they "
            "now have or why to watch the next one.",
            "Three sentences: what they have, the one thing to remember, and a specific "
            "reason to continue ('next we fix the part that breaks at scale').")
    elif recap:
        recap_text = " ".join(s.text for s in section_sentences(recap[0]))
        if not re.search(r"\b(next|then|after this|coming up|lesson|module|we'?ll|you'?ll)\b",
                         recap_text, re.I):
            add(findings, "medium", "structure.recap-no-bridge", lesson, recap[0].start_line,
                recap_text[:200],
                "The recap does not name a specific reason to watch the next lesson.",
                "End with what breaks next, or what they still cannot do yet.")

    if not beats:
        add(findings, "high", "structure.no-beats", lesson, lesson.start_line, lesson.title,
            "No `## BEAT n` sections — the body has no teaching structure.",
            "One beat = one teaching point + its evidence. 3-6 per 10-minute lesson.")
    elif len(beats) > max_beats:
        add(findings, "high", "structure.too-many-beats", lesson, beats[max_beats].start_line,
            beats[max_beats].title,
            f"{len(beats)} beats in a {runtime:g}-minute lesson (max {max_beats}). "
            "Past this the lesson is two lessons.",
            f"Split after BEAT {max_beats}, or merge the overlapping beats.")
    elif len(beats) < min_beats:
        add(findings, "medium", "structure.too-few-beats", lesson, lesson.start_line,
            f"{len(beats)} beat(s)",
            f"Only {len(beats)} beat(s) for a {runtime:g}-minute lesson.",
            "Either add the missing teaching points or shorten the target runtime.")

    for beat in beats:
        text = " ".join(s.text for s in section_sentences(beat))
        if not text:
            add(findings, "high", "structure.empty-beat", lesson, beat.start_line, beat.title,
                "Beat section is empty.",
                "Fill Teach / Show / Say, or delete the beat.")

    bad_steps = []
    for demo in demos:
        steps = [(lineno, raw) for lineno, raw in demo.lines
                 if re.match(r"^\s*\d+[.)]\s+\S", raw)]
        for lineno, raw in steps:
            body = strip_to_speech(raw)
            tokens = [w.lower().strip(".,:;\"'") for w in body.split()]
            has_verb = any(t in STEP_VERBS or t.rstrip("s") in STEP_VERBS for t in tokens[:6])
            if not has_verb:
                bad_steps.append({"line": lineno, "text": body})
                add(findings, "medium", "structure.demo-step-not-executable", lesson, lineno, body,
                    "Demo step has no action verb — it describes rather than instructs.",
                    "Start with what to click or type: 'Click Settings', 'Type the API key'.")
            elif len(tokens) < 4:
                bad_steps.append({"line": lineno, "text": body})
                add(findings, "medium", "structure.demo-step-not-executable", lesson, lineno, body,
                    "Demo step names an action but no object or target.",
                    "Say exactly what gets clicked, typed or opened, and what appears after.")
        if steps:
            demo_text = " ".join(s.text for s in section_sentences(demo))
            if not re.search(r"\b(if (it|you|that)|fails?|error|instead|doesn'?t|won'?t|"
                             r"missing|wrong|breaks?)\b", demo_text, re.I):
                add(findings, "low", "structure.demo-no-failure-case", lesson, demo.start_line,
                    demo.title,
                    "Demo has no failure case. It will fail on camera.",
                    "Add: 'If you see X instead, it's because Y.'")

    for kind, label, severity in (("frame", "FRAME", "medium"),
                                  ("sidebar", "PRODUCTION SIDEBAR", "low"),
                                  ("ledger", "SOURCE LEDGER", "medium")):
        if not lesson.of_kind(kind):
            add(findings, severity, f"structure.no-{kind}", lesson, lesson.start_line,
                lesson.title,
                f"No `## {label}` section.",
                f"Add it from templates/script-lesson.md.")

    for lineno, raw in lesson.raw_lines():
        if PLACEHOLDER.search(raw) and "GAP:" not in raw.upper():
            add(findings, "medium", "structure.placeholder", lesson, lineno, raw.strip(),
                "Unfilled `{...}` template placeholder.",
                "Replace it, or turn it into a `[GAP: ...]` so it lands on the prep checklist.")

    return {"beats": len(beats), "max_beats": max_beats, "has_recap": bool(recap),
            "has_demo": bool(demos), "bad_demo_steps": bad_steps}


# --- gaps ------------------------------------------------------------------

def collect_markers(lesson: Lesson) -> list:
    out = []
    for lineno, raw in lesson.raw_lines():
        for m in MARKER_GAP.finditer(raw):
            out.append({"kind": "gap", "line": lineno, "text": m.group(1).strip()})
        for m in MARKER_VERIFY.finditer(raw):
            out.append({"kind": "verify", "line": lineno, "text": m.group(1).strip()})
    return out


SIDEBAR_FIELDS = ("assets to prepare", "b-roll", "on-screen text", "links to mention",
                  "edit notes", "lower-thirds")


def collect_prep(lesson: Lesson) -> list:
    """Pre-shoot items the PRODUCTION SIDEBAR already names."""
    out = []
    for section in lesson.of_kind("sidebar"):
        for lineno, raw in section.lines:
            m = re.match(r"^\s*[-*+]\s+\*\*([^*]+?):\*\*\s*(.+)$", raw)
            if not m:
                continue
            field_name = m.group(1).strip().lower()
            value = strip_to_speech(m.group(2))
            if field_name in SIDEBAR_FIELDS and value and not PLACEHOLDER.search(m.group(2)):
                out.append({"field": m.group(1).strip(), "line": lineno, "text": value})
    return out


# ---------------------------------------------------------------------------
# reporting
# ---------------------------------------------------------------------------

SEVERITY_TITLES = {
    "high": "Blocking — fix before you record",
    "medium": "Fix before you record",
    "low": "Tidy up",
    "info": "Noted (not defects)",
}


def write_report(out_dir: Path, lessons_summary: list, findings: list, config: dict) -> Path:
    lines = [
        "# Script lint",
        "",
        "Deterministic checks only — runtime math, speakability, hook rules, citation of",
        "numbers, slop phrasing, structure. It flags; you judge. Nothing here reads for",
        "meaning, so a clean report is not a good script, only a recordable one.",
        "",
        f"**Config:** {config['wpm']:g} wpm · runtime tolerance ±{config['tolerance'] * 100:.0f}% "
        f"· breath limit {config['breath']} words · hook limit {config['hook_max']} words "
        f"· demo counted at {DEMO_DENSITY:g}x density",
        "",
        "## Lesson summary",
        "",
        "| Lesson | Target | Spoken words | Est. runtime | Drift | Beats | Hook | High | Med | Low |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in lessons_summary:
        rt = s["runtime"]
        drift = f"{rt['drift_pct']:+.0f}%" if rt["drift_pct"] is not None else "—"
        lines.append(
            "| {lesson} | {target} | {words} | {est:g} min | {drift} | {beats}/{maxb} | "
            "{hook} | {high} | {med} | {low} |".format(
                lesson=s["lesson"],
                target=f"{rt['target_runtime']:g} min" if rt["target_runtime"] else "—",
                words=rt["spoken_words"],
                est=rt["estimated_minutes"],
                drift=drift,
                beats=s["structure"]["beats"],
                maxb=s["structure"]["max_beats"],
                hook=f"{s['hook']['words']}w" if s["hook"]["present"] else "MISSING",
                high=s["counts"].get("high", 0),
                med=s["counts"].get("medium", 0),
                low=s["counts"].get("low", 0),
            ))
    lines.append("")

    for severity in ("high", "medium", "low"):
        items = [f for f in findings if f.severity == severity]
        if not items:
            continue
        lines += [f"## {SEVERITY_TITLES[severity]} ({len(items)})", ""]
        for f in items:
            lines += [
                f"### `{Path(f.file).name}:{f.line}` — {f.check}",
                "",
                f"- **Lesson:** {f.lesson}",
                f"- **Problem:** {f.message}",
                f"- **Offending text:** {f.text or '—'}",
                f"- **Fix:** {f.fix}",
                "",
            ]

    longest = [
        (s["lesson"], item)
        for s in lessons_summary for item in s["long_sentences"]
    ]
    longest.sort(key=lambda pair: -pair[1]["words"])
    if longest:
        lines += ["## Unspeakable sentences, worst first", "",
                  "| Words | Lesson | Line | Sentence |", "|---|---|---|---|"]
        for lesson_name, item in longest[:20]:
            text = item["text"].replace("|", "\\|")
            lines.append(f"| {item['words']} | {lesson_name} | {item['line']} | {text[:180]} |")
        lines.append("")

    lines += ["## What this does not check", "",
              "- Whether the teaching is correct, or whether the examples are the user's.",
              "- Whether the lesson contains one line the source would not have said.",
              "- Whether wording was lifted from the source — that is `similarity_guard.py`.",
              ""]

    path = out_dir / "script_lint.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_prep_checklist(out_dir: Path, lessons_summary: list) -> Path:
    total_gaps = sum(len([m for m in s["markers"] if m["kind"] == "gap"]) for s in lessons_summary)
    total_verify = sum(len([m for m in s["markers"] if m["kind"] == "verify"]) for s in lessons_summary)
    total_uncited = sum(len(s["uncited_numbers"]) for s in lessons_summary)
    total_assets = sum(len(s["prep"]) for s in lessons_summary)

    lines = [
        "# Pre-shoot checklist",
        "",
        "Everything the script says you still have to supply, verify or set up, pulled out",
        "of every lesson. Work top to bottom. Nothing below is written yet — these are the",
        "holes you left on purpose plus the ones the linter found.",
        "",
        f"**{total_gaps}** gaps to fill · **{total_verify}** claims to verify · "
        f"**{total_uncited}** uncited figures · **{total_assets}** assets to prepare",
        "",
        "| Lesson | Gaps | Verify | Uncited figures | Assets | Runtime |",
        "|---|---|---|---|---|---|",
    ]
    for s in lessons_summary:
        rt = s["runtime"]
        drift = f"{rt['drift_pct']:+.0f}%" if rt["drift_pct"] is not None else "—"
        lines.append(
            f"| {s['lesson']} | {len([m for m in s['markers'] if m['kind'] == 'gap'])} | "
            f"{len([m for m in s['markers'] if m['kind'] == 'verify'])} | "
            f"{len(s['uncited_numbers'])} | {len(s['prep'])} | "
            f"{rt['estimated_minutes']:g} min ({drift}) |")
    lines.append("")

    if total_gaps:
        lines += ["## 1. Your material — nobody else can fill these", ""]
        for s in lessons_summary:
            gaps = [m for m in s["markers"] if m["kind"] == "gap"]
            if not gaps:
                continue
            lines += [f"**{s['lesson']}** — `{Path(s['file']).name}`", ""]
            for m in gaps:
                lines.append(f"- [ ] {m['text']}  ·  line {m['line']}")
            lines.append("")

    if total_verify or total_uncited:
        lines += ["## 2. Verify before you say it on camera", "",
                  "An uncited number in your own product is your liability, not the source's.",
                  ""]
        for s in lessons_summary:
            verify = [m for m in s["markers"] if m["kind"] == "verify"]
            uncited = s["uncited_numbers"]
            if not verify and not uncited:
                continue
            lines += [f"**{s['lesson']}** — `{Path(s['file']).name}`", ""]
            for m in verify:
                lines.append(f"- [ ] {m['text']}  ·  line {m['line']}")
            for u in uncited:
                lines.append(
                    f"- [ ] Cite or cut **{u['figure']}** ({u['kind']})  ·  line {u['line']}  "
                    f"·  \"{u['sentence'][:110]}\"")
            lines.append("")

    if total_assets:
        lines += ["## 3. Set up before you hit record", ""]
        for s in lessons_summary:
            if not s["prep"]:
                continue
            lines += [f"**{s['lesson']}**", ""]
            for item in s["prep"]:
                lines.append(f"- [ ] *{item['field']}:* {item['text']}")
            lines.append("")

    over = [s for s in lessons_summary
            if s["runtime"]["drift_pct"] is not None and abs(s["runtime"]["drift_pct"]) > 15]
    if over:
        lines += ["## 4. Trim or split before the shoot", ""]
        for s in over:
            rt = s["runtime"]
            direction = "over" if rt["drift_pct"] > 0 else "under"
            delta = abs(round(rt["effective_words"] - (rt["target_runtime"] or 0) * WPM))
            lines.append(
                f"- [ ] **{s['lesson']}** is {abs(rt['drift_pct']):.0f}% {direction} "
                f"({rt['spoken_words']} spoken words vs a {rt['target_runtime']:g}-min target) "
                f"— {'cut' if rt['drift_pct'] > 0 else 'add'} ~{delta} words")
        lines.append("")

    lines += ["---", "",
              "Regenerate with `script_lint.py <script-folder>` after every edit pass.", ""]

    path = out_dir / "prep-checklist.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------

def lint_file(path: Path, findings: list, config: dict) -> list:
    summaries = []
    for lesson in parse_script_file(path):
        before = len(findings)
        spoken = lesson_spoken(lesson)
        runtime = check_runtime(lesson, spoken, findings, config["wpm"], config["tolerance"])
        long_sentences = check_speakable(lesson, spoken, findings, config["breath"],
                                         config["long_words"])
        hook = check_hook(lesson, findings, config["hook_max"])
        uncited = check_numbers(lesson, spoken, findings)
        slop = check_slop(lesson, spoken, findings)
        structure = check_structure(lesson, spoken, findings)
        markers = collect_markers(lesson)
        prep = collect_prep(lesson)

        mine = findings[before:]
        counts: dict = {}
        for f in mine:
            counts[f.severity] = counts.get(f.severity, 0) + 1

        summaries.append({
            "file": lesson.file,
            "lesson": lesson.title,
            "line": lesson.start_line,
            "runtime": runtime,
            "hook": hook,
            "structure": structure,
            "long_sentences": long_sentences,
            "uncited_numbers": uncited,
            "slop": slop,
            "markers": markers,
            "prep": prep,
            "counts": counts,
        })
    return summaries


def main(argv) -> int:
    p = argparse.ArgumentParser(description="Deterministic QA over recording scripts.")
    p.add_argument("input", help="A script .md file or a folder of them")
    p.add_argument("--out", help="Output folder. Defaults to <input>/qa (or <file-parent>/qa)")
    p.add_argument("--wpm", type=float, default=WPM, help="Spoken pace (default 140)")
    p.add_argument("--tolerance", type=float, default=0.15,
                   help="Allowed runtime drift, fraction (default 0.15)")
    p.add_argument("--breath", type=int, default=BREATH_WORDS,
                   help="Words per breath before a sentence is flagged (default 30)")
    p.add_argument("--long-words", type=int, default=LONG_SENTENCE_WORDS,
                   help="Sentence length that is a blocking problem (default 45)")
    p.add_argument("--hook-max-words", type=int, default=HOOK_MAX_WORDS,
                   help="Hook word ceiling (default 45)")
    p.add_argument("--fail-on", choices=["high", "medium", "low", "never"], default="high",
                   help="Lowest severity that exits 1 (default high)")
    args = p.parse_args(argv)

    root = Path(args.input).expanduser().resolve()
    if not root.exists():
        print(json.dumps({"status": "error", "error": f"Not found: {root}"}))
        return 2

    if root.is_file():
        files = [root]
        default_out = root.parent / "qa"
    else:
        files = sorted(f for f in root.rglob("*.md")
                       if f.is_file() and f.name not in OWN_OUTPUTS)
        default_out = root / "qa"
    if not files:
        print(json.dumps({"status": "error", "error": f"No .md scripts under {root}"}))
        return 3

    out_dir = Path(args.out).expanduser().resolve() if args.out else default_out
    out_dir.mkdir(parents=True, exist_ok=True)

    config = {
        "wpm": args.wpm,
        "tolerance": args.tolerance,
        "breath": args.breath,
        "long_words": args.long_words,
        "hook_max": args.hook_max_words,
        "fail_on": args.fail_on,
    }

    findings: list[Finding] = []
    summaries: list = []
    for f in files:
        summaries.extend(lint_file(f, findings, config))

    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.file, f.line))

    counts: dict = {}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1

    md_path = write_report(out_dir, summaries, findings, config)
    prep_path = write_prep_checklist(out_dir, summaries)

    payload = {
        "status": "ok",
        "input": str(root),
        "config": config,
        "files": [str(f) for f in files],
        "lesson_count": len(summaries),
        "finding_counts": counts,
        "lessons": summaries,
        "findings": [asdict(f) for f in findings],
    }
    json_path = out_dir / "script_lint.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.fail_on == "never":
        blocking = 0
    else:
        limit = SEVERITY_ORDER[args.fail_on]
        blocking = sum(1 for f in findings if SEVERITY_ORDER[f.severity] <= limit)

    print(json.dumps({
        "status": "ok",
        "verdict": "fail" if blocking else "pass",
        "json": str(json_path),
        "markdown": str(md_path),
        "prep_checklist": str(prep_path),
        "lessons": len(summaries),
        "findings": counts,
        "blocking": blocking,
        "fail_on": args.fail_on,
        "gaps": sum(len([m for m in s["markers"] if m["kind"] == "gap"]) for s in summaries),
        "needs_verify": sum(len([m for m in s["markers"] if m["kind"] == "verify"]) for s in summaries),
        "worst": [
            {"file": Path(f.file).name, "line": f.line, "check": f.check, "text": f.text[:90]}
            for f in findings[:5]
        ],
        "next": "Read prep-checklist.md before the shoot; fix the high findings first.",
    }, ensure_ascii=False, indent=2))
    return 1 if blocking else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
