#!/usr/bin/env bash
# Renders a seekable page to a looping GIF, then checks the encoded GIF itself.
# Usage: bash make_gif.sh <page.html> <output.gif> [fps=12] [cover_time_s]
#   ffmpeg: $FFMPEG or ffmpeg on PATH. Playwright/browser: see render_frames.mjs.
# Writes next to the page in out/: frames/, palette.png, gif_first.png, gif_sheet.png, and cover.png beside the GIF.
set -euo pipefail
if [ $# -lt 2 ]; then echo "usage: bash make_gif.sh <page.html> <output.gif> [fps] [cover_time_s]"; exit 2; fi
here="$(cd "$(dirname "$0")" && pwd)"
page="$1"; gif="$2"; fps="${3:-12}"; cover_t="${4:-}"
FF="${FFMPEG:-ffmpeg}"
command -v "$FF" >/dev/null 2>&1 || { echo "ffmpeg not found: set FFMPEG=/path/to/ffmpeg"; exit 2; }
out="$(cd "$(dirname "$page")" && pwd)/out"

node "$here/render_frames.mjs" "$page" frames "$fps" --out "$out"
n=$(ls "$out/frames" | grep -c '^f-.*\.png$')
[ "$n" -gt 0 ] || { echo "FAIL no frames rendered"; exit 1; }

"$FF" -v error -y -framerate "$fps" -i "$out/frames/f-%05d.png" \
  -vf "palettegen=max_colors=192:stats_mode=diff" "$out/palette.png"
"$FF" -v error -y -framerate "$fps" -i "$out/frames/f-%05d.png" -i "$out/palette.png" \
  -lavfi "paletteuse=dither=sierra2_4a:diff_mode=rectangle" -loop 0 "$gif"

# cover: the given time, else 1 s before the end (the full state, before a loop-out fade)
if [ -n "$cover_t" ]; then idx=$(awk -v t="$cover_t" -v f="$fps" -v n="$n" 'BEGIN{i=int(t*f+0.5); if(i>n-1)i=n-1; print i}')
else idx=$(( n - 1 - fps )); [ "$idx" -ge 0 ] || idx=$(( n - 1 )); fi
cp "$out/frames/$(printf 'f-%05d.png' "$idx")" "$(dirname "$gif")/cover.png"

# done means watched: look at the GIF file, not the page
"$FF" -v error -y -i "$gif" -frames:v 1 "$out/gif_first.png"
"$FF" -v error -y -i "$gif" -vf "fps=2,scale=270:-1,tile=6x5" -frames:v 1 "$out/gif_sheet.png"

bytes=$(wc -c < "$gif" | tr -d ' ')
mb=$(awk -v b="$bytes" 'BEGIN{printf "%.1f", b/1048576}')
echo "GIF: $gif  ${mb} MB  ${n} frames  ${fps} fps  cover=frame $idx"
echo "Read: $out/gif_first.png (thumbnail) and $out/gif_sheet.png (2 fps sheet of the encoded GIF)"
if [ "$bytes" -ge 9437184 ]; then echo "WARN over 9 MB: the browser upload tool refuses 10 MB; lower fps or max_colors"; fi
