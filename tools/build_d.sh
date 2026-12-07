#!/bin/bash
# Part A build: full-HD street stills -> layered videos (twinkle, 3-layer snow, villagers) -> app data -> deploy
cd "$(dirname "$0")/.."; LOG=design/build_d.log; step() { echo "$(date '+%H:%M:%S') $*" >> "$LOG"; }
B=/Applications/Blender.app/Contents/MacOS/Blender
step start
until grep -q DONE design/villagers/d.log; do sleep 15; done; step "villagers ready"
[ -n "$SKIP_STILLS" ] || for V in 1 2; do STREET_VIEW=$V $B -b --factory-startup --python tools/blender/village_bg.py -- design/look/v$V still 1.0 2>&1 | grep -E "VILLAGE DONE|Traceback" >> "$LOG"; done
for V in 1 2; do python3 tools/composite_street.py $V 2>&1 | tail -1 >> "$LOG"; done
python3 - >> "$LOG" 2>&1 <<'PY'
import json
for v in (1, 2):
    A = json.load(open(f'design/look/v{v}/anchors_v{v}.json'))
    open(f'tv-test/street{v}.js', 'w').write(f'/* Main Street view {v}: screen positions projected from the Blender camera. */\nwindow.STREET{v} = ' + json.dumps(A) + ';\n')
    print('anchors', v, A['pip'])
PY
for V in 1 2; do ffmpeg -loglevel error -y -i tv-test/assets/street$V.mp4 -frames:v 1 -q:v 3 tv-test/assets/street$V.jpg; done
step "built"; echo END >> "$LOG"
for i in 1 2 3; do bash tools/deploy.sh 2>&1 | tail -1 | grep -q launched && { step "DEPLOYED"; break; }; sleep 5; done
echo FIN >> "$LOG"
