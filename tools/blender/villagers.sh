#!/bin/bash
# Render the Main Street villager line-up: Snow-rig variants (proportions, skin, hair, knitwear colours).
cd "$(dirname "$0")/../.."
B=/Applications/Blender.app/Contents/MacOS/Blender
RIG=assets-src/rigs/snow/Snow/snow_v4.2.blend
declare -a NAMES=(grandpa baker kid singer postman granny)
declare -a VARS=(
'{"ears":false,"props":false,"hat":"flatcap","scarf":false,"moustache":true,"belly":1.15,"coat":[0.3,0.2,0.12],"prop":"cane","scale":0.95,"head":1.28,"leg":0.72,"neck":[1,1,1],"skin":[0.86,0.62,0.48],"hair":[0.85,0.85,0.83],"rosy":0.4,"freckles":0.1,"green":[0.32,0.03,0.05],"red":[0.05,0.22,0.1],"cream":[0.85,0.8,0.68]}'
'{"ears":false,"props":false,"hat":"toque","scarf":false,"belly":1.3,"coat":[0.92,0.9,0.85],"prop":"pie","scale":0.84,"head":1.32,"leg":0.68,"neck":[1,1.1,1],"skin":[0.95,0.72,0.6],"hair":[0.55,0.18,0.04],"rosy":0.5,"freckles":0.35,"green":[0.6,0.25,0.35],"red":[0.85,0.8,0.7],"cream":[0.95,0.9,0.8]}'
'{"ears":false,"props":false,"hat":"bobble","scarf":true,"prop":"candycane","scale":0.6,"head":1.5,"leg":0.72,"neck":[1,1,1],"skin":[0.7,0.48,0.34],"hair":[0.05,0.03,0.02],"rosy":0.3,"freckles":0.0,"green":[0.75,0.52,0.04],"red":[0.08,0.25,0.65],"cream":[0.95,0.95,0.92]}'
'{"ears":false,"props":false,"hat":"earmuffs","scarf":true,"coat":[0.04,0.32,0.34],"prop":"book","scale":0.86,"head":1.2,"leg":0.95,"neck":[0.9,1.3,0.9],"skin":[0.5,0.32,0.22],"hair":[0.02,0.015,0.01],"rosy":0.2,"freckles":0.0,"green":[0.6,0.04,0.06],"red":[0.75,0.05,0.07],"cream":[0.95,0.88,0.72]}'
'{"ears":false,"props":false,"hat":"peaked","scarf":false,"coat":[0.05,0.08,0.26],"prop":"satchel","scale":0.9,"head":1.18,"leg":0.85,"neck":[1,1.15,1],"skin":[0.8,0.58,0.44],"hair":[0.22,0.12,0.06],"rosy":0.35,"freckles":0.15,"green":[0.06,0.1,0.32],"red":[0.6,0.05,0.04],"cream":[0.8,0.74,0.6]}'
'{"ears":false,"props":false,"hat":"bobble","scarf":false,"coat":[0.4,0.26,0.55],"prop":"basket","belly":1.1,"scale":0.74,"head":1.32,"leg":0.66,"neck":[1,1,1],"skin":[0.93,0.76,0.68],"hair":[0.82,0.82,0.85],"rosy":0.45,"freckles":0.05,"green":[0.5,0.32,0.62],"red":[0.6,0.12,0.4],"cream":[0.92,0.9,0.86]}'
)
for i in "${!NAMES[@]}"; do
  n=${NAMES[$i]}
  [ -n "$ONLY" ] && [[ " $ONLY " != *" $n "* ]] && continue
  if [ "$1" = "anim" ]; then
    for a in ${ANIMS:-walk wave}; do
      VILLAGER="${VARS[$i]}" PIP_ANIM=$a PIP_RES=0.4 $B -b "$RIG" --python tools/blender/pip_snow.py -- design/villagers/$n 20 x pose,face,skin,outfit,props 2>&1 | grep -E "RENDERED|Error|Traceback" | tail -2
    done
  else
    VILLAGER="${VARS[$i]}" PIP_RES=0.5 $B -b "$RIG" --python tools/blender/pip_snow.py -- design/villagers/$n 48 front 2>&1 | grep -E "RENDERED|Error|Traceback" | tail -2
  fi
done
