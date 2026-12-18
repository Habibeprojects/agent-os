"""Synthesize a cozy fingerpicked acoustic guitar + warm Rhodes soundtrack with frame-synced Foley SFX.

Run:  python3 build_audio_template.py --out assets/soundtrack.wav [--duration 41.5] [--bpm 74] [--cues cues.json]
cues.json format (optional list of [time_sec, sfx_type, dur_sec, gain]):
  [[0.55, "wood_creak", 0.45, 0.07], [2.8, "grain_scoop", 1.4, 0.08], [16.75, "button_click", 0.05, 0.22],
   [21.75, "knife_chop", 0.07, 0.18], [27.0, "flame_whoosh", 0.55, 0.12], [40.35, "coin_chime", 0.85, 0.11]]
Supported sfx_type: wood_creak, grain_scoop, grain_pour, water_pour, water_swirl, water_drain,
                    metal_thud, button_click, knife_chop, flame_whoosh, stew_simmer, plate_clink, coin_chime.

Needs: python3, pip install numpy scipy, ffmpeg on PATH (or FFMPEG set).
"""
import argparse
import json
import math
import os
import subprocess
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 48000
FF = os.environ.get("FFMPEG", "ffmpeg")

DEFAULT_CUES = [
    [0.55, "wood_creak", 0.45, 0.07],
    [2.80, "grain_scoop", 1.40, 0.075],
    [5.70, "grain_pour", 1.70, 0.085],
    [8.10, "water_pour", 1.30, 0.09],
    [9.30, "water_swirl", 1.50, 0.08],
    [11.00, "water_drain", 1.30, 0.08],
    [12.70, "water_pour", 1.50, 0.085],
    [15.15, "metal_thud", 0.18, 0.14],
    [17.30, "button_click", 0.05, 0.22],
    [18.40, "wood_creak", 0.50, 0.075],
    [21.75, "knife_chop", 0.07, 0.18], [22.12, "knife_chop", 0.07, 0.18],
    [22.48, "knife_chop", 0.07, 0.18], [22.84, "knife_chop", 0.07, 0.18],
    [23.35, "knife_chop", 0.07, 0.18], [23.72, "knife_chop", 0.07, 0.18],
    [24.08, "knife_chop", 0.07, 0.18], [24.38, "knife_chop", 0.07, 0.18],
    [24.80, "water_pour", 1.40, 0.085],
    [26.95, "button_click", 0.05, 0.18],
    [27.00, "flame_whoosh", 0.55, 0.12],
    [27.70, "stew_simmer", 2.80, 0.07],
    [31.30, "water_drain", 1.90, 0.085],
    [34.35, "plate_clink", 0.16, 0.11],
    [39.30, "plate_clink", 0.16, 0.10],
    [40.35, "coin_chime", 0.85, 0.11],
]


def karplus_strong(rng, freq, dur_s, brightness=0.55, decay=0.9965):
    n_samp = int(SR * dur_s)
    period = max(2, int(round(SR / freq)))
    exc = rng.standard_normal(period).astype(np.float64)
    sos = butter(2, min(0.45, (1400 + 2200 * brightness) / (SR / 2)), btype="low", output="sos")
    exc = sosfilt(sos, exc)
    exc -= np.mean(exc)
    exc /= (np.max(np.abs(exc)) + 1e-9)
    buf = np.zeros(n_samp + period, dtype=np.float64)
    buf[:period] = exc
    for i in range(period, n_samp):
        buf[i] = decay * 0.5 * (buf[i - period] + buf[i - period + 1])
    out = buf[:n_samp]
    att, rel = min(int(0.004 * SR), n_samp), min(int(0.18 * SR), n_samp)
    out[:att] *= np.linspace(0, 1, att)
    out[-rel:] *= np.linspace(1, 0, rel)
    return out


