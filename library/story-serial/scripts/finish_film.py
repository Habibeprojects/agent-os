"""Stage 9b: turn the assembled film into the one people finish watching.

Run:  python3 finish_film.py <episode.json> <out/epN_vK.mp4> [--out out/epN_vK_final.mp4] [--speed 1.1] [--dry]

What it does, from measurements, never by hand:
  1. Cuts dead tails. Each clip keeps its speech plus `finish.hold` (0.6 s). Past that, it keeps only picture that
     moves (an action, a reaction, lightning), up to `finish.max_action_tail` (1.6 s). The rest is cut on the clip's
     own last frames, so no shot jumps.
  2. Removes the end card. The film ends on the cliffhanger picture with `card.question` in a box over the last 1.5 s
     and `card.next` under it. Nothing after the moment: a poster is where viewers swipe.
  3. Plays everything at `finish.speed` (default 1.1), picture and voice together: lips stay in sync, pitch stays.
  4. Burns in captions: the script's own lines (never the transcript), timed to the spoken words, a colour per
     speaker (cast.<id>.caption_color, "#RRGGBB").
  5. Puts `hook_text` (episode.json) on screen for the first 3 s: the goal or the danger, readable on mute.
Arabic is drawn with Encoding -1 (right-to-left) and pre-formed lam-alef letters (libass draws لا as a box otherwise).
Writes the film, <film>.ass and <film>.finish.json (cuts, speed, captions). Never overwrites a file.
Then run retention_check.py on the new film, and LOOK at its strip.

Needs: ffmpeg with libass (FFMPEG/FFPROBE), pip install numpy faster-whisper librosa.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import FF, clip_windows, duration, lig, motion, phrases, speech_segments, ts, whisper_words  # noqa: E402

PALETTE = ["#7AF0B4", "#FF645A", "#FFCC40", "#D2B0FF", "#7FD3FF", "#FFA0C8"]


def ass_colour(hexs):
    h = hexs.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    ep, film = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    root = os.path.dirname(ep)
    E = json.load(open(ep, encoding="utf-8"))
    ED = json.load(open(os.path.join(root, "edit.json"), encoding="utf-8"))
    F = E.get("finish", {})
    speed = float(arg("--speed", F.get("speed", 1.1)))
    hold = float(F.get("hold", 0.6))
    max_tail = float(F.get("max_action_tail", 1.6))
    hook = E.get("hook_text")
    card = E.get("card", {})
    question = card.get("question") or (card.get("cta", "").split("؟")[0] + "؟" if "؟" in card.get("cta", "") else "")
    nxt = card.get("next", "")
    if not hook or not question:
        sys.exit("episode.json needs hook_text (first 3 s, on mute) and card.question (the last 1.5 s): "
                 "see references/retention.md")
    out = os.path.abspath(arg("--out", os.path.splitext(film)[0] + "_final.mp4"))
    if os.path.exists(out) and "--dry" not in sys.argv:
        sys.exit(f"{out} exists: pick a new name (--out), never overwrite a version")
    stem = os.path.splitext(os.path.basename(out))[0]
    tmp = os.path.join(root, "out", "tmp")
    os.makedirs(tmp, exist_ok=True)

    n = len(ED["clips"])
    win, card_len, _ = clip_windows(root, n)
    wj = os.path.join(tmp, os.path.basename(film) + ".words.json")
    if os.path.exists(wj):
        words = json.load(open(wj))
    else:
        words = whisper_words(film, E["series"], os.path.join(tmp, "finish.wav"))
        json.dump(words, open(wj, "w"), ensure_ascii=False)
    mot = motion(film)
    fps = 5
    busy = max(8.0, 1.5 * float(sorted(mot)[len(mot) // 2]))
    lines = {c["n"]: [r for r in c["timeline"] if r.get("line")] for c in E["clips"]}
    colours = {cid: ass_colour(c.get("caption_color") or PALETTE[i % len(PALETTE)])
               for i, (cid, c) in enumerate(E["cast"].items())}

    cuts, events, report = [], [], []
    for k, (c, (t0, t1)) in enumerate(zip(ED["clips"], win)):
        cn = c.get("_n", k + 1)
        W = [w for w in words if t0 - 0.35 <= (w[0] + w[1]) / 2 < t1]
        vf = c.get("voice_file")
        if vf and os.path.exists(os.path.join(root, vf)):
            sg = speech_segments(os.path.join(root, vf))
            s_end = t0 + float(c.get("voice_delay", 0)) + sg[-1][1] if sg else t0
        else:
            s_end = W[-1][1] if W else t0
        last = k == n - 1
        h = max(hold, 1.5) if last else hold
        keep_to = s_end + h
        tail_moves = [i / fps for i in range(int(keep_to * fps), int(t1 * fps)) if i < len(mot) and mot[i] > busy]
        if tail_moves:
            keep_to = min(max(keep_to, tail_moves[-1] + 0.4), s_end + max(h, max_tail), t1)
        if t1 - keep_to > 0.3:
            cuts.append((round(keep_to, 2), round(t1, 2)))
            report.append(f"clip {cn}: cut {t1 - keep_to:.2f} s of tail (speech ends {s_end - t0:.2f} s into the clip)")
        rows = lines.get(cn, [])
        chunks = [(r["who"], p, len(p.split())) for r in rows for p in phrases(r["line"])]
        N, M, acc = sum(x[2] for x in chunks) or 1, len(W), 0
        for who, p, kw in chunks:
            if M:
                i0 = min(round(acc * M / N), M - 1)
                i1 = max(min(round((acc + kw) * M / N) - 1, M - 1), i0)
                a, b = W[i0][0], W[i1][1]
            else:
                a, b = t0 + (s_end - t0) * acc / N, t0 + (s_end - t0) * (acc + kw) / N
            events.append([a, b, who, p])
            acc += kw
    film_end = win[-1][1]
    if card_len:
        report.append(f"end card: removed {card_len:.1f} s")

    def mp(x):
        return (x - sum(min(b, x) - a for a, b in cuts if x > a)) / speed

    for i in range(len(events) - 1):
        nx = events[i + 1][0]
        events[i][1] = min(max(events[i][1] + 0.25, events[i][0] + 0.8), nx - 0.02)
    out_len = mp(film_end)

    hdr = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n[V4+ Styles]\n"
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
           "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
           "MarginR, MarginV, Encoding\n")
    font = F.get("font", "Geeza Pro" if sys.platform == "darwin" else "Noto Sans Arabic")
    st = [f"Style: S_{cid},{font},74,{col},&H000000FF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,2,110,110,470,-1"
          for cid, col in colours.items()]
    st += [f"Style: Hook,{font},78,&H00FFFFFF,&H000000FF,&H28000000,&H00000000,1,0,0,0,100,100,0,0,3,22,0,8,80,80,190,-1",
           f"Style: Q,{font},80,&H00FFFFFF,&H000000FF,&H30000000,&H00000000,1,0,0,0,100,100,0,0,3,24,0,5,80,80,0,-1",
           f"Style: N,{font},58,&H0040CCFF,&H000000FF,&H30000000,&H00000000,1,0,0,0,100,100,0,0,3,18,0,5,80,80,0,-1"]
    ev = ["\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
          f"Dialogue: 1,{ts(0)},{ts(3.0)},Hook,,0,0,0,,{{\\fad(0,200)}}{lig(hook)}"]
    ev += [f"Dialogue: 0,{ts(mp(a))},{ts(min(mp(b), out_len))},S_{w},,0,0,0,,{lig(p)}" for a, b, w, p in events]
    ev.append(f"Dialogue: 2,{ts(out_len - 1.5)},{ts(out_len)},Q,,0,0,0,,{{\\pos(540,700)\\fad(150,0)}}{lig(question)}")
    if nxt:
        ev.append(f"Dialogue: 2,{ts(out_len - 1.5)},{ts(out_len)},N,,0,0,0,,{{\\pos(540,830)\\fad(150,0)}}{lig(nxt)}")
    ass = os.path.join(os.path.dirname(out), stem + ".ass")
    for line in report:
        print("CUT  ", line)
    print(f"INFO  {duration(film):.1f} s -> {out_len:.1f} s at {speed}x, {len(events)} captions")
    if "--dry" in sys.argv:
        return
    open(ass, "w", encoding="utf-8").write(hdr + "\n".join(st) + "\n".join(ev) + "\n")
    keep, prev = [], 0.0
    for a, b in cuts:
        keep.append((prev, a))
        prev = b
    keep.append((prev, film_end))
    fc = []
    for i, (a, b) in enumerate(keep):
        fc.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,"
                  f"afade=t=out:st={max(b - a - 0.04, 0):.3f}:d=0.04[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[v][a]")
    fc.append(f"[v]setpts=PTS/{speed},fps=30,subtitles={os.path.basename(ass)},format=yuv420p[vo]")
    fc.append(f"[a]atempo={speed}[ao]")
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", film, "-filter_complex", ";".join(fc),
                    "-map", "[vo]", "-map", "[ao]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", out], check=True, cwd=os.path.dirname(out))
    json.dump({"source": os.path.relpath(film, root), "speed": speed, "cuts": cuts, "card_removed": card_len,
               "hook_text": hook, "question": question, "captions": len(events), "out_seconds": round(out_len, 2)},
              open(os.path.splitext(out)[0] + ".finish.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"DONE  {os.path.relpath(out, root)}: now run retention_check.py on it and look at its strip")


if __name__ == "__main__":
    main()
