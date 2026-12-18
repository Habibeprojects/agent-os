"""Score a drafted script against a voice profile and name the drifting lines.

Reads the fingerprint written by voice_profile.py and measures a script (one
file or a folder of lesson files) against it on nine dimensions. Output is an
overall 0-100 match score, a score per lesson, and a list of the worst lines
with a concrete rewrite hint for each — the specific problem, never "make it
more natural".

Script structure is skipped, not scored: production sidebars, source ledgers,
gap lists, tables, code fences and `[show: ...]` markers are stripped, so the
numbers describe what gets spoken.

Usage:
    python voice_lint.py <script-file-or-folder> --profile <voice_profile.json> --out <folder>
    python voice_lint.py build/script --profile build/voice_profile.json --top 40
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from voice_profile import (  # noqa: E402  (sibling module, same folder)
    EXPANSION_COMPILED,
    HEDGE_COMPILED,
    LATINATE,
    PROFILE_VERSION,
    SLOP_COMPILED,
    STOPWORDS,
    TEXT_EXTS,
    Metrics,
    Sentence,
    content_words,
    count_contractions,
    measure,
    sentences_from_file,
    tokens,
)

# ---------------------------------------------------------------------------
# scoring model — weights are documented in the .md header, not hidden here
# ---------------------------------------------------------------------------

WEIGHTS = {
    "length_envelope": 22,
    "avoid_slop": 20,
    "contractions": 12,
    "pronoun_mix": 12,
    "rhythm": 10,
    "hedging": 8,
    "register": 8,
    "signature": 4,
    "tone": 4,
}

DIMENSION_TITLES = {
    "length_envelope": "Sentence-length envelope",
    "avoid_slop": "AI slop / avoid list",
    "contractions": "Contractions",
    "pronoun_mix": "Pronoun mix",
    "rhythm": "Rhythm (lumpiness)",
    "hedging": "Hedging",
    "register": "Register / word choice",
    "signature": "Signature vocabulary",
    "tone": "Profanity and slang level",
}

FIX_ORDERS = {
    "length_envelope": "Split the long lines. Every sentence over the hard max is a retake on camera.",
    "avoid_slop": "Delete the avoid-list words. Each one is a word the user has never said.",
    "contractions": "Contract everything. 'do not' -> \"don't\" across the whole draft.",
    "pronoun_mix": "Rewrite the pronouns to the user's mix before touching anything else — it changes who the script is talking to.",
    "rhythm": "Break up the uniform middle. Three short sentences, then a long one.",
    "hedging": "Cut the hedges. Say the thing or cut the claim.",
    "register": "Swap the long latinate words for the short ones the user actually uses.",
    "signature": "Work the user's own recurring words back in — cheapest possible fix.",
    "tone": "Match their swearing and slang level exactly, in both directions.",
}

CONTRACTION_FOR = {
    "do not": "don't", "does not": "doesn't", "did not": "didn't", "is not": "isn't",
    "are not": "aren't", "was not": "wasn't", "were not": "weren't", "will not": "won't",
    "would not": "wouldn't", "could not": "couldn't", "should not": "shouldn't",
    "cannot": "can't", "can not": "can't", "have not": "haven't", "has not": "hasn't",
    "had not": "hadn't", "it is": "it's", "that is": "that's", "there is": "there's",
    "there are": "there're (or recast)", "you are": "you're", "you will": "you'll",
    "you have": "you've", "we are": "we're", "we will": "we'll", "we have": "we've",
    "they are": "they're", "they will": "they'll", "they have": "they've", "i am": "I'm",
    "i will": "I'll", "i have": "I've", "let us": "let's", "he is": "he's", "she is": "she's",
    "who is": "who's", "what is": "what's", "here is": "here's", "must not": "mustn't",
}

SPLIT_HINTS = [" and ", " but ", " because ", " which ", " so that ", " while ", " when ", " if "]
ADJ_SUFFIX = re.compile(r"(ive|ful|ous|able|ible|ent|ant|ic|al|ary|less|ish)$", re.I)
TRIAD = re.compile(r"\b([a-z]{4,}), ([a-z]{4,}),? and ([a-z]{4,})\b", re.I)

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}


@dataclass
class Finding:
    file: str
    line: int
    severity: str
    kind: str
    problem: str
    fix: str
    excerpt: str


@dataclass
class LessonScore:
    lesson: str
    path: str
    words: int
    sentences: int
    score: float
    verdict: str
    dimensions: dict = field(default_factory=dict)
    findings: int = 0
    worst: list = field(default_factory=list)


def clamp(value: float) -> float:
    return round(max(0.0, min(100.0, value)), 1)


def verdict_for(score: float) -> str:
    if score >= 85:
        return "records as-is"
    if score >= 70:
        return "light pass — fix the flagged lines"
    if score >= 55:
        return "rewrite the flagged lines before recording"
    return "voice drift — this is not their script yet"


# ---------------------------------------------------------------------------
# dimensions
# ---------------------------------------------------------------------------

def dim(score: float, observed: str, target: str, note: str = "") -> dict:
    return {"score": clamp(score), "observed": observed, "target": target, "note": note}


def score_dimensions(s: Metrics, p: dict, sents: list[Sentence]) -> dict:
    pm = p["metrics"]
    env = p["envelope"]
    out: dict[str, dict] = {}

    # 1. length envelope
    over_hard = sum(1 for x in sents if x.words > env["hard_max"])
    over_hard_pct = round(over_hard / len(sents) * 100, 1) if sents else 0.0
    pen = 0.0
    pen += max(0.0, s.pct_over_25 - max(pm["pct_over_25"], 2.0)) * 2.5
    pen += max(0.0, pm["pct_under_8"] - s.pct_under_8) * 1.2
    pen += max(0.0, s.pct_under_8 - pm["pct_under_8"] - 10) * 1.0
    pen += abs(s.mean_len - pm["mean_len"]) / max(pm["mean_len"], 1.0) * 60
    pen += over_hard_pct * 1.5
    out["length_envelope"] = dim(
        100 - pen,
        f"mean {s.mean_len}w, p90 {s.p90_len}w, {s.pct_over_25}% over 25w, {over_hard} sentence(s) over the {env['hard_max']}w hard max",
        f"mean {pm['mean_len']}w, p90 {pm['p90_len']}w, {pm['pct_over_25']}% over 25w",
        f"{over_hard_pct}% of the script is unrecordable at their pace" if over_hard_pct > 5 else "",
    )

    # 2. avoid list / AI slop — words already in their own writing are exempt
    exempt = set(p.get("slop_used", []))
    hits = sum(v for k, v in s.slop_counts.items() if k not in exempt)
    slop_rate = round(hits / max(s.sentences, 1) * 100, 2)
    flagged = [k for k in s.slop_counts if k not in exempt]
    out["avoid_slop"] = dim(
        100 - slop_rate * 10,
        f"{hits} hit(s) = {slop_rate} per 100 sentences" + (f" ({', '.join(flagged[:8])})" if flagged else ""),
        "0 — every term on the avoid list is absent from their samples",
        "Each hit costs 10 points per 100 sentences." if hits else "",
    )

    # 3. contractions
    if pm["contraction_density"] is None or s.contraction_density is None:
        out["contractions"] = dim(
            -1, f"{s.contractions_per_100w}/100w", f"{pm['contractions_per_100w']}/100w",
            "skipped — too few chances to contract to measure",
        )
    else:
        diff = abs(s.contraction_density - pm["contraction_density"])
        out["contractions"] = dim(
            100 - diff * 130,
            f"density {s.contraction_density} ({s.contractions_per_100w}/100w)",
            f"density {pm['contraction_density']} ({pm['contractions_per_100w']}/100w)",
            "",
        )

    # 4. pronoun mix
    if pm["pronouns_per_1000"] < 5:
        out["pronoun_mix"] = dim(-1, "", "", "skipped — the sample barely uses pronouns")
    else:
        tv = 0.5 * sum(abs(s.pronoun_mix.get(k, 0.0) - pm["pronoun_mix"].get(k, 0.0)) for k in ("i", "you", "we"))
        deficit = 20.0 if s.pronouns_per_1000 < pm["pronouns_per_1000"] * 0.5 else 0.0
        out["pronoun_mix"] = dim(
            100 - tv * 150 - deficit,
            f"I {round(s.pronoun_mix.get('i', 0) * 100)}% / you {round(s.pronoun_mix.get('you', 0) * 100)}% / "
            f"we {round(s.pronoun_mix.get('we', 0) * 100)}% at {s.pronouns_per_1000}/1000w",
            f"I {round(pm['pronoun_mix']['i'] * 100)}% / you {round(pm['pronoun_mix']['you'] * 100)}% / "
            f"we {round(pm['pronoun_mix']['we'] * 100)}% at {pm['pronouns_per_1000']}/1000w",
            "the script talks to a different person than they do" if tv > 0.25 else "",
        )

    # 5. rhythm
    if pm["sentences"] < 10 or s.sentences < 6:
        out["rhythm"] = dim(-1, "", "", "skipped — not enough sentences on one side to compare")
    else:
        out["rhythm"] = dim(
            100 - abs(s.cv_len - pm["cv_len"]) / max(pm["cv_len"], 0.15) * 90,
            f"lumpiness {s.cv_len} (stdev {s.stdev_len})",
            f"lumpiness {pm['cv_len']}",
            "sentences are too uniform — reads like a machine wrote it" if s.cv_len < pm["cv_len"] * 0.7 else "",
        )

    # 6. hedging
    d = s.hedges_per_100s - pm["hedges_per_100s"]
    out["hedging"] = dim(
        100 - (d * 4 if d > 0 else -d * 2),
        f"{s.hedges_per_100s} per 100 sentences" + (f" ({', '.join(list(s.hedge_counts)[:6])})" if s.hedge_counts else ""),
        f"{pm['hedges_per_100s']} per 100 sentences",
        "they do not hedge; the script does" if d > 3 and pm["hedges_per_100s"] < 3 else "",
    )

    # 7. register
    out["register"] = dim(
        100 - abs(s.pct_long_words - pm["pct_long_words"]) * 3.5 - abs(s.mean_word_len - pm["mean_word_len"]) * 25,
        f"{s.pct_long_words}% long/latinate words, mean word {s.mean_word_len} chars",
        f"{pm['pct_long_words']}%, mean word {pm['mean_word_len']} chars",
        "",
    )

    # 8. signature vocabulary
    sig = [d_["word"] for d_ in p.get("signature_words", [])[:20]]
    expected = sum(d_["per_1000"] for d_ in p.get("signature_words", [])[:20])
    if not sig or expected <= 0:
        out["signature"] = dim(-1, "", "", "skipped — the sample had no repeated content words")
    else:
        script_words = content_words(" ".join(x.text for x in sents))
        got = sum(1 for w in script_words if w in sig)
        got_rate = round(got / max(s.words, 1) * 1000, 2)
        ratio = min(1.0, got_rate / expected)
        missing = [w for w in sig[:12] if w not in set(script_words)]
        out["signature"] = dim(
            40 + 60 * ratio,
            f"{got_rate} of their top-20 words per 1000w",
            f"{round(expected, 2)} per 1000w",
            ("unused: " + ", ".join(missing[:8])) if missing else "",
        )

    # 9. tone
    pen = 0.0
    if pm["profanity_level"] == "none" and s.profanity_level != "none":
        pen += 40 + min(40.0, s.profanity_per_1000w * 5)
    elif pm["profanity_level"] != "none" and s.profanity_level == "none":
        pen += 35
    else:
        pen += min(30.0, abs(s.profanity_per_1000w - pm["profanity_per_1000w"]) * 2)
    pen += min(20.0, abs(s.slang_per_1000w - pm["slang_per_1000w"]) * 1.5)
    out["tone"] = dim(
        100 - pen,
        f"profanity {s.profanity_level} ({s.profanity_per_1000w}/1000w), slang {s.slang_per_1000w}/1000w",
        f"profanity {pm['profanity_level']} ({pm['profanity_per_1000w']}/1000w), slang {pm['slang_per_1000w']}/1000w",
        "",
    )
    return out


def overall_score(dims: dict) -> float:
    live = {k: v for k, v in dims.items() if v["score"] >= 0}
    total_weight = sum(WEIGHTS[k] for k in live)
    if not total_weight:
        return 0.0
    return round(sum(WEIGHTS[k] * live[k]["score"] for k in live) / total_weight, 1)


# ---------------------------------------------------------------------------
# line-level findings
# ---------------------------------------------------------------------------

def split_hint(text: str) -> str:
    for word in SPLIT_HINTS:
        at = text.find(word, 20)
        if at > 0:
            return f"split at '{word.strip()}'"
    return "cut it into two sentences"


def find_line_problems(sents: list[Sentence], p: dict) -> list[Finding]:
    pm = p["metrics"]
    env = p["envelope"]
    exempt = set(p.get("slop_used", []))
    fix_by_id = {sid: fix for sid, _rx, fix in SLOP_COMPILED}
    contracts_hard = (pm["contraction_density"] or 0) >= 0.6
    never_hedges = pm["hedges_per_100s"] < 3
    short_register = pm["pct_long_words"] < 10
    you_first = pm["pronoun_mix"].get("you", 0) >= 0.45 and pm["pronoun_mix"].get("we", 1) < 0.2
    sig_words = {d["word"] for d in p.get("signature_words", [])[:20]}

    out: list[Finding] = []
    we_flags = 0
    for s in sents:
        excerpt = s.text if len(s.text) <= 220 else s.text[:217] + "..."

        if s.words > env["hard_max"]:
            severity = "high" if s.words > env["hard_max"] * 1.4 else "medium"
            out.append(Finding(
                file=s.file, line=s.line, severity=severity, kind="long_sentence",
                problem=f"{s.words} words. Their hard max is {env['hard_max']} (p90 {env['p90']}, median {env['median']}).",
                fix=f"{split_hint(s.text)} — target {int(env['median'])}-{int(env['p90'])} words per sentence. "
                    "Say it out loud: if you need a second breath, it is two sentences.",
                excerpt=excerpt,
            ))

        slop_here = [(sid, rx) for sid, rx, _f in SLOP_COMPILED if sid not in exempt and rx.search(s.text)]
        for sid, rx in slop_here:
            hit = rx.search(s.text)
            out.append(Finding(
                file=s.file, line=s.line,
                severity="high" if len(slop_here) > 1 else "medium",
                kind="avoid_list",
                problem=f"\"{hit.group(0)}\" is on their avoid list — it never appears in their samples.",
                fix=f"Replace with {fix_by_id.get(sid, 'their own wording')}.",
                excerpt=excerpt,
            ))

        if contracts_hard:
            for label, rx in EXPANSION_COMPILED:
                hit = rx.search(s.text)
                if hit:
                    out.append(Finding(
                        file=s.file, line=s.line, severity="medium", kind="no_contraction",
                        problem=f"\"{hit.group(0)}\" left expanded. They contract "
                                f"{round((pm['contraction_density'] or 0) * 100)}% of the time.",
                        fix=f"\"{hit.group(0)}\" -> \"{CONTRACTION_FOR.get(label, label)}\".",
                        excerpt=excerpt,
                    ))
                    break

        if never_hedges:
            for label, rx in HEDGE_COMPILED:
                hit = rx.search(s.text)
                if hit:
                    out.append(Finding(
                        file=s.file, line=s.line, severity="medium", kind="hedge",
                        problem=f"Hedge \"{hit.group(0)}\" — they hedge {pm['hedges_per_100s']} times per 100 sentences.",
                        fix=f"Delete \"{hit.group(0)}\" and state it flat, or cut the claim if it cannot be stated flat.",
                        excerpt=excerpt,
                    ))
                    break

        if short_register:
            heavy = [
                w for w in tokens(s.text.lower())
                if (len(w) >= 10 or (len(w) >= 8 and LATINATE.search(w)))
                and w not in STOPWORDS and w not in sig_words
            ]
            if len(heavy) >= 2:
                out.append(Finding(
                    file=s.file, line=s.line, severity="low", kind="register",
                    problem=f"{len(heavy)} long latinate words ({', '.join(heavy[:4])}) in one sentence. "
                            f"Only {pm['pct_long_words']}% of their words are that heavy.",
                    fix="Swap each for the short word they would say. If there is no short word, the idea needs an example instead.",
                    excerpt=excerpt,
                ))

        if you_first and we_flags < 8:
            if re.search(r"\b(we|we're|our|us)\b", s.text, re.I) and not re.search(r"\byou(r|'re)?\b", s.text, re.I):
                we_flags += 1
                out.append(Finding(
                    file=s.file, line=s.line, severity="low", kind="pronoun",
                    problem="\"we\" with no \"you\" — their samples are you-first "
                            f"({round(pm['pronoun_mix']['you'] * 100)}% you vs {round(pm['pronoun_mix']['we'] * 100)}% we).",
                    fix="Recast to second person: \"we need to check X\" -> \"check X\" or \"you check X\".",
                    excerpt=excerpt,
                ))

        triad = TRIAD.search(s.text)
        if triad and all(ADJ_SUFFIX.search(g) for g in triad.groups()):
            out.append(Finding(
                file=s.file, line=s.line, severity="low", kind="triad",
                problem=f"Triad of adjectives: \"{triad.group(0)}\". Nobody says three adjectives out loud.",
                fix="Keep the strongest one, delete the other two.",
                excerpt=excerpt,
            ))

    out.sort(key=lambda f: (SEVERITY_RANK[f.severity], f.file, f.line))
    return out


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------

SCORE_DOC = """## How the score is computed

