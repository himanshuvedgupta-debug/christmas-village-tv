#!/bin/bash
# Full Mixamo re-render: Aeris moves + sprite sheets, then villager walk and sing.
cd "$(dirname "$0")/.."; export MIXAMO=1
B=/Applications/Blender.app/Contents/MacOS/Blender
for A in run skid idle wave ask; do
  rm -rf design/pip-anim/$A
  PIP_ANIM=$A $B -b assets-src/rigs/snow/Snow/snow_v4.2.blend --python tools/blender/pip_snow.py -- design/pip-anim 32 x pose,face,ears,skin,outfit,props 2>&1 | grep -E 'RENDERED|Traceback|Error:'
  N=$(ls design/pip-anim/$A/f_*.png | wc -l | tr -d ' '); ROWS=$(( (N + 7) / 8 ))
  ffmpeg -v error -y -framerate 24 -pattern_type glob -i "design/pip-anim/$A/f_*.png" \
    -vf "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(alpha(X,Y),110)+lt(r(X,Y)+g(X,Y)+b(X,Y),40)*lt(alpha(X,Y),250),0,alpha(X,Y))',scale=204:306:flags=lanczos,tile=8x${ROWS}" \
    -frames:v 1 tv-test/assets/pip-$A.png && echo "SHEET $A $N $(date +%T)"
done
ONLY="grandpa baker kid singer postman granny" ANIMS=walk bash tools/blender/villagers.sh anim; echo "WALK DONE $(date +%T)"
ONLY="grandpa singer granny postman" ANIMS=sing bash tools/blender/villagers.sh anim; echo "SING DONE $(date +%T)"
echo ALL RENDERED
