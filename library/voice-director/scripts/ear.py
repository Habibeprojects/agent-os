"""The ear: measures speech clips so Claude can judge takes it cannot hear, and picks the best take per group.

python ear.py <dir|files...> [--texts texts.json | --text "script"] [--utmos] [--wpm 140-180]
              [--copy-best DIR] [--csv out.csv] [--json out.json]
  texts.json: {"<group or clip>": "<script as sent>"} or the jobs.json list itself ([{id, text}, ...]).
  Takes named <group>_t<N>.wav are ranked per group; --copy-best writes each group's winner to DIR/<group>.wav.
  Naturalness = SQUIM (torchaudio, deterministic, best human agreement in TTSDS2) against a clean human reference;
  --utmos adds UTMOSv2 averaged over 5 seeded looks (slow; a single look is as noisy as the differences between takes).

Scores compare takes of the SAME script and voice; they are not verdicts (MOS predictors agree only loosely with
human listeners on modern TTS), and a matching transcript does not prove the delivery is right: a human listens
to the winner. Numbers are compared by position, not value ("249" = "two hundred forty-nine"): listen to them.
"""
import argparse, csv, difflib, json, math, os, re, shutil, sys, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("TQDM_DISABLE", "1")
import numpy as np

def need(mod, pip):
    try: return __import__(mod)
    except ImportError: sys.exit(f"ear.py: missing Python package '{mod}'. Install: pip install {pip}")
parselmouth = need("parselmouth", "praat-parselmouth"); sf = need("soundfile", "soundfile"); pyln = need("pyloudnorm", "pyloudnorm")

ap = argparse.ArgumentParser(description="Score speech takes")
ap.add_argument("paths", nargs="+"); ap.add_argument("--text"); ap.add_argument("--texts")
ap.add_argument("--utmos", action="store_true"); ap.add_argument("--fast", action="store_true", help="ignored (old flag)"); ap.add_argument("--wpm", default="140-180")
ap.add_argument("--copy-best"); ap.add_argument("--csv"); ap.add_argument("--json")
ap.add_argument("--lang", default="en", help="spoken language (en, fr, ...); other than en uses the multilingual model")
a = ap.parse_args()
WPM_LO, WPM_HI = (int(x) for x in a.wpm.split("-"))
files = []
for p in a.paths:
    if os.path.isdir(p): files += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith((".wav", ".mp3", ".flac")))
    elif os.path.exists(p): files.append(p)
    else: sys.exit(f"ear.py: not found: {p}")
if not files: sys.exit("ear.py: no .wav/.mp3/.flac files in " + ", ".join(a.paths))
texts = {}
if a.texts:
    t = json.load(open(a.texts, encoding="utf-8-sig"))
    texts = {j["id"]: j["text"] for j in t} if isinstance(t, list) else t
group_of = lambda name: re.sub(r"_t\d+$", "", name)
warned = set()
def warn(key, msg):
    if key not in warned: warned.add(key); print(f"ear.py: NOTE {msg}", file=sys.stderr)

# ---------- text normalisation ----------
NUMW = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion oh zéro un une deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize vingt trente quarante cinquante soixante cent cents mille millions".split())
def tokens(s):
    s = re.sub(r"<[^>]+>", " ", s or "").lower().replace("-", " ")
    s = re.sub(r"(\d)[,.](\d)", r"\1\2", s)
    out = []
    for w in re.sub(r"[^\w\s']", " ", s).split():
        w = w.strip("'")
        if not w: continue
        isnum = w.isdigit() or re.fullmatch(r"\d+(st|nd|rd|th|s)?", w) or w in NUMW or (w in ("and", "et") and out and out[-1] == "<num>")
        if isnum:
            if out and out[-1] == "<num>": continue
            out.append("<num>")
        else: out.append(w)
    return out
compact = lambda toks: "".join(w for w in toks if w not in ("<num>", "dot"))

