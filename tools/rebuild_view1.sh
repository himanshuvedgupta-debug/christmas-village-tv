#!/bin/bash
# Re-render street view 1 (still -> layered composite) and rebuild the combined street.mp4 (v1 + 0.5 s head + v2 + head).
cd "$(dirname "$0")/.."; set -e; V=design/videos
STREET_VIEW=1 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/village_bg.py -- design/look/v1 still 1.0 2>&1 | grep -E "VILLAGE DONE|Traceback" || true
OUT=$V/street1.mp4 python3 tools/composite_street.py 1 | tail -1
ENC="-c:v libx264 -profile:v high -preset slow -b:v 6M -maxrate 9M -bufsize 12M -g 60 -level:v 4.1 -an"
ffmpeg -v error -y -i $V/street1.mp4 -i $V/street2.mp4 -filter_complex \
 "[0]split[a][b];[b]trim=end_frame=15,setpts=PTS-STARTPTS[h1];[1]split[c][d];[d]trim=end_frame=15,setpts=PTS-STARTPTS[h2];[a][h1][c][h2]concat=n=4:v=1:a=0,format=yuv420p[o]" \
 -map "[o]" -r 30 $ENC -movflags +faststart tv-test/assets/street.new.mp4
mv tv-test/assets/street.new.mp4 tv-test/assets/street.mp4
ffmpeg -v error -y -i $V/street1.mp4 -frames:v 1 -q:v 3 tv-test/assets/street1.jpg
ffprobe -v error -show_entries stream=nb_frames -of csv=p=0 tv-test/assets/street.mp4
echo REBUILD DONE
