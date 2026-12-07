"""Nativity creche diorama for Main Street: stone back wall, timber frame, real straw thatch (hair strands),
hanging lantern, hooded carved figurines (Mary, Joseph, angel), manger with glowing baby, woolly sheep.
Used by ginger_tiles.py (BUILD['nativity']). Run alone for a close-up preview:
Blender -b --factory-startup --python tools/blender/nativity.py -- <out.png> <samples>
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__':
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
import ginger_lib as G
from ginger_lib import D

R = random.Random(7)

# ---------------- materials ----------------
def stone_mat():
    if 'creche_stone' in G.MATS: return G.MATS['creche_stone']
    m = bpy.data.materials.new('creche_stone'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    oi = nt.nodes.new('ShaderNodeObjectInfo'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.13, 0.095, 0.07, 1); ramp.color_ramp.elements[1].color = (0.4, 0.31, 0.22, 1)
    nt.links.new(oi.outputs['Random'], ramp.inputs['Fac'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); G.set_in(nz, 'Scale', 18); G.set_in(nz, 'Detail', 8)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; G.set_in(mix, 'Factor', 0.45)
    nt.links.new(ramp.outputs['Color'], mix.inputs[6]); nt.links.new(nz.outputs['Color'], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs['Base Color']); G.set_in(b, 'Roughness', 0.85)
    bn = nt.nodes.new('ShaderNodeBump'); G.set_in(bn, 'Strength', 0.6)
    nt.links.new(nz.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    G.MATS['creche_stone'] = m; return m

def cloth(name, col, sheen=0.8):
    return G.bumpify(G.M(name, col, rough=0.8, sheen=sheen), 60, 0.12)

def skin(): return G.M('creche_skin', (0.72, 0.5, 0.38), rough=0.55, sss=0.25)

def straw_mat(name='straw_hair', col=(0.62, 0.45, 0.2)):
    return G.M(name, col, rough=0.6, sheen=0.3)

# ---------------- mesh helpers ----------------
def lathe(name, prof, m, folds=0, amp=0.0, seed=0, n=56, solid=0.0, sub=1):
    """Surface of revolution around Z. prof = [(r, z, gap_deg)]; gap opens the front (-Y) for mantles/hoods."""
    rnd = random.Random(seed); ph1, ph2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    zt = max(p[1] for p in prof); bm = bmesh.new(); rings = []
    closed = all(p[2] == 0 for p in prof)
    for r, z, gap in prof:
        ring = []; cnt = n if closed else n
        for j in range(cnt):
            if closed: th = 2 * math.pi * j / n
            else:
                g = math.radians(gap); th = -math.pi / 2 + g / 2 + (2 * math.pi - g) * j / (n - 1)
            k = amp * (1 - z / zt) ** 0.8 if zt > 0 else 0
            f = 1 + k * (0.7 * math.sin(folds * th + ph1) + 0.3 * math.sin(2.3 * folds * th + ph2))
            ring.append(bm.verts.new((r * f * math.cos(th), r * f * math.sin(th), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        L = len(a)
        for j in range(L if closed else L - 1):
            j2 = (j + 1) % L
            try: bm.faces.new((a[j], a[j2], b[j2], b[j]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = G.mesh_obj(name, bm)
    if solid:
        s = o.modifiers.new('solid', 'SOLIDIFY'); s.thickness = solid; s.offset = -1
    return G.keep(o, m, True, sub)

def limb(p1, p2, r1, r2, m, verts=14):
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1
    o = G.cone((p1 + p2) / 2, r1, r2, d.length, m, verts)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o

def slab(name, center, size, rot, m):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    mat = Matrix.Translation(center) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return G.keep(G.mesh_obj(name, bm), m, False)

def quad(name, corners, m):
    bm = bmesh.new(); bm.faces.new([bm.verts.new(c) for c in corners])
    return G.keep(G.mesh_obj(name, bm), m, False)

def hair(o, hm, count, length, normal=1.0, align=(0, 0, 0), rand=0.2, children=6, radius=0.0025,
         clump=0.0, rough=0.0, curl=0.0, seed=1, show_emitter=True):
    if hm.name not in [s.name for s in o.data.materials]: o.data.materials.append(hm)
    md = o.modifiers.new('hair', 'PARTICLE_SYSTEM'); psys = o.particle_systems[-1]; psys.seed = seed
    p = psys.settings; p.type = 'HAIR'; p.count = count; p.use_advanced_hair = True
    mag = math.sqrt(normal ** 2 + sum(a * a for a in align)) + rand * 0.5; k = length / 4.0 / max(mag, 1e-6)
    p.normal_factor = normal * k; p.object_align_factor = tuple(a * k for a in align); p.factor_random = rand * k
    p.length_random = 0.35; p.material_slot = hm.name; o.show_instancer_for_render = show_emitter
    p.child_type = 'INTERPOLATED' if children else 'NONE'; p.child_percent = p.rendered_child_count = children
    p.child_radius = 0.06; p.clump_factor = clump; p.roughness_2 = rough; p.roughness_endpoint = rough * 0.5
    if curl: p.kink = 'CURL'; p.kink_amplitude = curl; p.kink_frequency = 3.0
    p.radius_scale = radius; p.root_radius = 1.0; p.tip_radius = 0.35; p.display_step = 3; p.render_step = 4
    return psys

def rig(children, loc, yaw):
    e = bpy.data.objects.new('grp', None); G.sc.collection.objects.link(e); G.PARTS.append(e)
    for c in children: c.parent = e
    e.location = loc; e.rotation_euler = (0, 0, D(yaw)); return e

def collect(fn):
    n0 = len(G.PARTS); fn(); return G.PARTS[n0:]

def hood_profile(hz, hr, gap_head, below):
    """Hood arc around the head (centre hz, radius hr), then the mantle falling to the ground."""
    pts = []
    for a in (82, 60, 35, 10, -15, -40):
        pts.append((hr * math.cos(math.radians(a)) + 0.004, hz + hr * math.sin(math.radians(a)), gap_head))
    return [(0.012, hz + hr * 1.02, gap_head)] + pts + below

def face(hz, hr, m_skin, tilt=0.0, beard=None):
    head = G.ball((0, 0, hz), hr, m_skin, scale=(0.92, 0.95, 1.08), seg=24)
    G.ball((0, -hr * 0.95, hz - hr * 0.08), hr * 0.17, m_skin, scale=(0.8, 1.0, 1.1), seg=12)  # nose
    for sx in (-1, 1):  # carved closed eyes / brow shadow
        G.ball((sx * hr * 0.36, -hr * 0.84, hz + hr * 0.12), hr * 0.16, G.M('creche_lid', (0.5, 0.33, 0.25), rough=0.7), scale=(1.2, 0.4, 0.45), seg=10)
    if beard:
        bm = G.bumpify(G.M('beard_%s' % beard[0], beard[1], rough=0.9, sheen=0.4), 120, 0.4)
        G.ball((0, -hr * 0.55, hz - hr * 0.62), hr * 0.62, bm, scale=(1.0, 0.8, 1.15), seg=16)
        G.ball((0, -hr * 0.88, hz - hr * 0.3), hr * 0.3, bm, scale=(1.6, 0.6, 0.5), seg=10)

# ---------------- figures (built facing -Y around the origin) ----------------
def mary():
    BL, RED, CREAM = cloth('mary_blue', (0.08, 0.2, 0.5)), cloth('mary_red', (0.5, 0.1, 0.07)), cloth('mary_cream', (0.85, 0.78, 0.66))
    sk = lathe('mary_skirt', [(0.0, 0.0, 0), (0.17, 0.0, 0), (0.168, 0.03, 0), (0.14, 0.1, 0), (0.105, 0.17, 0), (0.085, 0.22, 0), (0.0, 0.235, 0)], RED, 9, 0.1, 1)
    sk.scale = (1, 1.25, 1); sk.location.y = 0.03
    lathe('mary_body', [(0.088, 0.2, 0), (0.078, 0.3, 0), (0.064, 0.37, 0), (0.04, 0.4, 0), (0.0, 0.41, 0)], CREAM, 6, 0.05, 2)
    hz, hr = 0.455, 0.046
    face(hz, hr, skin())
    G.ball((0, 0.01, hz + 0.012), hr * 1.12, cloth('veil_white', (0.92, 0.9, 0.86)), scale=(1, 1, 1.05), seg=18)        # inner veil
    mt = lathe('mary_mantle', hood_profile(hz, hr * 1.3, 105, [(0.075, 0.37, 90), (0.105, 0.3, 80), (0.14, 0.18, 80), (0.18, 0.05, 70), (0.19, 0.0, 70)]),
               BL, 11, 0.12, 3, solid=0.008)
    mt.scale = (1, 1.18, 1); mt.location.y = 0.02
    for sx in (-1, 1):
        limb((sx * 0.07, 0.0, 0.37), (sx * 0.035, -0.06, 0.31), 0.02, 0.03, BL)
        limb((sx * 0.035, -0.06, 0.31), (sx * 0.01, -0.085, 0.36), 0.03, 0.028, BL)
        G.ball((sx * 0.007, -0.096, 0.375), 0.015, skin(), scale=(0.6, 1.0, 1.4), seg=12)

def joseph():
    TAN, BROWN, ROPE = cloth('jo_tan', (0.5, 0.37, 0.22)), cloth('jo_brown', (0.3, 0.13, 0.06)), G.M('rope', (0.5, 0.38, 0.22), rough=0.9)
    lathe('jo_robe', [(0.0, 0.0, 0), (0.12, 0.0, 0), (0.118, 0.03, 0), (0.095, 0.2, 0), (0.08, 0.36, 0), (0.074, 0.47, 0), (0.06, 0.52, 0), (0.03, 0.545, 0), (0.0, 0.55, 0)], TAN, 9, 0.09, 4)
    G.torus((0, 0, 0.34), 0.08, 0.008, ROPE)
    hz, hr = 0.6, 0.05
    face(hz, hr, skin(), beard=('jo', (0.3, 0.22, 0.16)))
    lathe('jo_cloak', hood_profile(hz, hr * 1.35, 115, [(0.08, 0.5, 70), (0.1, 0.42, 60), (0.115, 0.25, 55), (0.13, 0.05, 50), (0.135, 0.0, 50)]),
          BROWN, 10, 0.1, 5, solid=0.008)
    limb((0.08, 0.0, 0.5), (0.11, -0.04, 0.43), 0.03, 0.026, TAN); limb((0.11, -0.04, 0.43), (0.13, -0.075, 0.47), 0.026, 0.02, TAN)
    G.ball((0.13, -0.085, 0.475), 0.018, skin(), scale=(1, 0.9, 1.2), seg=12)
    G.cyl((0.13, -0.085, 0.42), 0.009, 0.84, G.frame_wood(), 10)                        # staff
    limb((-0.08, 0.0, 0.5), (-0.1, -0.05, 0.42), 0.03, 0.026, TAN); limb((-0.1, -0.05, 0.42), (-0.06, -0.1, 0.43), 0.026, 0.02, TAN)
    G.ball((-0.055, -0.11, 0.435), 0.018, skin(), scale=(1, 0.8, 1.1), seg=12)        # open hand toward the child

def angel():
    WHITE, GREEN = cloth('angel_white', (0.9, 0.88, 0.82), 1.0), cloth('angel_sage', (0.42, 0.5, 0.42))
    lathe('angel_robe', [(0.0, 0.0, 0), (0.11, 0.0, 0), (0.108, 0.03, 0), (0.085, 0.2, 0), (0.07, 0.38, 0), (0.06, 0.45, 0), (0.03, 0.475, 0), (0.0, 0.48, 0)], GREEN, 10, 0.08, 6)
    G.torus((0, 0, 0.36), 0.072, 0.006, G.gold())
    hz, hr = 0.525, 0.044
    face(hz, hr, skin())
    HAIR = G.bumpify(G.M('angel_hair', (0.72, 0.5, 0.22), rough=0.6, sheen=0.5), 90, 0.5)
    G.ball((0, 0.012, hz + 0.008), hr * 1.12, HAIR, scale=(1.0, 1.0, 1.05), seg=18)
    G.ball((0, 0.03, hz - 0.035), hr * 0.9, HAIR, scale=(1.0, 0.7, 1.2), seg=14)
    for sx in (-1, 1):
        limb((sx * 0.065, 0, 0.44), (sx * 0.03, -0.06, 0.37), 0.02, 0.03, GREEN); limb((sx * 0.03, -0.06, 0.37), (sx * 0.008, -0.085, 0.41), 0.03, 0.028, GREEN)
        G.ball((sx * 0.006, -0.094, 0.42), 0.014, skin(), scale=(0.6, 1.0, 1.4), seg=12)
        FEATHER = G.M('feather', (0.95, 0.93, 0.88), rough=0.5, sheen=1.0, sss=0.2)
        for row, (lm, off) in enumerate(((1.0, 0.0), (0.62, -0.006), (0.36, -0.012))):
            for k in range(14):
                t = k / 13.0
                root = Vector((sx * (0.035 + 0.19 * t), 0.075 + 0.05 * t + off, 0.42 + 0.3 * math.sin(t * math.pi * 0.62) + row * 0.012))
                L = (0.07 + 0.22 * t) * lm
                f = G.ball(root - Vector((0, 0, L * 0.5)), 1.0, FEATHER, scale=(0.026, 0.007, L * 0.5), seg=12)
                f.rotation_euler = (D(-8), D(sx * (-4 - 26 * t)), 0)

def sheep(lying=True, s=1.0):
    WOOL = G.bumpify(G.M('wool', (0.9, 0.87, 0.8), rough=0.95, sheen=1.0, sss=0.3), 70, 0.9)
    FACE = G.M('sheep_face', (0.86, 0.82, 0.76), rough=0.6, sheen=0.5)
    z = 0.075 * s if lying else 0.13 * s
    b = G.ball((0, 0, z), 1.0, WOOL, scale=(0.1 * s, 0.14 * s, 0.075 * s), seg=24)
    hair(b, G.M('wool_hair', (0.88, 0.84, 0.76), rough=0.8, sheen=0.6), 2500, 0.03 * s, normal=1.0, rand=0.5, children=12,
         radius=0.004 * s, clump=0.6, curl=0.01 * s, seed=int(s * 10))
    hz = z + 0.05 * s
    G.ball((0, -0.15 * s, hz), 1.0, FACE, scale=(0.04 * s, 0.065 * s, 0.045 * s), seg=16).rotation_euler = (D(25), 0, 0)
    for sx in (-1, 1):
        G.ball((sx * 0.05 * s, -0.12 * s, hz + 0.02 * s), 1.0, FACE, scale=(0.035 * s, 0.01 * s, 0.014 * s), seg=10).rotation_euler = (0, D(sx * -25), 0)
        G.ball((sx * 0.025 * s, -0.19 * s, hz + 0.018 * s), 0.006 * s, G.M('eye_dark', (0.03, 0.02, 0.02), rough=0.2), seg=8)
    if not lying:
        for sx in (-1, 1):
            for sy in (-1, 1): G.cyl((sx * 0.05 * s, sy * 0.08 * s, 0.045 * s), 0.012 * s, 0.09 * s, FACE, 10)

# ---------------- the stable ----------------
def build():
    WOOD = G.frame_wood(); BEAM = G.bumpify(G.M('log_dark', (0.2, 0.12, 0.07), rough=0.85), 40, 0.5)
    PLANK = G.tex_mat('creche_planks', 'brown_planks_05', tint=(0.42, 0.27, 0.15), scale=2.2)
    STRAW = straw_mat(); SNOW = G.snow_mat()
    W, YB, YF, EAVE, RIDGE = 0.86, 0.46, -0.42, 0.95, 1.42
    # ground: earth pad with scattered straw, snow drifting in at the front edge
    EARTH = G.bumpify(G.M('earth', (0.18, 0.12, 0.08), rough=1.0), 30, 0.4)
    floor = slab('creche_floor', Vector((0, 0.0, 0.0)), (2 * W + 0.1, 1.02, 0.04), (0, 0, 0), EARTH)
    fl = quad('straw_floor', [(-W, YF - 0.05, 0.021), (W, YF - 0.05, 0.021), (W, YB, 0.021), (-W, YB, 0.021)], EARTH)
    hair(fl, straw_mat('straw_floor', (0.7, 0.53, 0.26)), 2500, 0.07, normal=0.12, rand=1.0, children=5, radius=0.0018, rough=0.02, seed=3)
    for x in (-0.95, -0.55, 0.6, 0.98):
        G.ball((x, -0.6, 0.0), 1.0, SNOW, scale=(R.uniform(0.18, 0.3), 0.14, 0.07), seg=18)
    # back wall of rounded field stones on dark mortar
    slab('mortar', Vector((0, YB + 0.05, 0.5)), (2 * W, 0.06, 1.0), (0, 0, 0), G.M('mortar', (0.1, 0.08, 0.06), rough=1.0))
    ST = stone_mat(); z = 0.06
    STX = bpy.data.textures.new('rockclouds', 'CLOUDS'); STX.noise_scale = 0.04; STX.noise_depth = 3
    while z < EAVE - 0.03:
        h = R.uniform(0.07, 0.15); x = -W + R.uniform(0.0, 0.05)
        while x < W - 0.04:
            w = min(R.uniform(0.1, 0.28), W - x)
            s = slab('stone', Vector((x + w / 2, YB + R.uniform(-0.02, 0.0), z)), (w * 0.92, 0.07, h * 0.9), (R.uniform(-0.05, 0.05), R.uniform(-0.12, 0.12), R.uniform(-0.06, 0.06)), ST)
            bv = s.modifiers.new('bev', 'BEVEL'); bv.width = min(w, h) * 0.32; bv.segments = 4
            sd = s.modifiers.new('sub', 'SUBSURF'); sd.levels = sd.render_levels = 2
            dp = s.modifiers.new('rock', 'DISPLACE'); dp.texture = STX; dp.strength = 0.03; dp.texture_coords = 'GLOBAL'
            for pg in s.data.polygons: pg.use_smooth = True
            x += w
        z += h * 0.98
    # back gable of planks above the stones, lit warm from below
    quad('gable_back', [(-W, YB + 0.02, EAVE - 0.04), (W, YB + 0.02, EAVE - 0.04), (0, YB + 0.02, RIDGE - 0.04)], PLANK)
    # timber frame: posts, beams, front truss with king post (rough logs)
    for x in (-W, W):
        for y in (YF, YB - 0.04):
            p = G.cyl((x, y, EAVE / 2), 0.042, EAVE + 0.04, BEAM, 12); p.rotation_euler = (R.uniform(-0.02, 0.02), R.uniform(-0.02, 0.02), 0)
        limb((x, YF, EAVE - 0.03), (x, YB - 0.04, EAVE - 0.03), 0.032, 0.032, BEAM)
    for y in (YF, YB - 0.04): limb((-W - 0.12, y, EAVE), (W + 0.12, y, EAVE), 0.035, 0.035, BEAM)
    limb((-W - 0.05, YF, EAVE), (0, YF, RIDGE), 0.03, 0.03, BEAM); limb((W + 0.05, YF, EAVE), (0, YF, RIDGE), 0.03, 0.03, BEAM)
    limb((0, YF, EAVE), (0, YF, RIDGE), 0.026, 0.026, BEAM)
    limb((-W * 0.55, YF, EAVE), (0, YF, EAVE + 0.2), 0.02, 0.02, BEAM); limb((W * 0.55, YF, EAVE), (0, YF, EAVE + 0.2), 0.02, 0.02, BEAM)
    limb((0, YF - 0.12, RIDGE + 0.02), (0, YB + 0.14, RIDGE + 0.02), 0.035, 0.035, BEAM)                 # ridge pole
    # low rails between the side posts
    for x in (-W, W): limb((x, YF, 0.32), (x, YB - 0.04, 0.32), 0.018, 0.018, WOOD)
    # thatched roof: dark base slab + downslope straw strands with a ragged fringe past the eaves
    ang = math.atan2(RIDGE - EAVE, W); run = (W + 0.16) / math.cos(ang)
    for sx in (-1, 1):
        c = Vector((sx * (W + 0.16) / 2, (YF + YB) / 2, (EAVE + RIDGE) / 2 + 0.03))
        slab('roof_base', c, (run + 0.04, YB - YF + 0.36, 0.05), (0, sx * ang, 0), straw_mat('thatch_base', (0.22, 0.15, 0.07)))
        n = Vector((-sx * math.sin(ang), 0, math.cos(ang))); down = Vector((sx * math.cos(ang), 0, -math.sin(ang)))
        for layer, (lz, ln) in enumerate(((0.026, 0.3), (0.05, 0.26))):
            top = c + n * lz; half = down * (run / 2); side = Vector((0, (YB - YF + 0.36) / 2, 0))
            em = quad('thatch_em', [top - half - side, top + half - side, top + half + side, top - half + side], straw_mat('thatch_base', (0.22, 0.15, 0.07)))
            hair(em, straw_mat('thatch', (0.55, 0.4, 0.18) if layer == 0 else (0.66, 0.5, 0.24)), 5000, ln,
                 normal=0.08, align=tuple(down * 0.9), rand=0.08, children=8, radius=0.0022, rough=0.012, clump=0.15, seed=10 + layer + sx, show_emitter=False)
        # soft snow resting on the upper thatch
        sn = G.ball(c + n * 0.075 - down * (run * 0.18), 1.0, SNOW, scale=(run * 0.36, (YB - YF + 0.3) / 2, 0.035), seg=28)
        sn.rotation_euler = (0, sx * ang, 0)
    G.ball((0, (YF + YB) / 2, RIDGE + 0.07), 1.0, SNOW, scale=(0.09, (YB - YF + 0.36) / 2, 0.045), seg=24)
    # manger with straw spilling out, the child glowing softly
    for sy in (-1, 1):
        slab('manger_side', Vector((0, -0.05 + sy * 0.065, 0.16)), (0.32, 0.018, 0.09), (D(sy * 22), 0, 0), WOOD)
    for sx in (-1, 1):
        slab('manger_end', Vector((sx * 0.155, -0.05, 0.155)), (0.018, 0.15, 0.1), (0, 0, 0), WOOD)
        for k in (-1, 1): limb((sx * 0.13, -0.05 + k * 0.07, 0.0), (sx * 0.13, -0.05 - k * 0.04, 0.13), 0.011, 0.011, WOOD)
    mg = slab('manger_fill', Vector((0, -0.05, 0.19)), (0.28, 0.12, 0.02), (0, 0, 0), straw_mat('thatch_base', (0.22, 0.15, 0.07)))
    hair(mg, straw_mat('straw_floor', (0.7, 0.53, 0.26)), 900, 0.07, normal=0.6, rand=0.9, children=5, radius=0.0016, seed=21)
    SWAD = G.M('swaddle', (0.97, 0.94, 0.88), rough=0.7, sheen=0.8, emit=(1.0, 0.82, 0.55), strength=0.35)
    G.ball((-0.01, -0.05, 0.225), 1.0, SWAD, scale=(0.075, 0.042, 0.035), seg=18)
    G.ball((0.072, -0.05, 0.235), 0.03, G.M('creche_skin_glow', (0.9, 0.7, 0.56), rough=0.5, sss=0.3, emit=(1.0, 0.8, 0.55), strength=0.15), seg=16)
    bl = bpy.data.lights.new('child_glow', 'POINT'); bl.energy = 2.5; bl.color = (1.0, 0.8, 0.5); bl.shadow_soft_size = 0.05
    bo = bpy.data.objects.new('child_glow', bl); G.sc.collection.objects.link(bo); bo.location = (0, -0.1, 0.3); G.PARTS.append(bo)
    # hanging lantern from the front beam, the warm key light of the scene
    IRON = G.M('iron', (0.05, 0.045, 0.04), rough=0.4, metal=0.9)
    lx, ly, lz = -0.08, YF + 0.16, 0.68
    G.cyl((lx, ly, (EAVE + lz + 0.1) / 2), 0.003, EAVE - lz - 0.1, IRON, 6)
    G.box((lx, ly, lz), (0.06, 0.06, 0.08), G.warm_glass(6.0))
    for dx in (-1, 1):
        for dy in (-1, 1): G.cyl((lx + dx * 0.032, ly + dy * 0.032, lz), 0.004, 0.1, IRON, 6)
    G.cone((lx, ly, lz + 0.07), 0.05, 0.008, 0.05, IRON, 4).rotation_euler = (0, 0, D(45))
    G.box((lx, ly, lz - 0.05), (0.07, 0.07, 0.012), IRON)
    ll = bpy.data.lights.new('lantern', 'POINT'); ll.energy = 32; ll.color = (1.0, 0.6, 0.28); ll.shadow_soft_size = 0.03
    lo = bpy.data.objects.new('lantern', ll); G.sc.collection.objects.link(lo); lo.location = (lx, ly, lz); G.PARTS.append(lo)
    wl = bpy.data.lights.new('wall_wash', 'AREA'); wl.energy = 7; wl.color = (1.0, 0.62, 0.3); wl.size = 1.2
    wo = bpy.data.objects.new('wall_wash', wl); G.sc.collection.objects.link(wo); wo.location = (0, -0.1, 0.25)
    wo.rotation_euler = (Vector((0, YB, 0.7)) - wo.location).to_track_quat('-Z', 'Y').to_euler(); G.PARTS.append(wo)
    # figures
    rig(collect(mary), (-0.29, -0.08, 0.02), -38)
    rig(collect(joseph), (0.34, 0.06, 0.02), 38)
    rig(collect(angel), (-0.66, -0.5, 0.02), -18)
    rig(collect(lambda: sheep(True, 1.0)), (0.58, -0.4, 0.02), 25)
    rig(collect(lambda: sheep(False, 0.7)), (0.27, -0.6, 0.02), -30)
    # the star: four long rays and four short, high above the ridge
    pts = []
    for k in range(8):
        a = math.pi / 2 + k * math.pi / 4; L = 0.2 if k % 2 == 0 else 0.09
        pts += [(math.cos(a) * L, math.sin(a) * L), (math.cos(a + math.pi / 8) * 0.025, math.sin(a + math.pi / 8) * 0.025)]
    G._flat('nativity_star', pts, Vector((0, YF, RIDGE + 0.42)), G.M('star_bright', (1, 0.95, 0.8), emit=(1.0, 0.9, 0.65), strength=25), depth=0.01)
    sl = bpy.data.lights.new('star_light', 'POINT'); sl.energy = 6; sl.color = (1.0, 0.88, 0.6)
    so = bpy.data.objects.new('star_light', sl); G.sc.collection.objects.link(so); so.location = (0, YF - 0.1, RIDGE + 0.4); G.PARTS.append(so)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    OUT, SAMPLES = os.path.abspath(argv[0]), int(argv[1])
    sc = G.sc; build()
    w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    sky = nt.nodes.new('ShaderNodeTexGradient'); tc = nt.nodes.new('ShaderNodeTexCoord'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, D(-90), 0)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], sky.inputs['Vector'])
    ramp.color_ramp.elements[0].color = (0.02, 0.04, 0.09, 1); ramp.color_ramp.elements[1].color = (0.05, 0.11, 0.2, 1)
    nt.links.new(sky.outputs['Fac'], ramp.inputs['Fac'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); G.set_in(vor, 'Scale', 260); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'LESS_THAN'; mr.inputs[1].default_value = 0.035
    nt.links.new(vor.outputs['Distance'], mr.inputs[0])
    add = nt.nodes.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'
    nt.links.new(mr.outputs[0], add.inputs[0]); nt.links.new(ramp.outputs['Color'], add.inputs[6]); add.inputs[7].default_value = (1.5, 1.4, 1.2, 1)
    nt.links.new(add.outputs[2], nt.nodes['Background'].inputs['Color']); G.set_in(nt.nodes['Background'], 'Strength', 1.0)
    for loc, e, c, s in (((2.2, 2.4, 2.6), 120, (0.5, 0.65, 1.0), 1.5), ((-1.5, -3.0, 1.6), 3, (0.55, 0.65, 1.0), 3.0)):
        ld = bpy.data.lights.new('moon', 'AREA'); ld.energy = e; ld.color = c; ld.size = s
        o = bpy.data.objects.new('moon', ld); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.02)); g = bpy.context.object
    g.data.materials.append(G.snow_mat())
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 50; cam.location = (0.45, -3.7, 0.95)
    cam.rotation_euler = (Vector((0.02, 0, 0.72)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for dv in pr.devices: dv.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('gpu', e)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE', OUT)
