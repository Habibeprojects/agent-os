"""Cut one paragraph take into per-line files at the silences between lines (natural flow, separate files).

python split_lines.py <paragraph.wav> <lines.json> <outDir> [--pad 0.04] [--lang fr]
  lines.json: [{"id": "v1", "text": "first line"}, ...] in reading order; the paragraph must contain them in order.
Writes <outDir>/<id>.wav (mono, the source sample rate) and prints each cut. Cuts land in the middle of the pause after a line's
last word, so no breath or word is clipped. Exit 2 if a line could not be matched (the take misread a word: pick
another take or regenerate).
"""
import json, os, re, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import soundfile as sf

if len(sys.argv) < 4: sys.exit(__doc__)
src, lines_path, out_dir = sys.argv[1:4]
pad = float(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 0.04
lang = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "en"
lines = json.load(open(lines_path, encoding="utf-8-sig"))
NUMW = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion oh zéro un une deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize vingt trente quarante cinquante soixante cent cents mille millions".split())
def toks(s):
    """Same normalisation as ear.py: lower case, tags dropped, any run of number words/digits = one <num> token."""
    s = re.sub(r"(\d)[,.](\d)", r"\1\2", re.sub(r"<[^>]+>", " ", s or "").lower().replace("-", " "))
    out = []
    for w in re.sub(r"[^\w\s']", " ", s).split():
        w = w.strip("'")
        if not w: continue
        if w.isdigit() or re.fullmatch(r"\d+(st|nd|rd|th|s)?", w) or w in NUMW or (w in ("and", "et") and out and out[-1] == "<num>"):
            if not (out and out[-1] == "<num>"): out.append("<num>")
        else: out.append(w)
    return out
targets = [toks(l["text"]) for l in lines]

try: from faster_whisper import WhisperModel
except ImportError: sys.exit("split_lines: missing package faster-whisper. Install: pip install faster-whisper")
names = sorted({w for l in lines for w in re.findall(r"\b[A-Z][\w'-]+", l["text"])})
model = WhisperModel("small.en" if lang == "en" else "small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(src, word_timestamps=True, beam_size=5, language=lang, hotwords=" ".join(names) or None)
words = []   # (token, start, end); a run of number words becomes one <num> spanning them
for s in segs:
    for w in s.words:
        for t in toks(w.word):
            if t == "<num>" and words and words[-1][0] == "<num>": words[-1] = ("<num>", words[-1][1], w.end)
            else: words.append((t, w.start, w.end))
if not words: sys.exit("split_lines: no words recognised in " + src)

# walk the transcript, assigning words to lines by count (tolerant to small misreads), and check the last word
ends, i = [], 0
for li, t in enumerate(targets):
    j = min(len(words) - 1, i + len(t) - 1)
    # look a few words around the expected end for the line's real last word
    best = j
    nxt = targets[li + 1] if li + 1 < len(targets) else None
    anchored = False
    if nxt:
        # strongest anchor: the NEXT line's first two words follow the cut (robust to "every one" read as "everyone")
        for k in sorted(range(max(i, j - 3), min(len(words) - 1, j + 4)), key=lambda k: abs(k - j)):
            if words[k + 1][0] == nxt[0] and (len(nxt) < 2 or k + 2 >= len(words) or words[k + 2][0] == nxt[1]):
                best = k; anchored = True; break
    if not anchored:
        for k in range(max(i, j - 2), min(len(words), j + 3)):
            if words[k][0] == t[-1]: best = k; break
    ends.append(best); i = best + 1
    if i >= len(words) and li < len(targets) - 1: print(f"split_lines: ran out of words at line {lines[li]['id']}: the take is missing text; use another take", file=sys.stderr); sys.exit(2)

y, sr = sf.read(src, always_2d=True); y = y.mean(axis=1)
os.makedirs(out_dir, exist_ok=True)
start, mismatched = 0.0, 0
for li, (l, e) in enumerate(zip(lines, ends)):
    last_end = words[e][2]
    nxt = words[e + 1][1] if e + 1 < len(words) else len(y) / sr
    cut = (last_end + nxt) / 2 if li < len(lines) - 1 else len(y) / sr
    seg = y[int(max(0, start - pad) * sr): int(cut * sr)]
    got = " ".join(w[0] for w in words[(ends[li - 1] + 1 if li else 0): e + 1])
    ok = got.split() == targets[li]
    if not ok: mismatched += 1
    fade = int(0.01 * sr); seg = seg.copy()
    if len(seg) > 2 * fade: seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    sf.write(os.path.join(out_dir, f"{l['id']}.wav"), seg, sr)
    print(f"{l['id']:6s} {start:6.2f}-{cut:6.2f} s  {'OK  ' if ok else 'DIFF'} heard: {got}")
    start = cut
sys.exit(2 if mismatched else 0)
