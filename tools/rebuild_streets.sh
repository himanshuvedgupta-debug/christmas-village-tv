#!/bin/bash
# Composite all four streets (fresh sprites, snow, feet), join into the single street.mp4 (v1 + 0.5 s head + v2 + head + v3 + head + v4 + head), refresh stills, deploy.
cd "$(dirname "$0")/.."; set -e; V=design/videos
rm -rf design/villagers/*/*_s design/villagers/*/*_s_o* design/villagers/snow_*.png
for v in 1 2 3 4; do OUT=$V/street$v.mp4 python3 tools/composite_street.py $v | tail -1; done
ENC="-c:v libx264 -profile:v high -level:v 4.1 -preset slow -tune film -crf 30 -maxrate 8M -bufsize 12M -g 60 -force_key_frames 36.5,73,109.5 -an"   # store build (Dec 2026): CRF 30 ~31 MB for four sides (CRF 26 was ~46 MB) (two sides were ~25 MB; -b:v 6M was 53 MB)
H=""; for i in 0 1 2 3; do H="$H[$i]split[a$i][b$i];[b$i]trim=end_frame=15,setpts=PTS-STARTPTS[h$i];"; done
ffmpeg -v error -y -i $V/street1.mp4 -i $V/street2.mp4 -i $V/street3.mp4 -i $V/street4.mp4 -filter_complex \
 "${H}[a0][h0][a1][h1][a2][h2][a3][h3]concat=n=8:v=1:a=0,format=yuv420p[o]" \
 -map "[o]" -r 30 $ENC -movflags +faststart tv-test/assets/street.new.mp4
mv tv-test/assets/street.new.mp4 tv-test/assets/street.mp4
for v in 1 2 3 4; do ffmpeg -v error -y -i $V/street$v.mp4 -frames:v 1 -q:v 3 tv-test/assets/street$v.jpg; done
python3 - <<'P'
import json
for v in (1, 2):
    A = json.load(open(f'design/look/v{v}/anchors_v{v}.json'))
    open(f'tv-test/street{v}.js', 'w').write(f'/* Main Street view {v}: screen positions projected from the Blender camera. */\nwindow.STREET{v} = ' + json.dumps(A) + ';\n')
P
echo STREETS BUILT
nc -z -G 3 192.168.0.100 26101 && bash tools/deploy.sh 2>&1 | tail -1
