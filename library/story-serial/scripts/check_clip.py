"""Check one generated clip against the script: the words said, the voice, the timing, and a frame strip to look at.

Run:  python3 check_clip.py <episode.json> <clip number> <video file> [--take b] [--cost N] [--no-keep]
                            [--keep-voice "<why this voice is kept>"]
      python3 check_clip.py <episode.json> <clip number> --reject [--take b]     the strip showed a fault: un-keep it
Copies the file to clips/c<NN>_<take>.mp4 next to the episode file, then writes:
  check/c<NN>_<take>_strip.jpg   2 frames a second: LOOK at it (right speaker, on-model, no doubled props, no text)
  checks.json                    speech start/end, score and which take is kept (read by build_edit.py)
  spend.json + PROGRESS.md       one ledger line for a new take: --cost N is what Flow charged; without it the
                                 episode's per-clip estimate is recorded and marked as an estimate (spend.py)
A take whose words pass becomes the kept take (the newest passing take wins). Exit code 1 when the words do not
match, or when a solo speaker's pitch is outside the character's pitch_band: retake, correct the band in
episode.json, or keep it with --keep-voice and a reason (the take then goes on the list a person must hear).
A clip is only kept when this passes AND the strip looks right: use --reject when it does not.

Needs: ffmpeg + ffprobe on PATH (or FFMPEG / FFPROBE set), pip install faster-whisper; pip install librosa (optional:
adds pitch and a tighter speech window). The speech model is series.whisper_model (default "small"); a model already in
the Hugging Face cache is used offline.
"""
import difflib
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

FF = os.environ.get("FFMPEG", "ffmpeg")
FP = os.environ.get("FFPROBE", "ffprobe")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spend import record, status  # noqa: E402
from story_lint import credits  # noqa: E402

PASS_SCORE = 0.80
VALUE_FLAGS = ("--take", "--cost", "--keep-voice")
PITCH_BANDS = {"low": (70, 155), "mid": (135, 225), "high": (205, 370)}


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").casefold()
    s = re.sub(r"[ً-ْٰـ]", "", s)  # Arabic marks and tatweel
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        s = s.replace(a, b)
    return "".join(ch for ch in s if ch.isalnum())


def model_path(name):
    """A model already in the Hugging Face cache, so the check also runs offline."""
    repo = name if "/" in name else f"Systran/faster-whisper-{name}"
    for hub in (os.path.join(os.environ.get("HF_HOME", ""), "hub"), os.path.expanduser("~/.cache/huggingface/hub")):
        hits = glob.glob(os.path.join(hub, "models--" + repo.replace("/", "--"), "snapshots", "*"))
        if hits:
            return hits[0]
    return name


