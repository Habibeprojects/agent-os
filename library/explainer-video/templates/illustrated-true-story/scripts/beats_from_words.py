"""Beat durations and line times from a narration's word times.

Needs: python3 (stdlib only). Input word file: one word per line, "start<TAB>end<TAB>word" (seconds), as written by
transcribe_words.py. Beat file: one beat per line, the first words of that beat, then optional "|" and the first words
of each on-screen line, for example:
    In southern | Southern | Goats live
    They climb | They climb | for its
Usage:
    python3 beats_from_words.py narration.words.tsv beats.txt [--lead 0.3] [--tail 3.0]
Prints each beat's dur and each line's `at` ready for beats.js, and exits 1 naming any phrase it cannot find.
"""
import sys, argparse, re

ap = argparse.ArgumentParser()
ap.add_argument("words"); ap.add_argument("beats")
ap.add_argument("--lead", type=float, default=0.3, help="beat starts this long before its first word")
ap.add_argument("--tail", type=float, default=3.0, help="hold after the last word")
a = ap.parse_args()

norm = lambda s: re.sub(r"[^a-z0-9%]", "", s.lower())
W = []
for line in open(a.words, encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    if len(p) >= 3: W.append((float(p[0]), float(p[1]), norm(p[2])))

def find(phrase, after):
    toks = [norm(t) for t in phrase.split() if norm(t)]
    for i in range(len(W) - len(toks) + 1):
        if W[i][0] + 1e-6 < after: continue
        if all(W[i + k][2].startswith(toks[k]) for k in range(len(toks))): return W[i][0]
    return None

beats = [l.strip() for l in open(a.beats, encoding="utf-8") if l.strip() and not l.startswith("#")]
starts, lines, bad, prev = [], [], [], 0.0
for b in beats:
    parts = [x.strip() for x in b.split("|")]
    t = find(parts[0], prev)
    if t is None: bad.append(parts[0]); starts.append(prev); lines.append([]); continue
    s = max(0.0, t - a.lead) if starts else 0.0
    starts.append(s); prev = t
    ls = []
    for ph in parts[1:]:
        lt = find(ph, t - 0.01)
        if lt is None: bad.append(ph); ls.append(None)
        else: ls.append(round(max(0.2, lt - s - 0.1), 2))
    lines.append(ls)
end = W[-1][1] + a.tail if W else 0
for i, s in enumerate(starts):
    e = starts[i + 1] if i + 1 < len(starts) else end
    print(f"beat {i + 1}: dur {e - s:.2f}  (starts {s:.2f})  line at: {lines[i]}")
print(f"total {end:.2f} s")
if bad:
    print("NOT FOUND (check the spelling against the transcript):", "; ".join(bad)); sys.exit(1)