Nine dimensions, each scored 0-100 against the profile, then averaged by weight.
A dimension that cannot be measured (too few sentences, no chance to contract)
is skipped and its weight is redistributed across the rest — so the number is
never propped up by a test that did not run.

| Dimension | Weight | What moves it |
|---|---|---|
| Sentence-length envelope | 22 | Distance of mean length from theirs, share of sentences over 25 words, and every sentence over the profile's hard max (p90 + headroom). Long lines are the failure that stops a recording. |
| AI slop / avoid list | 20 | 10 points off per hit per 100 sentences. Terms that appear in their own samples are exempt. |
| Contractions | 12 | Gap in contraction density (contracted / every chance to contract), x130. |
| Pronoun mix | 12 | Total-variation distance between the I/you/we shares, x150, plus 20 off if the script uses half their pronoun density. |
| Rhythm | 10 | Gap in lumpiness (stdev/mean of sentence length) relative to theirs. Uniform sentences read as machine-written. |
| Hedging | 8 | Excess hedges cost 4 points each per 100 sentences; missing hedges cost 2. |
| Register | 8 | Gap in the share of long/latinate words and in mean word length. |
| Signature vocabulary | 4 | How much of their own top-20 vocabulary survives into the script. Floors at 40 — absence is weak evidence in a short lesson. |
| Profanity and slang | 4 | Swearing they never do costs more than swearing they do that is missing. |

