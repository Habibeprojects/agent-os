"""Six large frames of a kept take, cropped to the upper part of the picture: faces and mouths at a size you can judge.

Run:  python3 face_sheet.py <episode.json> <clip number> [--take b] [--crop 0.12:0.50]
Reads clips/c<NN>_<take>.mp4 next to the episode file (check_clip.py put it there) and writes
check/c<NN>_<take>_faces.jpg. The strip from check_clip.py shows the whole shot at 2 frames a second, small; this
sheet is for a people cast, where a drifting face, shiny skin or a moving mouth on the wrong person only show large.
--crop top:height as fractions of the picture height (default 0.12:0.50, the head zone of a mid shot).
LOOK for: each face still the portrait's face at the end of the shot, matte skin, only the speaker's mouth open.

Needs: ffmpeg + ffprobe on PATH (or FFMPEG / FFPROBE set). Stdlib only.
"""
import os
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")
FP = os.environ.get("FFPROBE", "ffprobe")
AT = (0.03, 0.2, 0.4, 0.6, 0.8, 0.97)


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in ("--take", "--crop")]
    if len(args) < 2:
        sys.exit(__doc__)
    root = os.path.dirname(os.path.abspath(args[0]))
    take, crop = opt("--take", "a"), opt("--crop", "0.12:0.50")
    try:
        top, height = (float(x) for x in crop.split(":"))
        assert 0 <= top < 1 and 0 < height <= 1 - top
    except (ValueError, AssertionError):
        sys.exit("--crop wants top:height as fractions of the picture height, e.g. 0.12:0.50")
    name = f"c{int(args[1]):02d}_{take}"
    src = os.path.join(root, "clips", name + ".mp4")
    if not os.path.exists(src):
        sys.exit(f"{os.path.relpath(src, root)} is missing: run check_clip.py on that take first")
    dur = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout.strip() or 0)
    if dur <= 0:
        sys.exit(f"cannot read the length of {src}")
    cmd, parts = [FF, "-v", "error", "-y"], []
    for i, frac in enumerate(AT):
        cmd += ["-ss", f"{dur * frac:.2f}", "-i", src]
        parts.append(f"[{i}:v]crop=iw:ih*{height}:0:ih*{top},scale=450:-2,format=yuv420p,setsar=1[t{i}]")
    graph = ";".join(parts) + ";" + "".join(f"[t{i}]" for i in range(6)) + \
        "xstack=inputs=6:layout=0_0|w0_0|w0+w1_0|0_h0|w0_h0|w0+w1_h0"
    os.makedirs(os.path.join(root, "check"), exist_ok=True)
    out = os.path.join(root, "check", name + "_faces.jpg")
    r = subprocess.run(cmd + ["-filter_complex", graph, "-frames:v", "1", "-q:v", "4", out], capture_output=True, text=True)
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        sys.exit("ffmpeg could not write the sheet: " + (r.stderr.strip().splitlines() or ["no message"])[-1])
    print(f"{os.path.relpath(out, root)}: frames at " + ", ".join(f"{dur * f:.1f}" for f in AT) + f" s of {dur:.2f} s")
    print("LOOK  each face is still the portrait's face in the last frame; skin matte; only the speaker's mouth is open")


if __name__ == "__main__":
    main()
