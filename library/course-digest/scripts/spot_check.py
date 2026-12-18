"""Sample figures from the analyst notes and confirm they occur in the raw transcripts.

    python spot_check.py --project DIR [--sample 40] [--seed 7]

Analysts (LLMs) sometimes report a number that is only in the video title, in a promo, or that they
hallucinated from a garbled caption. This gate takes a random sample of `numbers` items, extracts the
digits of each figure, and looks for them in that lesson's transcript (also matching "425k" against
"425,000" and "425 thousand"). Figures not found are listed for a manual read of the transcript around
the timestamp. It is a smoke test, not proof: a hit means the digits appear, not that the context is right.
Expect ~90%+ found on a healthy run; the exit code is 1 (fail) when more than 20% is not found.
"""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import load_notes, parser, project_dir, secs, utf8  # noqa: E402


ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
        "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}


def spell(n: int) -> list[str]:
    """Spoken forms of 11..999 as auto-captions write them (captions vary: 'twenty five', 'twenty-five')."""
    if n < 20:
        return [ONES[n]]
    if n < 100:
        t, o = (n // 10) * 10, n % 10
        return [TENS[t]] if o == 0 else [f"{TENS[t]} {ONES[o]}", f"{TENS[t]}-{ONES[o]}"]
    h, rest = n // 100, n % 100
    head = f"{ONES[h]} hundred"
    return [head] if rest == 0 else [f"{head} {r}" for r in spell(rest)] + [f"{head} and {r}" for r in spell(rest)]


def informative(figure: str) -> bool:
    """A lone digit 0-10 appears in almost any transcript, so matching it proves nothing: skip those."""
    nums = [float(t.replace(",", "")) for t in re.findall(r"\d[\d,]*\.?\d*", figure) if t.replace(",", "").replace(".", "", 1).isdigit()]
    return any(v > 10 for v in nums) or bool(re.search(r"\d\.\d", figure))


def variants(figure: str) -> set[str]:
    out: set[str] = set()
    for tok in re.findall(r"\d[\d,\.]*[kKmM]?", figure):
        tok = tok.rstrip(".,")
        mult = tok[-1].lower() if tok and tok[-1] in "kKmM" else ""
        base = tok.rstrip("kKmM").replace(",", "")
        if not base:
            continue
        out.add(base)
        if re.fullmatch(r"\d+", base) and 11 <= int(base) <= 999 and not mult:
            out.update(spell(int(base)))
        if mult == "k" and re.fullmatch(r"\d+", base):
            out.add(str(int(base) * 1000))
            out.add(f"{base} thousand")
        if mult == "m" and re.fullmatch(r"\d+", base):
            out.add(f"{base} million")
        if "." in base:
            out.add(base.replace(".", " point "))
    return {v for v in out if v}


def main() -> int:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("--sample", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    project = project_dir(args)
    notes = load_notes(project)
    pool = [(n, x) for n, l in notes.items() for x in l["numbers"] if variants(x["figure"]) and informative(x["figure"])]
    random.Random(args.seed).shuffle(pool)
    sample = pool[: args.sample]
    text_cache: dict[int, str] = {}
    hits, misses = 0, []
    for n, x in sample:
        if n not in text_cache:
            raw = (project / "agent_input" / f"{n:03d}.txt").read_text(encoding="utf-8").lower()
            text_cache[n] = raw.replace(",", "")
        body = text_cache[n]
        found = any(re.search(r"(?<![\d.])" + re.escape(v.lower()) + r"(?![\d])", body) for v in variants(x["figure"]))
        if found:
            hits += 1
        else:
            misses.append((n, x))
    print(f"sampled {len(sample)} figures from {len(pool)}: found {hits}, not found {len(misses)}")
    for n, x in misses:
        print(f"  NOT FOUND L{n:03d} t={x.get('t', '')}: {x['figure']} - {x['context'][:90]}")
    if misses:
        print("Read the transcript near each timestamp: a caption may spell the number out, or the analyst may have invented it. "
              "Fix or delete the item in notes/gNN.json, then re-run make_atoms.py.")
    return 1 if sample and len(misses) / len(sample) > 0.2 else 0


if __name__ == "__main__":
    sys.exit(main())