**Read the number as a band, not a measurement.** 85+ records as-is; 70-84 needs
a light pass; 55-69 means rewriting the flagged lines; under 55 is drift and the
draft is not theirs yet. The per-line findings below are the actionable part —
the score just tells you how much of the script they cover.
"""


def write_markdown(out_dir: Path, payload: dict, findings: list[Finding], top: int) -> Path:
    p = payload["profile"]
    lines = [
        f"# Voice lint — {payload['script_input']}",
        "",
        f"Profile: **{p['name']}** ({p['confidence']} confidence, {p['profile_words']} words of sample) · "
        f"linted {payload['generated']}",
        "",
        f"## Score: {payload['score']}/100 — {payload['verdict']}",
        "",
        f"{payload['lessons_count']} lesson file(s), {payload['words']} spoken words, "
        f"{payload['sentences']} sentences, {payload['findings_count']} flagged line(s).",
        "",
    ]
    if p["confidence"] == "low":
        lines += [
            "> The profile behind this score is low confidence. Use the findings, distrust the number.",
            "",
        ]

    lines += [SCORE_DOC, ""]

    lines += ["## Fix these first", ""]
    live = [(k, v) for k, v in payload["dimensions"].items() if v["score"] >= 0]
    ranked = sorted(live, key=lambda kv: -(WEIGHTS[kv[0]] * (100 - kv[1]["score"])))
    ordered = [f"{i}. **{DIMENSION_TITLES[k]}** ({v['score']}/100) — {FIX_ORDERS[k]}"
               for i, (k, v) in enumerate(ranked[:4], start=1) if v["score"] < 90]
    lines += ordered or ["Nothing structural. Read the flagged lines and ship it."]
    lines += [""]

    lines += [
        "## Per-lesson scores",
        "",
        "| Lesson | Score | Verdict | Words | Flagged lines |",
        "|---|---|---|---|---|",
    ]
    for lesson in payload["lessons"]:
        lines.append(
            f"| `{lesson['lesson']}` | **{lesson['score']}** | {lesson['verdict']} | "
            f"{lesson['words']} | {lesson['findings']} |"
        )
    lines += [""]

    lines += [
        "## Dimension breakdown",
        "",
        "| Dimension | Weight | Score | Script | Their profile |",
        "|---|---|---|---|---|",
    ]
    for key, value in payload["dimensions"].items():
        if value["score"] < 0:
            lines.append(f"| {DIMENSION_TITLES[key]} | — | skipped | {value['note']} | |")
            continue
        lines.append(
            f"| {DIMENSION_TITLES[key]} | {WEIGHTS[key]} | **{value['score']}** | "
            f"{value['observed']} | {value['target']} |"
        )
    lines += [""]
    notes = [f"- **{DIMENSION_TITLES[k]}**: {v['note']}" for k, v in payload["dimensions"].items() if v.get("note")]
    if notes:
        lines += ["### What those numbers mean", "", *notes, ""]

    lines += [
        f"## Worst lines ({min(top, len(findings))} of {len(findings)})",
        "",
        "Each one names the problem and the specific change. Fix the line, not the paragraph.",
        "",
    ]
    if not findings:
        lines += ["No line-level drift found.", ""]
    current_file = None
    for f in findings[:top]:
        if f.file != current_file:
            current_file = f.file
            lines += [f"### `{f.file}`", ""]
        lines += [
            f"**{f.severity.upper()} · {f.kind} · line {f.line}**",
            "",
            f"> {f.excerpt}",
            "",
            f"- Problem: {f.problem}",
            f"- Fix: {f.fix}",
            "",
        ]
    if len(findings) > top:
        lines += [f"_{len(findings) - top} more in the JSON. Re-run with `--top {len(findings)}` to see all of them._", ""]

    path = out_dir / "voice_lint.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv) -> int:
    ap = argparse.ArgumentParser(description="Score a drafted script against a voice profile.")
    ap.add_argument("input", help="Script markdown file, or a folder of lesson files")
    ap.add_argument("--profile", required=True, help="Path to voice_profile.json")
    ap.add_argument("--out", help="Output folder. Defaults to the profile's folder")
    ap.add_argument("--top", type=int, default=25, help="How many flagged lines to show in the .md (default 25)")
    ap.add_argument("--raw", action="store_true", help="Do not strip script structure — lint the file as plain prose")
    args = ap.parse_args(argv)

    prof_path = Path(args.profile).expanduser().resolve()
    if not prof_path.exists():
        print(json.dumps({
            "status": "error",
            "error": f"Profile not found: {prof_path}",
            "hint": "Build one first: voice_profile.py <samples> --out <folder>",
        }, indent=2))
        return 2
    try:
        profile = json.loads(prof_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"status": "error", "error": f"Profile is not valid JSON: {exc}"}, indent=2))
        return 2
    if "metrics" not in profile or "envelope" not in profile:
        print(json.dumps({
            "status": "error",
            "error": f"{prof_path} is not a voice profile (no metrics/envelope). Build it with voice_profile.py.",
        }, indent=2))
        return 2
    if profile.get("profile_version") != PROFILE_VERSION:
        print(json.dumps({
            "status": "error",
            "error": f"Profile version {profile.get('profile_version')} != {PROFILE_VERSION}. Rebuild it with voice_profile.py.",
        }, indent=2))
        return 2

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
        print(json.dumps({"status": "error", "error": f"No .md/.txt/.srt/.vtt script files under {root}"}))
        return 3

    out_dir = Path(args.out).expanduser().resolve() if args.out else prof_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    search_root = root if root.is_dir() else root.parent
    all_sents: list[Sentence] = []
    emphasis_total = 0
    lessons: list[LessonScore] = []
    all_findings: list[Finding] = []

    for f in files:
        label = str(f.relative_to(search_root)) if f.is_relative_to(search_root) else f.name
        sents, emphasis = sentences_from_file(f, label, args.raw)
        emphasis_total += emphasis
        if not sents:
            lessons.append(LessonScore(lesson=label, path=str(f), words=0, sentences=0, score=0.0,
                                       verdict="empty — nothing spoken in this file"))
            continue
        lm = measure(sents, emphasis)
        ldims = score_dimensions(lm, profile, sents)
        lfind = find_line_problems(sents, profile)
        all_findings.extend(lfind)
        all_sents.extend(sents)
        lscore = overall_score(ldims)
        lessons.append(LessonScore(
            lesson=label, path=str(f), words=lm.words, sentences=lm.sentences,
            score=lscore, verdict=verdict_for(lscore), dimensions=ldims,
            findings=len(lfind),
            worst=[f"{x.kind} @ line {x.line}" for x in lfind[:3]],
        ))

    if not all_sents:
        print(json.dumps({
            "status": "error",
            "error": f"No readable sentences in {root}. Empty files, or everything was stripped as script structure.",
            "hint": "Pass --raw to lint the files as plain prose.",
            "files_read": [l.lesson for l in lessons],
        }, indent=2))
        return 4

    metrics = measure(all_sents, emphasis_total)
    dims = score_dimensions(metrics, profile, all_sents)
    all_findings.sort(key=lambda f: (SEVERITY_RANK[f.severity], f.file, f.line))
    score = overall_score(dims)

    payload = {
        "status": "ok",
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "script_input": str(root),
        "profile_path": str(prof_path),
        "profile": {
            "name": profile.get("name", "the user"),
            "confidence": profile["confidence"]["level"],
            "profile_words": profile["metrics"]["words"],
        },
        "score": score,
        "verdict": verdict_for(score),
        "words": metrics.words,
        "sentences": metrics.sentences,
        "lessons_count": len(lessons),
        "findings_count": len(all_findings),
        "dimensions": dims,
        "script_metrics": asdict(metrics),
        "lessons": [asdict(l) for l in lessons],
        "findings": [asdict(f) for f in all_findings],
    }

    json_path = out_dir / "voice_lint.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path = write_markdown(out_dir, payload, all_findings, args.top)

    print(json.dumps({
        "status": "ok",
        "json": str(json_path),
        "markdown": str(md_path),
        "score": score,
        "verdict": verdict_for(score),
        "profile": profile.get("name"),
        "profile_confidence": profile["confidence"]["level"],
        "lessons": [{"lesson": l.lesson, "score": l.score, "findings": l.findings} for l in lessons],
        "dimensions": {k: v["score"] for k, v in dims.items()},
        "findings_count": len(all_findings),
        "by_severity": {
            s: sum(1 for f in all_findings if f.severity == s) for s in ("high", "medium", "low")
        },
        "next": "Fix the flagged lines in voice_lint.md, then re-run",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
