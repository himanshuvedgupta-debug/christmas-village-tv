"""Street ambience locked to the 36 s video loop: footsteps crunching in snow for every walker while they are on screen
(panned to where they are, louder on the near lanes), the dog's paw patter and a double bark, and a soft winter wind bed.
Timing comes from the same CAST / lane maths the video compositor uses, so sound and picture stay in step.
Run with Blender's Python (numpy): python3.13 tools/audio/make_ambient.py <view> <out.wav>
"""
import json, os, subprocess, sys, wave
import numpy as np

VIEW = int(sys.argv[1]); OUT = sys.argv[2]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.argv = [sys.argv[0], str(VIEW)]
import composite_street as C                      # CAST, LANES, STRIDE, LOOP, W ...

SR = 32000; N = int(C.LOOP * SR)
rng = np.random.default_rng(VIEW)
L = np.zeros(N); R = np.zeros(N)


def width_of(name, kind):
    f = os.path.join(C.VIL, name, kind + '_s', 'f_0001.png')
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width', '-of', 'csv=p=0', f], capture_output=True).stdout
    return int(out.decode().strip() or 200)


def place(sig, t, x, gain):
    """Add a mono sound at time t (wraps round the loop), panned to screen x (equal power)."""
    pan = min(1.0, max(0.0, x / C.W)); gl, gr = np.cos(pan * np.pi / 2) * gain, np.sin(pan * np.pi / 2) * gain
    i = int(t * SR) % N; n = len(sig); a = min(n, N - i)
    L[i:i + a] += sig[:a] * gl; R[i:i + a] += sig[:a] * gr
    if a < n: L[:n - a] += sig[a:] * gl; R[:n - a] += sig[a:] * gr


def bandnoise(n, lo, hi):
    spec = np.fft.rfft(rng.normal(0, 1, n)); f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, n)


def crunch(heavy):                                   # boot in packed snow: soft thud + granular crackle
    n = int(0.16 * SR); t = np.arange(n) / SR
    body = bandnoise(n, 150, 900) * np.exp(-t / 0.03) * (1.4 if heavy else 0.9)
    grains = np.zeros(n); idx = rng.integers(0, int(0.11 * SR), 26); grains[idx] = rng.uniform(0.3, 1, 26)
    crackle = np.convolve(grains, bandnoise(160, 1500, 6000) * np.hanning(160), 'same') * np.exp(-t / 0.06)
    s = body + crackle * 1.8
    return s / np.abs(s).max()


def paw():
    n = int(0.06 * SR); t = np.arange(n) / SR
    s = bandnoise(n, 400, 3000) * np.exp(-t / 0.015); return s / np.abs(s).max()


def bark():
    n = int(0.17 * SR); t = np.arange(n) / SR
    f0 = 520 - 220 * t / t[-1]; ph = 2 * np.pi * np.cumsum(f0) / SR
    s = sum(np.sin(k * ph) * a for k, a in ((1, 1), (2, 0.7), (3, 0.5), (4, 0.25), (5, 0.12)))
    s = s + bandnoise(n, 800, 3500) * 0.6
    s *= np.minimum(1, t / 0.01) * np.exp(-t / 0.07)
    return s / np.abs(s).max()


# ---- walkers: same motion maths as composite_street.main() ----
for name, lane, hw, d, off, stop, where in ([] if os.environ.get('NO_STEPS', '1') == '1' else (C.CAST if VIEW == 1 else C.CAST2)):   # footsteps removed (user: too fake)
    Ln = C.LANES[lane]; ppm = Ln['ppm'] * C.K; hpx = hw * ppm
    dog = name == 'dog'
    ww = width_of(name, 'run' if dog else 'walk')
    span = C.W + 2 * ww; v = 3.4 * ppm if dog else C.STRIDE * hpx
    tA = where * span / v if stop else 1e6
    gain = (0.25 + 0.35 * lane / 2.0) * 0.15         # near lanes are louder; footsteps sit softly under the scene
    step = (16 / 24.0) / 4 if dog else 14 / 24.0     # gallop: 4 paw hits per stride; stroll: a footfall every 14 frames
    p = 0.0; k = 0; barked = False
    while p < C.LOOP:
        moved = v * p if p < tA else (v * tA if p < tA + stop else v * (p - stop))
        if moved >= span: break
        walking = not (tA <= p < tA + stop)
        x = (-ww + moved if d > 0 else C.W - moved) + ww / 2
        if walking and 0 < x < C.W:
            place(paw() if dog else crunch(name in ('grandpa', 'baker', 'postman')), off + p, x, gain * (0.5 if dog else 1.0) * rng.uniform(0.8, 1.1))
            if dog and not barked and abs(x - C.W / 2) < 120:
                place(bark(), off + p, x, 0.5); place(bark(), off + p + 0.28, x, 0.45); barked = True
        p += step if walking else 0.05; k += 1

# ---- snowball fight (view 2): whoosh on release, soft snowy burst on impact, every 2 s per kid ----
if VIEW == 2 and os.environ.get('NO_STEPS', '1') != '1':
    def whoosh():
        n = int(0.45 * SR); t = np.arange(n) / SR; s = bandnoise(n, 900, 4000) * np.sin(np.pi * t / t[-1]) ** 2; return s / np.abs(s).max()
    def poff():
        n = int(0.22 * SR); t = np.arange(n) / SR; s = bandnoise(n, 200, 2500) * np.exp(-t / 0.05); return s / np.abs(s).max()
    kids = [st for st in C.STAND2 if st[0] == 'kid']
    for a, b in ((kids[0], kids[1]), (kids[1], kids[0])):
        tr = ((21 - a[6]) % 48) / 24.0
        for k in range(int(C.LOOP / 2)):
            place(whoosh(), tr + 2 * k, (a[4] + b[4]) / 2, 0.12); place(poff(), tr + 0.5 + 2 * k, b[4], 0.3)

# ---- wind bed: low rumble with slow gusts (seamless: modulation periods divide the loop) ----
t = np.arange(N) / SR
for ch, ph in ((L, 0.0), (R, 1.7)):
    w = bandnoise(N, 60, 700) * 0.08 + bandnoise(N, 700, 2500) * 0.015
    ch += w * (0.6 + 0.4 * np.sin(2 * np.pi * 2 * t / C.LOOP + ph)) * (0.8 + 0.2 * np.sin(2 * np.pi * 5 * t / C.LOOP))

mix = np.stack([L, R], 1); mix /= np.abs(mix).max() / 0.8
with wave.open(OUT, 'w') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUT)
