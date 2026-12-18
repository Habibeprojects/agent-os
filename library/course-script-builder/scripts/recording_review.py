"""Close the loop after recording: compare what was said to what was planned.

Takes the transcript of the user's OWN recording and the planned script, then
answers the questions that change what they do next: which beats never made it
out of their mouth, how long it actually ran, how fast they actually talk, how
far the word-for-word parts drifted — and squeezes a second set of products out
of the same recording (chapters, clips, a blog outline, and the improvised
material that was never in the script).

Matching is content-similarity based (normalized token sets + bigram shingles),
not exact wording, because the middle of a lesson gets improvised. Uncertain
matches are reported as `uncertain`, never as `skipped` — a false "you skipped
this" costs a pointless re-shoot.

Reads recordings as .md (from course_transcript_tool.py), .srt, .vtt, .txt, or a
transcript_manifest.json covering several lessons. Reads planned scripts as the
markdown produced from templates/script-lesson.md.

Usage:
    python recording_review.py <recording-file|folder|transcript_manifest.json> \
        --script <planned-script-file-or-folder> \
        --out <build-folder> \
        [--map "m1-l1-script.md=m1-l1-take2.md"] \
        [--threshold 0.30] [--uncertain 0.18] [--wpm 140] [--clips 8]
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path

TEXT_EXTS = {".md", ".txt", ".srt", ".vtt"}

# ---------------------------------------------------------------------------
# extract_value.py is imported as a sibling module so the value-signal patterns
# stay defined in exactly one place.
# ---------------------------------------------------------------------------

def _load_extract_value():
    path = Path(__file__).resolve().with_name("extract_value.py")
    spec = importlib.util.spec_from_file_location("csb_extract_value", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load sibling module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


EV = _load_extract_value()

# Weights for ranking clip candidates. Mechanics and frameworks travel well as
# shorts; a tool mention on its own does not; hype is a reason NOT to clip.
CLIP_WEIGHTS = {
    "framework": 3.0,
    "mechanic": 2.6,
    "exact_input": 2.4,
    "number": 2.0,
    "failure": 2.0,
    "conditional": 1.4,
    "anti_pattern": 1.4,
    "objection": 1.3,
    "story": 1.2,
    "tool": 0.4,
    "hype": -2.0,
}

# A clip that opens on one of these is answering a sentence the viewer never
# heard. It is not self-contained.
DANGLING_OPENERS = {
    "so", "and", "but", "then", "that", "this", "which", "because", "also",
    "anyway", "okay", "ok", "right", "now", "plus", "however", "though",
    "again", "otherwise", "instead", "yeah", "um", "uh",
}

EXTRA_STOPWORDS = {
    "gonna", "wanna", "gotta", "alright", "obviously", "essentially", "basically",
    "literally", "honestly", "quickly", "simply", "let", "lets", "put", "take",
    "use", "using", "used", "one", "two", "three", "need", "needs", "start",
}

STOPWORDS = set(EV.STOPWORDS) | EXTRA_STOPWORDS

NON_SPOKEN_HEADINGS = ("production sidebar", "gaps", "source ledger", "notes", "assets", "references", "repurpose", "slides")

MARKER_RE = re.compile(r"\[(?:show|pause|slow|cut|emphasis|b-roll|beat)\b[^\]]*\]", re.I)
GAP_RE = re.compile(r"\[(?:GAP|NEEDS VERIFY|TODO)\b[^\]]*\]", re.I)
LABEL_RE = re.compile(r"\*\*\s*(teach|show|say|do|note|on-screen text|b-roll)\b[^*]*\*\*\s*:?", re.I)


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------

@dataclass
class Chunk:
    idx: int
    start: float
    end: float
    text: str


@dataclass
class Beat:
    key: str
    kind: str          # hook | frame | beat | demo | recap | section
    title: str
    order: int
    text: str
    verbatim: str      # the word-for-word part (blockquote), when there is one
    words: int


@dataclass
class PlannedLesson:
    lesson_id: str
    title: str
    path: str
    target_runtime_min: float | None
    spoken_words: int
    beats: list[Beat] = field(default_factory=list)


@dataclass
class BeatMatch:
    beat: str
    kind: str
    title: str
    status: str        # delivered | uncertain | skipped
    score: float
    planned_order: int
    delivered_order: int | None
    start: float | None
    end: float | None
    timestamp: str | None
    planned_words: int
    delivered_words: int
    delivered_text: str
    note: str = ""


@dataclass
class DriftReport:
    part: str
    status: str        # as-written | drifted | rewritten | not-found | no-plan
    ratio: float
    changed_words: int
    planned: str
    delivered: str
    timestamp: str | None
    changes: list[str] = field(default_factory=list)


@dataclass
class Clip:
    lesson: str
    rank: int
    start: str
    end: str
    duration_seconds: float
    score: float
    signals: list[str]
    reason: str
    text: str


@dataclass
class Improvised:
    lesson: str
    timestamp: str
    type: str
    text: str


# ---------------------------------------------------------------------------
# text normalization and similarity
# ---------------------------------------------------------------------------

def stem(word: str) -> str:
    if len(word) > 5 and word.endswith("ing"):
        return word[:-3]
    if len(word) > 4 and word.endswith("ed"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokens(text: str) -> list[str]:
    out: list[str] = []
    for raw in re.findall(r"[a-z0-9][a-z0-9']*", text.lower()):
        word = raw.strip("'")
        if not word or word in STOPWORDS or len(word) < 2:
            continue
        out.append(stem(word))
    return out


def bigrams(seq: list[str]) -> set[tuple[str, str]]:
    return set(zip(seq, seq[1:]))


def similarity(plan: list[str], said: list[str]) -> float:
    """Blend of containment, Dice and bigram overlap.

    Containment carries the most weight because the delivered passage is usually
    longer than the planned beat (people pad live). Dice keeps a huge window from
    scoring well on containment alone. Bigram overlap rewards phrasing that
    genuinely survived, which separates a paraphrase from a coincidence.
    """
    a, b = set(plan), set(said)
    if not a or not b:
        return 0.0
    inter = a & b
    containment = len(inter) / len(a)
    dice = 2 * len(inter) / (len(a) + len(b))
    ba, bb = bigrams(plan), bigrams(said)
    bigram_cont = (len(ba & bb) / len(ba)) if ba else 0.0
    return round(0.55 * containment + 0.30 * dice + 0.15 * bigram_cont, 4)


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9'&$%-]+", text))


def fmt_clock(seconds: float) -> str:
    total = int(round(seconds))
    h, m, s = total // 3600, (total % 3600) // 60, total % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def fmt_stamp(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}"


# ---------------------------------------------------------------------------
# recording side
# ---------------------------------------------------------------------------

SRT_TIME = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[.,](\d{1,3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[.,](\d{1,3})"
)
MD_SEGMENT = re.compile(r"^- `(\d+(?:\.\d+)?)` → `(\d+(?:\.\d+)?)`: (.*)$", re.M)


def _srt_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000.0


def load_segments(path: Path) -> tuple[list[Chunk], bool, float | None]:
    """Return (segments, has_timing, duration_hint_seconds)."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    suffix = path.suffix.lower()
    segments: list[Chunk] = []

    if suffix in (".srt", ".vtt"):
        for block in re.split(r"\n\s*\n", text):
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            start = end = None
            body: list[str] = []
            for line in lines:
                m = SRT_TIME.search(line)
                if m:
                    start = _srt_seconds(*m.groups()[:4])
                    end = _srt_seconds(*m.groups()[4:])
                    continue
                if re.fullmatch(r"\d+", line) or line.upper() == "WEBVTT":
                    continue
                body.append(line)
            if body and start is not None and end is not None:
                segments.append(Chunk(len(segments), start, end, " ".join(body)))
        if segments:
            return segments, True, segments[-1].end

    hits = MD_SEGMENT.findall(text)
    if hits:
        for start, end, body in hits:
            body = body.strip()
            if body:
                segments.append(Chunk(len(segments), float(start), float(end), body))
        duration = segments[-1].end if segments else None
        dm = re.search(r"Duration seconds: `([\d.]+)`", text)
        if dm:
            duration = max(duration or 0.0, float(dm.group(1)))
        return segments, True, duration

    # untimed fallback: sentences, no clock
    body = text
    m = re.search(r"## Full transcript\n\n(.*?)(\n\n## |\Z)", text, flags=re.S)
    if m:
        body = m.group(1)
    body = re.sub(r"^#.*$", "", body, flags=re.M)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", body).strip()) if s.strip()]
    for s in sentences:
        segments.append(Chunk(len(segments), 0.0, 0.0, s))
    dm = re.search(r"Duration seconds: `([\d.]+)`", text)
    return segments, False, float(dm.group(1)) if dm else None


