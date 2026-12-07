#!/usr/bin/env python3
"""Side streets 3/4: the graded street still (every shop baked in, like views 1/2) + the anchors the app needs.
Run: python3 tools/build_side_streets.py <view> <render_dir>
  render_dir from:  STREET_VIEW=<v> Blender -b --factory-startup --python tools/blender/village_bg.py -- <render_dir> still
Writes tv-test/assets/street<v>.jpg, tv-test/street<v>.js and design/look/v<v>/{village_still.png, anchors_v<v>.json}."""
import json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADE = ("split[ga][gb];[gb]curves=all='0/0 0.6/0 1/1',gblur=sigma=16[gg];[ga][gg]blend=all_mode=screen:all_opacity=0.85,"   # = composite_street.py GRADE
         "colorbalance=rs=0.02:gs=-0.03:bs=0.09:rm=-0.01:bm=0.03:rh=-0.02:gh=0.0:bh=0.03,curves=all='0/0.03 0.25/0.24 0.8/0.84 1/1',eq=saturation=1.32:contrast=1.06")
V, R = int(sys.argv[1]), sys.argv[2]
still, anchors = os.path.join(R, 'village_still.png'), json.load(open(os.path.join(R, 'anchors_v%d.json' % V)))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', still, '-vf', GRADE, '-q:v', '3', os.path.join(ROOT, 'tv-test/assets/street%d.jpg' % V)], check=True)
look = os.path.join(ROOT, 'design/look/v%d' % V); os.makedirs(look, exist_ok=True)
shutil.copy(still, os.path.join(look, 'village_still.png')); json.dump(anchors, open(os.path.join(look, 'anchors_v%d.json' % V), 'w'), indent=1)
open(os.path.join(ROOT, 'tv-test/street%d.js' % V), 'w').write(f'/* Side street {V}: screen positions projected from the Blender camera (tools/build_side_streets.py). */\nwindow.STREET{V} = ' + json.dumps(anchors) + ';\n')
print('SIDE STREET', V)
