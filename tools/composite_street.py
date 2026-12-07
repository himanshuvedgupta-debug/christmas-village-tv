#!/usr/bin/env python3
"""Composite the villager sprites onto the Main Street background loop -> tv-test/assets/street1.mp4

Background: design/street/anim1/f_0001..0288.png (12 s seamless loop, fixed camera), repeated to make a 36 s loop.
Villagers: design/villagers/<name>/{walk,wave}/f_*.png (transparent Cycles sprites, side-on walk, front-facing wave).
Lanes (ground line + pixels per metre at three depths) come from design/street/anim1/anchors_v1.json.
Every walker covers exactly one screen-width per 36 s (minus a stop to wave), so the loop is seamless.
"""
import shutil, json, os, random, struct, subprocess, sys, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIEW = int(sys.argv[1]) if len(sys.argv) > 1 else 1
BG = os.path.join(ROOT, 'design/look/v%d' % VIEW)            # one sharp full-HD still per view; everything that moves is layered on top
VIL = os.path.join(ROOT, 'design/villagers')
OUT = os.environ.get('OUT') or os.path.join(ROOT, 'tv-test/assets/street%d.mp4' % VIEW)
W, H, LOOP, FPS = 1920, 1080, 36.0, 30          # full HD, 30 fps (divides the TV's 60 Hz evenly: no judder)
SPRITE_FPS = 24                                  # character cycles were animated at 24 fps
# film look: bloom on every light (highlights blurred and screened back), teal shadows / warm highlights, soft blacks
# Whoville grade: bloom on every light, blue-violet shadows (never black), warm highlights, rich reds/greens, bright snow
GRADE = ("split[ga][gb];[gb]curves=all='0/0 0.6/0 1/1',gblur=sigma=16[gg];[ga][gg]blend=all_mode=screen:all_opacity=0.85,"
         "colorbalance=rs=0.02:gs=-0.03:bs=0.09:rm=-0.01:bm=0.03:rh=-0.02:gh=0.0:bh=0.03,curves=all='0/0.03 0.25/0.24 0.8/0.84 1/1',eq=saturation=1.32:contrast=1.06")
K = 1.0                                       # anchors are in 1920x1080 pixels

A = json.load(open(os.path.join(BG, 'anchors_v%d.json' % VIEW)))
LANES = A['lanes']                              # far (y 0.4), mid (-0.8), near (-2.0)

# Physical rules (from the TV review): everyone walks IN FRONT of the props (never on/through them), heights are real
# proportions (adult 1.55, small granny 1.35, child ~2/3 of an adult), feet never slide (speed = stride x cadence),
# a soft contact shadow grounds every foot, and walkers wait off-screen between passes instead of crawling.
ADULT, GRANNY, CHILD = 1.55, 1.38, 1.05
# name, lane (0 far .. 2 near), height, direction (+1 right / -1 left), start time (s), stop to wave (s), where they stop (0..1)
CAST = [
    ('kid',     1, CHILD, -1,  6.0, 0.0, 0.0),
    ('baker',   2, ADULT, -1,  2.0, 4.0, 0.6),
]
CAST2 = [            # view 2: same villagers, different routines and timing
    ('postman', 0, ADULT,  1,  3.0, 4.0, 0.3),
    ('granny',  0, GRANNY, -1, 19.0, 0.0, 0.0),
    ('singer',  2, ADULT, -1, 25.0, 5.0, 0.5),
    ('grandpa', 2, ADULT,  1,  8.0, 0.0, 0.0),
]
# little scenes that stay put: name, anim, lane ('bakery' = behind the stall counter), height, centre x (px), mirrored, frame offset
STAND = [('grandpa', 'sing', 0, ADULT, 300, False, 0), ('singer', 'sing', 0, ADULT, 395, True, 12),        # carollers singing by the Prime Video cabin
         ('granny', 'sing', 0, GRANNY, 480, False, 24), ('postman', 'sing', 0, ADULT, 570, True, 36)]
STAND2 = [('baker', 'idle', 'bakery', ADULT, None, False, 0),                                                # the baker behind his counter
          ('kid', 'snowball', 1, CHILD, 1290, False, 0), ('kid', 'snowball', 1, CHILD, 1640, True, 22)]       # snowball fight
