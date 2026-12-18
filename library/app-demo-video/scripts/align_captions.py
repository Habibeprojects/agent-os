"""Timed captions measured from the voice itself, for scenes that play a pre-made audio file (`audio:` in the spec).
Transcribes each file with word timestamps (faster-whisper, local, ~0.5 GB model on first use), matches the caption
words to the spoken words, and writes <audio>.srt beside each file; the engine uses it instead of spreading the cues
over the whole file (which put captions 1.3-1.8 s early whenever a file starts with a silent lead-in). Also writes
<words-dir>/<audio name>.json: each caption word with its start and end, for timing scene actions to words.

Input: a JSON list [{"audio": "path.wav", "say": "caption text"}, ...] (dump it from the spec's scenes).
Usage: python -I align_captions.py scenes.json [--max 56] [--words-dir DIR] [--spoken "example.com=example dot com;mcp=m c p"]
Needs: pip install faster-whisper"""
import difflib, json, os, re, sys

args = sys.argv[1:]
opt = lambda k, d: args[args.index(k) + 1] if k in args else d
scenes = json.load(open(args[0], encoding="utf-8"))
MAX = int(opt("--max", 56))
WORDS = opt("--words-dir", None)
# caption spelling -> how it is spoken, so "example.com" matches "example dot com"
SPOKEN = dict(p.split("=", 1) for p in opt("--spoken", "").split(";") if "=" in p)

try:
    from faster_whisper import WhisperModel
except ImportError:
    sys.exit("faster-whisper is missing: pip install faster-whisper")
model = WhisperModel("small.en", device="cpu", compute_type="int8")
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))
srt_time = lambda t: (lambda ms: f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}")(max(0, round(t * 1000)))

for sc in scenes:
    audio, say = sc["audio"], sc["say"]
    name = os.path.splitext(os.path.basename(audio))[0]
    segs, _ = model.transcribe(audio, word_timestamps=True, beam_size=5, language="en")
    heard = [(norm(w.word), w.start, w.end) for s in segs for w in s.words if norm(w.word)]
    cap = say.split()
    toks, owner = [], []
    for i, w in enumerate(cap):
        key = norm(w.rstrip(".,!?:;"))
        for t in SPOKEN.get(key, SPOKEN.get(w.lower().rstrip(".,!?:;"), norm(w))).split():
            toks.append(norm(t)); owner.append(i)
    sm = difflib.SequenceMatcher(a=toks, b=[h[0] for h in heard], autojunk=False)
    t_start, t_end, matched = [None] * len(cap), [None] * len(cap), 0
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            i, h = owner[a + k], heard[b + k]
            matched += 1
            if t_start[i] is None: t_start[i] = h[1]
            t_end[i] = h[2]
    if matched < 0.8 * len(toks):
        sys.exit(f"{name}: only {matched}/{len(toks)} words matched what was heard; listen to the file, or add a --spoken entry")
    known = [i for i in range(len(cap)) if t_start[i] is not None]
    for i in range(len(cap)):   # words not heard: spread between matched neighbours
        if t_start[i] is None:
            prev = max([k for k in known if k < i], default=None); nxt = min([k for k in known if k > i], default=None)
            a = t_end[prev] if prev is not None else t_start[nxt] - 0.3
            b = t_start[nxt] if nxt is not None else a + 0.3
            span = list(range(prev + 1 if prev is not None else 0, nxt if nxt is not None else len(cap)))
            pos = span.index(i)
            t_start[i] = a + (b - a) * pos / len(span); t_end[i] = a + (b - a) * (pos + 1) / len(span)
    # one line per cue, at most MAX chars; a new cue per sentence (a very short one joins the next); long sentences split
    # into near-equal lines, preferably after a comma
    length = lambda ids: len(" ".join(cap[j] for j in ids))
    sentences, cur = [], []
    for i, w in enumerate(cap):
        cur.append(i)
        if re.search(r"[.!?:]$", w): sentences.append(cur); cur = []
    if cur: sentences.append(cur)
    merged = []
    for s in sentences:
        if merged and length(merged[-1]) < 12 and length(merged[-1] + s) <= MAX: merged[-1] = merged[-1] + s
        else: merged.append(s)
    def split(ids):
        if length(ids) <= MAX: return [ids]
        n = -(-length(ids) // MAX); target = length(ids) / n
        best = min((k for k in range(1, len(ids)) if length(ids[:k]) <= MAX),
                   key=lambda k: abs(length(ids[:k]) - target) - (10 if cap[ids[k - 1]].endswith(",") else 0))
        return [ids[:best]] + split(ids[best:])
    cues = [c for s in merged for c in split(s)]
    out = []
    for k, c in enumerate(cues):
        nxt = t_start[cues[k + 1][0]] if k + 1 < len(cues) else None
        end = nxt if nxt is not None and nxt - t_end[c[-1]] < 0.6 else t_end[c[-1]] + 0.4
        out.append((t_start[c[0]], end, " ".join(cap[j] for j in c)))
    with open(os.path.splitext(audio)[0] + ".srt", "w", encoding="utf-8") as f:
        f.write("\n".join(f"{n + 1}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for n, (a, b, t) in enumerate(out)))
    if WORDS:
        os.makedirs(WORDS, exist_ok=True)
        json.dump([{"w": cap[i], "start": round(t_start[i], 3), "end": round(t_end[i], 3)} for i in range(len(cap))],
                  open(os.path.join(WORDS, f"{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{name}: {matched}/{len(toks)} words heard, first word at {t_start[0]:.2f}s, {len(out)} cues")
