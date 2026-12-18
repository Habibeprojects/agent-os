"""Word timestamps for every line, on the film's clock: python word_times.py <timing.json> <linesDir> <out.json> [--lang fr]
Each line's words get absolute start/end = line start in timing.json + offset inside the line file (faster-whisper).
Whisper's word starts are corrected against the audio (2026-10-22, after two fresh-eye reviews measured cues 0.4-0.9 s
early): whisper gives a pause to the word after it, so a word that starts inside a pause, or starts just before one and
runs across it, is moved to where the pause ends; and words it "hears" after the script's last word are dropped.
Later the same day a third review measured captions still 0.3-0.4 s off: 60-120 ms pauses between words ("videos | and")
now count too (only near a word's start, so a gap inside "four thousand" does not), and a word whisper starts late
after a pause is pulled back to where the pause ends. Checked by ear-level RMS on 12 moved words across three films.
Pass the mixer's trimmed line files (vo_mix's outDir, e.g. voiceover/), not the raw takes: the raw takes still carry
their leading silence, which shifts every word by that much."""
import json, os, re, subprocess, sys, wave, warnings
warnings.filterwarnings("ignore")
from faster_whisper import WhisperModel
timing = json.load(open(sys.argv[1], encoding="utf-8-sig"))
lines_dir, out = sys.argv[2], sys.argv[3]
lang = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "en"
names = sorted({w for l in timing["lines"] for w in re.findall(r"\b[A-Z][\w'-]+", l.get("text", ""))})
m = WhisperModel("small.en" if lang == "en" else "small", device="cpu", compute_type="int8")

PAUSE_DB, PAUSE_MIN, MERGE, BEFORE = -35, 0.12, 0.15, 0.45   # TTS pauses carry breath near -40 dB; -35 finds them

def silences(f, db=PAUSE_DB, d=PAUSE_MIN):
    """Pauses inside a line file as [(start, end)], from ffmpeg silencedetect; pauses closer than MERGE are joined."""
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", f"silencedetect=noise={db}dB:d={d}", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", e)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", e)]
    if len(en) < len(st):   # a silence still open at the end of the file
        with wave.open(f) as wf: en.append(wf.getnframes() / wf.getframerate())
    merged = []
    for a, b in zip(st, en):
        if merged and a - merged[-1][1] < MERGE: merged[-1] = (merged[-1][0], b)
        else: merged.append((a, b))
    return merged

def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())

res = {}
for l in timing["lines"]:
    f = os.path.join(lines_dir, f"{l['id']}.wav")
    if not os.path.exists(f): continue
    segs, _ = m.transcribe(f, word_timestamps=True, beam_size=5, language=lang, hotwords=" ".join(names))
    with wave.open(f) as wf: dur = wf.getnframes() / wf.getframerate()
    gaps = silences(f)
    tail = next((a for a, b in gaps if b >= dur - 0.02), dur)   # speech ends where a final pause begins
    # short pauses (60-120 ms) between words: whisper also hands these to the next word ("videos | and"), but a stop
    # consonant inside a word looks the same, so they only count near the start of the word (first half, at most 0.28 s in)
    short = [(a, b) for a, b in silences(f, PAUSE_DB, 0.06) if b - a < PAUSE_MIN and b < tail]
    words = [w for s in segs for w in s.words if l["start"] + w.start <= l["end"] + 0.05 and w.start < tail - 0.02]
    # with hotwords, whisper sometimes "hears" extra words after the line ends: cut after the script's last word
    script = [norm(x) for x in re.findall(r"[\w'-]+", l.get("text", "")) if norm(x)]
    if script:
        hits = [i for i, w in enumerate(words) if norm(w.word) == script[-1] and i >= len(script) // 2 - 1]
        if hits: words = words[: hits[0] + 1]
    def onset(st, en):
        for a, b in gaps:
            if b >= tail: continue
            if a - 0.05 <= st < b: return b                        # starts inside a pause
            if a - BEFORE <= st < a and en > b + 0.05: return b    # starts just before a pause and runs across it
        for a, b in short:
            if st < a and en > b + 0.05 and a - st <= min(0.28, 0.55 * (en - st)): return b   # not a gap inside "four thousand"
        return st
    res[l["id"]] = []
    prev_end = None
    for w in words:
        st = onset(w.start, w.end)
        # the opposite slip: after a pause whisper can start the next word late ("Claude" 0.28 s after the voice did);
        # speech that follows a pause belongs to the next word, so it starts where that pause ends
        if prev_end is not None:
            for a, b in gaps:
                if b < tail and a >= prev_end - 0.3 and prev_end <= b + 0.02 and b < st - 0.08: st = b
        prev_end = w.end
        res[l["id"]].append({"w": re.sub(r"[^\w'-]", "", w.word), "s": round(l["start"] + st, 3), "e": round(l["start"] + max(w.end, st + 0.08), 3)})
    # whisper sometimes drops a short first word ("What's"): put it back where the speech starts, so the line's first
    # caption and any cue on it do not wait for the second word
    # (a soft first word can sit under the pause threshold, so it is placed a short word's length before the next one)
    out_w = res[l["id"]]
    if script and out_w and norm(out_w[0]["w"]) != script[0] and norm(out_w[0]["w"]) in script[1:3]:
        first = re.findall(r"[\w'-]+", l["text"])[0]
        loud = silences(f, -30, 0.05)   # where the voice really starts (a breath before it stays under -30 dB)
        voice = loud[0][1] if loud and loud[0][0] < 0.02 else 0.0
        st = min(out_w[0]["s"] - 0.02, max(l["start"] + voice, out_w[0]["s"] - 0.3))
        out_w.insert(0, {"w": first, "s": round(st, 3), "e": out_w[0]["s"]})
    print(l["id"], " ".join(f"{x['w']}@{x['s']}" for x in res[l["id"]]))
json.dump(res, open(out, "w", encoding="utf-8"), indent=1)
