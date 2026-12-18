#!/usr/bin/env python3
"""
Condense the course transcripts into a few readable text files.

Each transcript file holds the lesson twice (plain text, then the same text with
timestamps). This keeps the plain half only, joins the one-sentence-per-line
layout into paragraphs, drops spoken filler ("Right?", "Okay."), and flags
lessons whose text is identical to another lesson's.

  python3 condense_transcripts.py --src "..\\..\\transcripts" --out "..\\..\\transcripts_condensed"
"""
import argparse
import hashlib
import re
from pathlib import Path

FILLER = re.compile(r"^(right|okay|ok|all ?right|cool|so|yeah|yep|um+|uh+|boom|great|perfect|awesome|anyways?|"
                    r"you know|makes sense|make sense|does that make sense|got it|there we go|and so on)[\s,.!?]*$", re.I)


def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def body_of(text):
    m = re.search(r"^## Full Transcript\s*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    nxt = re.search(r"^## ", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


TICS = re.compile(r"(,?\s*\b(you know|i mean|kind of|sort of|basically|literally|obviously|essentially|"
                  r"at the end of the day|if that makes sense)\b,?)|(,\s*(right|okay|ok)\?)", re.I)
LEAD = re.compile(r"^(so|and|but|now|well|okay|ok|all ?right|um+|uh+|like|again|anyways?)[,\s]+", re.I)


def clean(body):
    out, prev = [], ""
    for line in body.splitlines():
        s = line.strip()
        if not s or FILLER.match(s):
            continue
        s = TICS.sub(" ", s)
        for _ in range(2):
            s = LEAD.sub("", s)
        s = re.sub(r"\b(\w+)( \1\b)+", r"\1", s, flags=re.I)      # "the the", "it's, it's"
        s = re.sub(r"\s{2,}", " ", s).strip()
        if not s or s.lower() == prev.lower():
            continue
        if len(s.split()) < 5 and not re.search(r"\d", s):
            continue
        out.append(s[0].upper() + s[1:])
        prev = s
    return " ".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--src", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--part-kb", type=int, default=110)
    a = p.parse_args()
    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted([f for f in src.glob("*.md") if f.name != "INDEX.md"], key=lambda f: natural(f.name))
    seen, lessons, raw_total = {}, [], 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        raw_total += len(text)
        course = "INT" if "Intermediate" in f.name else "BEG" if "Beginner" in f.name else "OTH"
        title = (re.search(r"^# (.+)$", text, re.M) or [None, f.stem])[1]
        dur = (re.search(r"\*\*Duration:\*\* ([\d:]+)", text) or [None, "?"])[1]
        body = clean(body_of(text))
        h = hashlib.md5(body.encode()).hexdigest()
        dup = seen.get(h)
        seen.setdefault(h, f"{course} {title}")
        lessons.append((course, title, dur, body, dup))
    order = {"BEG": 0, "INT": 1, "OTH": 2}
    lessons.sort(key=lambda l: (order[l[0]], natural(l[1])))
    parts, cur, size = [], [], 0
    for course, title, dur, body, dup in lessons:
        block = f"\n=== [{course}] {title} ({dur}) ===\n" + (f"[DUPLICATE of {dup}: text omitted]\n" if dup else body + "\n")
        if size + len(block) > a.part_kb * 1024 and cur:
            parts.append(cur); cur, size = [], 0
        cur.append(block); size += len(block)
    if cur:
        parts.append(cur)
    for i, blocks in enumerate(parts, 1):
        (out / f"part_{i:02d}.txt").write_text("".join(blocks), encoding="utf-8")
    kept = sum(len(l[3]) for l in lessons if not l[4])
    dups = [(l[0], l[1], l[4]) for l in lessons if l[4]]
    print(f"lessons: {len(lessons)}  duplicates: {len(dups)}  raw chars: {raw_total}  condensed chars: {kept}  parts: {len(parts)}")
    for d in dups:
        print(f"  duplicate: [{d[0]}] {d[1]}  ==  {d[2]}")
    for i, blocks in enumerate(parts, 1):
        print(f"  part_{i:02d}.txt  {sum(len(b) for b in blocks) // 1024} KB  {len(blocks)} lessons")


if __name__ == "__main__":
    main()
