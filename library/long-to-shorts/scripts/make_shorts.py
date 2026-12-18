"""Cuts a long video into vertical shorts: cut, optional dead-air trim, face-following 9:16 reframe, burned word
captions, contact sheet. Run with the studio Python (source <studio>/tools/env.sh first).

Usage: python make_shorts.py shorts.json [--out <dir>] [--trim-silence] [--reframe auto|face|fit|center|none]
                             [--captions burn|srt|none] [--lang en] [--names "Acme Studio,Sam"]
                             [--size 1080x1920] [--model small]
--reframe auto: follow the face when one is found in 40%+ of samples, else "fit" (whole frame over a blurred fill:
screens, slides). --captions none when the source already has burned-in subtitles.
shorts.json:
  {"source": "talk.mp4", "shorts": [{"id": "s01", "start": 12.3, "end": 58.0, "title": "Why agents pay"}]}
Times are seconds in the source. Outputs never overwrite: an existing output file stops the run.
Needs: ffmpeg + ffprobe (FFMPEG/FFPROBE or PATH, ffmpeg with libass for burned captions), opencv-python-headless,
faster-whisper (captions; first run downloads the model into HF_HOME), auto-editor (only with --trim-silence).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

FF = os.environ.get("FFMPEG", "ffmpeg")
FP = os.environ.get("FFPROBE", "ffprobe")


def die(msg):
    sys.exit(f"make_shorts: {msg}")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        die(f"{Path(cmd[0]).name} failed: {(r.stderr or r.stdout).strip().splitlines()[-3:]}")
    return r.stdout


def probe(f):
    j = json.loads(run([FP, "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", str(f)]))
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None) or die(f"{f}: no video stream")
    a, b = (int(x) for x in v["r_frame_rate"].split("/"))
    return {"w": v["width"], "h": v["height"], "fps": a / (b or 1), "dur": float(j["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in j["streams"])}


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()[:40] or "short"


def cut(src, start, end, out):
    run([FF, "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{end - start:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out)])


def trim_silence(src, out):
    exe = shutil.which("auto-editor") or die("--trim-silence needs auto-editor (studio venv)")
    run([exe, str(src), "--margin", "0.25sec", "--no-open", "--quiet", "-o", str(out)])


def face_track(src, info, step_s=0.2):
    """Centre x of the main face per sample time; None where no face. OpenCV Haar cascade (offline)."""
    import cv2
    det = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    cap = cv2.VideoCapture(str(src))
    step = max(1, round(info["fps"] * step_s))
    xs, i = [], 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            small = cv2.resize(frame, (640, int(640 * frame.shape[0] / frame.shape[1])))
            g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            faces = det.detectMultiScale(g, scaleFactor=1.1, minNeighbors=6, minSize=(40, 40))
            if len(faces):
                x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
                xs.append((i / info["fps"], (x + w / 2) * frame.shape[1] / 640))
            else:
                xs.append((i / info["fps"], None))
        i += 1
    cap.release()
    return xs


def smooth_path(samples, width, crop_w, deadzone=0.06):
    """Fill gaps, then follow the face slowly: move only when it leaves a dead zone; clamp inside the frame."""
    centre = width / 2
    filled, last = [], None
    for t, x in samples:
        last = x if x is not None else last
        filled.append((t, last if last is not None else centre))
    path, cur = [], None
    for t, x in filled:
        if cur is None:
            cur = x
        elif abs(x - cur) > deadzone * width:
            cur += (x - cur) * 0.25
        half = crop_w / 2
        path.append((t, min(max(cur, half), width - half)))
    return path


def fit_blur(src, out, size):
    """Whole frame scaled to the width, centred, over a blurred copy that fills 9:16 (for screens and slides)."""
    W, H = size
    fc = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:2,eq=brightness=-0.08[bg];"
          f"[0:v]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]")
    run([FF, "-v", "error", "-y", "-i", str(src), "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", str(out)])


def reframe(src, info, out, size, samples=None):
    import cv2
    W, H = size
    crop_w = int(info["h"] * W / H) // 2 * 2
    if crop_w >= info["w"]:
        die("source is not wider than the target: use --reframe none")
    samples = samples if samples is not None else face_track(src, info)
    found = sum(1 for _, x in samples if x is not None) / max(1, len(samples))
    path = smooth_path(samples, info["w"], crop_w)
    cap = cv2.VideoCapture(str(src))
    enc = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", f"{info['fps']:.5f}", "-i", "-", "-i", str(src), "-map", "0:v", "-map", "1:a?",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-c:a", "copy", "-shortest", str(out)], stdin=subprocess.PIPE)
    i, k = 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = i / info["fps"]
        while k + 1 < len(path) and path[k + 1][0] <= t:
            k += 1
        x0 = int(path[k][1] - crop_w / 2) if path else (info["w"] - crop_w) // 2
        enc.stdin.write(cv2.resize(frame[:, x0:x0 + crop_w], (W, H), interpolation=cv2.INTER_AREA).tobytes())
        i += 1
    cap.release()
    enc.stdin.close()
    if enc.wait() != 0:
        die("ffmpeg failed while encoding the reframed video")
    return found


def centre_crop(src, info, out, size):
    W, H = size
    vf = f"crop=ih*{W}/{H}:ih,scale={W}:{H}" if info["w"] / info["h"] > W / H else f"scale={W}:-2,crop={W}:{H}"
    run([FF, "-v", "error", "-y", "-i", str(src), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", "-c:a", "copy", str(out)])


def transcribe(src, lang, model_name, names=""):
    from faster_whisper import WhisperModel
    name = f"{model_name}.en" if lang == "en" and "." not in model_name and model_name in ("tiny", "base", "small", "medium") else model_name
    import numpy as np
    # ffmpeg decodes (16 kHz mono float32): faster-whisper's own PyAV decoder breaks when PyAV updates
    pcm = subprocess.run([FF, "-v", "error", "-i", str(src), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    model = WhisperModel(name, device="cpu", compute_type="int8")
    hint = names.replace(",", ", ") if names else None   # names the model must spell right ("Acme Studio, Sam")
    segs, _ = model.transcribe(np.frombuffer(pcm, dtype=np.float32), word_timestamps=True, language=lang,
                               hotwords=hint, initial_prompt=hint)
    return [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or []) if w.word.strip()]


def chunks(words, max_words=3, max_chars=16, gap=0.35):
    out, cur = [], []
    for i, (s, e, w) in enumerate(words):
        cur.append((s, e, w))
        nxt = words[i + 1][0] if i + 1 < len(words) else None
        text = " ".join(x[2] for x in cur)
        if len(cur) >= max_words or len(text) >= max_chars or w[-1:] in ".,?!" or nxt is None or nxt - e > gap:
            out.append((cur[0][0], max(cur[-1][1], cur[0][0] + 0.3), text))
            cur = []
    return out


def t_ass(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def t_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"


def write_captions(parts, ass, srt, size):
    W, H = size
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            "Style: Cap,Arial,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,%d,2,2,80,80,%d,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n") % (
        W, H, round(H * 0.045), max(4, round(H * 0.0042)), round(H * 0.29))
    ev = [f"Dialogue: 0,{t_ass(s)},{t_ass(e)},Cap,,0,0,0,,{t.upper()}" for s, e, t in parts]
    ass.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")
    srt.write_text("\n".join(f"{i}\n{t_srt(s)} --> {t_srt(e)}\n{t}\n" for i, (s, e, t) in enumerate(parts, 1)), encoding="utf-8")


def burn(src, ass, out):
    # run inside the folder with a plain file name: the subtitles filter cannot take paths with spaces or colons
    tmp = ass.parent / "_captions.ass"
    shutil.copy(ass, tmp)
    run([FF, "-v", "error", "-y", "-i", str(src), "-vf", "subtitles=_captions.ass", "-c:v", "libx264", "-preset",
         "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", str(out)], cwd=str(ass.parent))
    tmp.unlink()


def sheet(src, out, dur):
    n = min(48, max(1, int(dur)))           # about one tile per second, at most 48
    rows = -(-n // 8)
    run([FF, "-v", "error", "-y", "-i", str(src), "-vf", f"fps={n / dur:.4f},scale=180:-2,tile=8x{rows}",
         "-frames:v", "1", str(out)])


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        sys.exit(__doc__)
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    job = Path(a[0]).resolve()
    cfg = json.loads(job.read_text(encoding="utf-8"))
    src = (job.parent / cfg["source"]).resolve()
    if not src.is_file():
        die(f"source not found: {src}")
    out_dir = Path(opt("--out", str(job.parent / "shorts"))).resolve()
    size = tuple(int(x) for x in opt("--size", "1080x1920").split("x"))
    mode, caps, lang = opt("--reframe", "auto"), opt("--captions", "burn"), opt("--lang", None)
    model = opt("--model", "small")
    info = probe(src)
    work = out_dir / "_work"
    work.mkdir(parents=True, exist_ok=True)
    summary = []
    for s in cfg["shorts"]:
        sid, start, end = s["id"], float(s["start"]), float(s["end"])
        if not (0 <= start < end <= info["dur"] + 0.05):
            die(f"{sid}: start/end outside the source (0-{info['dur']:.1f} s)")
        final = out_dir / f"{sid} - {slug(s.get('title', sid))}.mp4"
        if final.exists():
            die(f"{final.name} exists: choose a new --out folder (outputs are never overwritten)")
        step = work / f"{sid}_1cut.mp4"
        cut(src, start, end, step)
        if "--trim-silence" in a:
            nxt = work / f"{sid}_2tight.mp4"
            trim_silence(step, nxt)
            step = nxt
        si = probe(step)
        face, layout = None, "as source"
        if mode != "none" and abs(si["w"] / si["h"] - size[0] / size[1]) > 0.01:
            nxt = work / f"{sid}_3vertical.mp4"
            wider = si["w"] / si["h"] > size[0] / size[1]
            if mode in ("auto", "face") and wider:
                samples = face_track(step, si)
                face = sum(1 for _, x in samples if x is not None) / max(1, len(samples))
                if mode == "face" or face >= 0.4:
                    reframe(step, si, nxt, size, samples)
                    layout = "face crop"
                else:
                    fit_blur(step, nxt, size)
                    layout = "fit (few faces found)"
            elif mode == "fit":
                fit_blur(step, nxt, size)
                layout = "fit"
            else:
                centre_crop(step, si, nxt, size)
                layout = "centre crop"
            step = nxt
        n_words = 0
        if caps != "none":
            words = transcribe(step, lang, model, opt("--names", ""))
            n_words = len(words)
            parts = chunks(words)
            ass, srt = out_dir / f"{sid}.ass", out_dir / f"{sid}.srt"
            write_captions(parts, ass, srt, size)
            if caps == "burn":
                nxt = work / f"{sid}_4captions.mp4"
                burn(step, ass, nxt)
                step = nxt
        shutil.copy(step, final)
        fi = probe(final)
        sheet(final, out_dir / f"{sid}_sheet.png", fi["dur"])
        row = {"id": sid, "file": final.name, "source_span": [start, end], "duration": round(fi["dur"], 2),
               "size": f"{fi['w']}x{fi['h']}", "layout": layout,
               "face_found_share": None if face is None else round(face, 2),
               "caption_words": n_words, "title": s.get("title", "")}
        summary.append(row)
        print(json.dumps(row))
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"{len(summary)} shorts -> {out_dir} (read each *_sheet.png; _work/ holds intermediate files)")


if __name__ == "__main__":
    main()
