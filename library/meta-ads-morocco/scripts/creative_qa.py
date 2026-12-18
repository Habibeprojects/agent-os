#!/usr/bin/env python3
"""
Technical QA for ad images and videos before the Critic looks at them.

Checks what a machine can check: size, aspect ratio, resolution, file weight,
text inside safe zones and contrast (from text_overlay's sidecar .json), video
length, frame rate, audio, a black first frame, and a slow audio start. For
videos it also saves frames at 0.5s, 1.5s, 3.0s and the last frame so the Critic
can LOOK at the hook and the end card.

It cannot judge whether the ad is good, whether hands or faces look wrong, or
whether the product matches the real one. That is the Critic's job, with eyes.

  python3 creative_qa.py ad_4x5.png ad_9x16.mp4 --frames-dir 04_creatives/frames --json
Exit code 0 = no failure, 2 = at least one file failed. Video checks need ffmpeg/ffprobe.
"""
import os
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = os.environ.get("FFMPEG") or "ffmpeg"     # set FFMPEG / FFPROBE when they are not on PATH
FFPROBE = os.environ.get("FFPROBE") or "ffprobe"

RATIOS = {"1:1": 1.0, "4:5": 0.8, "9:16": 0.5625, "1.91:1": 1.91, "16:9": 1.7778}
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}
VID_EXT = {".mp4", ".mov", ".m4v", ".webm"}


def _use_skill_venv():
    """Pillow may live in the skill's own .venv (install.sh makes it): run again with that Python."""
    venv = Path(__file__).resolve().parent.parent / ".venv"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if py.exists() and Path(sys.prefix).resolve() != venv.resolve():
        import subprocess
        sys.exit(subprocess.call([str(py), *sys.argv]))


def ratio_name(w, h):
    r = w / h
    for name, val in RATIOS.items():
        if abs(r - val) / val < 0.015:
            return name
    return None


def check_common(path, w, h, out):
    rn = ratio_name(w, h)
    out["dimensions"] = [w, h]
    out["aspect"] = rn
    if rn is None:
        out["fail"].append(f"aspect ratio {w}x{h} is not 1:1, 4:5, 9:16, 16:9 or 1.91:1")
    elif rn in ("16:9", "1.91:1"):
        out["warn"].append(f"{rn} is landscape: it gets little space on phones. Prefer 4:5 or 9:16.")
    if min(w, h) < 600:
        out["fail"].append(f"resolution {w}x{h} is too low")
    elif w < 1080:
        out["warn"].append(f"width {w}px is under 1080; export at 1080 wide")


