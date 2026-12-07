#!/bin/bash
# Unattended build: R2 fixes + R3 (two street views) -> deploy, then R4 (Pip skid/ask sprites) -> deploy.
# Runs independently of the Claude session. Progress: design/overnight.log
cd "$(dirname "$0")/.."
LOG=design/overnight.log
B=/Applications/Blender.app/Contents/MacOS/Blender
step() { echo "$(date '+%H:%M:%S') $*" >> "$LOG"; }
deploy() { for i in 1 2 3; do bash tools/deploy.sh 2>&1 | tail -1 | grep -q launched && { step "DEPLOYED $1"; return 0; }; sleep 5; done; step "DEPLOY FAILED $1"; }

step "start"
step "1/8 villager walk cycles (natural arms, steady prop hand)"
ANIMS=walk tools/blender/villagers.sh anim >> "$LOG" 2>&1

for V in 1 2; do
  D=design/street/anim1; [ $V = 2 ] && D=design/street2/anim
  step "$((V*2))/8 street view $V loop (eye-level camera, 288 frames)"
  rm -rf "$D"; mkdir -p "$D"
  STREET_VIEW=$V $B -b --factory-startup --python tools/blender/village_bg.py -- "$D" anim 0.6667 2>&1 | grep -E "VILLAGE DONE|Traceback" >> "$LOG"
  step "$((V*2+1))/8 composite villagers view $V"
  python3 tools/composite_street.py $V >> "$LOG" 2>&1
done

step "6/8 app data (screen anchors, fallback stills)"
python3 - >> "$LOG" 2>&1 <<'EOF'
import json
for v, d in ((1, 'design/street/anim1'), (2, 'design/street2/anim')):
    A = json.load(open(f'{d}/anchors_v{v}.json'))
    open(f'tv-test/street{v}.js', 'w').write(f'/* Main Street view {v}: screen positions projected from the Blender camera. */\nwindow.STREET{v} = ' + json.dumps(A) + ';\n')
    print('anchors', v, A.get('panel'))
EOF
for V in 1 2; do ffmpeg -loglevel error -y -i tv-test/assets/street$V.mp4 -frames:v 1 -vf scale=1920:1080 -q:v 3 tv-test/assets/street$V.jpg; done
deploy "R2+R3 (two street views, realistic villagers)"

step "7/8 Pip R4 moves: skid stop + ask gesture"
for A in skid ask; do
  rm -rf design/pip-anim/$A
  PIP_ANIM=$A $B -b assets-src/rigs/snow/Snow/snow_v4.2.blend --python tools/blender/pip_snow.py -- design/pip-anim 32 x pose,face,ears,skin,outfit,props 2>&1 | grep -E 'RENDERED|Traceback' >> "$LOG"
  N=$(ls design/pip-anim/$A/f_*.png | wc -l | tr -d ' '); ROWS=$(( (N + 7) / 8 ))
  ffmpeg -v error -y -framerate 24 -pattern_type glob -i "design/pip-anim/$A/f_*.png" \
    -vf "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(alpha(X,Y),110),0,alpha(X,Y))',scale=204:306:flags=lanczos,tile=8x${ROWS}" \
    -frames:v 1 tv-test/assets/pip-$A.png && step "sheet $A ($N frames)"
done
step "8/8 deploy R4"
deploy "R4 (Pip entrance, skid stop, ask gesture)"
step "ALL DONE"
