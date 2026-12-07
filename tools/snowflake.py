"""Ice-crystal snowflake decorations (six-fold dendrites with side branches, soft glow, faint blue ice tint) as RGBA PNGs.
python3.13 tools/snowflake.py <out.png> <size> <seed>"""
import subprocess, sys, math
import numpy as np
OUT, S, SEED = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SS = S * 4          # 4x supersampled
rng = np.random.default_rng(SEED); img = np.zeros((SS, SS), np.float32); c = SS / 2
yy, xx = np.mgrid[0:SS, 0:SS].astype(np.float32)
def seg(x0, y0, x1, y1, w):
    global img
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
    dist = np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy))
    img = np.maximum(img, np.clip(1 - (dist - w) / 2.5, 0, 1))
R = SS * 0.46; branches = [(rng.uniform(0.3, 0.42), rng.uniform(0.22, 0.32)), (rng.uniform(0.55, 0.66), rng.uniform(0.16, 0.24)), (rng.uniform(0.78, 0.86), rng.uniform(0.09, 0.14))]
for k in range(6):
    a = math.pi / 3 * k - math.pi / 2; ux, uy = math.cos(a), math.sin(a)
    seg(c, c, c + ux * R, c + uy * R, SS * 0.014)
    for pos, ln in branches:
        bx, by = c + ux * R * pos, c + uy * R * pos
        for s_ in (-1, 1):
            b = a + s_ * math.pi / 3; seg(bx, by, bx + math.cos(b) * R * ln, by + math.sin(b) * R * ln, SS * 0.01)
for r_ in (SS * 0.06,):                                     # hexagonal centre plate
    for k in range(6):
        a0, a1 = math.pi / 3 * k, math.pi / 3 * (k + 1)
        seg(c + r_ * math.cos(a0), c + r_ * math.sin(a0), c + r_ * math.cos(a1), c + r_ * math.sin(a1), SS * 0.008)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'grayf32le', '-s', '%dx%d' % (SS, SS), '-i', '-', '-vf', 'scale=%d:%d:flags=area' % (S, S), '-f', 'rawvideo', '-pix_fmt', 'grayf32le', '-'],
                     input=img.tobytes(), capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32).reshape(S, S).copy()
glow = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'grayf32le', '-s', '%dx%d' % (S, S), '-i', '-', '-vf', 'gblur=sigma=%g' % (S / 22), '-f', 'rawvideo', '-pix_fmt', 'grayf32le', '-'],
                      input=a.tobytes(), capture_output=True, check=True).stdout
g = np.frombuffer(glow, np.float32).reshape(S, S)
alpha = np.clip(a * 0.92 + g * 0.6, 0, 1)
rgb = np.stack([0.88 + 0.12 * a, 0.95 + 0.05 * a, np.ones_like(a)], -1)            # white core, ice-blue glow
rgba = np.concatenate([rgb, alpha[..., None]], -1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (S, S), '-i', '-', OUT], input=(rgba * 255 + 0.5).astype(np.uint8).tobytes(), check=True)
print(OUT)