def script_names(expected):
    """Proper names worth biasing the transcriber toward: capitalised, not sentence-initial, not ALL CAPS emphasis."""
    clean = re.sub(r"<[^>]+>", " ", expected or "")
    names = set()
    for m in re.finditer(r"\b[A-Z][a-z][\w'-]*", clean):
        before = clean[:m.start()].rstrip()
        if before and before[-1] not in ".!?…:": names.add(m.group())
    # also brand words that start a sentence but recur mid-sentence elsewhere are already caught; add leading names
    for m in re.finditer(r"(?:^|[.!?…]\s+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)", clean): names.update(m.group(1).split())
    return sorted(names)

# ---------- measures ----------
def prosody(path):
    snd = parselmouth.Sound(path)
    f0 = snd.to_pitch_ac(time_step=0.01, pitch_floor=60, pitch_ceiling=600).selected_array["frequency"]
    v0, r = f0[f0 > 0], {}
    if len(v0) > 10:   # two-pass pitch range (floor 0.75*q15, ceiling 1.5*q85) avoids octave errors
        lo, hi = 0.75 * np.percentile(v0, 15), 1.5 * np.percentile(v0, 85)
        v = snd.to_pitch_ac(time_step=0.01, pitch_floor=max(40, lo), pitch_ceiling=hi, octave_jump_cost=0.6).selected_array["frequency"]
        v = v[v > 0]; st = 12 * np.log2(v / np.median(v))
        r.update(f0_hz=round(float(np.median(v))), f0_sd_st=round(float(np.std(st)), 2), f0_range_st=round(float(np.percentile(st, 90) - np.percentile(st, 10)), 2))
    inten = snd.to_intensity(time_step=0.01).values[0]
    sil = inten < (np.percentile(inten, 95) - 25)
    runs, cur = [], 0
    for i, s in enumerate(sil):
        if s: cur += 1
        elif cur: runs.append((i - cur, cur)); cur = 0
    if cur: runs.append((len(sil) - cur, cur))
    inner = [n * 0.01 for (s0, n) in runs if n >= 15 and s0 > 0 and s0 + n < len(sil)]   # pauses >= 150 ms inside speech
    lead = runs[0][1] * 0.01 if runs and runs[0][0] == 0 else 0.0
    trail = runs[-1][1] * 0.01 if runs and runs[-1][0] + runs[-1][1] >= len(sil) else 0.0
    r.update(pauses=len(inner), pause_mean=round(float(np.mean(inner)), 2) if inner else 0.0,
             pause_cv=round(float(np.std(inner) / np.mean(inner)), 2) if len(inner) > 1 else 0.0,
             lead_s=round(lead, 2), trail_s=round(trail, 2))
    return r, snd.get_total_duration()

_wh = None
def words(path, expected):
    """Transcript (faster-whisper small.en, or small for --lang other than en; ~0.5 GB each on first use), doubtful words, names to listen for."""
    global _wh
    fw = need("faster_whisper", "faster-whisper")
    if _wh is None: _wh = fw.WhisperModel("small.en" if a.lang == "en" else "small", device="cpu", compute_type="int8")
    names = script_names(expected)
    segs, _ = _wh.transcribe(path, word_timestamps=True, beam_size=5, language=a.lang, hotwords=" ".join(names) or None)
    ws = [w for s in segs for w in s.words]
    script_words = set(tokens(expected)) if expected else set()
    low = [(re.sub(r"[^\w'-]", "", w.word), w.probability) for w in ws if w.probability < 0.5]
    listen = [f"{w}({p:.2f})" for w, p in low if w and (w.lower() in script_words or w.isdigit())]
    unsure = [f"{w}({p:.2f})" for w, p in low if w and w.lower() not in script_words and not w.isdigit()]
    return " ".join(w.word.strip() for w in ws), unsure, listen

