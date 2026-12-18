"""Put the takes of a picture side by side, numbered, so one can be chosen with a single look.

Run:  python3 compare_takes.py <out.jpg> <image> <image> [<image> ...]
For the two variants of a portrait, a keyframe or a cover art before one is saved as cast/<id>.jpeg,
keys/kNN.jpeg or covers/start.jpeg. Four pictures a row, each 406 px wide; the number drawn on a tile is its place in
the command (1, 2, 3 ...), and the list printed under the command says which file that is. Up to 12 pictures.

Needs: ffmpeg on PATH (or FFMPEG set). Stdlib only.
"""
import os
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")
W, H = 406, 720


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    out, files = sys.argv[1], sys.argv[2:]
    if len(files) > 12:
        sys.exit("12 pictures at most: more than that cannot be judged in one sheet")
    for f in files:
        if not os.path.exists(f):
            sys.exit(f"no such picture: {f}")
    cmd, parts, layout = [FF, "-v", "error", "-y"], [], []
    for i, f in enumerate(files):
        cmd += ["-i", f]
        # the number is drawn as boxes of light on a dark tag, with no font: fonts are missing on many machines
        tag = f"drawbox=x=0:y=0:w=64:h=40:color=black@0.7:t=fill"
        dots = "".join(f",drawbox=x={8 + 9 * (k % 6)}:y={10 + 12 * (k // 6)}:w=6:h=8:color=white:t=fill"
                       for k in range(i + 1))
        # fit inside a box 2 px smaller than the tile: a one-pixel rounding then never makes pad fail
        parts.append(f"[{i}:v]scale={W - 2}:{H - 2}:force_original_aspect_ratio=decrease,"
                     f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,"
                     f"format=yuv420p,setsar=1,{tag}{dots}[t{i}]")  # one pixel format: xstack refuses a mix
        layout.append(f"{(i % 4) * W}_{(i // 4) * H}")
    graph = ";".join(parts) + ";" + "".join(f"[t{i}]" for i in range(len(files))) + \
        f"xstack=inputs={len(files)}:layout={'|'.join(layout)}:fill=black"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    r = subprocess.run(cmd + ["-filter_complex", graph, "-frames:v", "1", "-q:v", "3", out], capture_output=True, text=True)
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        sys.exit("ffmpeg could not write the sheet: " + (r.stderr.strip().splitlines() or ["no message"])[-1])
    print(f"{out}: {len(files)} pictures, left to right then down; the white marks on each tile count its number")
    for i, f in enumerate(files, 1):
        print(f"  {i}  {f}")


if __name__ == "__main__":
    main()
