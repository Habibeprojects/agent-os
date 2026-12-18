"""Shared measurements for finish_film.py, retention_check.py and voice_check.py.

Needs: ffmpeg on PATH (or FFMPEG set), pip install numpy faster-whisper librosa.
"""
import json
import math
import os
import re
import subprocess

import numpy as np

FF = os.environ.get("FFMPEG", "ffmpeg")
FP = os.environ.get("FFPROBE", "ffprobe")


def duration(path):
    out = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def mono16k(path, wav):
    subprocess.run([FF, "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    return wav


def whisper_words(path, series, tmp_wav):
    """Word timings of a film or a voice file: [[start, end, word], ...]."""
    from faster_whisper import WhisperModel
    from check_clip import model_path
    mono16k(path, tmp_wav)
    m = WhisperModel(model_path(series.get("whisper_model", "small")), device="cpu", compute_type="int8")
    segs, _ = m.transcribe(tmp_wav, language=series.get("whisper_language"), vad_filter=True, word_timestamps=True)
    return [[round(w.start, 2), round(w.end, 2), w.word.strip()] for s in segs for w in s.words]


def motion(path, fps=5):
    """Mean absolute grey-level change between frames, one value per 1/fps s. Under 5 reads as a still picture."""
    w, h = 64, 114
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-vf", f"fps={fps},scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    return np.concatenate([[d[0] if len(d) else 0.0], d])


def speech_segments(path, floor_db=35, merge=0.3):
    """Speech runs in a clean voice file (no music): [[start, end], ...] by loudness."""
    import librosa
    y, sr = librosa.load(path, sr=16000)
    r = librosa.feature.rms(y=y, frame_length=640, hop_length=320)[0]
    db = 20 * np.log10(r + 1e-9)
    on = db > db.max() - floor_db
    out = []
    for i, v in enumerate(on):
        t = i * 0.02
        if v:
            if out and t - out[-1][1] <= merge:
                out[-1][1] = t + 0.02
            else:
                out.append([t, t + 0.02])
    return [s for s in out if s[1] - s[0] > 0.08]


def median_f0(path, t0=None, t1=None):
    import librosa
    y, sr = librosa.load(path, sr=16000, offset=t0 or 0.0, duration=(t1 - t0) if t1 else None)
    if len(y) < sr * 0.5:
        return None
    f, v, _ = librosa.pyin(y, fmin=60, fmax=500, sr=sr, frame_length=1024)
    f = f[v] if v is not None else f
    f = f[~np.isnan(f)]
    return round(float(np.median(f))) if len(f) > 20 else None


def semitones(a, b):
    return abs(12 * math.log2(a / b))


def clip_windows(root, n_clips):
    """[(t0, t1), ...] of each clip in the assembled film, plus the card length (0 if none), from out/tmp/timing.json."""
    T = json.load(open(os.path.join(root, "out", "tmp", "timing.json")))
    starts, lens, cover = T["starts"], T["lens"], float(T.get("cover_start", 0))
    win = []
    for i in range(n_clips):
        a = starts[i] + (cover if i == 0 else 0.0)
        win.append((a, starts[i] + lens[i]))
    card = lens[n_clips] if len(lens) > n_clips else 0.0
    return win, card, cover


LIG = {"ا": ("\uFEFB", "\uFEFC"), "أ": ("\uFEF7", "\uFEF8"), "إ": ("\uFEF9", "\uFEFA"), "آ": ("\uFEF5", "\uFEF6")}
NOLEFT = set("اأإآدذرزوؤةء")


def lig(s):
    """libass draws لا as a box: write the lam-alef ligatures as their pre-formed letters."""
    o, i = [], 0
    while i < len(s):
        if s[i] == "ل" and i + 1 < len(s) and s[i + 1] in LIG:
            p = s[i - 1] if i else " "
            o.append(LIG[s[i + 1]][1 if "\u0621" <= p <= "\u064A" and p not in NOLEFT else 0])
            i += 2
        else:
            o.append(s[i])
            i += 1
    return "".join(o)


def phrases(line, max_words=7):
    parts = [p.strip() for p in re.findall(r"[^،؟!:…\.,?;]+[،؟!:…\.,?;]*", line) if p.strip()]
    res = []
    for p in parts:
        w = p.split()
        if res and len(w) <= 1:
            res[-1] += " " + p
            continue
        while len(w) > max_words:
            k = (len(w) + 1) // 2
            res.append(" ".join(w[:k]))
            w = w[k:]
        res.append(" ".join(w))
    return res


def ts(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
