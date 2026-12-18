"""Music bed synthesized from scratch (no samples, no licence needed): a plucked string, a soft pad, a hand drum.

Quiet and warm so the voices stay on top. The mood changes at the story turns:
tension (conflict), dark (the secret), tender (comfort), hope (the first step back).

Run:  python3 make_bed.py <seconds> <out.wav> [--sections 0:tension,45:dark,70:tender,100:hope]
                                             [--scale hijaz|minor|major] [--bpm 92]
Scales: hijaz (North African / Middle Eastern colour), minor (neutral drama), major (light, kids, brand).
Needs: pip install numpy scipy
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


if len(sys.argv) < 3:
    sys.exit(__doc__)
TOTAL = float(sys.argv[1])
OUT = sys.argv[2]
sections = [(float(a), b) for a, b in (s.split(":") for s in opt("--sections", "0:tension").split(","))]
SCALES = {
    "hijaz": [0, 1, 4, 5, 7, 8, 10],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "major": [0, 2, 4, 5, 7, 9, 11],
    "comedy": [0, 2, 4, 7, 9, 11, 12],
}
SCALE_NAME = opt("--scale", "hijaz")
SCALE = SCALES.get(SCALE_NAME)
if SCALE is None:
    sys.exit(f"--scale must be one of {sorted(SCALES)}")
BPM = float(opt("--bpm", 92))

SR = 48000
N = int(SR * TOTAL)
L, R = np.zeros(N), np.zeros(N)
rng = np.random.default_rng(11)
BEAT = 60 / BPM
BAR = 4 * BEAT


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(n): return np.arange(n) / SR
def filt(x, fc, kind="lp", order=2): return sosfilt(butter(order, fc, kind, fs=SR, output="sos"), x)
def semis(deg): return SCALE[deg % 7] + 12 * (deg // 7)


def place(sig, t, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= N or i < 0:
        return
    s = sig[: N - i] * gain
    L[i:i + len(s)] += s * (1 - max(pan, 0))
    R[i:i + len(s)] += s * (1 - max(-pan, 0))


def pluck(m, dur=1.4, bright=0.5):
    """Karplus-Strong string: a short nylon / oud-like pluck."""
    f = hz(m)
    n = int(dur * SR)
    p = int(SR / f)
    buf = filt(rng.standard_normal(p), 1800 + 3000 * bright)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    out *= np.minimum(1, tt(n) / 0.003)
    return filt(out, 3200)


def pad(m, dur):
    n = int(dur * SR)
    t = tt(n)
    f = hz(m)
    x = sum(np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28)) / k ** 1.6 for k in (1, 2, 3, 4))
    x += 0.5 * np.sin(2 * np.pi * f * 1.003 * t)
    e = np.minimum(1, t / 1.8) * np.minimum(1, (dur - t) / 1.8)
    return filt(x, 900) * e


def drum(low=True):
    n = int(0.5 * SR)
    t = tt(n)
    f = (78 if low else 150) * (1 + 0.25 * np.exp(-t / 0.03))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.16 if low else 0.07))
    buzz = filt(rng.standard_normal(n), 2500, "hp") * np.exp(-t / 0.03) * 0.15
    return body + buzz


D = 50  # root note (D)
# phrases in scale degrees (0 = root, 7 = octave, -1 = the note under the root); None = rest
PH = {
    "tension": [[0, 1, 2, 1, 0, None, 4, 3], [2, 3, 2, 1, 0, None, None, None]],
    "dark":    [[0, None, 1, None, 0, None, -1, None], [0, None, 1, 2, 1, None, 0, None]],
    "tender":  [[4, None, 3, 2, None, 3, 4, None], [7, None, 6, 5, 4, None, None, None]],
    "hope":    [[0, 2, 4, 7, 6, 5, 4, None], [3, 4, 5, 4, 3, 2, 0, None]],
}
ROOT = {"tension": D - 12, "dark": D - 12, "tender": D - 5, "hope": D - 12}
DRUM = {"tension": 0.55, "dark": 0.0, "tender": 0.0, "hope": 0.6}
for _, name in sections:
    if name not in PH:
        sys.exit(f"unknown mood '{name}': use {sorted(PH)}")


def mood_at(t):
    cur = sections[0][1]
    for a, name in sections:
        if t >= a:
            cur = name
    return cur


def marimba(m, dur=0.28):
    """Woody staccato cartoon marimba/xylophone tap — light, playful, never drones under dialogue."""
    f = hz(m)
    n = int(dur * SR)
    t = tt(n)
    body = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.085)
            + 0.35 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.022)
            + 0.12 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.04))
    attack = np.minimum(1.0, t / 0.0025)
    return filt(body * attack, 2100)


def pizz_bass(m, dur=0.35):
    """Bouncy cartoon pizzicato upright bass pluck."""
    f = hz(m)
    n = int(dur * SR)
    t = tt(n)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.14)
         + 0.45 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.07)
         + 0.18 * np.sin(2 * np.pi * f * 3 * t) * np.exp(-t / 0.035))
    return filt(x * np.minimum(1.0, t / 0.004), 950)


def woodblock(high=True):
    """Tiny cartoon tick-tock woodblock click."""
    n = int(0.09 * SR)
    t = tt(n)
    f = 980.0 if high else 740.0
    x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 1.52 * t)) * np.exp(-t / 0.018)
    return filt(x * np.minimum(1.0, t / 0.0015), 2600)


def shaker():
    """Soft crisp hi-hat/shaker brush."""
    n = int(0.06 * SR)
    t = tt(n)
    return filt(rng.standard_normal(n), 4500, "hp") * np.exp(-t / 0.015) * 0.18


bar = 0
t0 = 0.0
if SCALE_NAME == "comedy":
    # Playful Pixar-style sneaky/bouncy cartoon groove: pizzicato walking bass + light marimba + woodblock tick-tock.
    # Kept sparse and airy so spoken comedy lines land with maximum punch.
    C_BASS = [
        [0, None, 2, None, 3, None, 2, None],
        [0, None, 4, None, 3, None, 1, None],
    ]
    C_MARIMBA = {
        "tension": [[4, None, 5, 4, None, 2, 3, None], [4, None, 6, 5, None, 4, 2, None]],
        "dark":    [[2, None, None, 1, None, 0, None, None], [2, None, 3, 2, None, 0, None, None]],
        "tender":  [[4, None, 3, None, 2, None, 0, None], [3, None, 2, None, 0, None, None, None]],
        "hope":    [[0, 2, 4, None, 5, 4, 2, None], [4, 5, 6, None, 4, None, None, None]],
    }
    while t0 < TOTAL - 0.5:
        mood = mood_at(t0)
        bass_row = C_BASS[bar % 2]
        mel_row = C_MARIMBA[mood][bar % 2]
        for k in range(8):
            tk = t0 + k * BEAT / 2 + rng.uniform(-0.004, 0.004)
            if bass_row[k] is not None:
                place(pizz_bass(48 + semis(bass_row[k])), tk, 0.42, pan=-0.05)
            if mel_row[k] is not None:
                place(marimba(72 + semis(mel_row[k])), tk, 0.24 if mood != "dark" else 0.18, pan=0.22 if k % 2 else -0.22)
            if k in (0, 2, 4, 6):
                place(woodblock(k in (0, 4)), tk, 0.14 if mood != "dark" else 0.09, pan=-0.12)
            elif k in (1, 3, 5, 7) and mood in ("tension", "hope"):
                place(shaker(), tk, 0.16, pan=0.18)
        t0 += BAR
        bar += 1
else:
    while t0 < TOTAL - 1.0:
        mood = mood_at(t0)
        place(filt(pad(ROOT[mood] + 12, BAR + 2.0), 110, "hp"), t0, 0.035)
        place(filt(pad(ROOT[mood] + 19, BAR + 2.0), 110, "hp"), t0, 0.03, pan=0.3)
        for k, deg in enumerate(PH[mood][bar % 2]):
            if deg is None:
                continue
            place(pluck(D + 12 + semis(deg), 1.6, 0.35 if mood in ("tender", "dark") else 0.6),
                  t0 + k * BEAT / 2 + rng.uniform(-0.008, 0.008), 0.30 if mood != "dark" else 0.22, pan=-0.25)
        if bar % 2 == 0:
            place(pluck(ROOT[mood] + 12, 2.4, 0.2), t0, 0.10, pan=0.15)
        g = DRUM[mood]
        if g:
            for b, low in ((0, True), (1.5, False), (2, True), (3, False), (3.5, False)):
                place(drum(low), t0 + b * BEAT, g * (0.22 if low else 0.10), pan=0.1)
        t0 += BAR
        bar += 1

mix = np.stack([L, R], axis=1)
fade = int(1.5 * SR)
mix[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))[:, None]
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.7
wavfile.write(OUT, SR, (mix * 32767).astype(np.int16))
print(f"{OUT}: {TOTAL:.1f} s, {bar} bars at {BPM:g} bpm, scale {opt('--scale', 'hijaz')}, sections {sections}")
