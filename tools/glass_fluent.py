"""Hybrid glass for the widgets: Microsoft Fluent *Acrylic* body + Apple *Liquid Glass* rim, baked from the exact street
pixels behind each widget (the street camera is locked, so this is pixel-true and costs the TV nothing).

Fluent Acrylic (the body)
  1. heavy background blur
  2. luminosity layer: pull every pixel's brightness toward a target while keeping its hue -> calm, legible over any lights
  3. colour tint at low opacity (night navy)
  4. 2 % monochrome noise (Acrylic's tactile grain, also kills banding)
  5. 1 px inner stroke (Fluent "card stroke")
Apple Liquid Glass (the rim)
  6. a thick-glass lens band: near the edge the background is sampled from further out and less blurred, so the street
     bends round the rim like light through a curved glass edge
  7. chromatic dispersion in that band (R and B refract by slightly different amounts)
  8. specular rim: bright where the edge faces the key light (top-left), a faint counter-rim bottom-right, inner glow
Run with Blender's Python (numpy):  python3.13 tools/glass_fluent.py <view> <name> <x> <y> <w> <h> <radius>
"""
import subprocess, sys, os
import numpy as np

V, NAME = sys.argv[1], sys.argv[2]; X, Y, W, H, R = map(int, sys.argv[3:8])
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get('SRC') or os.path.join(ROOT, 'design/look/v%s/village_still.png' % V)
OUT = os.environ.get('OUT') or os.path.join(ROOT, 'tv-test/assets/glass_v%s_%s.png' % (V, NAME))
M = 48; CW, CH = W + 2 * M, H + 2 * M


def grab(sigma):
    vf = 'crop=%d:%d:%d:%d' % (CW, CH, X - M, Y - M) + (',gblur=sigma=%g' % sigma if sigma else '') + ',format=rgb24'
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', vf, '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(CH, CW, 3).astype(np.float32) / 255.0


sharp, soft, frost = grab(3), grab(9), grab(26)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)

# ---- signed distance to the rounded rect (negative inside), outward normal ----
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
qx = np.abs(xx - W / 2) - (W / 2 - R); qy = np.abs(yy - H / 2) - (H / 2 - R)
sdf = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - R
gy, gx = np.gradient(sdf); gn = np.hypot(gx, gy) + 1e-6; nx, ny = gx / gn, gy / gn
d = -sdf                                                     # depth inside the glass, px

def sample(img, ox, oy):                                     # bilinear sample of the margin crop at (x+ox, y+oy)
    sx = np.clip(xx + M + ox - 0.5, 0, CW - 1.001); sy = np.clip(yy + M + oy - 0.5, 0, CH - 1.001)
    x0, y0 = sx.astype(int), sy.astype(int); fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
    a, b, c, e = img[y0, x0], img[y0, x0 + 1], img[y0 + 1, x0], img[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + e * fx) * fy

# ---- 1-5  body: PURE glassmorphism (clear frosted glass, white veil, no tint/grain) or Fluent Acrylic ----
PURE = os.environ.get('PURE') == '1'
body = lin(sample(frost, 0, 0))
if PURE:
    body = body * 0.92 + lin(np.array([1.0, 1.0, 1.0], np.float32)) * 0.075        # thin white veil over the frosted street
else:
    lum = (body @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    TARGET, LUMOP = 0.115, 0.6
    body = body * ((lum * (1 - LUMOP) + TARGET * LUMOP) / (lum + 1e-4))
    tint = lin(np.array([0.11, 0.13, 0.34], np.float32)); body = body * (1 - 0.22) + tint * 0.22
# ---- 6-7  Liquid Glass lens rim with dispersion ----
BAND, PULL = 22.0, 36.0
k = np.clip(1 - d / BAND, 0, 1) ** 2                         # 1 at the edge, 0 deeper than BAND
rim = np.stack([lin(sample(soft, nx * PULL * k * 1.08, ny * PULL * k * 1.08))[..., 0],
                lin(sample(soft, nx * PULL * k, ny * PULL * k))[..., 1],
                lin(sample(soft, nx * PULL * k * 0.92, ny * PULL * k * 0.92))[..., 2]], -1)
rim = rim * 1.45 + 0.02                                     # glass edge gathers light
w = (k ** 0.8)[..., None]
glass = body * (1 - w) + rim * w
# ---- 8  specular + inner glow (in linear light) ----
L = np.array([-0.62, -0.78]); facing = np.clip(-(nx * L[0] + ny * L[1]), 0, 1)
spec = np.exp(-np.maximum(d, 0) / 1.3) * (0.08 + 0.85 * facing ** 2.2) + np.exp(-np.maximum(d, 0) / 1.6) * 0.18 * np.clip(nx * L[0] + ny * L[1], 0, 1) ** 2
inner = np.exp(-np.maximum(d, 0) / 10.0) * 0.035
glass = glass + (spec + inner)[..., None] * np.array([1.0, 0.97, 0.93], np.float32)
out = srgb(np.clip(glass, 0, 1))
if not PURE: out = out + (np.random.default_rng(7).normal(0, 0.011, (H, W, 1)))   # 4  acrylic grain
# ---- 9  ice: feathery frost crystals growing in from the rim, thicker in the corners ----
fr = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(ROOT, 'design/icon/frost.png'), '-vf', 'scale=w=max(iw\\,%d):h=max(ih\\,%d),crop=%d:%d:%d:%d,format=gray' % (W + 300, H + 300, W, H, (int(X) * 3) % 300, (int(Y) * 7) % 300), '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
fr = np.frombuffer(fr, np.uint8).reshape(H, W).astype(np.float32) / 255.0
corner = np.exp(-np.minimum(np.hypot(xx, yy), np.hypot(W - xx, H - yy)) / 30.0)          # top-left and bottom-right corners
reach = np.exp(-np.maximum(d, 0) / 4.5) * 0.5 + corner * 0.85
ice = np.clip((fr - 0.6) / 0.3, 0, 1) * np.clip(reach, 0, 1) ** 1.5 * 0.45
out = out + ice[..., None] * np.array([0.92, 0.97, 1.0], np.float32)
stroke = np.exp(-((d - 1.0) ** 2) / 0.5) * (0.22 if PURE else 0.10)                     # 5  Fluent 1 px inner stroke
out = np.clip(out + stroke[..., None], 0, 1)
alpha = np.clip(0.5 - sdf, 0, 1)                                    # anti-aliased rounded corners
rgba = np.concatenate([out, alpha[..., None]], -1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (W, H), '-i', '-', OUT],
               input=(rgba * 255 + 0.5).astype(np.uint8).tobytes(), check=True)
print(OUT)
