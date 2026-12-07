"""Gingerbread village background at dusk (EEVEE). Houses on a terraced hill, spiky snowy peaks, big tree, garlands, falling snow.
Seamless loop: camera drift is a sine, snow tiles slide one tile per loop.
Run: Blender -b --factory-startup --python tools/blender/village_bg.py -- <out_dir> [still|anim] [res_scale]
"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
import ginger_lib as G
from ginger_lib import D

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); MODE = argv[1] if len(argv) > 1 else 'still'
RES = float(argv[2]) if len(argv) > 2 else 1.0
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
N = 288
rnd = random.Random(21)

# ---------------- sky backdrop: dusk gradient + stars + moon ----------------
sky = bpy.data.materials.new('sky'); sky.use_nodes = True; nt = sky.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
cr.elements[0].position = 0.0; cr.elements[0].color = (0.25, 0.15, 0.18, 1)
cr.elements[1].position = 0.5; cr.elements[1].color = (0.008, 0.03, 0.08, 1)
e = cr.elements.new(0.16); e.color = (0.03, 0.12, 0.2, 1)
e = cr.elements.new(0.85); e.color = (0.002, 0.006, 0.022, 1)
nt.links.new(sep.outputs['Y'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 60, 18), rotation=(D(90), 0, 0)); bg = bpy.context.object; bg.scale = (200, 110, 1); bg.data.materials.append(sky)
STAR = G.M('star', (1, 1, 1), emit=(1, 0.95, 0.85), strength=6)
for k in range(90):
    G.ball((rnd.uniform(-70, 70), 59, rnd.uniform(20, 46)), rnd.uniform(0.03, 0.07), STAR, seg=6)
if False: G.ball((24, 58, 34), 3.0, G.M('moon', (1, 1, 1), emit=(1.0, 0.95, 0.85), strength=4), seg=32)

# ---------------- spiky snowy peaks (two layers) ----------------
PEAK = G.bumpify(G.M('peak', (0.45, 0.5, 0.68), rough=0.6), 2, 0.3)
for layer, (y, hmin, hmax, col) in enumerate(((50, 16, 28, (0.38, 0.43, 0.62)), (40, 9, 16, (0.55, 0.6, 0.78)))):
    m = G.bumpify(G.M('peak%d' % layer, col, rough=0.6, sss=0.2), 3, 0.4)
    x = -70
    while x < 70:
        h = rnd.uniform(hmin, hmax); r = h * rnd.uniform(0.38, 0.55)
        G.cone((x, y + rnd.uniform(-3, 3), h / 2 - 1), r, 0.05, h, m, 24, rot=(0, rnd.uniform(-0.08, 0.08), 0))
        G.cone((x, y - 0.3, h * 0.82 - 1), r * 0.36, 0.04, h * 0.36, G.snow_mat(), 24)
        x += r * rnd.uniform(1.0, 1.5)

# ---------------- hill terraces with houses ----------------
TER = [(16.0, 0.0), (22.0, 2.2), (28.5, 4.6)]          # (front edge y, height) of each terrace
for k, (y, z) in enumerate(TER):
    G.box((0, y + 4.0, z - 0.6), (90, 8.6, 1.2 + z * 0), G.snow_mat(), sub=0)
    for x in range(-44, 45, 2):                            # fluffy lip along each terrace edge
        G.ball((x + rnd.uniform(-0.6, 0.6), y - 0.2, z - 0.05), rnd.uniform(0.7, 1.1), G.snow_mat(), scale=(1.3, 0.9, 0.55), seg=16)
    if k: G.box((0, y + 0.5, z / 2 - 0.6), (90, 1.4, z), G.gingerbread('terrace_wall', (0.26, 0.12, 0.06)))
PAL = [(0.9, 0.2, 0.15), (0.15, 0.7, 0.72), (1.0, 0.5, 0.65), (0.55, 0.8, 0.2), (1.0, 0.82, 0.35), (0.35, 0.6, 0.95), (0.98, 0.93, 0.82), None]   # Whoville candy: tomato, turquoise, bubblegum, lime, butter, sky, cream
def village_house(x, y, z, scale, seed):
    r = random.Random(seed); col = r.choice(PAL)
    mat = G.gingerbread() if col is None else G.painted('vh_%.2f%.2f' % (col[0], col[1]), col)
    w, d, h = r.uniform(1.6, 2.4) * scale, 1.6 * scale, r.uniform(2.0, 3.6) * scale
    hs = G.House(x, y, w, d, h, mat, bulge=r.uniform(0.04, 0.12), lean=r.uniform(-0.12, 0.12), flare=r.uniform(0, 0.12), segs=4, z0=z)
    hw, hd = hs.top_half()
    G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.06 * scale, depth=0.08 * scale, per=0.25 * scale, r=0.035 * scale)
    if r.random() < 0.55:
        G.gable(hs.top_center(), hw, hd, r.uniform(0.9, 1.6) * scale, G.painted('vroof_%d' % (seed % 4), r.choice([(0.7, 0.08, 0.08), (0.9, 0.9, 0.92), (0.2, 0.55, 0.45), (0.85, 0.35, 0.5)])), seed=seed)
    else:
        G.frosting_cap(hs.top_center(), hw, hd, 0.5 * scale, seed=seed, drips=3)
    for row in range(int(h / (0.9 * scale))):
        zz = z + 0.7 * scale + row * 0.9 * scale
        if zz > z + h - 0.4 * scale: break
        for u in (-0.25, 0.25):
            if r.random() < 0.85:
                G.arched_window(hs, u, zz, 0.32 * scale, 0.36 * scale, glow=r.uniform(1.3, 1.9), shape=r.choice(['arch', 'arch', 'round']), wreath=r.random() < 0.3)
    if r.random() < 0.6:
        G.chimney(hs.top_center() + Vector((hw * 0.5, hd * 0.3, 0.3 * scale)), 0.9 * scale, 0.3 * scale, tilt=r.uniform(-15, 15))
    if y_front_row(y):
        for u in (-0.25, 0.25):        # warm light spilling from the windows onto the snow
            lp = hs.front(u, z + 0.9 * scale, out=0.6)
            ld = bpy.data.lights.new('winglow', 'POINT'); ld.use_shadow = False; ld.energy = 140 * scale; ld.color = (1.0, 0.55, 0.22); ld.shadow_soft_size = 0.4
            lo = bpy.data.objects.new('winglow', ld); sc.collection.objects.link(lo); lo.location = lp
    return hs
def y_front_row(y):
    return y < 20
houses = []
seed = 100
for (y, z, sc_, n, x0, x1) in ((30.5, 4.6, 1.5, 12, -38, 38), (24.0, 2.2, 1.5, 10, -34, 34), (18.0, 0.0, 1.6, 8, -30, 30)):
    xs = [x0 + (x1 - x0) * k / (n - 1) + rnd.uniform(-1.0, 1.0) for k in range(n)]
    for x in xs:
        if y == 18.0 and -16 < x < -8: continue          # room for the big tree on the left
        seed += 1; houses.append(village_house(x, y + rnd.uniform(-0.6, 0.6), z, sc_ * rnd.uniform(0.85, 1.15), seed))
# garlands between neighbouring front-row houses
front = [hh for hh in houses if hh.y < 20]
for a, b in zip(front[:-1], front[1:]):
    if abs(a.x - b.x) < 9:
        G.garland(a.front(0.4, a.z0 + a.h * 0.75, 0.05), b.front(-0.4, b.z0 + b.h * 0.75, 0.05), sag=0.8, n=10, r=0.06)

# ---------------- the big Christmas tree ----------------
SV = int(os.environ.get('STREET_VIEW', '0'))
TX, TY, TS = ((0.0, 11.5, 1.55) if SV == 1 else (-13.5, 17.0, 1.15)) if SV else (-12.0, 14.5, 1.0)
TRW = 2.75 if SV else 3.4
def tree_r(z):                                        # silhouette radius at height z (unscaled units)
    return max(0.15, TRW * (1 - (z - 0.8) / 8.6))
if SV:
    # ---- film tree: dark core + hundreds of drooping needle branches, lights glowing inside, glass baubles, gold beads ----
    PN = G.bumpify(G.M('pine_deep', (0.006, 0.05, 0.024), rough=0.75, sheen=0.8), 160, 0.9)
    PT = G.bumpify(G.M('pine_tip', (0.014, 0.09, 0.04), rough=0.7, sheen=0.9), 160, 0.9)
    G.cone((TX, TY, 4.6 * TS), 1.35 * TS, 0.1 * TS, 8.8 * TS, G.M('pine_core', (0.005, 0.03, 0.015), rough=0.9), 32)
    tips = []
    for i in range(22):
        t = i / 21.0; z = 0.9 + t * 7.9; rr = tree_r(z) * 1.02; nb = int(14 + 34 * (1 - t))
        for j in range(nb):
            a = -math.pi * 1.1 + (j + 0.5 * (i % 2)) / nb * math.pi * 1.2 + rnd.uniform(-0.08, 0.08)
            d = Vector((math.cos(a), math.sin(a), -0.32 - 0.2 * t)).normalized(); ln = rr * (rnd.uniform(1.15, 1.45) if rnd.random() < 0.12 else rnd.uniform(0.85, 1.12))
            base = Vector((TX, TY, z * TS))
            br = G.cone(base + d * (ln * TS / 2), (0.32 + 0.25 * (1 - t)) * TS, 0.02 * TS, ln * TS, PN if j % 3 else PT, 10)
            br.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            tips.append((base, d, ln))
    FAIRY = [G.M('fairy_%d' % i, c, emit=c, strength=40) for i, c in enumerate(((1.0, 0.12, 0.08), (0.15, 1.0, 0.3), (0.2, 0.4, 1.0), (1.0, 0.75, 0.2), (1.0, 0.25, 0.7), (1.0, 0.7, 0.4)))]
    for k in range(1100):                                 # dense saturated mini lights all through the branches
        base, d, ln = tips[rnd.randrange(len(tips))]
        q = base + d * (ln * TS * rnd.uniform(0.5, 0.98)) + Vector((0, 0, rnd.uniform(0.02, 0.12) * TS))
        G.ball(q, 0.032 * TS, FAIRY[k % 6], seg=6)
    def front_tip(lo=0.6, hi=0.95):
        base, d, ln = tips[rnd.randrange(len(tips))]
        while d.y > -0.25: base, d, ln = tips[rnd.randrange(len(tips))]
        return base + d * (ln * TS * rnd.uniform(lo, hi))
    GLASS = [G.M('glass_' + n, c, rough=0.06, metal=0.85, coat=1.0) for n, c in (('red', (0.75, 0.04, 0.05)), ('gold', (0.95, 0.68, 0.25)), ('silver', (0.85, 0.88, 0.92)))]
    RED = G.M('orn_red', (0.75, 0.04, 0.05), rough=0.3, coat=0.8); WHITE = G.M('orn_white', (0.95, 0.95, 0.93), rough=0.5, sss=0.2)
    S1 = 0.16 * TS
    for k in range(70):                                   # toy ornaments: baubles, snowmen, candy canes, bows, little gifts
        q = front_tip() - Vector((0, 0, 0.1 * TS)); kind = k % 5
        if kind == 0: G.ball(q, rnd.uniform(0.11, 0.16) * TS, GLASS[k % 3], seg=14)
        elif kind == 1:
            G.ball(q, S1 * 0.7, WHITE, seg=12); G.ball(q + Vector((0, 0, S1 * 0.95)), S1 * 0.48, WHITE, seg=12)
            G.ball(q + Vector((0, -S1 * 0.42, S1 * 1.0)), S1 * 0.08, G.M('carrot', (0.9, 0.35, 0.05)), seg=6)
        elif kind == 2:
            G.cyl(q, S1 * 0.12, S1 * 1.6, RED, 10); G.torus(q + Vector((S1 * 0.3, 0, S1 * 0.8)), S1 * 0.3, S1 * 0.12, RED, rot=(D(90), 0, 0))
        elif kind == 3:
            for sx in (-1, 1): G.ball(q + Vector((sx * S1 * 0.45, 0, 0)), 1.0, RED, scale=(S1 * 0.5, S1 * 0.2, S1 * 0.32), seg=10)
            G.ball(q, S1 * 0.18, RED, seg=8)
        else:
            gc = rnd.choice(((0.1, 0.45, 0.2), (0.2, 0.35, 0.8), (0.9, 0.7, 0.15)))
            G.box(q, (S1 * 1.2, S1 * 1.2, S1 * 1.0), G.M('giftorn_%.1f' % gc[0], gc, rough=0.4)); G.box(q, (S1 * 1.25, S1 * 0.3, S1 * 1.05), G.gold())
    BEAD = G.M('red_bead', (0.8, 0.03, 0.04), rough=0.15, coat=1.0)
    for z0 in (2.0, 3.6, 5.2, 6.6):                       # red bead swags drooping across the front
        rr = tree_r(z0) * 1.0 + 0.15
        for k in range(70):
            t = k / 69.0; a = -math.pi * 0.92 + t * math.pi * 0.84
            sag = 0.45 * math.sin(math.pi * ((t * 3) % 1.0))
            G.ball((TX + rr * TS * math.cos(a), TY + rr * TS * math.sin(a) * 1.02, (z0 - sag) * TS), 0.045 * TS, BEAD, seg=6)
    # the star: eight points (four long, four short), layered cream face on a gold back, outlined with marquee bulbs, on a gold finial
    sc_ = 1.05 * TS; SZ = 9.95 * TS; SY_ = TY - 0.55
    def star_pts(Lmaj, Lmin, inner):
        pts = []
        for k in range(8):
            ang = math.pi / 2 + k * math.pi / 4; L = Lmaj if k % 2 == 0 else Lmin
            pts += [(math.cos(ang) * L, math.sin(ang) * L), (math.cos(ang + math.pi / 8) * inner, math.sin(ang + math.pi / 8) * inner)]
        return pts
    outer = [(x * sc_, y * sc_) for x, y in star_pts(1.0, 0.62, 0.24)]
    G._flat('star_back', [(x * 1.08, y * 1.08) for x, y in outer], Vector((TX, SY_ + 0.12, SZ)), G.M('star_gold', (0.95, 0.68, 0.25), rough=0.25, metal=1.0), depth=0.12)
    G._flat('star_face', outer, Vector((TX, SY_, SZ)), G.M('star_cream', (1.0, 0.93, 0.78), emit=(1.0, 0.85, 0.55), strength=4), depth=0.1)
    MB = G.M('marquee', (1.0, 0.85, 0.55), emit=(1.0, 0.8, 0.45), strength=60)
    for i in range(len(outer)):
        (x0, y0), (x1, y1) = outer[i], outer[(i + 1) % len(outer)]
        nb = max(2, int(math.hypot(x1 - x0, y1 - y0) / (0.11 * TS)))
        for k in range(nb):
            t = k / nb; G.ball((TX + x0 + (x1 - x0) * t, SY_ - 0.13, SZ + y0 + (y1 - y0) * t), 0.04 * TS, MB, seg=6)
    for k in range(8):                                    # inner rays of bulbs from the centre
        ang = math.pi / 2 + k * math.pi / 4; L = (1.0 if k % 2 == 0 else 0.62) * sc_ * 0.85
        for j in range(1, 7):
            G.ball((TX + math.cos(ang) * L * j / 7, SY_ - 0.13, SZ + math.sin(ang) * L * j / 7), 0.035 * TS, MB, seg=6)
    for k, (z, r) in enumerate(((SZ - sc_ * 0.75, 0.12), (SZ - sc_ * 0.95, 0.17), (SZ - sc_ * 1.15, 0.13))):
        G.ball((TX, TY - 0.2, z), r * TS, G.gold(), scale=(1, 1, 1.3), seg=14)
    tl0 = bpy.data.lights.new('starlight', 'POINT'); tl0.energy = 900; tl0.color = (1.0, 0.8, 0.45)
    t0 = bpy.data.objects.new('starlight', tl0); sc.collection.objects.link(t0); t0.location = (TX, TY - 1.5, 9.4 * TS)
else:
  TIERS = 9
  def tree_r(z):                                        # silhouette radius at height z (unscaled units)
      return max(0.15, 3.4 * (1 - (z - 0.8) / 8.6))
  for i in range(TIERS):                                # many drooping tiers -> full, layered fir silhouette
      t = i / (TIERS - 1); z = 1.0 + t * 7.4; r = tree_r(z - 0.4) * 1.05
      G.cone((TX, TY, z * TS), r * TS, r * 0.35 * TS, 1.5 * TS, G.pine(), 40)
      G.ball((TX, TY - 0.15 * TS, (z + 0.55) * TS), 1.0, G.snow_mat(), scale=(r * 0.45 * TS, r * 0.45 * TS, 0.08 * TS), seg=20)
  G.ball((TX, TY, 9.7 * TS), 0.5 * TS, G.M('treestar', (1, .8, .3), emit=(1.0, 0.78, 0.3), strength=12), seg=6)
  WARM = G.bulb((1.0, 0.72, 0.32))
  for k in range(520 if SV else 160):                   # fairy lights: mostly warm gold, a sprinkle of colour, red baubles
      z = rnd.uniform(0.9, 8.7); rr = tree_r(z) * 0.93; a = rnd.uniform(-2.9, -0.25) if SV else rnd.uniform(-2.6, 0.5)
      m = WARM if k % 4 else G.bulb(G.BULB_COLS[k % 5])
      big = k % 9 == 0
      if big: m = G.M('ornament_red', (0.6, 0.02, 0.02), rough=0.15, metal=0.4)
      G.ball((TX + rr * TS * math.cos(a), TY + rr * TS * math.sin(a), z * TS), (0.14 if big else 0.055) * TS, m, seg=10 if big else 6)
  RIB = G.M('ribbon_red', (0.6, 0.02, 0.02), rough=0.35, sheen=0.6)
  G.tube([Vector((TX - 3.0 * TS, TY - 1.2 * TS, 1.4 * TS)), Vector((TX - 1.0 * TS, TY - 2.6 * TS, 3.6 * TS)), Vector((TX + 1.4 * TS, TY - 1.8 * TS, 5.6 * TS)), Vector((TX + 0.6 * TS, TY - 1.0 * TS, 7.6 * TS))], 0.12 * TS, RIB, name='ribbon')
if SV:                                               # the tree sits IN a heavy snow drift (weight settles it; snow banks up around the trunk)
    G.ball((TX, TY, -0.15), 1.0, G.snow_mat(), scale=(TRW * TS * 1.05, TRW * TS * 0.95, 0.75 * TS), seg=40)
    rd = random.Random(7)
    for k in range(16):
        a = 2 * math.pi * k / 16 + rd.uniform(-0.15, 0.15); rr = TRW * TS * rd.uniform(0.85, 1.1)
        G.ball((TX + rr * math.cos(a), TY + rr * math.sin(a) * 0.9, 0.0), rd.uniform(0.35, 0.6) * TS, G.snow_mat(), scale=(1.4, 1.2, 0.55), seg=16)
if SV:
    tl = bpy.data.lights.new('treeglow', 'POINT'); tl.energy = 2500; tl.color = (1.0, 0.7, 0.35); tl.shadow_soft_size = 3
    to = bpy.data.objects.new('treeglow', tl); sc.collection.objects.link(to); to.location = (TX, TY - 5.5, 6.0)

# ---------------- foreground street: clean snow for the app buildings, lamps at the sides ----------------
G.ball((0, 4, -0.6), 1.0, G.snow_mat(), scale=(60, 14, 0.7), seg=64)
for k in range(30):
    G.ball((rnd.uniform(-30, 30), rnd.uniform(6, 13), 0.0), rnd.uniform(0.6, 1.4), G.snow_mat(), scale=(1.8, 1.0, 0.5), seg=16)
for x in (-11, 11):
    G.cyl((x, 7, 2.2), 0.09, 4.4, G.M('iron', (0.03, 0.03, 0.035), rough=0.4, metal=0.7), 16)
    G.box((x, 7, 4.6), (0.5, 0.5, 0.6), G.warm_glass(6.0))
    G.frosting_cap(Vector((x, 7, 4.95)), 0.3, 0.3, 0.15, drips=2)
    ld = bpy.data.lights.new('lamp', 'POINT'); ld.energy = 500; ld.color = (1.0, 0.62, 0.3)
    lo = bpy.data.objects.new('lamp', ld); sc.collection.objects.link(lo); lo.location = (x, 6.6, 4.5)
    G.candy_cane(Vector((x + 1.4, 5.5, 0)), 1.6, 0.09, flip=1)


# ---------------- life: villagers walking, carollers, little cars (all loop seamlessly: one full lap per loop) ----------------
LAP = 56.0
def villager(seed, scale=1.0):
    r = random.Random(seed); root = bpy.data.objects.new('villager', None); sc.collection.objects.link(root)
    coat = G.painted('coat_%d' % (seed % 6), r.choice([(0.6, 0.05, 0.05), (0.05, 0.3, 0.15), (0.1, 0.2, 0.55), (0.75, 0.5, 0.1), (0.5, 0.15, 0.4), (0.2, 0.45, 0.5)]))
    parts = [G.cone((0, 0, 0.42 * scale), 0.24 * scale, 0.12 * scale, 0.7 * scale, coat, 16),
             G.ball((0, 0, 0.92 * scale), 0.15 * scale, G.M('vskin', (0.95, 0.74, 0.62), sss=0.3), seg=14),
             G.ball((0, -0.13 * scale, 0.9 * scale), 0.05 * scale, G.M('vnose', (0.95, 0.5, 0.45), sss=0.3), seg=10),
             G.cone((0, 0, 1.12 * scale), 0.15 * scale, 0.02 * scale, 0.28 * scale, G.M('vhat_%d' % (seed % 3), r.choice([(0.7, 0.04, 0.04), (0.05, 0.35, 0.15), (0.9, 0.9, 0.85)]), sheen=1.0), 14),
             G.ball((0, 0, 1.26 * scale), 0.045 * scale, G.snow_mat(), seg=10),
             G.torus((0, 0, 0.78 * scale), 0.13 * scale, 0.04 * scale, G.stripes('vscarf', (0.85, 0.05, 0.05), (0.95, 0.94, 0.9), 0, 25))]
    mit = G.M('mitten_%d' % (seed % 3), r.choice([(0.8, 0.1, 0.1), (0.1, 0.5, 0.2), (0.9, 0.85, 0.75)]), sheen=1.0)
    for sx in (-1, 1):
        parts.append(G.tube([Vector((sx * 0.16 * scale, 0, 0.66 * scale)), Vector((sx * 0.27 * scale, -0.05 * scale, 0.5 * scale)), Vector((sx * 0.25 * scale, -0.1 * scale, 0.36 * scale))], 0.045 * scale, coat, name='arm'))
        parts.append(G.ball((sx * 0.25 * scale, -0.1 * scale, 0.33 * scale), 0.055 * scale, mit, seg=10))
        parts.append(G.ball((sx * 0.055 * scale, -0.13 * scale, 0.96 * scale), 0.022 * scale, G.M('veye', (0.02, 0.02, 0.03), rough=0.1, coat=1.0), seg=8))
    for o in parts: o.parent = root
    return root
def walk_loop(obj, y, z, x0, speed_dir, bob=0.06, car=False):
    for f in range(1, N + 2, 3):
        t = (f - 1) / N; x = ((x0 + speed_dir * LAP * t + LAP / 2) % LAP) - LAP / 2
        obj.location = (x, y, z + bob * abs(math.sin(f * 0.6))); obj.rotation_euler = (0, 0, (0 if speed_dir > 0 else D(180)) if car else D(90 if speed_dir > 0 else -90))
        obj.keyframe_insert('location', frame=f); obj.keyframe_insert('rotation_euler', frame=f)
    if obj.animation_data and obj.animation_data.action:
        for fc in getattr(obj.animation_data.action, 'fcurves', []):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if fc.data_path == 'location' and fc.array_index == 0 and False else 'LINEAR'
vs = 300
for k in range(0 if SV else 10):                                  # street walkers in front of the terraces
    vs += 1; v = villager(vs, rnd.uniform(1.5, 1.8)); walk_loop(v, rnd.uniform(9.0, 12.5), 0.0, rnd.uniform(-28, 28), rnd.choice((-1, 1)))
for k in range(0 if SV else 8):                                   # terrace walkers
    vs += 1; ty, tz = rnd.choice(((21.2, 2.2), (27.6, 4.6))); v = villager(vs, 0.95); walk_loop(v, ty, tz, rnd.uniform(-28, 28), rnd.choice((-1, 1)))
for k in range(0 if SV else 5):                                   # carollers by the tree, swaying in place
    vs += 1; v = villager(vs, 0.95); v.location = (TX + 3.2 + k * 0.6, TY - 3.0 + (k % 2) * 0.4, 0)
    for f in range(1, N + 2, 12):
        v.rotation_euler = (0, D(4 * math.sin(f * 0.25 + k)), 0); v.keyframe_insert('rotation_euler', frame=f)
def car(seed):
    r = random.Random(seed); root = bpy.data.objects.new('car', None); sc.collection.objects.link(root)
    body = G.painted('car_%d' % (seed % 4), r.choice([(0.75, 0.05, 0.05), (0.1, 0.55, 0.6), (0.95, 0.75, 0.15), (0.3, 0.6, 0.3)]))
    parts = [G.box((0, 0, 0.45), (1.8, 0.95, 0.45), body, sub=2), G.box((-0.1, 0, 0.82), (1.0, 0.85, 0.4), body, sub=2),
             G.box((0.25, 0, 0.84), (0.42, 0.88, 0.3), G.M('car_glass', (0.6, 0.7, 0.9), rough=0.1, coat=1.0), sub=1),
             G.ball((-0.1, 0, 1.05), 1.0, G.snow_mat(), scale=(0.5, 0.42, 0.1), seg=16)]
    for dx in (-0.55, 0.55):
        for dy in (-0.48, 0.48): parts.append(G.cyl((dx, dy, 0.22), 0.2, 0.14, G.M('tyre', (0.02, 0.02, 0.02), rough=0.6), 20, rot=(D(90), 0, 0)))
    for dy in (-0.3, 0.3): parts.append(G.ball((0.9, dy, 0.5), 0.08, G.M('headlamp', (1, 1, 0.9), emit=(1.0, 0.95, 0.8), strength=25), seg=10))
    for o in parts: o.parent = root
    ld = bpy.data.lights.new('carlight', 'SPOT'); ld.energy = 300; ld.color = (1.0, 0.92, 0.75); ld.spot_size = D(50)
    lo = bpy.data.objects.new('carlight', ld); sc.collection.objects.link(lo); lo.parent = root; lo.location = (1.0, 0, 0.5); lo.rotation_euler = (0, D(95), 0)
    return root
for k, (ty, tz, d) in enumerate(() if SV else ((13.8, 0.0, 1), (13.8, 0.0, -1), (19.6, 2.2, 1), (26.0, 4.6, -1))):
    c = car(500 + k); walk_loop(c, ty, tz, -20 + k * 19, d, bob=0.0, car=True)
# more glowing street lamps along the front street
for x in (-22, -5, 5, 22):
    G.cyl((x, 9.5, 2.0), 0.08, 4.0, G.M('iron', (0.03, 0.03, 0.035), rough=0.4, metal=0.7), 16)
    G.box((x, 9.5, 4.2), (0.45, 0.45, 0.55), G.warm_glass(8.0)); G.frosting_cap(Vector((x, 9.5, 4.52)), 0.28, 0.28, 0.14, drips=2)
    ld = bpy.data.lights.new('lamp', 'POINT'); ld.energy = 1200; ld.color = (1.0, 0.62, 0.3)
    lo = bpy.data.objects.new('lamp', ld); sc.collection.objects.link(lo); lo.location = (x, 9.1, 4.1)


# ---------------- Main Street: the app shops ARE the street's buildings (same light, snow, camera) ----------------
VIEW = int(os.environ.get('STREET_VIEW', '0'))
if VIEW:
    import ginger_tiles as T
    G.STREET = True
    if VIEW >= 3: import ginger_shops_more                    # views 3/4: the extra app shops (shown per TV as sprites over an empty-plot still)
    shops = [['nativity', 'netflix', 'primevideo', 'youtube', 'jiohotstar'], ['appletv', 'spotify', 'applemusic', 'carols', 'about'],
             ['hulu', 'hbomax', 'disneyplus', 'paramountplus', 'peacock'], ['tubi', 'cottage_a', 'bbciplayer', 'cottage_b', 'plutotv']][VIEW - 1]   # (ITVX and Channel 4 left the street: plain cottages fill their plots)
    # a gentle plaza arc around the tree: outer shops come forward and turn in, breathing room between every house
    order = [shops[2], shops[1], shops[0], shops[3], shops[4]] if VIEW == 1 else ([shops[0], shops[1], shops[3], shops[2], shops[4]] if VIEW == 2 else list(shops))
    SKIP = [k for k in os.environ.get('SHOP_SKIP', '').split(',') if k]   # shops rendered as an empty plot (for per-TV covers / sprites)
    def plot(seed):                                        # an empty plot: snow drift, three little lit firs and a lantern post
        G.ball((0, 0.1, 0.05), 1.0, G.snow_mat(), scale=(0.85, 0.6, 0.22), seg=24)
        G.fir_tree(Vector((0.0, 0.15, 0.08)), 1.05, seed=seed, lights=True)
        G.fir_tree(Vector((-0.5, -0.05, 0.05)), 0.62, seed=seed + 1, lights=False); G.fir_tree(Vector((0.48, 0.0, 0.05)), 0.7, seed=seed + 2, lights=False)
        G.cyl((0.3, -0.45, 0.3), 0.012, 0.6, G.M('pole', (0.04, 0.04, 0.05), metal=0.7), 10)
        G.box((0.3, -0.45, 0.63), (0.07, 0.07, 0.09), G.warm_glass(6.0)); G.box((0.3, -0.45, 0.69), (0.09, 0.09, 0.02), G.gold())   # view 2: Carols chapel at the heart   # view 1: Nativity at the heart, under the tree
    LAYOUT = [(-8.4, 2.1, 24, 2.05), (-4.9, 3.9, 11, 2.15), (0.0, 4.6, 0, 2.65 if VIEW == 2 else 2.3), (4.9, 3.9, -11, 2.15), (8.4, 2.1, -24, 2.05)]
    SHOP_POS = []
    for (x, y, rz, SS), key in zip(LAYOUT, order):
        n0 = len(G.PARTS); (plot(len(SHOP_POS) * 7 + 3) if key in SKIP else T.BUILD[key]())
        root = bpy.data.objects.new('shop_' + key, None); sc.collection.objects.link(root)
        for o in G.PARTS[n0:]:
            if o.parent is None: o.parent = root
            if o.type == 'LIGHT': o.data.energy *= SS * SS * 1.6     # lights keep their look at street scale
        mesh = [o for o in G.PARTS[n0:] if o.type == 'MESH']
        if False and mesh:                                  # lattice wonk disabled: it pushed doors/windows off the walls
            bb = [o.matrix_world @ Vector(c) for o in mesh for c in o.bound_box]
            lo_, hi_ = Vector([min(v[i] for v in bb) for i in range(3)]), Vector([max(v[i] for v in bb) for i in range(3)])
            ld_ = bpy.data.lattices.new('wonk'); ld_.points_u, ld_.points_v, ld_.points_w = 3, 2, 5
            lt = bpy.data.objects.new('wonk', ld_); sc.collection.objects.link(lt); lt.location = (lo_ + hi_) / 2; lt.scale = hi_ - lo_ + Vector((0.02, 0.02, 0.02))
            lean = (0.12 if len(SHOP_POS) % 2 else -0.1) * (hi_.x - lo_.x)
            for pt in ld_.points:
                u, v_, t = pt.co_deform.x, pt.co_deform.y, pt.co_deform.z + 0.5
                bulge = 1 + 0.1 * math.sin(math.pi * t)
                pt.co_deform = Vector((u * bulge + lean * t * t / max(0.01, lt.scale.x), v_ * bulge, pt.co_deform.z))
            for o in mesh:
                m_ = o.modifiers.new('wonk', 'LATTICE'); m_.object = lt
            lt.parent = root
        root.location = (x, y, 0.0); root.scale = (SS, SS, SS); root.rotation_euler = (0, 0, D(rz)); SHOP_POS.append((key, x, y))
        G.ball((x, y + 0.6, 0.1), 1.0, G.snow_mat(), scale=(1.9 * SS / 2.2, 1.3, 0.35), seg=24)     # each house sits in its own drift
        ld = bpy.data.lights.new('glow', 'POINT'); ld.energy = 320; ld.color = (1.0, 0.6, 0.28); ld.shadow_soft_size = 1.2
        lo = bpy.data.objects.new('glow', ld); sc.collection.objects.link(lo); lo.location = (x, y - 3.0, 2.8)
    print('SHOP_POS', SHOP_POS)
    def light_string(p0, p1, sag, n, seed):                 # thin wire + big glowing bulbs (no greenery)
        pts = [p0.lerp(p1, k / 12.0) - Vector((0, 0, sag * math.sin(math.pi * k / 12.0))) for k in range(13)]
        G.tube(pts, 0.012, G.M('wire', (0.02, 0.03, 0.02), rough=0.6), name='wire')
        for k in range(n):
            t = (k + 0.5) / n; q = p0.lerp(p1, t) - Vector((0, 0, sag * math.sin(math.pi * t) + 0.07))
            G.ball(q, 0.075, G.bulb(G.BULB_COLS[(k + seed) % 5]), seg=8)
    # foreground storytelling props (near the lens, softly blurred): a snowman family and a sled piled with gifts
    S = G.snow_mat()
    GLINT0 = G.M('button_glint', (1, 1, 1), emit=(1, 1, 1), strength=5)
    def snowman(x, y, k, seed=1):                                 # the village's grand Whoville snowman: every detail hand-decorated for Christmas
        rs = random.Random(seed); RED = G.M('who_red', (0.86, 0.05, 0.06), rough=0.45, sheen=0.5); CRM = G.M('who_cream', (0.98, 0.95, 0.88), rough=0.6, sheen=0.5)
        GRN = G.M('who_green', (0.08, 0.5, 0.24), rough=0.42, sheen=0.5, coat=0.3); GLD = G.gold(); COAL = G.M('coal', (0.02, 0.02, 0.025), rough=0.22, coat=0.8)
        BRY = G.M('holly_berry', (0.9, 0.04, 0.06), rough=0.18, coat=1.0); ROSY = G.M('snow_rosy', (1.0, 0.56, 0.6), rough=0.7, sss=0.4); WOOD_ = G.M('twig', (0.3, 0.15, 0.07), rough=0.75)
        STAR = G.M('hat_star', (1.0, 0.82, 0.35), emit=(1.0, 0.72, 0.25), strength=7, rough=0.3)
        G.ball((x, y - 0.04 * k, 0.11), 1.0, S, scale=(0.98 * k, 0.86 * k, 0.17 * k), seg=36)                                                     # snow mound he stands on
        for dx, z, r in ((0, 0.47, 0.54), (0.03, 1.18, 0.38), (-0.02, 1.69, 0.28)): G.ball((x + dx * k, y, z * k), r * k, S, seg=40)
        hx, hz = x - 0.02 * k, 1.69 * k
        G.cone((hx, y - 0.32 * k, hz - 0.01 * k), 0.055 * k, 0.006, 0.38 * k, G.M('carrot', (1.0, 0.42, 0.05), rough=0.5, sheen=0.3), 16, rot=(D(90), 0, 0))
        for sx in (-1, 1):
            G.ball((hx + sx * 0.105 * k, y - 0.24 * k, hz + 0.075 * k), 0.04 * k, COAL, seg=14); G.ball((hx + sx * 0.118 * k, y - 0.277 * k, hz + 0.09 * k), 0.011 * k, G.M('eye_glint', (1, 1, 1), emit=(1, 1, 1), strength=6), seg=8)
            G.ball((hx + sx * 0.175 * k, y - 0.2 * k, hz - 0.035 * k), 0.052 * k, ROSY, scale=(1.1, 0.35, 0.8), seg=12)                                  # rosy cheeks
            br = G.box((hx + sx * 0.105 * k, y - 0.255 * k, hz + 0.145 * k), (0.085 * k, 0.012 * k, 0.018 * k), COAL, rot=(0, D(sx * 16), 0))          # friendly raised eyebrows
        for j in range(-4, 5): G.ball((hx + j * 0.038 * k, y - 0.25 * k - 0.002 * k * abs(j), hz - 0.115 * k + 0.0042 * j * j * k), 0.0145 * k, COAL, seg=8)   # wide smile
        G.torus((hx, y, hz + 0.21 * k), 0.26 * k, 0.058 * k, CRM)
        for j in range(26):                                                                                                                    # full curled striped hat with a gold star
            u = j / 25.0; a = u * 3.5; R_ = 0.185 * (1 - u) ** 0.62 + 0.035
            G.ball((hx + 0.36 * k * (1 - math.cos(a)) * (0.55 + 0.45 * u), y, hz + (0.27 + 0.34 * math.sin(a) * (1 - 0.25 * u) + 0.18 * u) * k), R_ * k, RED if (j // 3) % 2 == 0 else CRM, seg=20)
        tx_, tz_ = hx + 0.725 * k, hz + 0.37 * k; G.ball((tx_, y, tz_), 0.06 * k, STAR, seg=12)
        for j in range(5): G.cone((tx_ + 0.095 * k * math.sin(D(j * 72)), y, tz_ + 0.095 * k * math.cos(D(j * 72))), 0.045 * k, 0.003, 0.13 * k, STAR, 8, rot=(0, D(j * 72), 0))
        for j in range(9):                                                                                                                     # holly crown on the brim
            a = D(j * 40 - 160); G.ball((hx + 0.27 * k * math.cos(a), y - 0.2 * k * abs(math.sin(a)) - 0.07 * k, hz + 0.24 * k + 0.02 * k * math.sin(a * 3)), 0.04 * k, GRN if j % 3 else BRY, scale=(1.5, 0.45, 0.75) if j % 3 else (0.6, 0.6, 0.6), seg=10)
        G.torus((x + 0.01 * k, y, 1.44 * k), 0.275 * k, 0.074 * k, RED)
        for j in range(7): G.torus((x + 0.01 * k, y, (1.4 + j * 0.014) * k), 0.3 * k + 0.012 * k, 0.003 * k, CRM)                                 # knit ribs
        for j in range(2):
            sx = 0.17 + j * 0.13; G.box((x + sx * k, y - 0.29 * k, 1.17 * k), (0.115 * k, 0.04 * k, 0.4 * k), RED if j == 0 else GRN, rot=(0, D(-6 - j * 5), 0)); G.box((x + sx * k, y - 0.315 * k, 1.1 * k), (0.12 * k, 0.012 * k, 0.04 * k), CRM, rot=(0, D(-6 - j * 5), 0))
            for q in range(5): G.cyl((x + (sx - 0.045 + q * 0.022) * k, y - 0.29 * k, 0.945 * k), 0.006 * k, 0.05 * k, CRM, 5)                     # scarf fringe
        for sx in (-1, 1): G.ball((x + sx * 0.08 * k, y - 0.355 * k, 1.34 * k), 0.062 * k, GLD, scale=(1.25, 0.4, 0.8), seg=12)
        G.ball((x, y - 0.385 * k, 1.34 * k), 0.032 * k, GLD, seg=10)                                                                              # gold bow
        for z_, col in ((1.22, RED), (1.07, GLD), (0.92, GRN)): G.ball((x + 0.015 * k, y - 0.37 * k, z_ * k), 0.062 * k, col, seg=16); G.ball((x + 0.015 * k + 0.018 * k, y - 0.42 * k, (z_ + 0.022) * k), 0.012 * k, GLINT0, seg=6)
        cols = [(1.0, 0.25, 0.2), (1.0, 0.8, 0.3), (0.3, 0.9, 0.5), (0.4, 0.7, 1.0)]
        for j in range(54):                                                                                                                    # holly garland + fairy lights spiralling round the belly
            u = j / 54.0; a = u * 6.283 * 1.5 - 1.2; z_ = 0.2 + 0.56 * u; r_ = 0.54 * math.sqrt(max(0.08, 1 - ((z_ - 0.47) / 0.54) ** 2)) + 0.012; px_, py_ = x + r_ * k * math.cos(a), y + r_ * k * math.sin(a)
            G.ball((px_, py_, z_ * k), 0.04 * k, GRN if j % 3 else BRY, scale=(1.35, 0.8, 0.5) if j % 3 else (0.55, 0.55, 0.55), seg=8)
            if j % 3 == 1: G.ball((px_, py_, (z_ + 0.03) * k), 0.022 * k, G.M('fairy%d' % (j % 4), (1, 1, 1), emit=cols[j % 4], strength=12), seg=8)
        def branch(p0, p1, r): G.cyl(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2), r, (Vector(p1) - Vector(p0)).length, WOOD_, 8, rot=(Vector(p1) - Vector(p0)).to_track_quat('Z', 'Y').to_euler())
        L0, L1 = (x - 0.32 * k, y, 1.28 * k), (x - 0.8 * k, y - 0.03 * k, 1.56 * k); branch(L0, L1, 0.024 * k); branch((x - 0.62 * k, y, 1.45 * k), (x - 0.73 * k, y - 0.03 * k, 1.34 * k), 0.012 * k); G.ball(L1, 0.082 * k, GRN, seg=14); G.torus((L1[0] + 0.05 * k, L1[1], L1[2] - 0.05 * k), 0.055 * k, 0.018 * k, CRM)   # waving mitten
        R0, R1 = (x + 0.34 * k, y - 0.03 * k, 1.13 * k), (x + 0.76 * k, y - 0.08 * k, 1.03 * k); branch(R0, R1, 0.024 * k); branch((x + 0.58 * k, y - 0.05 * k, 1.08 * k), (x + 0.68 * k, y - 0.05 * k, 1.2 * k), 0.012 * k); G.ball(R1, 0.082 * k, GRN, seg=14)
        lx_, lz_ = R1[0] + 0.02 * k, R1[2] - 0.25 * k; G.cyl((lx_, R1[1], lz_ + 0.15 * k), 0.008 * k, 0.15 * k, GLD, 6); G.box((lx_, R1[1], lz_), (0.13 * k, 0.13 * k, 0.17 * k), G.M('lantern_glow', (1, 0.85, 0.5), emit=(1.0, 0.72, 0.32), strength=16))
        for dz in (-0.095, 0.095): G.box((lx_, R1[1], lz_ + dz * k), (0.165 * k, 0.165 * k, 0.025 * k), GLD)
        for cx_, cy_, fl in ((-0.84, -0.34, 1), (0.78, -0.46, -1)):                                                                             # candy canes planted in the snow
            for j in range(12): G.ball(((x + cx_ * k), y + cy_ * k, (0.08 + j * 0.05) * k), 0.031 * k, RED if j % 2 else CRM, seg=10)
            for j in range(7): a = D(j * 30); G.ball((x + (cx_ + fl * (0.085 - 0.085 * math.cos(a))) * k, y + cy_ * k, (0.63 + 0.085 * math.sin(a)) * k), 0.031 * k, RED if j % 2 else CRM, seg=10)
        for gx_, gy_, gs_, gc_, rb_ in ((-0.46, -0.55, 0.2, (0.12, 0.42, 0.75), GLD), (0.42, -0.62, 0.17, (0.95, 0.7, 0.15), RED)):                 # little presents at his feet
            G.box((x + gx_ * k, y + gy_ * k, 0.12 + gs_ * k / 2), (gs_ * k,) * 3, G.M('foot_gift_%.1f' % gc_[0], gc_, rough=0.35, coat=0.4), rot=(0, 0, D(18 * gx_ / abs(gx_))))
            G.box((x + gx_ * k, y + gy_ * k - gs_ * k / 2 - 0.004, 0.12 + gs_ * k / 2), (gs_ * k * 0.18, 0.012, gs_ * k * 1.01), rb_); G.ball((x + gx_ * k, y + gy_ * k, 0.13 + gs_ * k), 0.035 * k, rb_, seg=10)
        for dx_, e_ in ((-0.75, 90), (0.55, 70)):
            sl_ = bpy.data.lights.new('snowman_key', 'POINT'); sl_.energy = e_ * k; sl_.color = (0.94, 0.96, 1.0); sl_.use_shadow = False; sl_.shadow_soft_size = 1.0
            so_ = bpy.data.objects.new('snowman_key', sl_); sc.collection.objects.link(so_); so_.location = (x + dx_ * k, y - 1.9 * k, 1.9 * k)
    snowman(4.3, -2.55, 1.0, 1)
    WOODR = G.M('sled_red', (0.86, 0.06, 0.05), rough=0.3, coat=0.8)
    SX, SY = -4.2, -2.8                                            # a real Whoville sleigh resting ON the snow, gifts sitting on its deck
    for sy in (-1, 1):
        for j in range(110):                                       # gold runners with a big curl at the front
            u = j / 109.0; rx = -0.82 + 1.5 * u; rz = 0.16
            if u > 0.72: t_ = (u - 0.72) / 0.28 * 4.4; rx = 0.42 + 0.26 * math.sin(t_); rz = 0.16 + 0.24 * (1 - math.cos(t_)) * (1 - 0.18 * t_ / 4.4)
            G.ball((SX + rx, SY + sy * 0.33, rz), 0.03, G.gold(), seg=10)
        for px_ in (-0.5, 0.25): G.cyl((SX + px_, SY + sy * 0.33, 0.27), 0.022, 0.22, G.gold(), 10)
    G.box((SX - 0.08, SY, 0.42), (1.32, 0.76, 0.1), WOODR, sub=1); G.box((SX - 0.08, SY - 0.385, 0.42), (1.34, 0.025, 0.035), G.gold())
    G.box((SX - 0.72, SY, 0.62), (0.08, 0.76, 0.42), WOODR, sub=1)                                                     # backrest
    DECK = 0.47
    for gx, gy, gz, gs, gc, rc in ((-0.36, 0.02, 0.0, 0.42, (0.08, 0.5, 0.25), (1.0, 0.82, 0.35)), (0.2, -0.04, 0.0, 0.36, (0.95, 0.68, 0.12), (0.8, 0.06, 0.07)), (-0.12, 0.0, 0.40, 0.3, (0.8, 0.06, 0.09), (0.98, 0.95, 0.88))):
        cz = DECK + gz + gs / 2; gb = G.M('ribbon_%.1f' % rc[1], rc, rough=0.35, coat=0.4)
        G.box((SX + gx, SY + gy, cz), (gs, gs, gs), G.M('gift_%.1f' % gc[0], gc, rough=0.4, sheen=0.4), rot=(0, 0, D(6 if gs > 0.35 else -12)), sub=0)
        G.box((SX + gx, SY + gy - gs / 2 - 0.002, cz), (gs * 0.16, 0.012, gs * 1.01), gb); G.box((SX + gx, SY + gy - gs / 2 - 0.002, cz), (gs * 1.01, 0.012, gs * 0.16), gb)
        for sx in (-1, 1): G.ball((SX + gx + sx * gs * 0.13, SY + gy, cz + gs / 2 + 0.035), 1.0, gb, scale=(gs * 0.16, gs * 0.06, gs * 0.1), seg=10)
    for j in range(7): G.ball((SX - 0.85 + j * 0.28, SY - 0.42 + 0.04 * (j % 2), 0.13), 0.14, S, scale=(1.5, 0.8, 0.45), seg=12)      # snow banked against the runners
    # ---- surprise: the village has sculpted our three friends in snow, gathered round the big snowman ----
    NOSEP = G.M('snow_pink', (0.96, 0.58, 0.64), rough=0.45, sss=0.3); BLK = G.M('collar_black', (0.015, 0.015, 0.02), rough=0.3, coat=0.5); SILV = G.M('bell_silver', (0.86, 0.87, 0.9), rough=0.12, metal=1.0)
    COAL_ = G.M('coal2', (0.02, 0.02, 0.025), rough=0.2, coat=0.8); GLINT = G.M('glint2', (1, 1, 1), emit=(1, 1, 1), strength=6); PRL = G.M('pearl_bead', (0.98, 0.96, 0.92), rough=0.1, coat=1.0, sss=0.2)
    def eye(px_, py_, pz_, r_, m_):
        G.ball((px_, py_, pz_), r_, m_, scale=(1, 0.55, 1.1), seg=12); G.ball((px_ + r_ * 0.3, py_ - r_ * 0.5, pz_ + r_ * 0.35), r_ * 0.27, GLINT, seg=8)
    def snow_yuki(x, y, k):                                         # Yuki: Angora ruff, plume tail, pale-blue eyes, black collar + silver bell
        z0 = 0.11; BLUE = G.M('yuki_snow_eye', (0.28, 0.5, 0.8), rough=0.03, coat=1.0)
        G.ball((x, y, z0 + 0.3 * k), 0.3 * k, S, scale=(1, 0.92, 1.18), seg=28); G.ball((x, y - 0.08 * k, z0 + 0.5 * k), 0.2 * k, S, scale=(1.08, 0.85, 0.95), seg=22)
        G.ball((x, y - 0.03 * k, z0 + 0.82 * k), 0.215 * k, S, scale=(1.1, 0.95, 0.95), seg=26)
        for sx in (-1, 1):
            G.ball((x + sx * 0.17 * k, y - 0.08 * k, z0 + 0.74 * k), 0.09 * k, S, seg=12); G.ball((x + sx * 0.1 * k, y - 0.25 * k, z0 + 0.07 * k), 0.085 * k, S, scale=(0.9, 1.3, 0.7), seg=12)
            G.cone((x + sx * 0.13 * k, y - 0.01 * k, z0 + 1.05 * k), 0.09 * k, 0.006, 0.2 * k, S, 16, rot=(D(-5), D(sx * 16), 0)); G.cone((x + sx * 0.13 * k, y - 0.05 * k, z0 + 1.04 * k), 0.052 * k, 0.004, 0.14 * k, NOSEP, 12, rot=(D(-5), D(sx * 16), 0))
            eye(x + sx * 0.085 * k, y - 0.22 * k, z0 + 0.85 * k, 0.045 * k, BLUE)
        G.ball((x, y - 0.235 * k, z0 + 0.77 * k), 0.018 * k, NOSEP, seg=8)
        G.torus((x, y - 0.03 * k, z0 + 0.65 * k), 0.15 * k, 0.018 * k, BLK); G.ball((x, y - 0.19 * k, z0 + 0.59 * k), 0.036 * k, SILV, seg=12)
        for j in range(14):
            u = j / 13.0; a = D(-30 + 205 * u); G.ball((x + (0.3 + 0.08 * u) * k * math.cos(a), y + 0.06 * k - 0.3 * k * math.sin(a) * 0.9, z0 + (0.09 + 0.03 * math.sin(u * 3)) * k), (0.055 + 0.055 * math.sin(math.pi * min(1, u * 1.2))) * k, S, seg=12)
    def snow_pearl(x, y, k):                                        # Pearl: golden retriever pose, long kind muzzle, floppy ears, tongue out, pearl necklace
        z0 = 0.11
        G.ball((x + 0.02 * k, y + 0.16 * k, z0 + 0.27 * k), 0.31 * k, S, scale=(0.9, 1.25, 0.9), seg=26); G.ball((x, y - 0.07 * k, z0 + 0.5 * k), 0.24 * k, S, scale=(0.95, 0.85, 1.25), seg=26)
        G.ball((x, y - 0.08 * k, z0 + 0.93 * k), 0.2 * k, S, scale=(1.02, 1.05, 0.92), seg=26); G.ball((x, y - 0.3 * k, z0 + 0.86 * k), 0.095 * k, S, scale=(0.92, 1.5, 0.75), seg=18)
        G.ball((x, y - 0.455 * k, z0 + 0.885 * k), 0.037 * k, COAL_, scale=(1.15, 0.8, 0.85), seg=12)
        t_ = G.ball((x, y - 0.37 * k, z0 + 0.74 * k), 0.05 * k, NOSEP, scale=(0.85, 0.55, 1.45), seg=12); t_.rotation_euler = (D(16), 0, 0)
        for sx in (-1, 1):
            e_ = G.ball((x + sx * 0.2 * k, y - 0.03 * k, z0 + 0.87 * k), 0.09 * k, S, scale=(0.55, 0.95, 1.6), seg=16); e_.rotation_euler = (D(-6), D(sx * 13), 0)
            eye(x + sx * 0.082 * k, y - 0.25 * k, z0 + 1.0 * k, 0.03 * k, COAL_); G.ball((x + sx * 0.085 * k, y - 0.32 * k, z0 + 0.07 * k), 0.08 * k, S, scale=(0.9, 1.35, 0.7), seg=12); G.cyl((x + sx * 0.085 * k, y - 0.25 * k, z0 + 0.25 * k), 0.052 * k, 0.34 * k, S, 12)
        for j in range(19):
            a = D(j * 360 / 19.0); G.ball((x + 0.185 * k * math.sin(a), y - 0.07 * k - 0.17 * k * math.cos(a), z0 + (0.73 - 0.04 * math.cos(a)) * k), 0.021 * k, PRL, seg=10)
        for j in range(12): G.ball((x + (0.1 + j * 0.026) * k, y + (0.45 + j * 0.018) * k, z0 + (0.2 + j * 0.025) * k), (0.05 + 0.03 * math.sin(j / 11.0 * 3.14)) * k, S, seg=10)      # feathered tail
    def snow_aeris(x, y, k):                                        # Aeris: little snow-elf, pointed ears, curly elf hat, glowing lantern
        z0 = 0.11; RED_ = G.M('who_red', (0.86, 0.05, 0.06), rough=0.45, sheen=0.5); GRN_ = G.M('who_green', (0.12, 0.62, 0.3), rough=0.5, sheen=0.5); CRM_ = G.M('who_cream', (0.98, 0.95, 0.88), rough=0.6, sheen=0.5)
        G.ball((x, y, z0 + 0.3 * k), 0.31 * k, S, seg=28); G.ball((x, y, z0 + 0.72 * k), 0.22 * k, S, seg=24); G.ball((x, y - 0.01 * k, z0 + 1.04 * k), 0.2 * k, S, seg=26)
        G.torus((x, y, z0 + 0.88 * k), 0.15 * k, 0.04 * k, GRN_)
        for sx in (-1, 1):
            G.cone((x + sx * 0.25 * k, y, z0 + 1.07 * k), 0.06 * k, 0.004, 0.22 * k, S, 12, rot=(0, D(sx * 76), 0)); eye(x + sx * 0.075 * k, y - 0.18 * k, z0 + 1.08 * k, 0.03 * k, COAL_)
        G.cone((x, y - 0.2 * k, z0 + 1.02 * k), 0.028 * k, 0.003, 0.13 * k, G.M('carrot', (1.0, 0.42, 0.05), rough=0.5, sheen=0.3), 10, rot=(D(90), 0, 0))
        for j in range(5): G.ball((x + (j - 2) * 0.03 * k, y - 0.185 * k, z0 + (0.955 + 0.004 * (j - 2) ** 2) * k), 0.011 * k, COAL_, seg=6)
        G.torus((x, y - 0.01 * k, z0 + 1.2 * k), 0.16 * k, 0.04 * k, CRM_)
        for j in range(14):
            u = j / 13.0; a = u * 2.9; G.ball((x - 0.28 * k * (1 - math.cos(a)) * 0.8, y, z0 + (1.27 + 0.34 * math.sin(a) + 0.12 * u) * k), (0.14 * (1 - u) ** 0.7 + 0.025) * k, RED_ if (j // 2) % 2 == 0 else GRN_, seg=14)
        G.ball((x - 0.45 * k, y, z0 + 1.5 * k), 0.05 * k, CRM_, seg=12)
        G.cyl((x + 0.31 * k, y - 0.06 * k, z0 + 0.68 * k), 0.012 * k, 0.32 * k, G.M('twig', (0.28, 0.14, 0.06), rough=0.7), 8, rot=(0, D(-68), 0))
        lx_, lz_ = x + 0.47 * k, z0 + 0.58 * k; G.box((lx_, y - 0.06 * k, lz_), (0.07 * k, 0.07 * k, 0.11 * k), G.M('lantern_glow', (1, 0.85, 0.5), emit=(1.0, 0.72, 0.32), strength=18)); G.box((lx_, y - 0.06 * k, lz_ + 0.065 * k), (0.095 * k, 0.095 * k, 0.018 * k), G.gold()); G.box((lx_, y - 0.06 * k, lz_ - 0.065 * k), (0.095 * k, 0.095 * k, 0.018 * k), G.gold())
    snow_aeris(3.2, -2.95, 0.62); snow_pearl(5.75, -2.85, 0.7)
    for gx, gy in ((-11, -3.5), (11.5, -2.5)):
        G.ball((gx, gy, 0.0), 1.0, S, scale=(1.6, 0.9, 0.55), seg=20)
    for i, (sx, (x, y)) in enumerate(((-1, (-7.2, 1.0)), (1, (7.2, 1.0)), (-1, (-14.0, 3.0)), (1, (14.0, 3.0)))):   # four strings from the tree's sides, clear of its face
        light_string(Vector((sx * 2.2, 11.5, 8.0)), Vector((x, y, 3.4)), 1.4, 26, i + 2)
    ROOTS = [bpy.data.objects['shop_' + k] for k in order]
    if VIEW == 1:
        # ---------------- the Advent tower: a crooked gingerbread countdown tower, 24 doors + brass display ----------------
        # ---------------- the Advent Gift Tower: 24 wrapped presents piled crookedly, a brass clock-gift on top, a huge bow ----------------
        AX, AY = 9.4, 6.4; gr = random.Random(24); GS = 1.45
        PAPER = [(0.75, 0.05, 0.06), (0.45, 0.85, 0.7), (0.95, 0.55, 0.68), (0.98, 0.78, 0.25), (0.25, 0.45, 0.9), (0.95, 0.93, 0.88), (0.1, 0.45, 0.25), (0.6, 0.4, 0.85)]
        RIBC = [(0.95, 0.85, 0.45), (0.85, 0.05, 0.08), (0.97, 0.96, 0.92), (0.1, 0.35, 0.2)]
        TAG = G.M('gift_tag', (0.98, 0.94, 0.82), rough=0.6); INK = G.M('tag_ink', (0.55, 0.05, 0.05), rough=0.5)
        days = list(range(1, 25)); gr.shuffle(days)
        ADVENT_DOORS = [None] * 24
        rows = [(n_, sz * GS) for n_, sz in ((4, 1.3), (4, 1.18), (4, 1.08), (3, 1.12), (3, 1.0), (2, 1.05), (2, 0.95), (2, 0.9))]
        z = 0.0; lean = 0.0; k = 0
        for n, size in rows:
            h = size * gr.uniform(0.72, 0.85); lean += gr.uniform(-0.18, 0.18)
            for i in range(n):
                w = size * gr.uniform(0.9, 1.0); d = size * 0.9
                cx = AX + lean + (i - (n - 1) / 2.0) * size * 1.04 + gr.uniform(-0.06, 0.06); cy = AY + gr.uniform(-0.15, 0.15)
                rz = D(gr.uniform(-9, 9)); cz = z + h / 2
                pm = G.M('paper_%d' % (k % 8), PAPER[k % 8], rough=0.35, sheen=0.4, coat=0.3)
                rm = G.M('ribbon_%d' % (k % 4), RIBC[(k + 1) % 4], rough=0.25, coat=0.8)
                G.box((cx, cy, cz), (w, d, h), pm, rot=(0, 0, rz), sub=0)
                G.box((cx, cy, cz), (w * 0.16, d + 0.02, h + 0.02), rm, rot=(0, 0, rz))
                G.box((cx, cy, cz), (w + 0.02, d * 0.16, h + 0.02), rm, rot=(0, 0, rz))
                if gr.random() < 0.35:                                   # little bow on some lids
                    for sx in (-1, 1): G.ball((cx + sx * 0.1, cy, z + h + 0.05), 1.0, rm, scale=(0.12, 0.06, 0.07), seg=10)
                fx = cx + w * 0.22; fy = cy - d / 2 - 0.03; fz = cz - h * 0.12                   # numbered gift tag on the front
                G.box((fx, fy, fz), (0.5, 0.02, 0.34), TAG, rot=(0, D(gr.uniform(-12, 12)), 0))
                G._text(str(days[k]), Vector((fx - 0.03, fy - 0.015, fz - 0.1)), 0.26, INK)
                ADVENT_DOORS[days[k] - 1] = Vector((fx, fy - 0.03, fz)); k += 1
            z += h
        # the clock-gift on top: brass box with the flip-digit window, wrapped with a ribbon and crowned with a huge red bow
        cz = z + 0.85; cx = AX + lean * 0.5
        BRASS = G.M('brass_clock', (0.85, 0.6, 0.25), rough=0.22, metal=1.0)
        G.box((cx, AY, cz), (5.4, 1.6, 1.7), BRASS, sub=2)
        G.box((cx, AY - 0.79, cz), (4.8, 0.06, 1.22), G.M('display_black', (0.02, 0.012, 0.008), rough=0.35))
        for sx in (-1, 1):
            G.ball((cx + sx * 2.6, AY - 0.6, cz + 0.7), 0.24, BRASS, seg=16)
            G.cone((cx + sx * 2.6, AY - 0.6, cz + 0.98), 0.24, 0.05, 0.34, BRASS, 16)
        PANEL = [Vector((cx - 2.4, AY - 0.84, cz + 0.61)), Vector((cx + 2.4, AY - 0.84, cz - 0.61))]
        BOW = G.M('bow_red', (0.75, 0.02, 0.04), rough=0.2, sheen=0.6, coat=1.0)
        G.box((cx, AY, cz), (0.6, 1.66, 1.76), BOW)
        bz = cz + 0.85
        for sx in (-1, 1):
            lp = G.torus((cx + sx * 0.75, AY - 0.1, bz + 0.6), 0.62, 0.17, BOW, rot=(D(90), D(sx * 35), 0)); lp.scale = (1.0, 0.75, 1.0)
            tl_ = G.box((cx + sx * 0.6, AY - 0.75, bz - 0.4), (0.4, 0.05, 1.4), BOW, rot=(0, D(sx * 25), 0))
        G.ball((cx, AY - 0.2, bz + 0.25), 0.36, BOW, seg=18)
        for k2 in range(60):                                                   # string lights draped down over the pile
            t = k2 / 59.0; a = -math.pi * 0.95 + t * math.pi * 0.9
            G.ball((AX + 3.9 * math.cos(a), AY + 2.0 * math.sin(a) - 0.3, 0.3 + t * (z - 0.4)), 0.06, G.bulb(G.BULB_COLS[k2 % 5]), seg=8)
        tl = bpy.data.lights.new('towerlamp', 'POINT'); tl.energy = 260; tl.color = (1.0, 0.65, 0.32)
        to = bpy.data.objects.new('towerlamp', tl); sc.collection.objects.link(to); to.location = (AX - 1.0, AY - 4.0, 4.5)
    IRON = G.M('iron', (0.03, 0.03, 0.035), rough=0.4, metal=0.7)
    for gx, gy, h, sd in ((-7.0, 3.4, 2.6, 11), (7.0, 3.4, 2.8, 12), (-2.9, 6.2, 2.2, 13), (2.9, 6.2, 2.4, 14), (-13.0, 1.0, 3.2, 15), (13.0, 1.0, 3.0, 16)):
        G.fir_tree(Vector((gx, gy, 0.0)), height=h, seed=sd)                            # little firs in the gaps
        G.ball((gx, gy, 0.05), 1.0, G.snow_mat(), scale=(1.0, 0.8, 0.25), seg=18)
    LX = 6.5 if SV >= 3 else 7.2                             # side streets: lamps in the gap, clear of the big shop signs
    for lx, ly in ((-LX, 1.0), (LX, 1.0)):                   # street lamps between houses
        G.cyl((lx, ly, 1.6), 0.06, 3.2, IRON, 14); G.box((lx, ly, 3.35), (0.32, 0.32, 0.4), G.warm_glass(8.0))
        G.frosting_cap(Vector((lx, ly, 3.58)), 0.2, 0.2, 0.09, drips=2)
        ld = bpy.data.lights.new('lamp', 'POINT'); ld.energy = 260; ld.color = (1.0, 0.6, 0.28)
        lo = bpy.data.objects.new('lamp', ld); sc.collection.objects.link(lo); lo.location = (lx, ly - 0.3, 3.3)
    ROAD = G.bumpify(G.M('packed_snow', (0.4, 0.48, 0.68), rough=1.0, sheen=0.3, sss=0.2), 6, 0.25)
    # (street surface is now the fluffy snow mesh built with the camera block)  # G.box((0, -2.2, 0.11), (40, 6.4, 0.04), ROAD)                                        # Main Street where villagers and Pip walk
    for k in range(0):                                                                   # (flat drifts removed: read as pancakes)
        x = rnd.uniform(-14, 14); y = rnd.choice((rnd.uniform(-5.2, -4.4), rnd.uniform(-0.6, 0.2), rnd.uniform(-2.6, -1.6)))
        G.ball((x, y, 0.12), 1.0, G.snow_mat(), scale=(rnd.uniform(0.6, 1.8), rnd.uniform(0.25, 0.5), 0.07), seg=14)
    for a, b in ((-7.5, -2.5), (-2.5, 2.5), (2.5, 7.5)):     # overhead swags of multicolour bulbs right in front of the lens (blurred by DOF)
        G.garland(Vector((a, -5.6, 4.9)), Vector((b, -5.6, 4.9)), sag=0.75, n=22, r=0.04)
    IRON = G.M('iron', (0.03, 0.03, 0.035), rough=0.4, metal=0.7)
    G.cyl((6.2, -4.6, 2.0), 0.07, 4.0, IRON, 16); G.box((6.2, -4.6, 4.15), (0.36, 0.36, 0.45), G.warm_glass(9.0))
    G.frosting_cap(Vector((6.2, -4.6, 4.4)), 0.22, 0.22, 0.1, drips=2)
    pl = bpy.data.lights.new('postlamp', 'POINT'); pl.energy = 220; pl.color = (1.0, 0.6, 0.28)
    po = bpy.data.objects.new('postlamp', pl); sc.collection.objects.link(po); po.location = (6.2, -4.9, 4.1)
    for x in (-12, 12):                                      # foreground framing: soft snowbank + lamp silhouettes at the edges
        G.ball((x, -1.0, 0.2), 1.0, G.snow_mat(), scale=(3.0, 1.4, 1.0), seg=24)

# ---------------- falling snow: two stacked tiles slide down one tile per loop ----------------
FL = G.M('flake', (1, 1, 1), emit=(0.9, 0.93, 1.0), strength=2.5)
snow_root = bpy.data.objects.new('snow_root', None); sc.collection.objects.link(snow_root)
TILE = 9.0
for k in range(0 if VIEW else 240):
    x, y, z = rnd.uniform(-18, 18), rnd.uniform(5, 16), rnd.uniform(0, TILE)
    for dz in (0, TILE):
        o = G.ball((x, y, z + dz), rnd.uniform(0.018, 0.04), FL, seg=6); o.parent = snow_root
snow_root.keyframe_insert('location', frame=1); snow_root.location.z = -TILE; snow_root.keyframe_insert('location', frame=N + 1)

# ---------------- lighting ----------------
w = bpy.data.worlds.new('dusk'); sc.world = w; w.use_nodes = True
G.set_in(w.node_tree.nodes['Background'], 'Color', (0.1, 0.11, 0.34, 1)); G.set_in(w.node_tree.nodes['Background'], 'Strength', 0.35)   # blue-violet skylight fill
if VIEW:
    vs = w.node_tree.nodes.new('ShaderNodeVolumeScatter'); G.set_in(vs, 'Density', 0.0012); G.set_in(vs, 'Color', (0.75, 0.8, 1.0, 1))
    w.node_tree.links.new(vs.outputs[0], w.node_tree.nodes['World Output'].inputs['Volume'])            # 9 aerial haze
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 0.9 if VIEW else 0.0; sun.color = (0.95, 0.9, 1.0); sun.angle = D(6)   # 5 low warm key: long soft shadows
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (D(76), 0, D(-35))
fill = bpy.data.lights.new('moonfill', 'SUN'); fill.energy = 0.35; fill.color = (0.45, 0.8, 0.9)
fo = bpy.data.objects.new('moonfill', fill); sc.collection.objects.link(fo); fo.rotation_euler = (D(55), 0, D(-30))

for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
ee = sc.eevee
for k, v in (('shadow_pool_size', '1024'),):
    try: setattr(ee, k, v)
    except Exception as ex: print('skip', k, ex)
FAST = MODE == 'anim'
for k, v in (('taa_render_samples', 10 if FAST else 64), ('use_raytracing', not FAST), ('use_shadows', True)):
    if hasattr(ee, k):
        try: setattr(ee, k, v)
        except Exception as ex: print('skip', k, ex)
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = 0.7
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = int(1920 * RES), int(1080 * RES)
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = N

cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 30
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = (0, 22, 4.8)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
if VIEW:
    cam.location = (0.0, -12.5, 1.6); tgt.location = (0.0, 10.0, 4.7); cd.lens = 24   # eye level, standing back in the street like a villager
    cd.dof.use_dof = True; cd.dof.focus_distance = 15.0 if VIEW < 3 else 16.0; cd.dof.aperture_fstop = 1.0 if VIEW < 3 else 2.8   # side streets: shop signs pin-sharp
    from mathutils import noise as _nz
    NX, NY = 760, 220; X0, X1, Y0, Y1 = -32.0, 32.0, -14.0, 1.0; sv, sf = [], []              # soft, pillowy snow street right up to the lens
    for j in range(NY + 1):
        sy = Y0 + (Y1 - Y0) * j / NY; snear = max(0.0, min(1.0, (-5.2 - sy) / 3.0))                # calm under the walkers, deeper drifts toward the lens
        for i in range(NX + 1):
            sx_ = X0 + (X1 - X0) * i / NX
            sv.append((sx_, sy, 0.13 - 0.09 * max(0.0, min(1.0, (sy - 0.2) / 0.8)) + 0.03 * _nz.noise(Vector((sx_ * 0.55, sy * 0.55, 1.3))) + 0.012 * _nz.noise(Vector((sx_ * 2.1, sy * 2.1, 4.0))) + snear * (0.1 * _nz.noise(Vector((sx_ * 0.8, sy * 1.1, 7.0))) + 0.06)))
    for j in range(NY):
        for i in range(NX):
            q = j * (NX + 1) + i; sf.append((q, q + 1, q + NX + 2, q + NX + 1))
    sme = bpy.data.meshes.new('street_snow'); sme.from_pydata(sv, [], sf); sme.update(); sme.polygons.foreach_set('use_smooth', [True] * len(sf)); sme.update()
    gs_ = bpy.data.objects.new('street_snow', sme); sc.collection.objects.link(gs_)
    sme.materials.append(G.fluffy_snow_mat())
else:
  for f in range(1, N + 2, 6):
    t = (f - 1) / N
    cam.location = (1.2 * math.sin(2 * math.pi * t), -6.0 + 0.4 * math.sin(4 * math.pi * t), 2.6 + 0.15 * math.cos(2 * math.pi * t))
    cam.keyframe_insert('location', frame=f)

if VIEW == 2:
    # ---------------- view 2 hero: a Christmas carousel turning behind the Carols chapel ----------------
    import bmesh as _bm
    CX, CY = 0.0, 11.0; GOLDC = G.gold()
    RS = G.M('car_red', (0.75, 0.04, 0.05), rough=0.35, coat=0.6); WS = G.M('car_cream', (0.97, 0.93, 0.85), rough=0.4, coat=0.4)
    car = bpy.data.objects.new('carousel', None); sc.collection.objects.link(car); car.location = (CX, CY, 0)
    parts = []
    parts.append(G.cyl((CX, CY, 0.35), 4.4, 0.7, RS, 48)); parts.append(G.cyl((CX, CY, 0.72), 4.5, 0.08, GOLDC, 48))
    parts.append(G.cyl((CX, CY, 3.9), 0.55, 6.4, G.M('mirror_col', (0.9, 0.85, 0.7), rough=0.08, metal=1.0), 24))
    bm = _bm.new(); _bm.ops.create_cone(bm, cap_ends=True, segments=32, radius1=4.9, radius2=0.25, depth=3.8)
    for f in bm.faces:                                                    # red / cream striped canopy
        c = f.calc_center_median(); a = math.atan2(c.y, c.x); f.material_index = int((a + math.pi) / (2 * math.pi) * 16) % 2
    me = bpy.data.meshes.new('canopy'); bm.to_mesh(me); bm.free()
    cn = bpy.data.objects.new('canopy', me); sc.collection.objects.link(cn); cn.location = (CX, CY, 8.85)
    me.materials.append(RS); me.materials.append(WS); G.keep(cn, None, True, 1); parts.append(cn)
    for k in range(32):                                                   # scalloped valance + bulbs round the canopy rim
        a = 2 * math.pi * k / 32
        parts.append(G.ball((CX + 4.85 * math.cos(a), CY + 4.85 * math.sin(a), 6.95), 0.32, RS if k % 2 else WS, seg=12))
        parts.append(G.ball((CX + 4.95 * math.cos(a + 0.1), CY + 4.95 * math.sin(a + 0.1), 7.2), 0.09, G.bulb((1.0, 0.8, 0.45)), seg=8))
    for k in range(16):                                                   # bulbs up each canopy rib
        a = 2 * math.pi * k / 16
        for j in range(1, 7):
            t = j / 7.0; parts.append(G.ball((CX + 4.7 * (1 - t) * math.cos(a), CY + 4.7 * (1 - t) * math.sin(a), 7.15 + 2.5 * t), 0.07, G.bulb(G.BULB_COLS[(k + j) % 5]), seg=6))
    parts.append(G.ball((CX, CY, 10.8), 0.45, GOLDC, seg=18))
    SL = [G.M('sleigh_%d' % i, c, rough=0.3, coat=0.8) for i, c in enumerate(((0.75, 0.04, 0.05), (0.1, 0.45, 0.25), (0.2, 0.35, 0.8), (0.95, 0.75, 0.2)))]
    for k in range(10):                                                   # gold poles with little sleighs, bobbing as it turns
        a = 2 * math.pi * k / 10; px_, py_ = CX + 3.4 * math.cos(a), CY + 3.4 * math.sin(a)
        parts.append(G.cyl((px_, py_, 3.9), 0.06, 6.3, GOLDC, 10))
        sl = G.box((px_, py_, 2.1 + 0.4 * math.sin(3 * a)), (1.1, 0.6, 0.55), SL[k % 4], rot=(0, 0, a + math.pi / 2), sub=2); parts.append(sl)
        parts.append(G.torus((px_, py_, 2.45 + 0.4 * math.sin(3 * a)), 0.35, 0.05, GOLDC, rot=(D(90), 0, a + math.pi / 2)))
    for o in parts:
        if o.parent is None: o.parent = car; o.location -= Vector((CX, CY, 0))
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    car.keyframe_insert('rotation_euler', frame=1); car.rotation_euler.z = D(-36); car.keyframe_insert('rotation_euler', frame=N + 1)   # one pole-step per loop: seamless
    for fc in car.animation_data.action.fcurves if hasattr(car.animation_data.action, 'fcurves') else []:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    cl = bpy.data.lights.new('carousel_glow', 'POINT'); cl.energy = 1800; cl.color = (1.0, 0.68, 0.35); cl.shadow_soft_size = 2
    co = bpy.data.objects.new('carousel_glow', cl); sc.collection.objects.link(co); co.location = (CX, CY - 5.5, 5.0)

BAKERY = None
if VIEW == 2:                                        # bakery stall between Apple TV and Spotify: the baker stands behind the counter
    bx, by = -6.6, -0.4; BAKERY = (bx, by)
    cream = G.wood('stall_cream', (0.95, 0.88, 0.72)); red = G.painted('stall_red', (0.8, 0.08, 0.06))
    G.box((bx, by, 0.42), (1.9, 0.7, 0.84), cream)
    G.box((bx, by - 0.36, 0.45), (1.92, 0.03, 0.6), red)
    G.box((bx, by, 0.87), (2.05, 0.82, 0.06), G.gingerbread())
    crust = G.M('crust', (0.62, 0.3, 0.08), rough=0.6, sheen=0.4)
    for k in range(7):
        G.ball((bx - 0.8 + k * 0.26, by - 0.12 + (k % 2) * 0.18, 0.95), 1.0, crust, scale=(0.12, 0.07, 0.06), seg=14)
    for k in range(3):
        G.cyl((bx - 0.6 + k * 0.6, by + 0.25, 0.93), 0.14, 0.05, G.M('pie', (0.75, 0.4, 0.12), rough=0.5), 24)
    for sx in (-0.9, 0.9):
        G.cyl((bx + sx, by - 0.3, 1.5), 0.04, 1.3, red, 12); G.cyl((bx + sx, by + 0.38, 1.5), 0.04, 1.3, red, 12)
    G.awning(Vector((bx, by + 0.4, 2.2)), 2.3, 1.0)
    G.box((bx, by + 0.4, 2.55), (1.4, 0.06, 0.36), red)
    cu = bpy.data.curves.new('sign', 'FONT'); cu.body = 'Bakery'; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 0.28; cu.extrude = 0.01
    so_ = bpy.data.objects.new('sign', cu); sc.collection.objects.link(so_); so_.location = (bx, by + 0.36, 2.55); so_.rotation_euler = (D(90), 0, 0)
    so_.data.materials.append(G.M('sign_txt', (1.0, 0.92, 0.75), emit=(1.0, 0.85, 0.55), strength=3))
    G.garland(Vector((bx - 0.95, by - 0.38, 0.8)), Vector((bx + 0.95, by - 0.38, 0.8)), sag=0.12)
    bl = bpy.data.lights.new('bakery', 'POINT'); bl.energy = 180; bl.color = (1.0, 0.65, 0.35)
    bo = bpy.data.objects.new('bakery', bl); sc.collection.objects.link(bo); bo.location = (bx, by - 0.8, 1.9)
    if 'anchors_extra' not in dir(): pass

YUKI_OLD = os.environ.get('YUKI_FUR') != '1'          # smooth (no-fur) Yuki is the approved look; YUKI_FUR=1 = the fur experiment
YUKI_LOC, YUKI_ROT, YUKI_SCALE = (2.4, 2.3, 0.11), 10, 2.0
if VIEW == 1:                                        # Yuki: a white Turkish Angora sitting in the snow beside the Nativity, with her name board
    cx, cy = 2.45, 2.3
    _before = set(bpy.data.objects.keys())
    fur = G.M('yuki_fur', (0.98, 0.98, 0.97), rough=0.85, sheen=1.0, sss=0.35)
    nt = fur.node_tree; bs = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 140; nz.inputs['Detail'].default_value = 10
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.45
    nt.links.new(nz.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], bs.inputs['Normal'])
    pink = G.M('yuki_pink', (0.95, 0.62, 0.66), rough=0.6, sss=0.3)
    s = 1.0
    if YUKI_OLD:                                                # the old ball-model Yuki (now rendered with real fur as her own layer)
        def fb(dx, dy, z, sc_, m=fur, rot=(0, 0, 0)):
            G.ball((cx + dx, cy + dy, z), 1.0, m, scale=sc_, seg=28)
            if rot != (0, 0, 0): bpy.context.object.rotation_euler = rot
        fb(0, 0.08, 0.16, (0.13, 0.2, 0.16), rot=(D(-25), 0, 0))       # body: upright sitting, back sloping down to the haunch
        fb(0, 0.16, 0.09, (0.14, 0.15, 0.09))                           # haunches spread on the snow
        fb(0, -0.05, 0.26, (0.1, 0.08, 0.11))                           # chest ruff (Angora mane)
        for sx in (-1, 1):
            fb(0.045 * sx, -0.06, 0.12, (0.032, 0.03, 0.12))            # front legs
            fb(0.05 * sx, -0.11, 0.025, (0.038, 0.055, 0.028))          # front paws
        fb(0, -0.08, 0.43, (0.13, 0.11, 0.11))                          # head
        fb(0, -0.17, 0.4, (0.055, 0.045, 0.04))                         # muzzle
        for sx in (-1, 1):
            fb(0.085 * sx, -0.1, 0.4, (0.055, 0.05, 0.055))             # cheek ruffs
            for m_, r_, d_, dz in ((fur, 0.05, 0.13, 0.0), (pink, 0.03, 0.09, -0.005)):
                bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r_, depth=d_, location=(cx + 0.075 * sx, cy - 0.07 - (0.012 if m_ is pink else 0), 0.55 + dz))
                e = bpy.context.object; e.rotation_euler = (D(-10), D(20 * sx), 0); e.data.materials.append(m_); bpy.ops.object.shade_smooth(); G.PARTS.append(e)
            eye = G.M('yuki_eye_' + ('a' if sx < 0 else 'b'), (0.42, 0.58, 0.78), rough=0.05)
            G.ball((cx + 0.048 * sx, cy - 0.175, 0.455), 1.0, eye, scale=(0.022, 0.012, 0.017), seg=12)
            G.ball((cx + 0.048 * sx, cy - 0.183, 0.455), 1.0, G.M('yuki_pupil', (0.01, 0.01, 0.01), rough=0.05), scale=(0.006, 0.006, 0.014), seg=10)
        G.ball((cx, cy - 0.215, 0.415), 1.0, pink, scale=(0.014, 0.01, 0.01), seg=10)   # nose
        for k in range(16):                                               # one smooth plume: out from the back, sweeping round the paws
            u = k / 15.0; a = D(80 - 200 * u); r = 0.2
            G.ball((cx + r * math.cos(a) + 0.02, cy + 0.1 - r * math.sin(a) * 0.9, 0.04 + 0.02 * math.sin(math.pi * u)), 1.0, fur, scale=(0.035 + 0.035 * math.sin(math.pi * min(1, u * 1.3)),) * 3, seg=16)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.016, location=(cx, cy - 0.06, 0.33))
        red = G.M('yuki_collar', (0.62, 0.02, 0.04), rough=0.28, sheen=0.6)            # red satin ribbon
        col_ = bpy.context.object; col_.rotation_euler = (D(65), 0, 0); col_.scale = (1, 1, 1.25); col_.data.materials.append(red); G.PARTS.append(col_)
        for sx in (-1, 1):                                                              # little bow on the side of the neck
            G.ball((cx + 0.045 * sx, cy - 0.145, 0.33), 1.0, red, scale=(0.032, 0.012, 0.02), seg=14); bpy.context.object.rotation_euler = (0, D(25 * sx), 0)
        G.ball((cx, cy - 0.145, 0.33), 1.0, red, scale=(0.012, 0.013, 0.014), seg=12)
        gold = G.M('yuki_bell', (1.0, 0.72, 0.25), rough=0.15, metal=1.0)
        G.ball((cx, cy - 0.16, 0.28), 1.0, gold, scale=(0.03,) * 3, seg=20)                  # golden bell
        bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.004, location=(cx, cy - 0.16, 0.28)); r_ = bpy.context.object; r_.data.materials.append(gold); G.PARTS.append(r_)
        G.ball((cx, cy - 0.188, 0.268), 1.0, G.M('yuki_slot', (0.05, 0.03, 0.01), rough=0.5), scale=(0.016, 0.004, 0.004), seg=10)   # bell slot
    # name board on a little stake, angled to camera
    bdx, bdy = cx + (0.55 if YUKI_OLD else 0.85), cy - 0.15
    wood_ = G.wood('yuki_board', (0.55, 0.3, 0.14))
    G.cyl((bdx, bdy + 0.02, 0.15), 0.02, 0.5, wood_, 10)
    G.box((bdx, bdy, 0.42), (0.6, 0.04, 0.26), wood_, rot=(0, 0, D(-8)))
    G.box((bdx, bdy + 0.005, 0.58), (0.64, 0.08, 0.05), G.M('yuki_snowcap', (0.95, 0.97, 1.0), rough=0.6, sss=0.5), rot=(0, 0, D(-8)))
    cu = bpy.data.curves.new('yuki', 'FONT'); cu.body = 'Yuki'; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 0.2; cu.extrude = 0.008
    yo = bpy.data.objects.new('yuki_txt', cu); sc.collection.objects.link(yo); yo.location = (bdx, bdy - 0.025, 0.42); yo.rotation_euler = (D(90), 0, D(-8))
    yo.data.materials.append(G.M('yuki_ink', (1.0, 0.95, 0.85), emit=(1.0, 0.9, 0.7), strength=1.5))
    yk = bpy.data.objects.new('yuki_root', None); sc.collection.objects.link(yk); yk.location = (cx, cy, 0)
    bpy.context.view_layer.update()
    for nm in set(bpy.data.objects.keys()) - _before:
        o = bpy.data.objects[nm]
        if o is yk or o.parent is not None: continue
        mw = o.matrix_world.copy(); o.parent = yk; o.matrix_parent_inverse = yk.matrix_world.inverted()
    yk.scale = (1.7, 1.7, 1.7); yk.rotation_euler = (0, 0, D(28))
    yl = bpy.data.lights.new('yuki_key', 'POINT'); yl.energy = 60; yl.color = (1.0, 0.86, 0.7); yl.shadow_soft_size = 0.6; yl.use_shadow = False
    ylo = bpy.data.objects.new('yuki_key', yl); sc.collection.objects.link(ylo); ylo.location = (cx - 0.6, cy - 1.6, 1.4)
    if True:                                             # cool rim from behind: separates her white coat from the white snow
        rl = bpy.data.lights.new('yuki_rim', 'POINT'); rl.energy = 45; rl.color = (0.75, 0.85, 1.0); rl.shadow_soft_size = 0.4; rl.use_shadow = False
        rlo = bpy.data.objects.new('yuki_rim', rl); sc.collection.objects.link(rlo); rlo.location = (cx + 0.5, cy + 1.3, 1.7)

if VIEW:                                                   # screen-space anchors for the TV app (1920x1080)
    import json
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    def px(co):
        v = world_to_camera_view(sc, cam, co); return [round(v.x * 1920, 1), round((1 - v.y) * 1080, 1)]
    out = {'shops': []}
    for key, root in zip(order, ROOTS):
        if key.startswith('cottage'): continue               # houses, not shops: no focus target
        xs, ys = [], []
        for o in root.children_recursive:
            if o.type != 'MESH': continue
            for c in o.bound_box:
                p = px(o.matrix_world @ Vector(c)); xs.append(p[0]); ys.append(p[1])
        out['shops'].append({'key': key, 'rect': [min(xs), min(ys), max(xs), max(ys)], 'base': px(root.matrix_world @ Vector((0, -0.55, 0)))})
    out['lanes'] = []                                       # where villagers walk: ground line + pixels per metre at each depth
    pg0, pg1 = px(Vector((0, -5.9, 0.0))), px(Vector((0, -5.9, 1.0)))
    out['pip'] = {'y': -5.9, 'ground': pg0[1], 'ppm': round(pg0[1] - pg1[1], 1)}   # Pip's spot: in front of every lane, so the DOM overlay is depth-correct
    for ly in (-3.4, -4.1, -4.9):                         # lanes in front of the props (y > -3.1) and behind Pip
        g0, g1 = px(Vector((0, ly, 0.12))), px(Vector((0, ly, 1.12)))
        out['lanes'].append({'y': ly, 'ground': g0[1], 'ppm': round(g0[1] - g1[1], 1), 'xl': px(Vector((-14, ly, 0.12)))[0], 'xr': px(Vector((14, ly, 0.12)))[0]})
    if BAKERY:                                             # baker stands behind the counter: sprite is cut at the counter's front edge
        g0, g1 = px(Vector((BAKERY[0], BAKERY[1] + 0.75, 0))), px(Vector((BAKERY[0], BAKERY[1] + 0.75, 1)))
        out['bakery'] = {'x': g0[0], 'ground': g0[1], 'ppm': round(g0[1] - g1[1], 1), 'counter': px(Vector((BAKERY[0], BAKERY[1] - 0.41, 0.9)))[1]}
    if VIEW == 1:
        out['panel'] = [px(PANEL[0]), px(PANEL[1])]; out['doors'] = [px(d) for d in ADVENT_DOORS]
    json.dump(out, open(os.path.join(OUT, 'anchors_v%d.json' % VIEW), 'w'), indent=1); print('ANCHORS', out)

if MODE == 'depth':                                       # camera distance per pixel (metres / 60) for occlusion masks: lets Santa pass behind the app houses
    dm = bpy.data.materials.new('depth'); dm.use_nodes = True; nt = dm.node_tree; nt.nodes.clear()
    cdn = nt.nodes.new('ShaderNodeCameraData'); dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = 60.0
    em = nt.nodes.new('ShaderNodeEmission'); ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(cdn.outputs['View Distance'], dv.inputs[0]); nt.links.new(dv.outputs[0], em.inputs['Strength']); nt.links.new(em.outputs[0], ou.inputs[0])
    sc.view_layers[0].material_override = dm; wd = bpy.data.worlds.new('depthw'); wd.use_nodes = True; G.set_in(wd.node_tree.nodes['Background'], 'Color', (1, 1, 1, 1)); G.set_in(wd.node_tree.nodes['Background'], 'Strength', 1.0); sc.world = wd
    cd.dof.use_dof = False; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.eevee.taa_render_samples = 16
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'BW'; sc.render.image_settings.color_depth = '16'
    sc.frame_set(1); sc.render.filepath = os.path.join(OUT, 'depth.png'); bpy.ops.render.render(write_still=True)
elif MODE == 'yuki':                                       # Yuki's own layer: real fur in Cycles, everything else held out, snow catches her shadow
    import json, yuki_cat
    from bpy_extras.object_utils import world_to_camera_view
    YF = int(os.environ.get('YUKI_FRAMES', '90')); YFPS = 15
    yroot, yparts = yuki_cat.build(YUKI_LOC, D(YUKI_ROT), YUKI_SCALE)
    yuki_cat.animate(yparts, YF, YFPS)
    mine = set(o.name for o in yparts['all']) | {yroot.name}
    for o in sc.objects:
        if o.name in mine or o.type in ('LIGHT', 'CAMERA', 'EMPTY'): continue
        if o.name == 'street_snow': o.is_shadow_catcher = True
        else: o.is_holdout = True; o.visible_shadow = False      # the snow catches only Yuki's own shadow
    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in yparts['all']:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            v = world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)); xs.append(v.x); ys.append(v.y)
    pad = 0.035; x0, x1, y0, y1 = max(0, min(xs) - pad), min(1, max(xs) + pad), max(0, min(ys) - pad), min(1, max(ys) + pad * 1.6)
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for d_ in pr.devices: d_.use = True
        sc.cycles.device = 'GPU'
    except Exception as ex: print('GPU?', ex)
    sc.cycles.samples = int(os.environ.get('YUKI_SAMPLES', '128')); sc.cycles.use_denoising = True; sc.render.use_persistent_data = True
    sc.render.film_transparent = True; sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, y0, y1
    W_, H_ = sc.render.resolution_x, sc.render.resolution_y
    json.dump({'x': int(x0 * W_), 'y': int((1 - y1) * H_), 'fps': YFPS, 'frames': YF}, open(os.path.join(OUT, 'yuki_layer.json'), 'w'))
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.frame_start, sc.frame_end = 1, YF; sc.render.filepath = os.path.join(OUT, 'yk_')
    bpy.ops.render.render(animation=True)
elif MODE == 'stand':                                      # Aeris's ticket stand as its own layer: everything else held out, snow catches its shadow
    import json, ticket_stand
    from bpy_extras.object_utils import world_to_camera_view
    SX, SY = [float(v) for v in os.environ.get('STAND_AT', '112,1052').split(',')]
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]          # tr, br, bl, tl
    u, v = SX / 1920.0, SY / 1080.0; pt = fr[3].lerp(fr[0], u).lerp(fr[2].lerp(fr[1], u), v)
    org = cam.matrix_world.translation; hit, gloc, *_ = sc.ray_cast(dg, org, (pt - org).normalized())
    print('STAND GROUND', hit, gloc)
    sroot, sobjs, corners = ticket_stand.build(gloc, org)
    mine = set(o.name for o in sobjs) | {sroot.name}
    for o in sc.objects:
        if o.name in mine or o.type in ('LIGHT', 'CAMERA', 'EMPTY'): continue
        if o.name == 'street_snow': o.is_shadow_catcher = True
        else: o.is_holdout = True; o.visible_shadow = False
    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in sobjs:
        if o.type not in ('MESH', 'FONT'): continue
        for c in o.bound_box:
            q = world_to_camera_view(sc, cam, o.matrix_world @ Vector(c)); xs.append(q.x); ys.append(q.y)
    pad = 0.02; x0, x1, y0, y1 = max(0, min(xs) - pad), min(1, max(xs) + pad), max(0, min(ys) - pad * 2), min(1, max(ys) + pad)
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for d_ in pr.devices: d_.use = True
        sc.cycles.device = 'GPU'
    except Exception as ex: print('GPU?', ex)
    sc.cycles.samples = int(os.environ.get('STAND_SAMPLES', '160')); sc.cycles.use_denoising = True
    sc.render.film_transparent = True; sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, y0, y1
    W_, H_ = sc.render.resolution_x, sc.render.resolution_y
    bd = [[round(world_to_camera_view(sc, cam, c).x * W_, 1), round((1 - world_to_camera_view(sc, cam, c).y) * H_, 1)] for c in corners]
    json.dump({'x': int(x0 * W_), 'y': int((1 - y1) * H_), 'board': bd}, open(os.path.join(OUT, 'stand.json'), 'w'))
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.frame_set(1); sc.render.filepath = os.path.join(OUT, 'stand.png'); bpy.ops.render.render(write_still=True)
elif MODE == 'anchors': pass                               # positions only, no render
elif MODE == 'still':
    sc.frame_set(1); sc.render.filepath = os.path.join(OUT, 'village_still.png'); bpy.ops.render.render(write_still=True)
else:
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('VILLAGE DONE', OUT)
