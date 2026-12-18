"""Voice gate: run at Stage 7 (before any clip money) and again in retention_check.py.

Run:  python3 voice_check.py <episode.json> [--lock <voices.lock.json>] [--write-lock]

Measures each character's median pitch over the clips where they speak alone:
  voice_mode "external": voices/vNN.wav (the clean TTS file)
  voice_mode "flow":     checks.json pitch_hz of the kept take
FAIL when:
  - a character's median is outside the declared pitch_band (no "flag it for the ear and go on": re-voice, or the
    user writes cast.<id>.voice_exception after hearing it),
  - the hero (series.json spine.hero) is within 3 semitones of another speaking character: a viewer with the eyes
    closed cannot tell them apart,
  - with --lock: voice_mode, tts_voice or the median (more than 3 semitones) differs from the locked series voices.
    Viewers notice a voice that changes between parts; the lock is written once, after the user has heard
    episode 1 and said yes (--write-lock).
WARN when two other characters are within 2 semitones.
Exit code 1 on a failure. Needs: pip install librosa numpy.
"""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_clip import PITCH_BANDS  # noqa: E402
from measure import median_f0, semitones  # noqa: E402


def measure(ep):
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    mode = E["series"].get("voice_mode", "flow")
    checks = {}
    cj = os.path.join(root, "checks.json")
    if os.path.exists(cj):
        checks = json.load(open(cj, encoding="utf-8"))
    per = {}
    for c in E["clips"]:
        who = sorted({r["who"] for r in c.get("timeline", []) if r.get("line")})
        if len(who) != 1:
            continue
        hz = None
        if mode == "external":
            p = os.path.join(root, "voices", f"v{c['n']:02d}.wav")
            if os.path.exists(p):
                hz = median_f0(p)
        else:
            ent = checks.get(str(c["n"]), {})
            hz = (ent.get("takes", {}).get(ent.get("keep")) or {}).get("pitch_hz")
        if hz:
            per.setdefault(who[0], []).append((c["n"], hz))
    return E, mode, per


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ep = os.path.abspath(sys.argv[1])
    lock = sys.argv[sys.argv.index("--lock") + 1] if "--lock" in sys.argv else None
    E, mode, per = measure(ep)
    sj = os.path.join(os.path.dirname(ep), "series.json")
    spine = json.load(open(sj, encoding="utf-8")).get("spine", {}) if os.path.exists(sj) else {}
    hero = spine.get("hero")
    cast = E["cast"]
    fails, med = [], {}
    if not per:
        print(f"FAIL  no voice measured: voice_mode '{mode}' needs voices/vNN.wav or checks.json pitch_hz first")
        sys.exit(1)
    for cid, vals in per.items():
        hz = round(statistics.median(v for _, v in vals))
        med[cid] = hz
        band = cast.get(cid, {}).get("pitch_band")
        lo, hi = PITCH_BANDS.get(band, (0, 9999))
        clips = ", ".join(f"c{n}:{v}" for n, v in vals)
        if lo <= hz <= hi:
            print(f"PASS  {cid}: median {hz} Hz inside {band} {lo}-{hi} Hz ({clips})")
        elif cast.get(cid, {}).get("voice_exception"):
            print(f"WARN  {cid}: median {hz} Hz outside {band} {lo}-{hi} Hz, kept by the user: "
                  f"{cast[cid]['voice_exception']}")
        else:
            print(f"FAIL  {cid}: median {hz} Hz is outside the declared {band} band {lo}-{hi} Hz ({clips}). "
                  f"Re-voice with another tts_voice or voice words; do not go on and 'flag it for the ear'")
            fails.append(cid)
    ids = sorted(med)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            st = semitones(med[a], med[b])
            if hero in (a, b) and st < 3:
                print(f"FAIL  {a} {med[a]} Hz and {b} {med[b]} Hz are {st:.1f} semitones apart: the hero must be "
                      f"3 or more from everyone, or the viewer cannot tell who speaks")
                fails.append(f"{a}~{b}")
            elif st < 2:
                print(f"WARN  {a} and {b} are only {st:.1f} semitones apart: give one of them another voice")
    if lock and os.path.exists(lock) and "--write-lock" not in sys.argv:
        L = json.load(open(lock, encoding="utf-8"))
        for cid, want in L.get("cast", {}).items():
            have_v = cast.get(cid, {}).get("tts_voice")
            if L.get("voice_mode") != mode:
                print(f"FAIL  voice_mode is '{mode}', the series is locked to '{L.get('voice_mode')}': every episode "
                      f"uses the same voices")
                fails.append("mode")
                break
            if want.get("tts_voice") and have_v != want["tts_voice"]:
                print(f"FAIL  {cid}: tts_voice '{have_v}', locked '{want['tts_voice']}'")
                fails.append(cid)
            if cid in med and want.get("median_hz") and semitones(med[cid], want["median_hz"]) > 3:
                print(f"FAIL  {cid}: {med[cid]} Hz, locked at {want['median_hz']} Hz: the voice moved between episodes")
                fails.append(cid)
        print(f"INFO  compared with {lock}")
    if "--write-lock" in sys.argv:
        if not lock:
            sys.exit("--write-lock needs --lock <path>, next to series.json")
        if fails:
            sys.exit("not locking voices that fail: fix them first")
        json.dump({"voice_mode": mode, "cast": {cid: {"tts_voice": cast[cid].get("tts_voice"), "median_hz": med.get(cid)}
                                                for cid in cast if cid in med}},
                  open(lock, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"LOCKED  {lock}: write it only after the user heard these voices and said yes")
    print("RESULT:", "FAIL" if fails else "PASS", "(measured pitch only: a person still judges dialect and feel)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