def merge_chunks(segments: list[Chunk], max_words: int = 32) -> list[Chunk]:
    """Group whisper's tiny segments into sentence-ish units, keeping both ends."""
    merged: list[Chunk] = []
    buf: list[str] = []
    start = 0.0
    end = 0.0
    for seg in segments:
        if not buf:
            start = seg.start
        buf.append(seg.text.strip())
        end = seg.end
        joined = " ".join(buf)
        if len(joined.split()) >= max_words or re.search(r'[.!?]"?$', seg.text.strip()):
            merged.append(Chunk(len(merged), start, end, re.sub(r"\s+", " ", joined).strip()))
            buf = []
    if buf:
        merged.append(Chunk(len(merged), start, end, re.sub(r"\s+", " ", " ".join(buf)).strip()))
    return [c for c in merged if c.text and not EV.FILLER.match(c.text)]


# ---------------------------------------------------------------------------
# script side
# ---------------------------------------------------------------------------

def clean_spoken(raw: str) -> str:
    text = raw
    text = MARKER_RE.sub(" ", text)
    text = GAP_RE.sub(" ", text)
    text = LABEL_RE.sub(" ", text)
    text = re.sub(r"^\s*>\s?", "", text, flags=re.M)
    text = re.sub(r"^\s*[-*]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*-{3,}\s*$", " ", text, flags=re.M)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\*{1,3}([^*]*)\*{1,3}", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\{[^}]*\}", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def blockquote(raw: str) -> str:
    lines = [l for l in raw.splitlines() if l.lstrip().startswith(">")]
    if not lines:
        return ""
    return clean_spoken("\n".join(lines))


def classify_heading(heading: str) -> tuple[str, str]:
    """Return (kind, title)."""
    plain = re.sub(r"\*+", "", heading).strip()
    low = plain.lower()
    title = plain
    if "—" in plain:
        head, _, tail = plain.partition("—")
        if tail.strip():
            title = tail.strip()
    title = re.sub(r"\((?:word-for-word|not spoken)\)", "", title, flags=re.I).strip()
    title = re.sub(r"^\d{1,2}:\d{2}[–\-—]\d{1,2}:\d{2}\s*", "", title).strip()

    if low.startswith("hook"):
        return "hook", "Hook"
    if low.startswith("frame"):
        return "frame", "Frame"
    if low.startswith("beat"):
        num = re.match(r"beat\s*(\d+)", low)
        label = f"BEAT {num.group(1)}" if num else "BEAT"
        return "beat", title or label
    if low.startswith("demo") or "walkthrough" in low:
        return "demo", title if title and not title.lower().startswith("demo") else "Demo / walkthrough"
    if low.startswith("recap"):
        return "recap", "Recap + bridge"
    return "section", title or plain


def beat_key(kind: str, heading: str, index: int) -> str:
    plain = re.sub(r"\*+", "", heading).strip()
    if kind == "beat":
        num = re.match(r"beat\s*(\d+)", plain.lower())
        return f"BEAT {num.group(1)}" if num else f"BEAT {index}"
    return {"hook": "HOOK", "frame": "FRAME", "demo": "DEMO", "recap": "RECAP"}.get(
        kind, plain.split("—")[0].strip().upper() or f"SECTION {index}"
    )


