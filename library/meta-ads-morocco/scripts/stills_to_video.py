#!/usr/bin/env python3
"""
Cheapest video: still images with slow camera movement, caption overlays, and an
optional voice-over. No paid generation. Use it for every first test of an angle;
pay for generated video only after an angle has won.

scenes.json:
[
  {"image": "bg1.jpg", "overlay": "cap1.png", "seconds": 2.5, "motion": "in"},
  {"image": "bg2.jpg", "overlay": "cap2.png", "seconds": 3.0, "motion": "out"},
  {"image": "bg3.jpg", "seconds": 3.0, "motion": "none"}
]
"overlay" is a transparent PNG from text_overlay.py --transparent (same --size).
Captions stay still while the picture moves, so the text is always readable.

  python3 stills_to_video.py --scenes scenes.json --size 9x16 --audio vo.mp3 --out ad.mp4
Needs ffmpeg on PATH. Hard cuts between scenes (faster pacing than cross-fades).
"""
import os
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = os.environ.get("FFMPEG") or "ffmpeg"     # set FFMPEG / FFPROBE when they are not on PATH
FFPROBE = os.environ.get("FFPROBE") or "ffprobe"

SIZES = {"1x1": (1080, 1080), "4x5": (1080, 1350), "9x16": (1080, 1920)}
FPS = 30


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scenes", required=True)
    p.add_argument("--size", choices=SIZES, default="9x16")
    p.add_argument("--audio", help="voice-over or music file")
    p.add_argument("--zoom", type=float, default=1.10, help="how far the slow push goes (1.10 = 10%%)")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    if not shutil.which(FFMPEG):
        sys.exit("error: ffmpeg not found on PATH")
    sp = Path(a.scenes)
    scenes = json.loads(sp.read_text(encoding="utf-8"))
    if not scenes:
        sys.exit("error: scenes.json is empty")
    W, H = SIZES[a.size]
    base = sp.parent
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    filters, labels, idx, total = [], [], 0, 0.0
    for i, sc in enumerate(scenes):
        img = (base / sc["image"]) if not Path(sc["image"]).is_absolute() else Path(sc["image"])
        if not img.exists():
            sys.exit(f"error: scene {i + 1} image not found: {img}")
        secs = float(sc.get("seconds", 3))
        if secs <= 0:
            sys.exit(f"error: scene {i + 1} has no duration")
        total += secs
        frames = max(1, round(secs * FPS))
        motion = sc.get("motion", "in")
        if motion == "in":
            z = f"1+({a.zoom}-1)*on/{frames}"
        elif motion == "out":
            z = f"{a.zoom}-({a.zoom}-1)*on/{frames}"
        elif motion == "none":
            z = "1"
        else:
            sys.exit(f"error: scene {i + 1} motion must be in, out or none")
        cmd += ["-i", str(img)]
        vi = idx; idx += 1
        # upscale 2x before zoompan: avoids the jitter zoompan shows on small sources
        filters.append(
            f"[{vi}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
            f"setsar=1,format=yuv420p[b{i}]")
        if sc.get("overlay"):
            ov = (base / sc["overlay"]) if not Path(sc["overlay"]).is_absolute() else Path(sc["overlay"])
            if not ov.exists():
                sys.exit(f"error: scene {i + 1} overlay not found: {ov}")
            cmd += ["-i", str(ov)]
            oi = idx; idx += 1
            filters.append(f"[{oi}:v]scale={W}:{H}[o{i}];[b{i}][o{i}]overlay=0:0:eof_action=repeat,format=yuv420p[s{i}]")
            labels.append(f"[s{i}]")
        else:
            labels.append(f"[b{i}]")
    filters.append(f"{''.join(labels)}concat=n={len(labels)}:v=1:a=0[v]")
    if a.audio:
        if not Path(a.audio).exists():
            sys.exit(f"error: audio not found: {a.audio}")
        cmd += ["-i", a.audio]
        amap = f"{idx}:a"
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        amap = f"{idx}:a"
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd += ["-filter_complex", ";".join(filters), "-map", "[v]", "-map", amap,
            "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"error: ffmpeg failed:\n{r.stderr[-1500:]}")
    print(f"saved {out}  ({len(scenes)} scenes, {total:.1f}s, {W}x{H})")
    if not a.audio:
        print("  note: silent track added. Add --audio for a voice-over; sound-on placements need it.")


if __name__ == "__main__":
    main()
