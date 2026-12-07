"""Make every Aeris sprite sheet the same body scale with the same sole line (he must never change size between moves)."""
import subprocess, sys
from collections import deque
import numpy as np
SRC, DST = 'design/pip-sheets-mixamo-raw', 'tv-test/assets'; CW, CH, SOLE = 204, 306, 293
JOBS = {'idle': (230, 97), 'wave': (230, 97), 'ask': (230, 97), 'run': (222, 93), 'skid': (222, 97)}     # target median height, body-centre x in source
def load(f, vf='format=rgba'):
    w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(','))
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True).stdout, np.uint8).reshape(h, w, 4).copy()
def clean(c):                                                  # drop shadow-catcher specks: keep the big connected body (and pieces near it)
    m = c[..., 3] > 100; lab = np.zeros(m.shape, int); best = (0, 0); n = 0; sizes = {}
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]: continue
        n += 1; q = deque([(y0, x0)]); lab[y0, x0] = n; k = 0
        while q:
            y, x = q.popleft(); k += 1
            for yy in range(max(0, y - 2), min(m.shape[0], y + 3)):
                for xx in range(max(0, x - 2), min(m.shape[1], x + 3)):
                    if m[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; q.append((yy, xx))
        sizes[n] = k
    if not sizes: return c
    big = max(sizes, key=sizes.get); c[(lab != big) & (lab > 0)] = 0; c[(c[..., 3] <= 100)] = 0; return c
for name, (th, ax) in JOBS.items():
    f = f'{SRC}/pip-{name}.png'; a = load(f); R, C = a.shape[0] // CH, a.shape[1] // CW; cells = []; H = []; B = []
    for r in range(R):
        for c_ in range(C):
            c = clean(a[r * CH:(r + 1) * CH, c_ * CW:(c_ + 1) * CW].copy()); cells.append(c); ys = np.where((c[..., 3] > 128).any(1))[0]
            if len(ys): H.append(ys[-1] - ys[0] + 1); B.append(ys[-1])
    s = th / float(np.median(H)); mb = float(np.median(B)); nw, nh = int(round(CW * s)), int(round(CH * s)); out = np.zeros_like(a)
    for i, c in enumerate(cells):
        if not c[..., 3].any(): continue
        p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{CW}x{CH}', '-i', '-', '-vf', f'scale={nw}:{nh}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], input=c.tobytes(), capture_output=True).stdout
        z = np.frombuffer(p, np.uint8).reshape(nh, nw, 4); dx = int(round(97 - ax * s)); dy = int(round(SOLE - mb * s))
        x0, y0 = max(0, dx), max(0, dy); x1, y1 = min(CW, dx + nw), min(CH, dy + nh); r, c_ = divmod(i, C)
        out[r * CH + y0:r * CH + y1, c_ * CW + x0:c_ * CW + x1] = z[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{a.shape[1]}x{a.shape[0]}', '-i', '-', f'{DST}/pip-{name}.png'], input=out.tobytes(), check=True); print(name, 'scale', round(s, 3), 'frames', len(H), flush=True)
