"""Match each 420px cell of tv-test/assets/splash.jpg to its source frame in design/icon/anim2 (run with Blender's python: needs numpy)."""
import subprocess, numpy as np, sys, json
def raw(args, w, h):
    b = subprocess.run(['ffmpeg', '-v', 'error'] + args + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, h, w, 3).astype(np.float32)
sheet = raw(['-i', '../../tv-test/assets/splash.jpg'], 2520, 2520)[0]
cells = [sheet[(k // 6) * 420:(k // 6) * 420 + 420, (k % 6) * 420:(k % 6) * 420 + 420] for k in range(36)]
frames = raw(['-i', 'anim2/%03d.png', '-vf', 'format=rgb24,scale=420:420'], 420, 420)
m = (slice(60, 360), slice(60, 360))
out = []
for k, c in enumerate(cells):
    e = [float(np.mean((f[m] - c[m]) ** 2)) for f in frames]
    i = int(np.argmin(e)); out.append(i + 1); print(k, i + 1, round(e[i], 1), round(sorted(e)[1], 1))
json.dump(out, open('splash_map.json', 'w'))