def parse_script(path: Path) -> PlannedLesson:
    text = path.read_text(encoding="utf-8", errors="ignore")
    title_m = re.search(r"^#\s+(.*)$", text, flags=re.M)
    title = title_m.group(1).strip() if title_m else path.stem

    runtime = None
    rm = re.search(r"Target runtime:\*{0,2}\s*[`*]{0,2}\s*(\d+(?:\.\d+)?)", text, re.I)
    if rm:
        runtime = float(rm.group(1))

    parts = re.split(r"^##\s+(.*)$", text, flags=re.M)
    beats: list[Beat] = []
    order = 0
    for i in range(1, len(parts), 2):
        heading, body = parts[i].strip(), parts[i + 1]
        if any(heading.lower().startswith(h) for h in NON_SPOKEN_HEADINGS):
            continue
        kind, sec_title = classify_heading(heading)
        spoken = clean_spoken(body)
        if not spoken:
            continue
        order += 1
        beats.append(
            Beat(
                key=beat_key(kind, heading, order),
                kind=kind,
                title=sec_title,
                order=order,
                text=spoken,
                verbatim=blockquote(body),
                words=word_count(spoken),
            )
        )

    return PlannedLesson(
        lesson_id=lesson_key(path.stem) or path.stem,
        title=title,
        path=str(path),
        target_runtime_min=runtime,
        spoken_words=sum(b.words for b in beats),
        beats=beats,
    )


# ---------------------------------------------------------------------------
# pairing scripts to recordings
# ---------------------------------------------------------------------------

