"""Final review of the assembled film: format, loudness, every scripted line in the mix, the thumbnail, pictures.

Run:  python3 review_film.py <episode.json> <film.mp4> [--without 5,6]
--without: the film is a partial cut built with build_edit.py --without; those clips' lines are not expected.
Writes check/<film>_sheet.jpg (one frame every 3 s), check/<film>_first.jpg (the first frame = the thumbnail) and
check/<film>_card.jpg (the last frame): LOOK at all three.
Prints one line per check and one per scripted line that was not found whole in the mix. Exit code 1 on a failure.
Still for a person: how natural the voices sound, the lip-sync feel, the music taste.

Needs: ffmpeg + ffprobe on PATH (or FFMPEG / FFPROBE set), pip install faster-whisper.
"""
import difflib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_clip import model_path, norm  # noqa: E402

FF = os.environ.get("FFMPEG", "ffmpeg")
FP = os.environ.get("FFPROBE", "ffprobe")
LINE_PASS = 0.70


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ep, film = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    without = set()
    if "--without" in sys.argv:
        try:
            without = {int(x) for x in sys.argv[sys.argv.index("--without") + 1].split(",")}
        except (IndexError, ValueError):
            sys.exit("--without wants clip numbers separated by commas, e.g. --without 5,6")
    in_cut = [c for c in E["clips"] if c["n"] not in without]
    order = {c["n"]: i for i, c in enumerate(in_cut)}  # a clip's place in this film
    stem = os.path.splitext(os.path.basename(film))[0]
    os.makedirs(os.path.join(root, "check"), exist_ok=True)
    fails = []

    # 1. format
    out = subprocess.run([FP, "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate:format=duration",
                          "-of", "json", film], capture_output=True, text=True).stdout
    info = json.loads(out)
    v = next(s for s in info["streams"] if s.get("width"))
    a = [s for s in info["streams"] if not s.get("width")]
    dur = float(info["format"]["duration"])
    ok = (v["codec_name"], v["width"], v["height"], v["r_frame_rate"]) == ("h264", 1080, 1920, "30/1") and a
    print(f"{'PASS' if ok else 'FAIL'}  format: {v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']} fps, "
          f"audio {a[0]['codec_name'] if a else 'MISSING'}, {dur:.1f} s")
    if not ok:
        fails.append("format")

    # 2. loudness
    err = subprocess.run([FF, "-hide_banner", "-nostats", "-i", film, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)[-1])
    ok = -15.5 <= lufs <= -12.5 and peak <= -0.5
    print(f"{'PASS' if ok else 'FAIL'}  loudness: {lufs:.1f} LUFS (want about -14), true peak {peak:.1f} dBFS (want -0.5 or lower)")
    if not ok:
        fails.append("loudness")

    # 3. every scripted line is in the mix, in order
    wav = os.path.join(root, "check", stem + ".wav")
    subprocess.run([FF, "-v", "error", "-y", "-i", film, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    from faster_whisper import WhisperModel
    S = E["series"]
    m = WhisperModel(model_path(S.get("whisper_model", "small")), device="cpu", compute_type="int8")
    segs, _ = m.transcribe(wav, language=S["whisper_language"], condition_on_previous_text=False, vad_filter=False)
    heard = norm(" ".join(s.text for s in segs))
    lines = [(c["n"], r["line"]) for c in in_cut for r in c["timeline"] if r.get("line")]
    expected, spans = "", []
    for n, line in lines:
        t = norm(line)
        spans.append((n, line, len(expected), len(expected) + len(t)))
        expected += t
    found = [0] * len(expected)
    for i, _, size in difflib.SequenceMatcher(None, expected, heard, autojunk=False).get_matching_blocks():
        if size >= 3:
            found[i:i + size] = [1] * size
    starts = []
    tj = os.path.join(root, "out", "tmp", "timing.json")
    if os.path.exists(tj):
        starts = json.load(open(tj))["starts"]
    weak = 0
    for n, line, s, e in spans:
        cover = sum(found[s:e]) / max(e - s, 1)
        if cover < LINE_PASS:
            weak += 1
            at = f" (clip starts at {starts[order[n]]:.1f} s)" if len(starts) > order[n] else ""
            print(f"FAIL  clip {n}{at}: only {cover:.0%} of this line was heard in the mix: {line}")
    total = sum(found) / max(len(found), 1)
    print(f"{'PASS' if not weak else 'FAIL'}  script in the mix: {len(lines) - weak} of {len(lines)} lines found, "
          f"{total:.0%} of the script's letters matched in order")
    if weak:
        fails.append("script")

    # 3b. no clip trimmed earlier than its active speech end
    ej = os.path.join(root, "edit.json")
    cj = os.path.join(root, "checks.json")
    if os.path.exists(ej) and os.path.exists(cj):
        ed_clips = json.load(open(ej, encoding="utf-8")).get("clips", [])
        chk = json.load(open(cj, encoding="utf-8"))
        chopped = []
        for c_meta, ec in zip(in_cut, ed_clips):
            ed_dur = float(ec.get("end", 0)) - float(ec.get("start", 0)) + float(ec.get("pad", 0))
            vf = ec.get("voice_file")
            if vf and os.path.exists(os.path.join(root, vf)):
                vr = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration",
                                     "-of", "default=nw=1:nk=1", os.path.join(root, vf)],
                                    capture_output=True, text=True).stdout.strip()
                sp_end = float(vr) if vr else 0.0
            else:
                ent = chk.get(str(c_meta["n"]), {})
                tk = ent.get("takes", {}).get(ent.get("keep")) or {}
                sp_end = float(tk.get("speech_end", 0.0))
            if sp_end > ed_dur + 0.15:
                chopped.append((c_meta["n"], ed_dur, sp_end))
        if chopped:
            for cn, ed_d, sp_e in chopped:
                print(f"FAIL  speech cut: clip {cn} trimmed at {ed_d:.2f} s while speech runs to {sp_e:.2f} s")
            fails.append("speech_cut")
        else:
            print("PASS  speech trims: no clip trimmed before speech_end")

    # 4. pictures for the eyes
    sheet = os.path.join(root, "check", stem + "_sheet.jpg")
    card = os.path.join(root, "check", stem + "_card.jpg")
    cols = 10
    rows = int(dur / 3 / cols) + 1
    subprocess.run([FF, "-v", "error", "-y", "-i", film, "-vf", f"fps=1/3,scale=180:-1,tile={cols}x{rows}",
                    "-frames:v", "1", sheet], check=True)
    subprocess.run([FF, "-v", "error", "-y", "-sseof", "-0.2", "-i", film, "-frames:v", "1", "-vf", "scale=540:-1", card],
                   check=True)
    # 5. the thumbnail: the film's very first frame must be the start cover (platforms take the grid picture from it)
    first = os.path.join(root, "check", stem + "_first.jpg")
    subprocess.run([FF, "-v", "error", "-y", "-i", film, "-frames:v", "1", "-vf", "scale=540:-1", first], check=True)
    cover = os.path.join(root, "covers", "start_final.png")
    if os.path.exists(cover):
        err = subprocess.run([FF, "-hide_banner", "-nostats", "-i", film, "-i", cover, "-filter_complex",
                              "[0:v]trim=end_frame=1,scale=540:960[a];[1:v]scale=540:960[b];[a][b]ssim", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        m = re.findall(r"All:([\d.]+)", err)
        same = float(m[-1]) if m else 0.0
        ok = same >= 0.90
        print(f"{'PASS' if ok else 'FAIL'}  thumbnail: the first frame matches covers/start_final.png at {same:.2f} (want 0.90+)")
        if not ok:
            fails.append("thumbnail")
    else:
        print("WARN  thumbnail: no covers/start_final.png, the film opens on clip 1 with no cover "
              "(make_cover.py, then build_edit.py and assemble.py again)")
    print(f"LOOK  {os.path.relpath(sheet, root)}: clips in story order, no black or frozen frames, no burned-in text")
    print(f"LOOK  {os.path.relpath(first, root)}: the start cover: faces free of text, title spelled right")
    print(f"LOOK  {os.path.relpath(card, root)}: end cover (or card) complete and spelled right")
    # 6. what no script and no agent can judge: the list a person must hear
    hear = ["clip 1 (the dialect and each voice, before anything else is judged)"]
    cj = os.path.join(root, "checks.json")
    if os.path.exists(cj):
        from check_clip import PITCH_BANDS
        for k, ent in sorted(json.load(open(cj, encoding="utf-8")).items(), key=lambda kv: int(kv[0])):
            t = ent.get("takes", {}).get(ent.get("keep")) or {}
            sp = (t.get("speakers") or [None])[0]
            band = E.get("cast", {}).get(sp, {}).get("pitch_band")
            hz = t.get("pitch_hz")
            if t.get("voice_exception"):
                hear.append(f"clip {k} ({sp}, {hz} Hz, kept by choice: {t['voice_exception']})")
            elif hz and len(t.get("speakers") or []) == 1 and band in PITCH_BANDS and not (
                    PITCH_BANDS[band][0] <= hz <= PITCH_BANDS[band][1]):
                hear.append(f"clip {k} ({sp} measures {hz} Hz, declared {band} "
                            f"{PITCH_BANDS[band][0]}-{PITCH_BANDS[band][1]} Hz)")
    hear.append("the whole film once: natural voices, lip-sync feel, music level, the first 3 s as a stranger")
    for h in hear:
        print(f"HEAR  {h}")
    print("NOTE  the word score says the words are there. It does not say the dialect is right or the voice is good: "
          "only a person who speaks the language can.")
    if without:
        print(f"NOTE  partial cut: clip(s) {sorted(without)} are not in this film; it is not the finished episode")
    print("\nRESULT:", f"FAIL ({', '.join(fails)}): fix in the stage that owns it, assemble a new version, review again"
          if fails else "measured checks PASS. Look at the three pictures, run make_preview.py, and give the user "
                        "the preview with the HEAR list: the film is not delivered as checked by ear until they answer")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