_dns = None
def dnsmos(path):
    """Microsoft DNSMOS (ONNX): SIG speech, BAK background, OVRL overall quality, 1-5. Model in ~/.cache/dnsmos."""
    global _dns
    ort = need("onnxruntime", "onnxruntime"); librosa = need("librosa", "librosa")
    if _dns is None:
        f = os.path.join(os.path.expanduser("~"), ".cache", "dnsmos", "sig_bak_ovr.onnx")
        if not os.path.exists(f):
            warn("dns", f"DNSMOS model missing ({f}); ARTIFACTS check skipped. See SKILL.md Needs."); return {}
        _dns = ort.InferenceSession(f)
    y, sr = sf.read(path, always_2d=True); y = y.mean(axis=1)
    if sr != 16000: y = librosa.resample(y, orig_sr=sr, target_sr=16000)
    L = int(9.01 * 16000)
    while len(y) < L: y = np.append(y, y)
    ovr, sig, bak = [], [], []
    for i in range(int(np.floor(len(y) / 16000) - 9.01) + 1):
        seg = y[i * 16000: i * 16000 + L]
        if len(seg) < L: continue
        s, b, o = _dns.run(None, {"input_1": seg.astype("float32")[None, :]})[0][0]
        sig.append(np.poly1d([-0.08397278, 1.22083953, 0.0052439])(s)); bak.append(np.poly1d([-0.13166888, 1.60915514, -0.39604546])(b))
        ovr.append(np.poly1d([-0.06766283, 1.11546468, 0.04602535])(o))
    return {"dnsmos": round(float(np.mean(ovr)), 2), "dns_sig": round(float(np.mean(sig)), 2), "dns_bak": round(float(np.mean(bak)), 2)}

_sq = None
def squim(path):
    """TorchAudio SQUIM subjective MOS (1-5), averaged over clean human reference clips in ~/.cache/squim/
    (ref_human.wav male, ref_human_f.wav female): one reference alone favours voices like it."""
    global _sq
    try:
        import torch, torchaudio
        from torchaudio.pipelines import SQUIM_SUBJECTIVE
    except ImportError:
        warn("sq", "torch/torchaudio not installed: SQUIM naturalness skipped (see SKILL.md Needs)."); return None
    if _sq is None:
        d = os.path.join(os.path.expanduser("~"), ".cache", "squim")
        refs = [os.path.join(d, f) for f in ("ref_human.wav", "ref_human_f.wav") if os.path.exists(os.path.join(d, f))]
        if not refs:
            warn("sqref", f"SQUIM reference clips missing in {d}: naturalness skipped. See SKILL.md Needs."); return None
        if len(refs) == 1: warn("sqone", f"only one SQUIM reference ({refs[0]}): scores lean toward voices like it; add the other (SKILL.md Needs).")
        def load16(p):
            y, sr = sf.read(p, always_2d=True); t = torch.from_numpy(y.mean(axis=1).astype("float32"))[None, :]
            return torchaudio.functional.resample(t, sr, 16000) if sr != 16000 else t
        _sq = (SQUIM_SUBJECTIVE.get_model(), [load16(r) for r in refs], load16, torch)
    model, refs, load16, torch = _sq
    x = load16(path)
    with torch.no_grad(): return round(sum(float(model(x, r)) for r in refs) / len(refs), 3)

_ut = None
def utmos(path):
    global _ut
    try: import utmosv2
    except ImportError: warn("ut", "UTMOSv2 not installed: ranking uses DNSMOS, words and prosody only (see SKILL.md Needs)."); return None
    if _ut is None:
        ck = os.path.join(os.path.expanduser("~"), ".cache", "utmosv2", "models", "fusion_stage3", "fold0_s42_best_model.pth")
        if not os.path.exists(ck): sys.exit(f"ear.py: UTMOSv2 weights missing at {ck}. Download with curl (Windows has no wget): see SKILL.md Needs, or drop --utmos.")
        _ut = utmosv2.create_model(pretrained=True, device="cpu")
    np.random.seed(0)   # UTMOSv2 scores random slices: seed + 5 looks makes it repeatable and less noisy
    return round(float(_ut.predict(input_path=path, device="cpu", verbose=False, num_repetitions=5)), 3)

