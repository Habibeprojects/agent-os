#!/bin/zsh
# Renders index.html to ../out/<name>.mp4 (1080x1920, 30 fps) with the narration.
# Usage (terminal panel; Chromium can't start in Claude's sandbox):
#   zsh make.sh "<name>.mp4"                     voice = ../assets/voice/narration.mp3
#   VOICE=../assets/voice/take_b.mp3 zsh make.sh "<name>.mp4"
# Needs: ffmpeg (FFMPEG from the studio's tools/env.sh, or ffmpeg on PATH), node, python3.
set -e
cd "$(dirname "$0")"
[ -f ../../tools/env.sh ] && source ../../tools/env.sh
FF="${FFMPEG:-ffmpeg}"
out="${1:-film.mp4}"
node render.mjs frames 30
voice="${VOICE:-../assets/voice/narration.mp3}"
# Length from the frames. Never -shortest: with apad it cut a 53.7 s narration at 43.7 s (28 Nov 2026).
D=$(python3 -c "import glob; print(round(len(glob.glob('out/frames/f-*.png'))/30, 3))")
mkdir -p ../out
if [ -f "$voice" ]; then
  "$FF" -v error -y -framerate 30 -i out/frames/f-%05d.png -i "$voice" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 \
    -pix_fmt yuv420p -c:a aac -b:a 160k -af "apad=whole_dur=$D" -t "$D" -movflags +faststart "../out/$out"
else
  "$FF" -v error -y -framerate 30 -i out/frames/f-%05d.png -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart "../out/$out"
fi
ls -lh "../out/$out"