def normalize_stem(stem_text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", stem_text.lower())


def lesson_key(stem_text: str) -> str | None:
    low = stem_text.lower()
    m = re.search(r"\bm(?:od(?:ule)?)?\s*[-_. ]?(\d+)\s*[-_. ]?l(?:esson)?\s*[-_. ]?(\d+)", low)
    if m:
        return f"m{int(m.group(1))}l{int(m.group(2))}"
    m = re.search(r"\bl(?:esson)?\s*[-_. ]?(\d+)", low)
    if m:
        return f"l{int(m.group(1))}"
    m = re.match(r"(\d{1,3})[-_. ]", low)
    if m:
        return f"l{int(m.group(1))}"
    return None


def stem_tokens(stem_text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", stem_text.lower()) if t and t not in
            {"script", "lesson", "take", "final", "raw", "rec", "recording", "transcript", "v1", "v2"}}


def pair_files(scripts: list[Path], recordings: list[Path], overrides: dict[str, str]) -> dict[str, Path | None]:
    """Map script path -> recording path (or None)."""
    pairing: dict[str, Path | None] = {}
    used: set[Path] = set()
    by_norm = {normalize_stem(r.stem): r for r in recordings}
    by_key: dict[str, Path] = {}
    for r in recordings:
        key = lesson_key(r.stem)
        if key and key not in by_key:
            by_key[key] = r

    for script in scripts:
        chosen: Path | None = None
        ov = overrides.get(normalize_stem(script.stem)) or overrides.get(script.stem)
        if ov:
            cand = Path(ov)
            if not cand.exists():
                cand = by_norm.get(normalize_stem(Path(ov).stem))
            chosen = cand if cand and cand.exists() else None
        if chosen is None:
            chosen = by_norm.get(normalize_stem(script.stem))
        if chosen is None:
            key = lesson_key(script.stem)
            if key:
                chosen = by_key.get(key)
        if chosen is None:
            st = stem_tokens(script.stem)
            best, best_score = None, 0.0
            for r in recordings:
                rt = stem_tokens(r.stem)
                if not st or not rt:
                    continue
                score = len(st & rt) / len(st | rt)
                if score > best_score:
                    best, best_score = r, score
            if best is not None and best_score >= 0.5:
                chosen = best
        if chosen is not None and chosen in used:
            chosen = None
        if chosen is not None:
            used.add(chosen)
        pairing[str(script)] = chosen
    return pairing


# ---------------------------------------------------------------------------
# matching
# ---------------------------------------------------------------------------

def best_window(
    plan_tokens: list[str],
    chunks: list[Chunk],
    used: set[int],
    allowed: range | None = None,
    max_words: int = 200,
) -> tuple[float, int, int]:
    """Best (score, start_idx, end_idx_inclusive) over contiguous unused chunks."""
    best = (0.0, -1, -1)
    indices = list(allowed) if allowed is not None else list(range(len(chunks)))
    for i in indices:
        if i >= len(chunks) or i in used:
            continue
        acc: list[str] = []
        words = 0
        for j in range(i, len(chunks)):
            if j in used:
                break
            if allowed is not None and j not in allowed:
                break
            acc.extend(tokens(chunks[j].text))
            words += word_count(chunks[j].text)
            score = similarity(plan_tokens, acc)
            if score > best[0]:
                best = (score, i, j)
            if words > max_words:
                break
    return best


def match_lesson(
    plan: PlannedLesson,
    chunks: list[Chunk],
    threshold: float,
    uncertain: float,
) -> tuple[list[BeatMatch], set[int]]:
    duration = chunks[-1].end if chunks else 0.0
    used: set[int] = set()
    results: dict[str, tuple[float, int, int]] = {}

    def window_budget(beat: Beat) -> int:
        return max(int(beat.words * 2.6) + 40, 90)

    # Anchor the word-for-word ends first, inside their own time windows, so the
    # hook cannot be "found" in the middle of the lesson.
    anchors = [
        ("hook", range(0, max(1, len(chunks) // 4))),
        ("recap", range(max(0, len(chunks) - max(3, len(chunks) // 4)), len(chunks))),
    ]
    for kind, window in anchors:
        for beat in [b for b in plan.beats if b.kind == kind]:
            plan_text = beat.verbatim or beat.text
            score, i, j = best_window(tokens(plan_text), chunks, used, window, window_budget(beat))
            if score >= uncertain and i >= 0:
                used.update(range(i, j + 1))
            results[beat.key] = (score, i, j)

    # Then everything else, strongest first, so a confident match claims its
    # segments before a weak one can steal them.
    rest = [b for b in plan.beats if b.key not in results]
    pending = {b.key: best_window(tokens(b.text), chunks, used, None, window_budget(b)) for b in rest}
    while pending:
        key = max(pending, key=lambda k: pending[k][0])
        score, i, j = pending.pop(key)
        beat = next(b for b in plan.beats if b.key == key)
        if score >= uncertain and i >= 0 and not (set(range(i, j + 1)) & used):
            used.update(range(i, j + 1))
            results[key] = (score, i, j)
        else:
            results[key] = best_window(tokens(beat.text), chunks, used, None, window_budget(beat))
            score2, i2, j2 = results[key]
            if score2 >= uncertain and i2 >= 0:
                used.update(range(i2, j2 + 1))
        pending = {k: best_window(tokens(next(b for b in plan.beats if b.key == k).text), chunks, used,
                                  None, window_budget(next(b for b in plan.beats if b.key == k)))
                   for k in pending}

    matches: list[BeatMatch] = []
    for beat in plan.beats:
        score, i, j = results.get(beat.key, (0.0, -1, -1))
        if score >= threshold and i >= 0:
            status = "delivered"
        elif score >= uncertain and i >= 0:
            status = "uncertain"
        else:
            status = "skipped"
        span = chunks[i:j + 1] if (i >= 0 and status != "skipped") else []
        delivered = " ".join(c.text for c in span)
        matches.append(
            BeatMatch(
                beat=beat.key,
                kind=beat.kind,
                title=beat.title,
                status=status,
                score=score,
                planned_order=beat.order,
                delivered_order=None,
                start=span[0].start if span else None,
                end=span[-1].end if span else None,
                timestamp=fmt_clock(span[0].start) if span else None,
                planned_words=beat.words,
                delivered_words=word_count(delivered),
                delivered_text=delivered,
                note="",
            )
        )

    # delivered order + reorder flags
    positioned = [m for m in matches if m.start is not None]
    positioned.sort(key=lambda m: m.start or 0.0)
    for n, m in enumerate(positioned, start=1):
        m.delivered_order = n
    planned_seq = [m.beat for m in sorted(positioned, key=lambda m: m.planned_order)]
    actual_seq = [m.beat for m in positioned]
    if planned_seq != actual_seq:
        sm = difflib.SequenceMatcher(None, planned_seq, actual_seq)
        keep = set()
        for block in sm.get_matching_blocks():
            keep.update(planned_seq[block.a: block.a + block.size])
        for m in positioned:
            if m.beat not in keep:
                m.note = (m.note + " reordered").strip()

    if duration <= 0:
        for m in matches:
            m.timestamp = None
    return matches, used


# ---------------------------------------------------------------------------
# drift on the word-for-word parts
# ---------------------------------------------------------------------------

def drift(part: str, planned: str, match: BeatMatch | None) -> DriftReport:
    if not planned:
        return DriftReport(part, "no-plan", 0.0, 0, "", "", None)
    if match is None or match.status == "skipped" or not match.delivered_text:
        return DriftReport(part, "not-found", 0.0, 0, planned, "", None)

    delivered = match.delivered_text
    pw = re.findall(r"[a-z0-9']+", planned.lower())
    dw = re.findall(r"[a-z0-9']+", delivered.lower())
    sm = difflib.SequenceMatcher(None, pw, dw)
    ratio = round(sm.ratio(), 4)

    changes: list[str] = []
    changed = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        was = " ".join(pw[i1:i2]) or "—"
        now = " ".join(dw[j1:j2]) or "—"
        changed += max(i2 - i1, j2 - j1)
        if len(changes) < 12:
            changes.append(f"{tag}: `{was}` -> `{now}`")

    if ratio >= 0.93:
        status = "as-written"
    elif ratio >= 0.70:
        status = "drifted"
    else:
        status = "rewritten"
    return DriftReport(part, status, ratio, changed, planned, delivered, match.timestamp, changes)


# ---------------------------------------------------------------------------
# improvised material, clips, chapters, blog outline
# ---------------------------------------------------------------------------

def pick_type(text: str) -> str:
    kinds = EV.classify(text)
    for kind in EV.TYPE_ORDER:
        if kind in kinds:
            return kind
    return "improvised"


def find_improvised(lesson: str, chunks: list[Chunk], used: set[int], min_words: int = 25) -> list[Improvised]:
    out: list[Improvised] = []
    run: list[Chunk] = []
    for c in chunks:
        if c.idx in used:
            if run:
                out.extend(_flush_improvised(lesson, run, min_words))
                run = []
            continue
        run.append(c)
    if run:
        out.extend(_flush_improvised(lesson, run, min_words))
    return out


def _flush_improvised(lesson: str, run: list[Chunk], min_words: int) -> list[Improvised]:
    text = " ".join(c.text for c in run).strip()
    if word_count(text) < min_words:
        return []
    return [Improvised(lesson=lesson, timestamp=fmt_stamp(run[0].start), type=pick_type(text), text=text)]


def clip_candidates(lesson: str, chunks: list[Chunk], limit: int, min_s: float = 20.0, max_s: float = 60.0) -> list[Clip]:
    windows: list[tuple[float, int, int, list[str]]] = []
    for i in range(len(chunks)):
        for j in range(i, len(chunks)):
            duration = chunks[j].end - chunks[i].start
            if duration > max_s:
                break
            if duration < min_s:
                continue
            text = " ".join(c.text for c in chunks[i:j + 1])
            signals = EV.classify(text)
            score = sum(CLIP_WEIGHTS.get(s, 0.0) for s in signals)
            if score <= 0:
                continue
            first = re.findall(r"[a-z']+", text.lower())
            if first and first[0] in DANGLING_OPENERS:
                score -= 1.6
            if re.search(r'[.!?]"?$', text.strip()):
                score += 0.4
            words = word_count(text)
            if words < 45:
                score -= 0.8
            windows.append((round(score, 2), i, j, signals))

    windows.sort(key=lambda w: -w[0])
    chosen: list[tuple[float, int, int, list[str]]] = []
    for w in windows:
        if w[0] <= 0:
            continue
        if any(not (w[2] < c[1] or w[1] > c[2]) for c in chosen):
            continue
        chosen.append(w)
        if len(chosen) >= limit:
            break

    clips: list[Clip] = []
    for rank, (score, i, j, signals) in enumerate(chosen, start=1):
        text = " ".join(c.text for c in chunks[i:j + 1])
        reason_bits = [EV.TYPE_TITLES.get(s, s).lower() for s in signals if CLIP_WEIGHTS.get(s, 0) > 0]
        reason = "carries " + ", ".join(reason_bits[:3]) if reason_bits else "high signal density"
        if "hype" in signals:
            reason += " — contains an unverified claim, cut or qualify it before posting"
        clips.append(
            Clip(
                lesson=lesson,
                rank=rank,
                start=fmt_clock(chunks[i].start),
                end=fmt_clock(chunks[j].end),
                duration_seconds=round(chunks[j].end - chunks[i].start, 1),
                score=score,
                signals=signals,
                reason=reason,
                text=text,
            )
        )
    return clips


def chapter_lines(matches: list[BeatMatch], improvised: list[Improvised], lesson_title: str) -> list[str]:
    rows: list[tuple[float, str]] = []
    for m in matches:
        if m.start is None or m.status == "skipped":
            continue
        label = {"hook": "Intro", "frame": "What you'll have", "recap": "Recap"}.get(m.kind, m.title)
        rows.append((m.start, label))
    for imp in improvised:
        seconds = sum(int(p) * f for p, f in zip(imp.timestamp.split(":"), (3600, 60, 1)))
        rows.append((float(seconds), title_from_text(imp.text)))
    rows.sort(key=lambda r: r[0])

    lines: list[str] = []
    seen: set[str] = set()
    for seconds, label in rows:
        label = label.strip().rstrip(".")
        if not label or label.lower() in seen:
            continue
        seen.add(label.lower())
        stamp = "00:00" if not lines else fmt_clock(seconds)
        lines.append(f"{stamp} {label[:70]}")
    if lines and not lines[0].startswith("00:00"):
        lines.insert(0, "00:00 Intro")
    return lines


def title_from_text(text: str, words: int = 6) -> str:
    terms = EV.top_terms(text, n=words)
    if not terms:
        return "Aside"
    return " ".join(t.capitalize() if i == 0 else t for i, t in enumerate(terms[:4]))


def blog_outline(lesson_title: str, matches: list[BeatMatch], improvised: list[Improvised],
                 chunks: list[Chunk]) -> dict:
    sections: list[dict] = []
    ordered = sorted(
        [m for m in matches if m.start is not None and m.kind in ("beat", "demo", "section")],
        key=lambda m: m.start or 0.0,
    )
    for m in ordered:
        span = [c for c in chunks if m.start is not None and m.end is not None and c.start >= m.start and c.end <= m.end]
        sections.append({
            "heading": m.title,
            "source": f"delivered beat {m.beat}",
            "timestamp": m.timestamp,
            "evidence": quotables(span or chunks, 3),
        })
    for imp in improvised:
        seconds = sum(int(p) * f for p, f in zip(imp.timestamp.split(":"), (3600, 60, 1)))
        span = [c for c in chunks if abs(c.start - seconds) < 1e-6 or (c.text in imp.text)]
        sections.append({
            "heading": title_from_text(imp.text),
            "source": f"improvised ({imp.type}) — not in the script",
            "timestamp": fmt_clock(seconds),
            "evidence": quotables(span or [], 2) or [{"timestamp": fmt_clock(seconds), "quote": imp.text[:400]}],
        })
    sections.sort(key=lambda s: s["timestamp"] or "")

    skipped = [m.title for m in matches if m.status == "skipped" and m.kind in ("beat", "demo")]
    return {
        "title": lesson_title,
        "sections": sections,
        "missing_from_video": skipped,
    }


def quotables(span: list[Chunk], limit: int) -> list[dict]:
    scored = []
    for c in span:
        signals = EV.classify(c.text)
        score = sum(CLIP_WEIGHTS.get(s, 0.0) for s in signals)
        if word_count(c.text) < 8:
            continue
        scored.append((score, c))
    scored.sort(key=lambda s: (-s[0], s[1].start))
    return [{"timestamp": fmt_clock(c.start), "quote": c.text.strip()} for _, c in scored[:limit]]


# ---------------------------------------------------------------------------
# per-lesson review
# ---------------------------------------------------------------------------

@dataclass
class LessonReview:
    lesson_id: str
    lesson_title: str
    script_path: str
    recording_path: str | None
    status: str
    has_timing: bool
    target_runtime_min: float | None
    actual_runtime_min: float | None
    planned_words: int
    spoken_words: int
    measured_wpm: float | None
    planned_wpm_assumed: float
    runtime_delta_min: float | None
    matches: list[BeatMatch] = field(default_factory=list)
    drift: list[DriftReport] = field(default_factory=list)
    improvised: list[Improvised] = field(default_factory=list)
    clips: list[Clip] = field(default_factory=list)
    chapters: list[str] = field(default_factory=list)
    blog: dict = field(default_factory=dict)


def review_lesson(plan: PlannedLesson, recording: Path | None, args) -> LessonReview:
    if recording is None:
        return LessonReview(
            lesson_id=plan.lesson_id,
            lesson_title=plan.title,
            script_path=plan.path,
            recording_path=None,
            status="no-recording",
            has_timing=False,
            target_runtime_min=plan.target_runtime_min,
            actual_runtime_min=None,
            planned_words=plan.spoken_words,
            spoken_words=0,
            measured_wpm=None,
            planned_wpm_assumed=args.wpm,
            runtime_delta_min=None,
        )

    raw, has_timing, duration_hint = load_segments(recording)
    chunks = merge_chunks(raw)
    for n, c in enumerate(chunks):
        c.idx = n

    matches, used = match_lesson(plan, chunks, args.threshold, args.uncertain)
    spoken_words = sum(word_count(c.text) for c in chunks)
    duration = (chunks[-1].end if (chunks and has_timing) else 0.0) or (duration_hint or 0.0)
    actual_min = round(duration / 60.0, 2) if duration else None
    measured_wpm = round(spoken_words / (duration / 60.0), 1) if duration else None

    hook_m = next((m for m in matches if m.kind == "hook"), None)
    recap_m = next((m for m in matches if m.kind == "recap"), None)
    hook_plan = next((b.verbatim or b.text for b in plan.beats if b.kind == "hook"), "")
    recap_plan = next((b.verbatim or b.text for b in plan.beats if b.kind == "recap"), "")

    improvised = find_improvised(plan.lesson_id, chunks, used, args.min_improv_words)
    clips = clip_candidates(plan.lesson_id, chunks, args.clips) if has_timing else []
    chapters = chapter_lines(matches, improvised, plan.title) if has_timing else []

    return LessonReview(
        lesson_id=plan.lesson_id,
        lesson_title=plan.title,
        script_path=plan.path,
        recording_path=str(recording),
        status="reviewed",
        has_timing=has_timing,
        target_runtime_min=plan.target_runtime_min,
        actual_runtime_min=actual_min,
        planned_words=plan.spoken_words,
        spoken_words=spoken_words,
        measured_wpm=measured_wpm,
        planned_wpm_assumed=args.wpm,
        runtime_delta_min=(round(actual_min - plan.target_runtime_min, 2)
                           if actual_min is not None and plan.target_runtime_min else None),
        matches=matches,
        drift=[drift("HOOK", hook_plan, hook_m), drift("RECAP", recap_plan, recap_m)],
        improvised=improvised,
        clips=clips,
        chapters=chapters,
        blog=blog_outline(plan.title, matches, improvised, chunks),
    )


# ---------------------------------------------------------------------------
# reports
# ---------------------------------------------------------------------------

def write_markdown(out_dir: Path, reviews: list[LessonReview], unmatched_recordings: list[str], args) -> Path:
    L: list[str] = [
        "# Recording review — what you said vs what you planned",
        "",
        f"Similarity threshold: **{args.threshold}** = delivered. "
        f"**{args.uncertain}–{args.threshold}** = uncertain (verify by ear, do not re-shoot on this alone). "
        f"Below **{args.uncertain}** = skipped.",
        "",
        "Matching is token-set + bigram overlap on normalized words, so rewording still matches "
        "as long as the subject nouns survive. A beat you delivered in *completely* different "
        "vocabulary can land in `uncertain` — that band exists so you check, not re-shoot.",
        "",
    ]

    # 1. skipped beats — the thing worth re-shooting
    L += ["## 1. Skipped beats — re-shoot candidates", ""]
    any_skipped = False
    for r in reviews:
        if r.status != "reviewed":
            continue
        skipped = [m for m in r.matches if m.status == "skipped"]
        uncertain = [m for m in r.matches if m.status == "uncertain"]
        if not skipped and not uncertain:
            L.append(f"- **{r.lesson_title}** — every planned beat landed. Nothing to re-shoot.")
            continue
        any_skipped = True
        L += [f"### {r.lesson_title}", ""]
        for m in skipped:
            weight = "RE-SHOOT" if m.kind in ("beat", "demo") else "minor"
            L.append(f"- **{m.beat} — {m.title}** · `{weight}` · best similarity {m.score} (below {args.uncertain})")
            L.append(f"  - Planned: {planned_excerpt(r, m.beat)}")
        for m in uncertain:
            L.append(f"- **{m.beat} — {m.title}** · `UNCERTAIN` · similarity {m.score} at `{m.timestamp or '--'}` "
                     f"— listen to that timestamp before deciding; it probably landed in other words.")
            L.append(f"  - Closest passage: \"{shorten(m.delivered_text, 220)}\"")
        L.append("")
    if not any_skipped:
        L.append("")
    L += ["Rule of thumb: a skipped **mechanic, number or step** is a re-shoot. A skipped "
          "aside, analogy or transition is an edit — or nothing at all. A delivered clinical statement that "
          "differs from the verified wording is a re-shoot. See `references/post-production.md`.", ""]

    # 2. runtime reality
    L += ["## 2. Runtime reality", "",
          "| Lesson | Planned | Actual | Delta | Planned words | Words spoken | **Measured WPM** |",
          "|---|---|---|---|---|---|---|"]
    for r in reviews:
        if r.status != "reviewed":
            L.append(f"| {r.lesson_title} | {fmt_min(r.target_runtime_min)} | — | — | {r.planned_words} | — | — |")
            continue
        L.append(
            f"| {r.lesson_title} | {fmt_min(r.target_runtime_min)} | {fmt_min(r.actual_runtime_min)} | "
            f"{fmt_delta(r.runtime_delta_min)} | {r.planned_words} | {r.spoken_words} | "
            f"**{r.measured_wpm if r.measured_wpm is not None else '—'}** |"
        )
    wpms = [r.measured_wpm for r in reviews if r.measured_wpm]
    if wpms:
        avg = round(sum(wpms) / len(wpms), 1)
        L += ["",
              f"**Your measured pace is {avg} words per minute.** Scriptcraft's default is "
              f"{args.wpm}. Plan the next script's word budget at **{avg}** — a {args.wpm}-word-per-minute "
              f"budget will run {abs(round((args.wpm / avg - 1) * 100))}% "
              f"{'long' if avg < args.wpm else 'short'} for you. "
              f"For a 10-minute lesson that is about {int(round(avg * 10))} words, not {args.wpm * 10}.",
              ""]

    # 3. unmatched
    missing = [r for r in reviews if r.status == "no-recording"]
    if missing or unmatched_recordings:
        L += ["## 3. Not paired", ""]
        for r in missing:
            L.append(f"- **{r.lesson_title}** (`{Path(r.script_path).name}`) — no recording found. "
                     "Not scored: this is unrecorded, not skipped.")
        for rec in unmatched_recordings:
            L.append(f"- Recording `{Path(rec).name}` matched no planned script. "
                     "Pass `--map \"<script-file>=<recording-file>\"` if it belongs to one.")
        L.append("")

    # 4. delivery diff
    L += ["## 4. Delivery diff", ""]
    for r in reviews:
        if r.status != "reviewed":
            continue
        L += [f"### {r.lesson_title}", "",
              "| Beat | Planned # | Delivered # | Status | Similarity | At | Planned w | Said w | Note |",
              "|---|---|---|---|---|---|---|---|---|"]
        for m in r.matches:
            L.append(
                f"| {m.beat} — {m.title} | {m.planned_order} | {m.delivered_order or '—'} | "
                f"`{m.status}` | {m.score} | {m.timestamp or '—'} | {m.planned_words} | "
                f"{m.delivered_words} | {m.note or ''} |"
            )
        L.append("")

    # 5. drift
    L += ["## 5. Drift on the word-for-word parts", "",
          "The hook and the recap are the two places the script is meant to be delivered as written.", ""]
    for r in reviews:
        if r.status != "reviewed":
            continue
        L += [f"### {r.lesson_title}", ""]
        for d in r.drift:
            if d.status == "no-plan":
                L.append(f"- **{d.part}** — not present in the script.")
                continue
            if d.status == "not-found":
                L.append(f"- **{d.part}** — `not-found` in the recording. This one is worth re-shooting: "
                         "it is the part the viewer decides on.")
                continue
            L += [f"- **{d.part}** — `{d.status}` · word-level match {round(d.ratio * 100)}% · "
                  f"{d.changed_words} words changed · at `{d.timestamp or '--'}`"]
            if d.status != "as-written":
                L += ["",
                      f"  | as written | \"{shorten(d.planned, 400)}\" |",
                      "  |---|---|",
                      f"  | **as delivered** | \"{shorten(d.delivered, 400)}\" |",
                      ""]
                if d.changes:
                    L.append("  Changes: " + "; ".join(d.changes[:6]))
                    L.append("")
        L.append("")

    # 6. improvised
    L += ["## 6. Improvised material — not in the script", "",
          "These passages map to no planned beat. This is usually the best content in the video and "
          "it exists nowhere else. Paste them into the value bank before they are lost.", ""]
    for r in reviews:
        if r.status != "reviewed" or not r.improvised:
            continue
        L += [f"### {r.lesson_title}", ""]
        for imp in r.improvised:
            L.append(f"- `{imp.lesson} @ {imp.timestamp}` — **{imp.type}** — {shorten(imp.text, 600)}")
        L.append("")
    if not any(r.improvised for r in reviews):
        L += ["Nothing improvised — you stuck to the script.", ""]

    # 7. chapters + clips pointers
    L += ["## 7. Chapters", "", "Paste `chapters.txt` into the video description. YouTube needs the first "
          "chapter at `00:00` and at least three chapters.", ""]
    for r in reviews:
        if not r.chapters:
            continue
        L += [f"**{r.lesson_title}**", "", "```text"] + r.chapters + ["```", ""]

    L += ["## 8. Clip candidates", "", f"Full list with transcripts in `clips.md`. Top picks:", ""]
    for r in reviews:
        for c in r.clips[:3]:
            L.append(f"- **{r.lesson_title}** `{c.start}–{c.end}` ({c.duration_seconds}s, score {c.score}) — {c.reason}")
    L.append("")

    # 9. blog outline
    L += ["## 9. Blog outline — from what was actually said", "",
          "Headings and evidence only. Hand this to a writing pass; do not publish the transcript.", ""]
    for r in reviews:
        if not r.blog or not r.blog.get("sections"):
            continue
        L += [f"### {r.blog['title']}", ""]
        for s in r.blog["sections"]:
            L.append(f"**{s['heading']}** — _{s['source']}_ · `{s['timestamp'] or '--'}`")
            for ev in s["evidence"]:
                L.append(f"  - `{ev['timestamp']}` \"{shorten(ev['quote'], 300)}\"")
            L.append("")
        if r.blog.get("missing_from_video"):
            L += ["_In the script but not in the video — decide per item: write it into the post as "
                  "extra value, or leave it as a reason to buy the course:_ "
                  + ", ".join(r.blog["missing_from_video"]), ""]

    path = out_dir / "recording_review.md"
    path.write_text("\n".join(L), encoding="utf-8")
    return path


def planned_excerpt(review: LessonReview, key: str) -> str:
    plan = review.blog.get("_planned_text", {}) if review.blog else {}
    return shorten(plan.get(key, ""), 240) if plan.get(key) else "(see the script)"


def shorten(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def fmt_min(value: float | None) -> str:
    return f"{value:g} min" if value else "—"


def fmt_delta(value: float | None) -> str:
    if value is None:
        return "—"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:g} min"


def write_chapters(out_dir: Path, reviews: list[LessonReview]) -> Path:
    lines: list[str] = []
    multi = sum(1 for r in reviews if r.chapters) > 1
    for r in reviews:
        if not r.chapters:
            continue
        if multi:
            lines += [f"# {r.lesson_title}"]
        lines += r.chapters
        if multi:
            lines.append("")
    if not lines:
        lines = ["(no timed recording — chapters need timestamps)"]
    path = out_dir / "chapters.txt"
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return path


def write_clips(out_dir: Path, reviews: list[LessonReview]) -> Path:
    L = ["# Clip candidates", "",
         "Self-contained 20–60 second segments, ranked by value signal. Timestamps are from the "
         "recording, so they cut straight in the editor. Check the opening line still makes sense "
         "with no setup before posting — that is the one thing the ranker can only guess at.", ""]
    empty = True
    for r in reviews:
        if not r.clips:
            continue
        empty = False
        L += [f"## {r.lesson_title}", ""]
        for c in r.clips:
            L += [
                f"### {c.rank}. `{c.start} → {c.end}` ({c.duration_seconds}s) · score {c.score}",
                "",
                f"**Why:** {c.reason}",
                f"**Signals:** {', '.join(c.signals) or '—'}",
                "",
                f"> {shorten(c.text, 1200)}",
                "",
            ]
    if empty:
        L += ["No clip candidates found. Either the recording has no timestamps, or no 20–60 second "
              "window carried enough signal. The second case usually means the lesson is all setup "
              "and no mechanics.", ""]
    path = out_dir / "clips.md"
    path.write_text("\n".join(L), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------

def collect_recordings(target: Path) -> list[Path]:
    if target.is_file():
        if target.name == "transcript_manifest.json" or target.suffix.lower() == ".json":
            data = json.loads(target.read_text(encoding="utf-8", errors="ignore"))
            out = []
            for res in data.get("results", []):
                if res.get("status") == "ok" and res.get("transcript_path"):
                    p = Path(res["transcript_path"])
                    if p.exists():
                        out.append(p)
            return out
        return [target] if target.suffix.lower() in TEXT_EXTS else []
    files = sorted(f for f in target.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXTS)
    skip = {"value_bank.md", "course_digest.md", "recording_review.md", "clips.md", "chapters.txt"}
    keep = [f for f in files if f.name not in skip]
    # prefer the .md when .md/.srt/.txt triplets exist for the same stem
    by_stem: dict[str, list[Path]] = {}
    for f in keep:
        by_stem.setdefault(normalize_stem(f.stem), []).append(f)
    order = {".md": 0, ".srt": 1, ".vtt": 2, ".txt": 3}
    return [sorted(v, key=lambda p: order.get(p.suffix.lower(), 9))[0] for v in by_stem.values()]


def collect_scripts(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    skip = {"recording_review.md", "clips.md", "value_bank.md"}
    return sorted(f for f in target.rglob("*.md") if f.is_file() and f.name not in skip)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv) -> int:
    p = argparse.ArgumentParser(
        description="Compare a recording against the script that planned it, and mine the recording for chapters, clips and a blog outline."
    )
    p.add_argument("recording", help="Transcript file, folder of transcripts, or transcript_manifest.json")
    p.add_argument("--script", required=True, help="Planned script file or folder of lesson scripts")
    p.add_argument("--out", help="Output folder. Defaults to <script-folder>/../review")
    p.add_argument("--map", action="append", default=[],
                   help='Force a pairing: --map "m1-l1-script.md=take3.md". Repeatable.')
    p.add_argument("--threshold", type=float, default=0.30, help="Similarity at or above which a beat counts as delivered")
    p.add_argument("--uncertain", type=float, default=0.18, help="Similarity below which a beat counts as skipped")
    p.add_argument("--wpm", type=float, default=140.0, help="The words-per-minute the script was planned at")
    p.add_argument("--clips", type=int, default=8, help="Max clip candidates per lesson")
    p.add_argument("--min-improv-words", type=int, default=25, help="Shortest unmatched passage worth reporting")
    args = p.parse_args(argv)

    if args.uncertain > args.threshold:
        print(json.dumps({"status": "error", "error": "--uncertain must be <= --threshold"}))
        return 2

    rec_root = Path(args.recording).expanduser().resolve()
    script_root = Path(args.script).expanduser().resolve()
    if not rec_root.exists():
        print(json.dumps({"status": "error", "error": f"Recording not found: {rec_root}"}))
        return 2
    if not script_root.exists():
        print(json.dumps({"status": "error", "error": f"Script not found: {script_root}"}))
        return 2

    recordings = collect_recordings(rec_root)
    scripts = collect_scripts(script_root)
    if not recordings:
        print(json.dumps({"status": "error", "error": f"No transcripts under {rec_root}"}))
        return 3
    if not scripts:
        print(json.dumps({"status": "error", "error": f"No script markdown under {script_root}"}))
        return 3

    overrides: dict[str, str] = {}
    for item in args.map:
        if "=" not in item:
            print(json.dumps({"status": "error", "error": f"--map needs LEFT=RIGHT, got: {item}"}))
            return 2
        left, right = item.split("=", 1)
        overrides[normalize_stem(Path(left.strip()).stem)] = right.strip()

    out_dir = Path(args.out).expanduser().resolve() if args.out else (
        (script_root if script_root.is_dir() else script_root.parent).parent / "review"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    plans = [parse_script(s) for s in scripts]
    pairing = pair_files(scripts, recordings, overrides)
    paired = {v for v in pairing.values() if v is not None}
    unmatched_recordings = [str(r) for r in recordings if r not in paired]

    reviews: list[LessonReview] = []
    planned_text: dict[str, dict[str, str]] = {}
    for plan, script in zip(plans, scripts):
        review = review_lesson(plan, pairing.get(str(script)), args)
        planned_text[plan.lesson_id] = {b.key: b.text for b in plan.beats}
        if review.blog is None:
            review.blog = {}
        review.blog["_planned_text"] = planned_text[plan.lesson_id]
        reviews.append(review)

    md_path = write_markdown(out_dir, reviews, unmatched_recordings, args)
    chapters_path = write_chapters(out_dir, reviews)
    clips_path = write_clips(out_dir, reviews)

    for r in reviews:
        if r.blog:
            r.blog.pop("_planned_text", None)

    wpms = [r.measured_wpm for r in reviews if r.measured_wpm]
    payload = {
        "status": "ok",
        "recording_input": str(rec_root),
        "script_input": str(script_root),
        "threshold": {"delivered_at_or_above": args.threshold, "skipped_below": args.uncertain},
        "planned_wpm_assumed": args.wpm,
        "measured_wpm_mean": round(sum(wpms) / len(wpms), 1) if wpms else None,
        "unmatched_recordings": unmatched_recordings,
        "lessons": [asdict(r) for r in reviews],
        "improvised_value_bank": [
            {"lesson": i.lesson, "timestamp": i.timestamp, "type": i.type, "text": i.text}
            for r in reviews for i in r.improvised
        ],
    }
    json_path = out_dir / "recording_review.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    skipped = [
        {"lesson": r.lesson_id, "beat": m.beat, "title": m.title, "kind": m.kind}
        for r in reviews for m in r.matches if m.status == "skipped"
    ]
    uncertain = [
        {"lesson": r.lesson_id, "beat": m.beat, "score": m.score, "at": m.timestamp}
        for r in reviews for m in r.matches if m.status == "uncertain"
    ]
    print(json.dumps({
        "status": "ok",
        "json": str(json_path),
        "markdown": str(md_path),
        "chapters": str(chapters_path),
        "clips": str(clips_path),
        "threshold": args.threshold,
        "uncertain_band": [args.uncertain, args.threshold],
        "lessons_reviewed": sum(1 for r in reviews if r.status == "reviewed"),
        "lessons_without_recording": [r.lesson_title for r in reviews if r.status == "no-recording"],
        "unmatched_recordings": [Path(u).name for u in unmatched_recordings],
        "skipped_beats": skipped,
        "uncertain_beats": uncertain,
        "improvised_passages": sum(len(r.improvised) for r in reviews),
        "clip_candidates": sum(len(r.clips) for r in reviews),
        "measured_wpm": {r.lesson_id: r.measured_wpm for r in reviews if r.measured_wpm},
        "runtime_delta_min": {r.lesson_id: r.runtime_delta_min for r in reviews if r.runtime_delta_min is not None},
        "next": "Read recording_review.md top-down: skipped beats first, runtime second. Then references/post-production.md for the re-shoot vs edit call.",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
