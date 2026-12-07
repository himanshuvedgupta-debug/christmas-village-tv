"""Cut the near scenery (app houses, lamps, snowmen...) out of the graded street as an overlay, from the depth render, so Santa can fly BEHIND it.
python3.13 tools/santa_occ.py <view> [still.png]   -> tv-test/assets/occ_v<view>.png (1920x550, drawn at y=130); prints candidate rooftop landings"""
import subprocess, sys, re
import numpy as np
V = sys.argv[1]; STILL = sys.argv[2] if len(sys.argv) > 2 else f'design/look/v{V}/village_still.png'; Y0, H, NEAR = 130, 550, 45.0
GRADE = re.search(r'GRADE = \((.*?)\)\n', open('tools/composite_street.py').read(), re.S).group(1); GRADE = eval('(' + GRADE + ')')
d = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'design/depth/v{V}/depth.png', '-f', 'rawvideo', '-pix_fmt', 'gray16le', '-'], capture_output=True).stdout, np.uint16).reshape(1080, 1920).astype(np.float32) / 65535 * 60
rgb = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', STILL, '-filter_complex', f'[0]format=gbrp,{GRADE},format=rgb24', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout, np.uint8).reshape(1080, 1920, 3)
a = np.clip((NEAR + 0.15 - d) / 0.3, 0, 1); a = (a * 255).astype(np.uint8)[Y0:Y0 + H]
rgba = np.dstack([rgb[Y0:Y0 + H], a])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'1920x{H}', '-i', '-', '-vf', 'format=rgba', '-compression_level', '9', f'tv-test/assets/occ_v{V}.png'], input=rgba.tobytes(), check=True)