def main():
    take = sys.argv[sys.argv.index("--take") + 1] if "--take" in sys.argv else "a"
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in VALUE_FLAGS]
    keep_voice = sys.argv[sys.argv.index("--keep-voice") + 1] if "--keep-voice" in sys.argv else None
    cost = int(sys.argv[sys.argv.index("--cost") + 1]) if "--cost" in sys.argv else None
    if "--reject" in sys.argv and len(args) >= 2:  # the words passed but the picture is wrong
        cj = os.path.join(os.path.dirname(os.path.abspath(args[0])), "checks.json")
        checks = json.load(open(cj, encoding="utf-8"))
        entry = checks[str(int(args[1]))]
        entry["takes"][take]["rejected"] = True
        if entry.get("keep") == take:
            del entry["keep"]
        json.dump(checks, open(cj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sys.exit(f"clip {args[1]} take {take}: rejected; no take is kept for this clip until another one passes")
    if len(args) < 3:
        sys.exit(__doc__)
    ep, n, src = os.path.abspath(args[0]), int(args[1]), args[2]
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    clip = next((c for c in E["clips"] if c["n"] == n), None)
    if clip is None:
        sys.exit(f"clip {n} is not in {ep}")
    name = f"c{n:02d}_{take}"
    os.makedirs(os.path.join(root, "clips"), exist_ok=True)
    os.makedirs(os.path.join(root, "check"), exist_ok=True)
    dst = os.path.join(root, "clips", name + ".mp4")
    new_take = os.path.abspath(src) != dst
    if new_take:
        if os.path.exists(dst):
            sys.exit(f"{dst} exists: use another --take letter, a take is never overwritten")
        shutil.copy(src, dst)
    dur = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                               capture_output=True, text=True).stdout.strip() or 0)
    wav = os.path.join(root, "check", name + ".wav")
    strip = os.path.join(root, "check", name + "_strip.jpg")
    ext_voice = None
    for cand_name in (f"v{n:02d}_sync.wav", f"v{n:02d}.wav", f"v{n:02d}.mp3", f"v{n:02d}.m4a"):
        cand = os.path.join(root, "voices", cand_name)
        if os.path.exists(cand):
            ext_voice = cand
            break
    audio_src = ext_voice if (ext_voice and E.get("series", {}).get("voice_mode") == "external") else dst
    subprocess.run([FF, "-v", "error", "-y", "-i", audio_src, "-ac", "1", "-ar", "16000", wav], check=True)
    subprocess.run([FF, "-v", "error", "-y", "-i", dst, "-vf", "fps=2,scale=216:-1,tile=10x3", "-frames:v", "1", strip],
                   check=True)

    from faster_whisper import WhisperModel
    S = E["series"]
    if new_take:
        est = cost is None
        paid = cost if cost is not None else credits(clip["seconds"], S.get("video_tool") or "omni-flash",
                                                     S.get("initial_resolution") or "720p", S.get("flow_plan"),
                                                     S.get("credits_per_clip"))
        record(root, f"clip {n} take {take}", paid, S.get("budget_credits"), estimated=est)
    m = WhisperModel(model_path(S.get("whisper_model", "small")), device="cpu", compute_type="int8")
    segs, _ = m.transcribe(wav, language=S["whisper_language"], word_timestamps=True,
                           condition_on_previous_text=False, vad_filter=False)
    segs = list(segs)
    heard = " ".join(s.text.strip() for s in segs)
    wtimes = [(w.start, w.end) for s in segs for w in (s.words or [])]
    expected = " ".join(r["line"] for r in clip["timeline"] if r.get("line"))
    score = difflib.SequenceMatcher(None, norm(expected), norm(heard)).ratio() if expected else 1.0

    start = wtimes[0][0] if wtimes else 0.0
    end = wtimes[-1][1] if wtimes else dur
    pitch = None
    try:
        import librosa
        import numpy as np
        y, sr = librosa.load(wav, sr=16000)
        f0, voiced, _ = librosa.pyin(y, fmin=70, fmax=450, sr=sr, frame_length=1024, hop_length=160)
        rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=160)[0]
        t = np.arange(len(rms)) * 160 / sr
        loud = rms > 0.25 * np.percentile(rms, 95)
        if loud.any():
            start, end = float(t[loud][0]), float(t[loud][-1])
        if voiced.any():
            pitch = float(np.median(f0[voiced]))
    except ImportError:
        pass

    problems = []
    if score < PASS_SCORE:
        problems.append(f"words: score {score:.2f} is under {PASS_SCORE}. Retake with the line reworded or split.")
    is_veo_lite = S.get("video_tool") == "veo-lite"
    if is_veo_lite and clip["seconds"] <= 8:
        if not (clip["seconds"] - 0.6 <= dur <= 8.6):
            problems.append(f"length: file is {dur:.2f} s, Veo Lite expects {clip['seconds']}-8 s")
    elif abs(dur - clip["seconds"]) > 0.6:
        problems.append(f"length: file is {dur:.2f} s, the script says {clip['seconds']} s")
    print(f"clip {n} take {take}: {dur:.2f} s, speech {start:.2f}-{end:.2f} s"
          + (f", voice pitch median {pitch:.0f} Hz" if pitch else ""))
    print(f"expected: {expected}\nheard:    {heard}\nscore:    {score:.2f}")
    if is_veo_lite and dur > clip["seconds"] + 0.6:
        print(f"note: Veo Lite native {dur:.2f} s clip will trim cleanly to its {clip['seconds']} s slot in build_edit.py")
    if end > dur - 0.15:
        print("note: speech runs to the end of the file; build_edit.py will hold the last frame so no word is cut")

    speakers = []
    for r in clip["timeline"]:
        if r.get("line") and r.get("who") and r["who"] not in speakers:
            speakers.append(r["who"])

    cj = os.path.join(root, "checks.json")
    checks = json.load(open(cj, encoding="utf-8")) if os.path.exists(cj) else {}
    # Voice-consistency checks (pitch band + cross-clip drift for the same solo speaker)
    voice_warns = []
    if pitch and len(speakers) == 1:
        sp = speakers[0]
        band = E.get("cast", {}).get(sp, {}).get("pitch_band")
        if band in PITCH_BANDS:
            lo, hi = PITCH_BANDS[band]
            if not (lo <= pitch <= hi):
                msg = f"voice band: {sp} is {pitch:.0f} Hz (declared {band}: {lo}-{hi} Hz)"
                if keep_voice:
                    voice_warns.append(msg + f"; kept by choice: {keep_voice}")
                else:
                    problems.append(msg + ". Retake, correct pitch_band in episode.json if the character's voice is "
                                    "not this band, or keep this take with --keep-voice \"<reason>\" (a person must "
                                    "then hear it)")
        prev_p = []
        for k, ent in checks.items():
            if str(k) == str(n):
                continue
            kt = ent.get("takes", {}).get(ent.get("keep"))
            if kt and kt.get("speakers") == [sp] and kt.get("pitch_hz"):
                prev_p.append(float(kt["pitch_hz"]))
        if prev_p:
            prev_p.sort()
            ref_hz = prev_p[len(prev_p) // 2]
            if abs(pitch - ref_hz) > max(65.0, 0.40 * ref_hz):
                voice_warns.append(f"voice drift: {sp} is {pitch:.0f} Hz here vs {ref_hz:.0f} Hz in earlier kept "
                                   "clip(s) — sounds like a different voice; retake or switch to voice_mode 'external'")

    entry = checks.setdefault(str(n), {"takes": {}})
    entry["takes"][take] = {"file": f"clips/{name}.mp4", "duration": round(dur, 3), "speech_start": round(start, 2),
                            "speech_end": round(end, 2), "score": round(score, 2), "heard": heard,
                            "pitch_hz": round(pitch) if pitch else None, "speakers": speakers,
                            "words_ok": not problems}
    if keep_voice:
        entry["takes"][take]["voice_exception"] = keep_voice
    if ext_voice and audio_src == ext_voice:
        entry["takes"][take]["voice_file"] = os.path.relpath(ext_voice, root)
    if not problems and "--no-keep" not in sys.argv:
        entry["keep"] = take
    json.dump(checks, open(cj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for w in voice_warns:
        print("WARN ", w)
    for p in problems:
        print("FAIL ", p)
    _, stop, line = status(root, S.get("budget_credits"))
    print("LEDGER", line)
    if stop:
        print("STOP  80% of the credit limit is spent: generate nothing more until the user says yes "
              "(spend.py <episode.json> allow \"<their words>\")")
    print("RESULT:", "FAIL" if problems else f"words PASS. Now look at {os.path.relpath(strip, root)} before keeping it.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
