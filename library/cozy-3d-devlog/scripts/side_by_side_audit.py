"""Generate side-by-side Original vs Ours comparison contact sheets for visual 3D QA audits.

Run:  python3 side_by_side_audit.py <left_video.mp4> <right_video_or_snap_dir> <out_dir> [--times 0.8,3.2,6.4,...]
When the second argument is an MP4, extracts matching frames at each timestamp.
When the second argument is a HyperFrames snapshot folder (frame-00-at-0.8s.png ...), matches those PNGs directly.
Writes tiled 4x2 comparison sheets (sheet_a.jpg, sheet_b.jpg ...) inside <out_dir>.

Needs: python3 (stdlib only) + ffmpeg on PATH (or FFMPEG set).
"""
import argparse
import glob
import math
import os
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")
DEFAULT_TIMES = "0.8,3.2,6.4,10,11.8,16.8,19.6,22.4,24,28.8,32.2,34.4,37.8,40.5"


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("left", help="Reference video path (MP4)")
    ap.add_argument("right", help="Rendered MP4 or HyperFrames snapshot directory")
    ap.add_argument("out_dir", help="Output folder for paired frames and tiled sheets")
    ap.add_argument("--times", default=DEFAULT_TIMES, help="Comma-separated timestamps in seconds")
    ap.add_argument("--left-label", default="ORIG", help="Label prefix for left panel")
    ap.add_argument("--right-label", default="OURS", help="Label prefix for right panel")
    args = ap.parse_args()

    times = [x.strip() for x in args.times.split(",") if x.strip()]
    os.makedirs(args.out_dir, exist_ok=True)
    is_dir = os.path.isdir(args.right)

    pairs = []
    for i, t in enumerate(times):
        idx = f"{i:02d}"
        out_pair = os.path.join(args.out_dir, f"pair_{idx}.jpg")
        if is_dir:
            hits = sorted(glob.glob(os.path.join(args.right, f"frame-{idx}-*.png")))
            if not hits:
                sys.exit(f"Missing snapshot frame-{idx}-*.png in {args.right}")
            in_right = ["-i", hits[0]]
        else:
            in_right = ["-ss", t, "-i", args.right]

        fc = (
            f"[0:v]scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2,"
            f"drawtext=text={args.left_label}_{t}s:x=10:y=10:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.7[a];"
            f"[1:v]scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2,"
            f"drawtext=text={args.right_label}_{t}s:x=10:y=10:fontsize=20:fontcolor=lime:box=1:boxcolor=black@0.7[b];"
            "[a][b]hstack=inputs=2"
        )
        subprocess.run([FF, "-v", "error", "-y", "-ss", t, "-i", args.left] + in_right
                       + ["-filter_complex", fc, "-frames:v", "1", out_pair], check=True)
        pairs.append(out_pair)

    per_sheet = 8
    n_sheets = int(math.ceil(len(pairs) / per_sheet))
    pattern = os.path.join(args.out_dir, "pair_%02d.jpg")
    for s in range(n_sheets):
        lo, hi = s * per_sheet, min(len(pairs) - 1, (s + 1) * per_sheet - 1)
        out_sheet = os.path.join(args.out_dir, f"sheet_{chr(97 + s)}.jpg")
        subprocess.run([FF, "-v", "error", "-y", "-i", pattern,
                        "-vf", f"select=between(n\\,{lo}\\,{hi}),tile=4x2", "-frames:v", "1", out_sheet], check=True)
        print(f"Wrote {out_sheet} (pairs {lo}..{hi})")


if __name__ == "__main__":
    main()
