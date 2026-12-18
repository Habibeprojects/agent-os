"""Make the small 720p copy of a finished film: the file a person watches and hears on a phone before posting.

Run:  python3 make_preview.py <film.mp4>
Writes <film>_720p.mp4 beside it (720x1280) and prints its size. An existing preview is kept:
a new film version gets a new name, so its preview does too.
Needs: ffmpeg on PATH (or FFMPEG set).
"""
import os
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    film = os.path.abspath(sys.argv[1])
    if not os.path.exists(film):
        sys.exit(f"{film} does not exist")
    out = os.path.splitext(film)[0] + "_720p.mp4"
    if os.path.exists(out):
        sys.exit(f"{out} exists already ({os.path.getsize(out) / 1e6:.1f} MB)")
    subprocess.run([FF, "-v", "error", "-i", film, "-vf", "scale=720:-2", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "29", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "112k", "-movflags", "+faststart", out],
                   check=True)
    print(f"{out}: {os.path.getsize(out) / 1e6:.1f} MB. Send it to the user: a person hears it before it is posted.")


if __name__ == "__main__":
    main()
