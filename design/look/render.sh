cd "$(dirname "$0")/../.."
for V in 1 2; do STREET_VIEW=$V /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/village_bg.py -- design/look/v$V still 1.0 2>&1 | grep -E "Traceback|VILLAGE DONE" -A3; done > design/look/render.log; echo END >> design/look/render.log
