"""Lossy PNG quantiser for the TV sprite sheets (pngquant-like, numpy only; run with tools/tts-venv/bin/python).
RGBA -> 256-colour palette with full alpha (PLTE + tRNS), k-means in premultiplied RGBA, light 4x4 ordered dither.
Usage: png_quant.py in.png out.png [colours]   (reads/writes raw RGBA through ffmpeg; prints PSNR of the visible pixels)
"""
import subprocess, sys, zlib, struct
import numpy as np

def read_rgba(path):
    wh = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path]).decode().strip().split(',')
    w, h = int(wh[0]), int(wh[1])
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'])
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4)

def nearest(px, pal, chunk=200000):
    out = np.empty(len(px), np.int32); p2 = (pal * pal).sum(1)
    for i in range(0, len(px), chunk):
        x = px[i:i + chunk]
        d = p2[None, :] - 2 * x @ pal.T
        out[i:i + chunk] = d.argmin(1)
    return out

def quantise(img, n=256, iters=12, seed=1):
    h, w, _ = img.shape
    f = img.reshape(-1, 4).astype(np.float32)
    a = f[:, 3:4] / 255.0
    pm = np.concatenate([f[:, :3] * a, f[:, 3:4]], 1)                 # premultiplied: colour under low alpha matters less
    vis = pm[f[:, 3] > 0]
    rng = np.random.default_rng(seed)
    samp = vis[rng.choice(len(vis), min(len(vis), 300000), replace=False)] if len(vis) else pm[:1]
    pal = samp[rng.choice(len(samp), n - 1, replace=False)] if len(samp) >= n - 1 else samp
    for _ in range(iters):                                              # k-means on a sample
        lab = nearest(samp, pal)
        for k in range(len(pal)):
            m = lab == k
            if m.any(): pal[k] = samp[m].mean(0)
            else: pal[k] = samp[rng.integers(len(samp))]
    pal = np.vstack([np.zeros((1, 4), np.float32), pal])                # entry 0 = fully transparent
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16 - 0.5
    noise = np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w].reshape(-1, 1) * 3.0   # ~±1.5 levels: breaks banding, invisible
    q = pm.copy(); q[:, :3] += noise * (q[:, 3:4] > 0)
    idx = nearest(q, pal)
    idx[f[:, 3] == 0] = 0
    # un-premultiply the palette for PLTE/tRNS
    pa = np.clip(np.round(pal[:, 3]), 0, 255)
    rgb = np.where(pa[:, None] > 0, pal[:, :3] * 255.0 / np.maximum(pa[:, None], 1), 0)
    rgb = np.clip(np.round(rgb), 0, 255)
    return idx.reshape(h, w).astype(np.uint8), rgb.astype(np.uint8), pa.astype(np.uint8)

def write_png(path, idx, rgb, alpha):
    h, w = idx.shape
    # sort palette so opaque entries come last and tRNS can be truncated
    order = np.argsort(alpha, kind='stable'); inv = np.empty_like(order); inv[order] = np.arange(len(order))
    idx = inv[idx].astype(np.uint8); rgb = rgb[order]; alpha = alpha[order]
    nt = int(np.nonzero(alpha < 255)[0].max() + 1) if (alpha < 255).any() else 0
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    raw = b''.join(b'\x00' + idx[y].tobytes() for y in range(h))
    data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0)) + chunk(b'PLTE', rgb.tobytes())
    if nt: data += chunk(b'tRNS', alpha[:nt].tobytes())
    data += chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    open(path, 'wb').write(data)
    return idx, rgb, alpha

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 256
    img = read_rgba(src)
    idx, rgb, a = write_png(dst, *quantise(img, n))
    out = np.concatenate([rgb[idx], a[idx][..., None]], 2).astype(np.float32)
    ref = img.astype(np.float32)
    vis = ref[..., 3] > 0
    # error on what the screen shows: premultiplied over black
    e = (out[..., :3] * out[..., 3:] / 255 - ref[..., :3] * ref[..., 3:] / 255)[vis]
    psnr = 10 * np.log10(255 ** 2 / max(1e-9, (e ** 2).mean()))
    print('%s psnr %.1f dB' % (dst, psnr))