CAST3 = [           # view 3 (side street): same villagers, their own routines; one walker per lane at a time (nobody walks through anybody)
    ('singer',  1, ADULT,  1,  3.0, 0.0, 0.0),
    ('granny',  2, GRANNY, -1,  5.0, 4.0, 0.62),
]
CAST4 = [            # view 4 (side street)
    ('postman', 2, ADULT, -1,  4.0, 4.0, 0.45),
    ('grandpa', 1, ADULT,  1, 18.0, 0.0, 0.0),
]
STAND3 = [('grandpa', 'idle', 0, ADULT, 700, False, 0), ('postman', 'idle', 0, ADULT, 800, True, 20)]          # two neighbours chatting by the tree (lane 0: no walkers there)
STAND4 = [('singer', 'sing', 0, ADULT, 1150, False, 6), ('granny', 'sing', 0, GRANNY, 1240, True, 30)]          # carol duet by the tree
DOG_H = 0.62           # the dog's sprite height (ears up) in scene units; gallops ~3.4 m/s
if os.path.isdir(os.path.join(VIL, 'dog', 'run')) and len(os.listdir(os.path.join(VIL, 'dog', 'run'))) >= 16:
    CAST.append(('dog', 1, DOG_H, 1, 16.0, 0.0, 0.0)); CAST2.append(('dog', 2, DOG_H, -1, 4.0, 0.0, 0.0))
    CAST3.append(('dog', 1, DOG_H, -1, 25.0, 0.0, 0.0)); CAST4.append(('dog', 1, DOG_H, -1, 7.0, 0.0, 0.0))   # bounds across the plaza now and then
STRIDE = 0.45          # body-heights travelled per second by the walk cycle (28 frames, two steps): matches the feet


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        sys.exit(r.stderr.decode()[-2000:])
    return r.stdout


def alpha_bbox(folder):
    """Union bounding box of the alpha channel over all frames (stdlib only: ffmpeg gives raw alpha bytes)."""
    files = sorted(f for f in os.listdir(folder) if f.endswith('.png'))
    probe = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', os.path.join(folder, files[0])])
    w, h = map(int, probe.decode().strip().split(','))
    raw = run(['ffmpeg', '-v', 'error', '-i', os.path.join(folder, 'f_%04d.png'), '-vf', 'alphaextract', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'])
    x0, y0, x1, y1 = w, h, 0, 0; foot = 0
    for i in range(0, len(raw), w * h):
        fr = raw[i:i + w * h]
        for y in range(0, h, 2):
            row = fr[y * w:(y + 1) * w]
            if max(row) < 230: continue
            xs = [x for x in range(w) if row[x] >= 230]
            x0, x1 = min(x0, xs[0]), max(x1, xs[-1]); y0, y1 = min(y0, y), max(y1, y)
            if len(xs) >= 9: foot = max(foot, y)                 # shoe-wide row: canes / poles / baskets are thinner
    return w, h, x0, y0, x1 + 2, y1 + 2, (foot + 2 if foot else y1 + 2)


FOOTOFF = {}                                                     # sprite dir -> px from the true foot line to the sprite bottom


def prep(name, kind, height_px):
    """Clean the shadow-catcher haze, crop to the character, scale to its on-screen height."""
    src = os.path.join(VIL, name, kind); dst = os.path.join(VIL, name, kind + '_s'); os.makedirs(dst, exist_ok=True)
    w, h, x0, y0, x1, y1, foot = alpha_bbox(src)
    ch = y1 - y0; s = height_px / float(foot - y0)                 # body height = head to feet (props may hang lower)
    ow, oh = max(2, int((x1 - x0) * s) // 2 * 2), max(2, int(ch * s) // 2 * 2)
    run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(src, 'f_%04d.png'), '-vf',
         "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(alpha(X,Y),200),0,alpha(X,Y))',"
         f'crop={x1 - x0}:{ch}:{x0}:{y0},scale={ow}:{oh}:flags=lanczos', os.path.join(dst, 'f_%04d.png')])
    FOOTOFF[dst] = (y1 - foot) * s
    return dst, ow, oh


def shadow_png():
    path = os.path.join(VIL, 'contact_shadow.png')
    if not os.path.exists(path):
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black:s=200x60', '-frames:v', '1', '-vf',
             "format=rgba,geq=r=0:g=0:b=0:a='150*exp(-(pow((X-100)/62,2)+pow((Y-30)/16,2)))'", path])
    return path


