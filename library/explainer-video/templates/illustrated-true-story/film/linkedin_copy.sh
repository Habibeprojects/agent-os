#!/bin/zsh
# Makes a ~3 MB 720p upload copy for LinkedIn (bigger uploads dropped through the browser tool).
# Usage: zsh linkedin_copy.sh "../out/<film>.mp4" "../out/<film>-linkedin.mp4"   Needs: ffmpeg.
set -e
[ -f "$(dirname "$0")/../../tools/env.sh" ] && source "$(dirname "$0")/../../tools/env.sh"
FF="${FFMPEG:-ffmpeg}"
in="$1"; out="$2"; tmp="$(mktemp -d)"
cd "$tmp"
"$FF" -v error -y -i "$in" -vf "scale=720:-2,hqdn3d=1.5:1.5:3:3" -c:v libx264 -preset slow -b:v 360k -pass 1 -an -f null /dev/null
"$FF" -v error -y -i "$in" -vf "scale=720:-2,hqdn3d=1.5:1.5:3:3" -c:v libx264 -preset slow -b:v 360k -pass 2 -c:a aac -b:a 64k -movflags +faststart "$out"
ls -lh "$out"