def check_image(path):
    out = {"file": str(path), "type": "image", "fail": [], "warn": []}
    try:
        from PIL import Image
    except ImportError:
        out["fail"].append("Pillow not installed (python3 -m pip install pillow, or run install.sh)")
        return out
    try:
        with Image.open(path) as im:
            w, h = im.size
    except Exception as e:
        out["fail"].append(f"cannot open image: {e}")
        return out
    check_common(path, w, h, out)
    mb = path.stat().st_size / 1e6
    out["size_mb"] = round(mb, 2)
    if mb > 30:
        out["fail"].append(f"file is {mb:.1f} MB (limit 30 MB)")
    side = Path(str(path) + ".json")
    if side.exists():
        rep = json.loads(side.read_text(encoding="utf-8"))
        out["text_engine"] = rep.get("engine")
        for e in rep.get("elements", []):
            if not e.get("inside_safe_area", True):
                out["fail"].append(f"text '{e['role']}' is outside the safe area for {rep.get('placement')}")
            cr = e.get("contrast_ratio")
            if cr is not None and cr < 3.0:
                out["fail"].append(f"text '{e['role']}' contrast {cr}:1 is unreadable")
            elif cr is not None and cr < 4.5:
                out["warn"].append(f"text '{e['role']}' contrast {cr}:1 is weak (aim for 4.5:1)")
    else:
        out["warn"].append("no text_overlay sidecar: if this image contains text, it was not drawn by "
                           "text_overlay.py. The Critic must read every word for garbled letters.")
    return out


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def check_video(path, frames_dir):
    out = {"file": str(path), "type": "video", "fail": [], "warn": []}
    if not shutil.which(FFPROBE) or not shutil.which(FFMPEG):
        out["fail"].append("ffmpeg/ffprobe not found; cannot check video")
        return out
    pr = run([FFPROBE, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)])
    if pr.returncode != 0:
        out["fail"].append(f"ffprobe cannot read file: {pr.stderr.strip()[:200]}")
        return out
    info = json.loads(pr.stdout)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        out["fail"].append("no video stream")
        return out
    w, h = int(v["width"]), int(v["height"])
    rot = str(v.get("tags", {}).get("rotate", "0"))
    for sd in v.get("side_data_list", []):
        rot = str(sd.get("rotation", rot))
    if rot.lstrip("-") in ("90", "270"):
        w, h = h, w
    check_common(path, w, h, out)
    dur = float(info["format"].get("duration", 0))
    out["duration_s"] = round(dur, 2)
    num, den = (v.get("avg_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = float(num) / float(den) if float(den) else 0
    out["fps"] = round(fps, 2)
    out["codec"] = v.get("codec_name")
    out["size_mb"] = round(path.stat().st_size / 1e6, 2)
    if dur < 1:
        out["fail"].append("video shorter than 1 second")
    if dur > 90:
        out["warn"].append(f"{dur:.0f}s is long for a cold test; most test videos should be 10-40s")
    if fps and fps < 23:
        out["warn"].append(f"{fps:.0f} fps looks choppy; export at 30")
    if v.get("codec_name") not in ("h264", "hevc"):
        out["warn"].append(f"codec {v.get('codec_name')}: export H.264 MP4 for safe upload")
    if out["size_mb"] > 4000:
        out["fail"].append("file over 4 GB")
    if not a:
        out["warn"].append("no audio track: many placements play with sound; add voice or music")
    else:
        sd = run([FFMPEG, "-hide_banner", "-t", "6", "-i", str(path), "-af",
                  "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"])
        m = re.search(r"silence_start: 0(?:\.0+)?\b.*?silence_end: ([\d.]+)", sd.stderr, re.S)
        if m:
            onset = float(m.group(1))
            out["audio_onset_s"] = round(onset, 2)
            if onset >= min(dur, 6) - 0.25:
                out["warn"].append("audio track is silent: add a voice-over or music")
            elif onset > 1.0:
                out["warn"].append(f"sound starts at {onset:.1f}s; the hook should be heard in the first second")
        else:
            out["audio_onset_s"] = 0.0
    if frames_dir:
        fd = Path(frames_dir)
        fd.mkdir(parents=True, exist_ok=True)
        saved = []
        stamps = [("0.0s", 0.0), ("0.5s", 0.5), ("1.5s", 1.5), ("3.0s", 3.0), ("end", max(dur - 0.3, 0))]
        for label, t in stamps:
            if t > dur:
                continue
            dst = fd / f"{path.stem}_{label}.jpg"
            r = run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(path),
                     "-frames:v", "1", "-q:v", "3", str(dst)])
            if r.returncode == 0 and dst.exists():
                saved.append(str(dst))
        out["frames"] = saved
        first = fd / f"{path.stem}_0.0s.jpg"
        if first.exists():
            try:
                from PIL import Image, ImageStat
                lum = ImageStat.Stat(Image.open(first).convert("L")).mean[0]
                out["first_frame_brightness"] = round(lum, 1)
                if lum < 16:
                    out["fail"].append("first frame is black: the feed thumbnail and first instant show nothing")
            except ImportError:
                pass
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--frames-dir", help="where to save hook/end frames from videos")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        import PIL  # noqa: F401
    except ImportError:
        _use_skill_venv()
    results = []
    for f in a.files:
        path = Path(f)
        if not path.exists():
            results.append({"file": f, "fail": ["file not found"], "warn": []}); continue
        ext = path.suffix.lower()
        if ext in IMG_EXT:
            results.append(check_image(path))
        elif ext in VID_EXT:
            results.append(check_video(path, a.frames_dir))
        else:
            results.append({"file": f, "fail": [f"unsupported type {ext}"], "warn": []})
    for r in results:
        r["status"] = "FAIL" if r["fail"] else ("WARN" if r["warn"] else "PASS")
    failed = any(r["fail"] for r in results)
    if a.json:
        print(json.dumps({"status": "FAIL" if failed else "PASS", "files": results}, indent=2, ensure_ascii=False))
    else:
        for r in results:
            print(f"[{r['status']}] {r['file']}  {r.get('dimensions', '')} {r.get('aspect') or ''} "
                  f"{str(r.get('duration_s', '')) + 's' if 'duration_s' in r else ''}")
            for x in r["fail"]:
                print(f"    FAIL: {x}")
            for x in r["warn"]:
                print(f"    warn: {x}")
            if r.get("frames"):
                print(f"    frames for the Critic: {len(r['frames'])} saved")
    sys.exit(2 if failed else 0)


if __name__ == "__main__":
    main()