def snowball_fight(inputs, chains, last, n):
    """The kids' snowballs fly in a real arc from the thrower's hand to the other kid, then burst on impact.
    Release = frame 21 of each kid's 48-frame throw (24 fps loop of exactly 2 s); flight 0.5 s; burst in two stages."""
    Ln = LANES[1]; g = Ln['ground'] * K; h = CHILD * Ln['ppm'] * K
    kids = [st for st in STAND2 if st[0] == 'kid']
    ball, puff1, puff2 = (os.path.join(VIL, f) for f in ('snowball.png', 'puff_small.png', 'puff_big.png'))
    if not os.path.exists(ball):
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=white:s=18x18', '-frames:v', '1', '-vf',
             "format=rgba,geq=r='235+20*(9-Y)/9':g='240+15*(9-Y)/9':b=255:a='255*lt(hypot(X-9,Y-9),8)'", ball])
        for f, w_, hh, k_ in ((puff1, 64, 48, 11), (puff2, 130, 90, 20)):
            run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=white:s={w_}x{hh}', '-frames:v', '1', '-vf',
                 f"format=rgba,geq=r=250:g=252:b=255:a='min(255,300*(exp(-(pow((X-{w_ / 2})/{k_ * 1.3},2)+pow((Y-{hh / 2})/{k_},2)))+0.7*exp(-(pow((X-{w_ * 0.3})/{k_ * 0.8},2)+pow((Y-{hh * 0.4})/{k_ * 0.7},2)))+0.7*exp(-(pow((X-{w_ * 0.7})/{k_ * 0.8},2)+pow((Y-{hh * 0.6})/{k_ * 0.7},2)))))'", f])
    for (_, _, _, _, xa, fa, oa), (_, _, _, _, xb, fb, ob) in ((kids[0], kids[1]), (kids[1], kids[0])):
        tr = ((21 - oa) % 48) / 24.0                       # when this thrower's hand opens
        sgn = 1 if xb > xa else -1
        x0, y0 = xa + sgn * 0.22 * h, g - 0.82 * h          # hand at release
        x1, y1 = xb - sgn * 0.12 * h, g - 0.55 * h          # the other kid's chest
        c = f'mod(t-{tr:.4f}+200,2)'; u = f'({c}/0.5)'
        bx = f'{x0:.1f}+({x1 - x0:.1f})*{u}-9'; by = f'{y0:.1f}+({y1 - y0:.1f})*{u}-4*{0.45 * h:.1f}*{u}*(1-{u})-9'
        inputs += ['-loop', '1', '-framerate', str(FPS), '-i', ball]                    # the ball in flight
        chains.append(f'[{n}:v]format=rgba[b{n}]')
        chains.append(f"[{last}][b{n}]overlay=x='{bx}':y='{by}':enable='lt({c},0.5)':eval=frame[o{n}]"); last = f'o{n}'; n += 1
        seq = burst_loop(tr, sgn)                                                        # 3D burst (tools/blender/snowburst.py), looped in step with the throw
        hx = 152 if sgn > 0 else 256 - 152
        inputs += ['-loop', '1', '-framerate', str(FPS), '-i', os.path.join(seq, 'l_%02d.png')]
        chains.append(f'[{n}:v]format=rgba[b{n}]')
        chains.append(f"[{last}][b{n}]overlay=x={x1 - hx:.0f}:y={y1 - 91:.0f}[o{n}]"); last = f'o{n}'; n += 1
    return last, n


def burst_loop(tr, sgn):
    """A 2 s, 60-frame loop: empty except the burst, which starts the moment the ball lands (0.5 s after release at tr)."""
    src = os.path.join(ROOT, 'design/burst'); out = os.path.join(src, 'loop_%d_%d' % (round(tr * 1000), sgn)); os.makedirs(out, exist_ok=True)
    blank = os.path.join(src, 'blank.png')
    if not os.path.exists(blank): run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black@0.0:s=256x192,format=rgba', '-frames:v', '1', blank])
    start = round((tr + 0.5) * FPS)
    for j in range(60):
        k = (j - start) % 60; f = os.path.join(src, 'b_%04d.png' % (k + 1)); dst = os.path.join(out, 'l_%02d.png' % j)
        if k >= 24: shutil.copy(blank, dst)
        elif sgn > 0: shutil.copy(f, dst)
        else: run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vf', 'hflip', dst])
    return out


def write_png(path, w, h, rgba):
    raw = b''.join(b'\x00' + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))


def snow_tile(name, n, r0, r1, alpha, stretch, seed):
    """A seamlessly wrapping 2000x1080 tile of soft flakes (slightly stretched vertically = motion blur)."""
    path = os.path.join(VIL, 'snow_%s.png' % name)
    if os.path.exists(path): return path
    w, h = 2000, 1080; buf = bytearray(w * h * 4); rnd = random.Random(seed)
    for _ in range(n):
        cx, cy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(r0, r1); a0 = alpha * rnd.uniform(0.6, 1.0)
        R = int(r * stretch) + 2
        for dy in range(-R, R + 1):
            for dx in range(-int(r) - 2, int(r) + 3):
                d2 = (dx / r) ** 2 + (dy / (r * stretch)) ** 2
                if d2 > 1.6: continue
                a = int(a0 * 255 * min(1.0, 1.25 * max(0.0, 1 - d2 / 1.6) ** 0.9))      # crisp edge, bright core
                x, y = int(cx + dx) % w, int(cy + dy) % h; i = (y * w + x) * 4
                if a > buf[i + 3]: buf[i:i + 4] = bytes((245, 248, 255, a))
    write_png(path, w, h, buf); return path