def warm_rhodes(freq, dur_s):
    n_samp = int(SR * dur_s)
    t = np.arange(n_samp) / SR
    sig = (0.70 * np.sin(2 * math.pi * freq * t)
           + 0.22 * np.sin(2 * math.pi * freq * 2.0 * t) * np.exp(-t * 3.5)
           + 0.08 * np.sin(2 * math.pi * freq * 3.0 * t) * np.exp(-t * 7.0))
    env = (1 - np.exp(-t / 0.025)) * np.exp(-t / max(0.8, dur_s * 0.65))
    rel = min(int(0.15 * SR), n_samp)
    env[-rel:] *= np.linspace(1, 0, rel)
    return sig * env


def bp_noise(rng, dur_s, lo, hi, env_fn):
    n_samp = max(16, int(SR * dur_s))
    sos = butter(3, [lo / (SR / 2), min(0.49, hi / (SR / 2))], btype="band", output="sos")
    y = sosfilt(sos, rng.standard_normal(n_samp))
    y /= (np.max(np.abs(y)) + 1e-9)
    return y * env_fn(np.linspace(0, 1, n_samp))


def make_sfx(rng, kind, dur_s):
    t = np.arange(max(16, int(SR * dur_s))) / SR
    if kind == "wood_creak":
        return bp_noise(rng, dur_s, 180, 850, lambda u: np.sin(math.pi * u) ** 2)
    if kind == "grain_scoop":
        return bp_noise(rng, dur_s, 2400, 7500, lambda u: np.sin(math.pi * u) * (0.5 + 0.5 * np.sin(10 * u)))
    if kind == "grain_pour":
        return bp_noise(rng, dur_s, 3000, 9000, lambda u: np.sin(math.pi * u) ** 0.8)
    if kind == "water_pour":
        return bp_noise(rng, dur_s, 900, 4200, lambda u: np.minimum(1, u * 8) * np.minimum(1, (1 - u) * 8))
    if kind == "water_swirl":
        return bp_noise(rng, dur_s, 450, 2200, lambda u: np.sin(math.pi * u) * (0.55 + 0.45 * np.sin(14 * u)))
    if kind == "water_drain":
        return bp_noise(rng, dur_s, 400, 2600, lambda u: np.sin(math.pi * u))
    if kind == "metal_thud":
        return np.sin(2 * math.pi * 165 * t) * np.exp(-t * 26) + 0.35 * np.sin(2 * math.pi * 510 * t) * np.exp(-t * 40)
    if kind == "button_click":
        return np.sin(2 * math.pi * 1950 * t) * np.exp(-t * 110) + 0.6 * np.sin(2 * math.pi * 840 * t) * np.exp(-t * 90)
    if kind == "knife_chop":
        return (np.sin(2 * math.pi * 240 * t) * np.exp(-t * 65) + 0.45 * np.sin(2 * math.pi * 680 * t) * np.exp(-t * 95)
                + 0.25 * bp_noise(rng, dur_s, 1400, 4500, lambda u: np.exp(-u * 14)))
    if kind == "flame_whoosh":
        return bp_noise(rng, dur_s, 200, 1400, lambda u: (u ** 0.3) * np.exp(-u * 3.5))
    if kind == "stew_simmer":
        return bp_noise(rng, dur_s, 350, 1900, lambda u: np.sin(math.pi * u) * (0.65 + 0.35 * np.sin(18 * u)))
    if kind == "plate_clink":
        return np.sin(2 * math.pi * 2450 * t) * np.exp(-t * 35) + 0.5 * np.sin(2 * math.pi * 3820 * t) * np.exp(-t * 48)
    if kind == "coin_chime":
        return np.sin(2 * math.pi * 1568 * t) * np.exp(-t * 6.5) + 0.7 * np.sin(2 * math.pi * 2349 * t) * np.exp(-t * 8.0)
    raise SystemExit(f"Unknown sfx_type: {kind}")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ap = argparse.ArgumentParser(description="Synthesize cozy acoustic guitar + cooking Foley SFX soundtrack.")
    ap.add_argument("--out", required=True, help="Output WAV path (e.g. assets/soundtrack.wav)")
    ap.add_argument("--duration", type=float, default=41.5, help="Length in seconds (default: 41.5)")
    ap.add_argument("--bpm", type=float, default=74.0, help="Tempo in BPM (default: 74)")
    ap.add_argument("--cues", help="Optional JSON file of [time_s, sfx_type, dur_s, gain] cues")
    ap.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    n_total = int(SR * args.duration)
    mix = np.zeros((n_total, 2), dtype=np.float64)

    def add_st(sig, t_s, gain=1.0, pan=0.0):
        i0 = int(round(t_s * SR))
        if i0 < 0 or i0 >= n_total:
            return
        i1 = min(n_total, i0 + len(sig))
        seg = sig[:i1 - i0] * gain
        mix[i0:i1, 0] += seg * math.cos((pan + 1) * math.pi / 4)
        mix[i0:i1, 1] += seg * math.sin((pan + 1) * math.pi / 4)

    def m2f(m):
        return 440.0 * (2.0 ** ((m - 69) / 12.0))

    chords = [
        (43, [55, 59, 62, 66, 62, 59, 64, 62], 71),
        (47, [54, 59, 62, 66, 62, 59, 62, 59], 69),
        (40, [52, 55, 59, 64, 59, 55, 62, 59], 67),
        (48, [55, 60, 64, 67, 64, 60, 64, 60], 64),
        (45, [52, 57, 60, 64, 60, 57, 62, 60], 67),
        (50, [54, 57, 62, 66, 62, 57, 60, 57], 66),
        (43, [55, 59, 62, 67, 62, 59, 66, 62], 71),
        (40, [52, 55, 59, 64, 59, 55, 62, 59], 74),
    ]
    beat = 60.0 / args.bpm
    bar_len = 4 * beat
    for b in range(int(math.ceil(args.duration / bar_len))):
        t0 = b * bar_len
        bass_m, arp, mel = chords[b % len(chords)]
        pg = 0.085 if b < 4 else 0.115
        add_st(warm_rhodes(m2f(bass_m), bar_len * 1.05), t0, gain=pg * 1.25, pan=-0.1)
        for idx, nm in enumerate(arp[:4]):
            add_st(warm_rhodes(m2f(nm), bar_len * 0.95), t0 + idx * 0.025, gain=pg * 0.55, pan=(idx - 1.5) * 0.2)
        for step, nm in enumerate(arp):
            ts = t0 + step * (beat * 0.5)
            if ts >= args.duration - 0.1:
                break
            add_st(karplus_strong(rng, m2f(nm), 1.65, brightness=0.48), ts,
                   gain=0.16 if step in (0, 4) else 0.115, pan=-0.22 + 0.06 * step)
        if t0 + beat * 1.5 < args.duration - 0.4:
            add_st(karplus_strong(rng, m2f(mel), 2.1, brightness=0.62, decay=0.9972), t0 + beat * 1.5, gain=0.145, pan=0.18)

    rev = np.zeros_like(mix)
    for d_ms, g in ((37, 0.20), (79, 0.15), (131, 0.11), (211, 0.08), (317, 0.05)):
        sh = int(SR * d_ms / 1000.0)
        if sh < n_total:
            rev[sh:, 0] += mix[:-sh, 1] * g
            rev[sh:, 1] += mix[:-sh, 0] * g
    mix += rev

    cues = json.load(open(args.cues, encoding="utf-8")) if args.cues else DEFAULT_CUES
    for t_s, kind, dur_s, gain in cues:
        if t_s < args.duration:
            add_st(make_sfx(rng, kind, dur_s), t_s, gain=gain, pan=0.05)

    fi, fo = min(int(0.4 * SR), n_total), min(int(1.0 * SR), n_total)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.88

    out_abs = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    raw = out_abs + ".raw.wav"
    wavfile.write(raw, SR, (mix * 32767).astype(np.int16))
    subprocess.run([FF, "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14.5:TP=-1.0:LRA=7",
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out_abs], check=True)
    os.remove(raw)
    print(f"Wrote {out_abs} ({args.duration:.1f}s, {len(cues)} Foley cues, mastered to -14.5 LUFS)")


if __name__ == "__main__":
    main()