# ---------- run ----------
rows = []
for f in files:
    name = os.path.splitext(os.path.basename(f))[0]
    exp = texts.get(name) or texts.get(group_of(name)) or a.text
    if not exp: warn("text", "no script text for some clips (--text/--texts): word checks skipped for them.")
    r = {"clip": name, "group": group_of(name), "file": f}
    pr, dur = prosody(f)
    y, sr = sf.read(f, always_2d=True); mono = y.mean(axis=1)
    r["dur"] = round(dur, 2)
    try: r["lufs"] = round(pyln.Meter(sr).integrated_loudness(mono), 1)
    except Exception: r["lufs"] = None
    r["peak_db"] = round(20 * math.log10(max(1e-9, float(np.max(np.abs(mono))))), 1)
    r["clipped"] = int(np.sum(np.abs(mono) >= 0.999))
    r.update(pr)
    heard, unsure, listen = words(f, exp)
    r["wpm"] = round(len(heard.split()) / max(0.1, dur - pr["lead_s"] - pr["trail_s"]) * 60)
    flags = []
    if exp:
        jiwer = need("jiwer", "jiwer")
        te, th = tokens(exp), tokens(heard)
        r["wer"] = round(jiwer.wer(" ".join(te), " ".join(th)), 3) if te else 0.0
        sim = difflib.SequenceMatcher(None, compact(te), compact(th)).ratio()
        if r["wer"] and sim < 0.97: flags.append("WORDS")
        elif r["wer"]: flags.append("FORM")       # same letters, different form ("desertmagic.ma" vs "desert magic dot M A")
        if te.count("<num>") != th.count("<num>"): flags.append("NUMBERS")
    r["unsure"] = " ".join(unsure); r["listen_for"] = " ".join(listen)
    r.update(dnsmos(f))
    r["squim"] = squim(f)
    if a.utmos: r["utmos"] = utmos(f)
    if unsure: flags.append("UNSURE-WORDS")
    if r["wpm"] > WPM_HI: flags.append("FAST")
    if r["wpm"] < WPM_LO and dur > 4: flags.append("SLOW")
    if r.get("f0_sd_st", 9) < 2.5 or r.get("f0_range_st", 99) < 6: flags.append("MONOTONE")
    if r["pauses"] >= 4 and r["pause_cv"] < 0.2: flags.append("UNIFORM-PAUSES")
    if r["peak_db"] > -1 or r["clipped"]: flags.append("PEAK")
    if r.get("dnsmos") is not None and r["dnsmos"] < 2.8: flags.append("ARTIFACTS")
    r["flags"] = " ".join(flags)
    hard = sum(f in ("WORDS", "NUMBERS", "PEAK", "ARTIFACTS") for f in flags)
    nat = r.get("squim") if r.get("squim") is not None else (r.get("utmos") or 3.0)
    r["rank_score"] = round(nat + 0.5 * ((r.get("dnsmos") or 3.0) - 3.0) + (0.5 * (r["utmos"] - 3.0) if r.get("utmos") else 0) - 1.0 * hard - 0.1 * (len(flags) - hard), 3)
    r["heard"] = heard
    rows.append(r)
    print(f"{name:28s} squim={r.get('squim')} utmos={r.get('utmos')} dnsmos={r.get('dnsmos')} wpm={r['wpm']} f0sd={r.get('f0_sd_st')} wer={r.get('wer')} flags=[{r['flags']}]", flush=True)

print("\nBest take per group (rank_score; a human listens to the winner):")
if a.copy_best: os.makedirs(a.copy_best, exist_ok=True)
for g in sorted({r["group"] for r in rows}):
    grp = sorted((r for r in rows if r["group"] == g), key=lambda r: -r["rank_score"])
    best = grp[0]
    alts = ", ".join(f"{r['clip']} {r['rank_score']}" for r in grp[1:4])
    print(f"  {g}: {best['clip']} ({best['rank_score']}{'; flags ' + best['flags'] if best['flags'] else ''})" + (f"   others: {alts}" if alts else ""))
    if "WORDS" in best["flags"] or "NUMBERS" in best["flags"]: print(f"    heard: \"{best['heard']}\"  -> fix the script or pronunciation and generate new takes")
    if best.get("listen_for"): print(f"    listen for: {best['listen_for']}")
    if a.copy_best:
        dst = os.path.join(a.copy_best, g + os.path.splitext(best["file"])[1])
        if os.path.abspath(dst) != os.path.abspath(best["file"]): shutil.copyfile(best["file"], dst)
if a.copy_best: print(f"Winners copied to {a.copy_best}")
if a.csv:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(a.csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
if a.json: json.dump(rows, open(a.json, "w", encoding="utf-8"), indent=1)
