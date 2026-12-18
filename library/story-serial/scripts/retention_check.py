"""Watch-through gate on a finished film: will a stranger stay to the end and want the next part?

Run:  python3 retention_check.py <episode.json> <film.mp4> [--lock <voices.lock.json>]

Measured (exit code 1 on any FAIL):
  first word       speech starts within 1.0 s
  hook text        text on screen in the first second (finish_film.py hook_text)
  captions         burned-in captions (finish_film.py)
  dead air         no silence of 1.5 s or more over a still picture, none of 2.5 s or more at all
  speech share     over 85 % FAIL, over 75 % WARN: faces need moments to react
  pace             under 1.9 words a second WARN: the lines sound read out
  still picture    any 6 s with nothing moving WARN
  ending           the last 1.5 s must move: a still card or poster after the cliffhanger FAILS
  length           93.5 s at most
  voices           voice_check.py (pitch bands, hero apart from everyone, the series voice lock)
Writes check/<film>_open.jpg (first 3 s) and check/<film>_end.jpg (last 3 s): LOOK at both, as a stranger with the
sound off. What only a person can judge is printed as HEAR lines.

Needs: ffmpeg (FFMPEG/FFPROBE), pip install numpy faster-whisper librosa.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import FF, duration, motion, whisper_words  # noqa: E402


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ep, film = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    stem = os.path.splitext(os.path.basename(film))[0]
    tmp = os.path.join(root, "out", "tmp")
    chk = os.path.join(root, "check")
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(chk, exist_ok=True)
    fin_p = os.path.splitext(film)[0] + ".finish.json"
    fin = json.load(open(fin_p, encoding="utf-8")) if os.path.exists(fin_p) else {}
    dur = duration(film)
    wj = os.path.join(tmp, os.path.basename(film) + ".words.json")
    if os.path.exists(wj):
        W = json.load(open(wj))
    else:
        W = whisper_words(film, E["series"], os.path.join(tmp, "retention.wav"))
        json.dump(W, open(wj, "w"), ensure_ascii=False)
    mot = motion(film)
    fps = 5
    fails, warns, lines = [], [], []

    def res(ok, label, msg, warn_only=False):
        tag = "PASS" if ok else ("WARN" if warn_only else "FAIL")
        print(f"{tag}  {label}: {msg}")
        lines.append(f"{tag}  {label}: {msg}")
        if not ok:
            (warns if warn_only else fails).append(label)

    first = W[0][0] if W else 99
    res(first <= 1.0, "first word", f"at {first:.2f} s (want 1.0 s or sooner: the premise is the first sentence)")
    res(bool(fin.get("hook_text")), "hook text",
        f"'{fin.get('hook_text')}'" if fin.get("hook_text") else "nothing to read in the first second: run finish_film.py")
    res(bool(fin.get("captions")), "captions",
        f"{fin.get('captions')} burned in" if fin.get("captions") else "none: most people watch on mute")

    runs = []
    for w in W:
        if runs and w[0] - runs[-1][1] < 0.3:
            runs[-1][1] = w[1]
        else:
            runs.append([w[0], w[1]])
    dead = []
    for i in range(len(runs) - 1):
        a, b = runs[i][1], runs[i + 1][0]
        if b - a >= 1.5:
            m = float(mot[int(a * fps):int(b * fps)].mean()) if int(b * fps) > int(a * fps) else 0
            if b - a >= 2.5 or m < 6:
                dead.append(f"{a:.1f}-{b:.1f} s ({b - a:.1f} s, picture change {m:.1f})")
    res(not dead, "dead air", "none" if not dead else "; ".join(dead) + ": cut the tail or add an action there")
    speech = sum(b - a for a, b in runs)
    share = speech / max(dur, 1)
    if share > 0.85:
        res(False, "speech share", f"{share:.0%} of the film is talk (want 75 % or less: silent reactions and actions)")
    else:
        res(share <= 0.75, "speech share", f"{share:.0%}", warn_only=True)
    pace = len(W) / max(speech, 1)
    res(pace >= 1.9, "pace", f"{pace:.2f} words a second while speaking (under 1.9 sounds read out: "
                             f"shorter lines or finish.speed 1.1-1.15)", warn_only=True)
    still = []
    i = 0
    while i + 6 * fps <= len(mot):
        if mot[i:i + 6 * fps].mean() < 5:
            still.append(f"{i / fps:.0f}-{i / fps + 6:.0f} s")
            i += 6 * fps
        else:
            i += fps
    res(not still, "still picture", "none" if not still else ", ".join(still) + " barely move: a cut, a punch-in or an action",
        warn_only=True)
    tail = float(mot[-int(1.5 * fps):].mean()) if len(mot) > 10 else 0
    res(tail >= 1.5, "ending", f"last 1.5 s picture change {tail:.1f}" + ("" if tail >= 1.5 else
        ": the film ends on a still card or poster; end on the cliffhanger picture (finish_film.py)"))
    res(dur <= 93.5, "length", f"{dur:.1f} s")

    cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_check.py"), ep]
    if "--lock" in sys.argv:
        cmd += ["--lock", sys.argv[sys.argv.index("--lock") + 1]]
    vc = subprocess.run(cmd, capture_output=True, text=True)
    for line in vc.stdout.splitlines():
        if line.startswith(("PASS", "FAIL", "WARN")):
            print("      voice " + line)
            lines.append("voice " + line)
    res(vc.returncode == 0, "voices", "voice_check.py " + ("PASS" if vc.returncode == 0 else "FAIL"))

    op, en = os.path.join(chk, stem + "_open.jpg"), os.path.join(chk, stem + "_end.jpg")
    subprocess.run([FF, "-v", "error", "-y", "-t", "3", "-i", film, "-vf", "fps=4,scale=180:-1,tile=12x1",
                    "-frames:v", "1", op], check=True)
    subprocess.run([FF, "-v", "error", "-y", "-sseof", "-3", "-i", film, "-vf", "fps=4,scale=180:-1,tile=12x1",
                    "-frames:v", "1", en], check=True)
    sheet = os.path.join(chk, stem + "_sheet.jpg")
    rows_n = max(1, -(-int(dur) // 10))
    subprocess.run([FF, "-v", "error", "-y", "-i", film, "-vf", f"fps=1,scale=160:-1,tile=10x{rows_n}",
                    "-frames:v", "1", sheet], check=True)
    with open(os.path.join(chk, stem + "_transcript.txt"), "w", encoding="utf-8") as f:
        for a, b in runs:
            f.write(f"{a:6.1f}-{b:6.1f} s  " + " ".join(w[2] if len(w) > 2 else "" for w in W
                                                       if a - 0.01 <= w[0] < b + 0.01).strip() + "\n")
    open(os.path.join(chk, stem + "_numbers.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"REVIEW give references/review-rubric.md and check/{stem}_sheet.jpg, _open.jpg, _end.jpg, "
          f"_transcript.txt, _numbers.txt to a FRESH agent; save its reply as check/{stem}_review.json")
    print(f"LOOK  {os.path.relpath(op, root)}: with the sound off, is the goal or the danger clear and is something "
          f"happening in second 1?")
    print(f"LOOK  {os.path.relpath(en, root)}: does it end on a face or a threat, not a poster, with a question?")
    print("HEAR  the first 3 s as a stranger; each cut point (music jump?); the speed; every voice against episode 1")
    print("\nRESULT:", f"FAIL ({', '.join(fails)})" if fails else "PASS",
          f"- {len(warns)} warning(s)" if warns else "")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
