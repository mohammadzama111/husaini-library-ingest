#!/bin/sh
# QC for a rendered video: 1080x1920, <=180s, has audio, loudness reading. Usage: render_check.sh video.mp4
set -e
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,duration -of csv=p=0 "$1"
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$1" | grep -q . || { echo "NO AUDIO"; exit 1; }
ffmpeg -hide_banner -i "$1" -af ebur128=peak=true -f null - 2>&1 | grep -E 'I:|Peak:' | tail -2