def main():
    inputs = ['-loop', '1', '-framerate', str(FPS), '-i', os.path.join(BG, 'village_still.png')]
    # twinkle: the still's lights (bright pixels) breathe on a coarse random grid, each cell at its own whole-number rate (seamless)
    inputs += ['-f', 'lavfi', '-i', f"color=black:s=120x68:r={FPS}"]
    tw = f"geq=lum='128+110*sin(2*PI*(T*(3+floor(mod(sin(X*12.9898+Y*78.233)*43758.5,1)*5))/{LOOP})+mod(sin(X*39.3+Y*11.1)*9631.7,1)*6.283)',scale={W}:{H}:flags=bicubic,format=gbrp"
    chains = ['[0:v]format=gbrp,split[base][hl]', f"[hl]curves=all='0/0 0.9/0 1/1',crop={W}:840:0:0,pad={W}:{H}:0:0:black[hl2]", f'[1:v]{tw}[mask]',
              '[hl2][mask]blend=all_mode=multiply[tw]', '[base][tw]blend=all_mode=addition:all_opacity=0.55,format=rgba[bgt]']
    last, n = 'bgt', 2
    # fine, crisp flakes in three depths (Grinch: "finely textured snow"): tiny+slow far, sharper mid, fast near flakes with a short fall streak
    snow = [('far2', 560, 0.7, 1.3, 0.6, 1.2, 1, 1), ('mid2', 230, 1.4, 2.2, 0.8, 1.5, 2, 3), ('near2', 70, 2.2, 3.4, 0.85, 2.8, 3, 8)]
    def add_snow(layer):
        nonlocal last, n
        name, cnt, r0, r1, al, st, seed, k = layer
        inputs.extend(['-loop', '1', '-framerate', str(FPS), '-i', snow_tile(name, cnt, r0, r1, al, st, seed)])
        v = k * H / LOOP; sw = 10 + 4 * k
        chains.append(f'[{n}:v]format=rgba,split[sa{n}][sb{n}]')
        for j, (lab, dy) in enumerate(((f'sa{n}', f'-{H}'), (f'sb{n}', '+0'))):      # two stacked copies = endless fall
            chains.append(f"[{last}][{lab}]overlay=x='-40+{sw}*sin(2*PI*t/{LOOP}*{k})':y='mod(t*{v:.4f},{H}){dy}':eval=frame[s{n}_{j}]")
            last = f's{n}_{j}'
        n += 1
    add_snow(snow[0]); add_snow(snow[1])
    sh_png = shadow_png()
    stands = {1: STAND, 2: STAND2, 3: STAND3, 4: STAND4}[VIEW]
    order = [('s', st) for st in stands if st[2] == 'bakery'] + sorted([('w', c) for c in {1: CAST, 2: CAST2, 3: CAST3, 4: CAST4}[VIEW]] + [('s', st) for st in stands if st[2] != 'bakery'], key=lambda it: it[1][1] if it[0] == 'w' else it[1][2])
    for typ, item in order:
      if typ == 's':                                       # a character standing in place, looping its anim
        name, kind, lane, hw, cx, flip, off = item
        L = A['bakery'] if lane == 'bakery' else LANES[lane]; ppm = L['ppm'] * K; ground = L['ground'] * K
        hpx = hw * ppm; src, sw, sh = prep(name, kind, hpx); fo = FOOTOFF.get(src, 0)
        if off:                                            # same loop, started at another frame (symlinked copy)
            fs = sorted(f for f in os.listdir(src) if f.endswith('.png')); d2 = src + '_o%d' % off; os.makedirs(d2, exist_ok=True)
            for i in range(len(fs)):
                t_ = os.path.join(d2, 'f_%04d.png' % (i + 1))
                if os.path.lexists(t_): os.remove(t_)
                os.symlink(os.path.join(src, fs[(i + off) % len(fs)]), t_)
            src = d2
        x0 = (L['x'] * K if cx is None else cx) - sw / 2; y0 = ground - sh + fo           # true feet on the ground line
        crop = ''
        if lane == 'bakery':                               # hidden below the counter's front edge
            vis = max(2, int(L['counter'] * K - y0) // 2 * 2); crop = f',crop={sw}:{min(sh, vis)}:0:0'
        else:
            sw_, shh = int(hpx * 0.55) // 2 * 2, max(4, int(hpx * 0.1) // 2 * 2)
            inputs += ['-loop', '1', '-framerate', str(FPS), '-i', sh_png]
            chains.append(f'[{n}:v]format=rgba,scale={sw_}:{shh}[sh{n}]')
            chains.append(f"[{last}][sh{n}]overlay=x={x0 + sw / 2 - sw_ / 2:.1f}:y={ground - shh / 2:.1f}[o{n}]"); last = f'o{n}'; n += 1
        inputs += ['-stream_loop', '-1', '-framerate', str(SPRITE_FPS), '-i', os.path.join(src, 'f_%04d.png')]
        chains.append(f'[{n}:v]format=rgba{",hflip" if flip else ""}{crop}[s{n}]')
        chains.append(f"[{last}][s{n}]overlay=x={x0:.1f}:y={y0:.1f}[o{n}]"); last = f'o{n}'; n += 1
        print(name, kind, 'standing at', round(x0), 'height px', round(hpx)); continue
      if True:
        name, lane, hw, d, off, stop, where = item
        L = LANES[lane]; ppm = L['ppm'] * K; ground = L['ground'] * K
        hpx = hw * ppm
        walk, ww, wh = prep(name, 'run' if name == 'dog' else 'walk', hpx)
        wave, vw, vh = (walk, ww, wh) if name == 'dog' else prep(name, 'wave', hpx)
        span = W + 2 * ww
        v = 3.4 * ppm if name == 'dog' else STRIDE * hpx                                    # px per second, locked to the stride so feet don't slide
        tA = where * span / v if stop else 1e6
        p = f'mod(t+{LOOP}-{off},{LOOP})'
        moved = f'if(lt({p},{tA}),{v}*{p},if(lt({p},{tA + stop}),{v}*{tA},{v}*({p}-{stop})))'
        x = f'-{ww}+{moved}' if d > 0 else f'{W}-({moved})'
        onscreen = f'lt({moved},{span})'
        walking = f'{onscreen}*not(between({p},{tA},{tA + stop}))'
        waving = f'between({p},{tA},{tA + stop})'
        # contact shadow under the feet (drawn first), then the character
        sw_, shh = int(hpx * 0.55) // 2 * 2, max(4, int(hpx * 0.1) // 2 * 2)
        inputs += ['-loop', '1', '-framerate', str(FPS), '-i', sh_png]
        chains.append(f'[{n}:v]format=rgba,scale={sw_}:{shh}[sh{n}]')
        chains.append(f"[{last}][sh{n}]overlay=x='({x})+{ww / 2 - sw_ / 2}':y={ground - shh / 2:.1f}:enable='{onscreen}':eval=frame[o{n}]")
        last = f'o{n}'; n += 1
        for src, sw, sh, en, flip in ((walk, ww, wh, walking, d < 0), (wave, vw, vh, waving, False)):
            if src == wave and not stop: continue
            inputs += ['-stream_loop', '-1', '-framerate', str(SPRITE_FPS), '-i', os.path.join(src, 'f_%04d.png')]
            lab = f's{n}'
            chains.append(f'[{n}:v]format=rgba{",hflip" if flip else ""}[{lab}]')
            xx = x if src == walk else f'({x})+{(ww - vw) / 2}'
            chains.append(f"[{last}][{lab}]overlay=x='{xx}':y={ground - sh + FOOTOFF.get(src, 0):.1f}:enable='{en}':eval=frame[o{n}]")
            last = f'o{n}'; n += 1
        print(name, 'lane', lane, 'height px', round(hpx), 'speed px/s', round(v), 'crossing s', round(span / v + stop, 1))
    if VIEW == 2: last, n = snowball_fight(inputs, chains, last, n)
    add_snow(snow[2])                                  # big soft flakes drift in front of everyone
    chains.append(f'[{last}]format=gbrp,{GRADE},format=yuv420p[out]')
    cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(chains), '-map', '[out]',
           '-t', os.environ.get('DUR', str(LOOP)), '-r', str(FPS), '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow',
           '-b:v', '10M', '-maxrate', '14M', '-bufsize', '20M', '-g', '60', '-level:v', '4.1', '-movflags', '+faststart', '-an', OUT]
    run(cmd)
    print('WROTE', OUT)


if __name__ == '__main__':
    main()
