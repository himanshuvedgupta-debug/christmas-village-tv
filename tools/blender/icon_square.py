"""Square (full-bleed, no rounded corners) app icon concepts for Christmas Express. Cycles GPU.
Blender -b --factory-startup --python tools/blender/icon_square.py -- <concept: engine|side|cottage> <out.png> [res] [samples]
"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ginger_lib as G
from ginger_lib import D, M, box, cyl, cone, ball, torus, tube

argv = sys.argv[sys.argv.index('--') + 1:]
CONCEPT = argv[0]; OUT = os.path.abspath(argv[1])
RES = int(argv[2]) if len(argv) > 2 else 1024; SAMPLES = int(argv[3]) if len(argv) > 3 else 256
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rnd = random.Random(11)
FONT = '/System/Library/Fonts/Supplemental/Georgia Bold.ttf'

# ---------------- palette ----------------
RED = M('lacquer_red', (0.42, 0.012, 0.02), rough=0.22, coat=1.0)
GREEN = M('deep_green', (0.01, 0.10, 0.045), rough=0.3, coat=0.8)
SOOT = M('soot', (0.025, 0.025, 0.03), rough=0.45, metal=0.3)
GOLD = M('gold_trim', (1.0, 0.70, 0.30), rough=0.18, metal=1.0)
GOLDTXT = M('gold_text', (1.0, 0.72, 0.32), rough=0.2, metal=1.0, emit=(1.0, 0.62, 0.25), strength=0.6)
IRON = M('iron', (0.08, 0.08, 0.09), rough=0.35, metal=0.9)
STEEL = M('rail', (0.6, 0.62, 0.66), rough=0.2, metal=1.0)
WOODS = M('sleeper', (0.12, 0.06, 0.03), rough=0.8)
WIN = M('window_glow', (1.0, 0.55, 0.18), emit=(1.0, 0.52, 0.16), strength=9)
LAMP = M('lamp_glow', (1.0, 0.85, 0.6), emit=(1.0, 0.82, 0.55), strength=40)
SNOW = G.fluffy_snow_mat()
PINE = G.pine()
BERRY = M('berry', (0.6, 0.01, 0.02), rough=0.15, coat=1.0)
RIBBON = M('ribbon', (0.55, 0.01, 0.02), rough=0.35, sheen=0.6)

def text(s, loc, size, rot, mat=GOLDTXT, depth=0.02, font=FONT):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.bevel_depth = depth * 0.4; cu.bevel_resolution = 2
    try: cu.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new('txt', cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat); return o

def steam_mat():
    m = bpy.data.materials.new('steam'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.95, 0.96, 1.0, 1); pv.inputs['Density'].default_value = 6.0
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 4
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs['From Min'].default_value = 0.35; rp.inputs['From Max'].default_value = 0.7
    rp.inputs['To Min'].default_value = 0.0; rp.inputs['To Max'].default_value = 7.0
    # fade to the edge of each puff so the spheres read as soft clouds
    gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; nt.links.new(tc.outputs['Object'], gr.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    nt.links.new(nz.outputs['Fac'], rp.inputs['Value']); nt.links.new(rp.outputs['Result'], mu.inputs[0]); nt.links.new(gr.outputs['Fac'], mu.inputs[1])
    nt.links.new(mu.outputs[0], pv.inputs['Density']); nt.links.new(pv.outputs[0], out.inputs['Volume'])
    return m
STEAM = steam_mat()

def puff_trail(p0, direction, n=9, r0=0.25, grow=0.11, seed=3):
    rr = random.Random(seed); p = Vector(p0)
    for k in range(n):
        r = r0 + grow * k
        o = ball(p.copy(), 1.0, STEAM, scale=(r, r, r * 0.9), seg=24)
        p += Vector(direction) * (r * 1.05) + Vector((rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), rr.uniform(-0.05, 0.12)))

def snow_cap(loc, size, seed=1, lumps=6):
    """a soft pillow of snow sitting on a surface"""
    rr = random.Random(seed); x, y, z = loc; sx, sy, sz = size
    ball((x, y, z), 1.0, SNOW, scale=(sx / 2, sy / 2, sz), seg=32)
    for k in range(lumps):
        ball((x + rr.uniform(-0.4, 0.4) * sx, y + rr.uniform(-0.4, 0.4) * sy, z + sz * 0.3), 1.0, SNOW,
             scale=(sx * rr.uniform(0.12, 0.22), sy * rr.uniform(0.15, 0.3), sz * rr.uniform(0.6, 1.0)), seg=16)

def wreath(loc, R, facing_rot, bow=True, seed=4):
    rr = random.Random(seed); cx, cy, cz = loc
    o = torus(loc, R, R * 0.28, PINE, rot=facing_rot)
    # needle clusters + berries around the ring (ring in the XZ plane, facing -Y)
    for k in range(34):
        a = 2 * math.pi * k / 34 + rr.uniform(-0.05, 0.05)
        p = Vector((cx + R * math.cos(a), cy - R * 0.12, cz + R * math.sin(a)))
        ball(p, 1.0, PINE, scale=(R * 0.2, R * 0.12, R * 0.2), seg=10)
        if k % 3 == 0:
            ball(p + Vector((rr.uniform(-0.05, 0.05) * R, -R * 0.22, rr.uniform(-0.05, 0.05) * R)), R * 0.07, BERRY, seg=10)
    if bow:
        b = Vector((cx, cy - R * 0.32, cz - R * 0.95))
        for s in (-1, 1):
            ball(b + Vector((s * R * 0.28, 0, R * 0.05)), 1.0, RIBBON, scale=(R * 0.3, R * 0.09, R * 0.17), seg=16)
            tube([b, b + Vector((s * R * 0.18, -R * 0.02, -R * 0.35)), b + Vector((s * R * 0.3, -R * 0.03, -R * 0.62))], R * 0.06, RIBBON, radii=[1.0, 0.9, 0.7], name='tail')
        ball(b, R * 0.1, RIBBON, seg=12)

# ---------------- the locomotive (front at -Y) ----------------
def locomotive(tender=False):
    BZ = 1.5; BR = 0.78
    cyl((0, 0.1, BZ), BR, 3.4, RED, 64, rot=(D(90), 0, 0))                               # boiler
    for y in (-1.25, -0.1, 1.05):
        cyl((0, y, BZ), BR + 0.025, 0.09, GOLD, 64, rot=(D(90), 0, 0))                      # gold bands
    cyl((0, -1.82, BZ), BR + 0.04, 0.55, SOOT, 64, rot=(D(90), 0, 0))                     # smokebox
    cyl((0, -2.1, BZ), BR - 0.02, 0.06, SOOT, 64, rot=(D(90), 0, 0))                      # smokebox door
    torus((0, -2.12, BZ), BR - 0.04, 0.035, GOLD, rot=(D(90), 0, 0))                     # gold door ring
    wreath((0, -2.2, BZ - 0.05), 0.42, (D(90), 0, 0))
    # chimney: flared funnel with a gold lip
    cone((0, -1.75, BZ + 1.05), 0.26, 0.42, 0.9, SOOT, 40)
    torus((0, -1.75, BZ + 1.5), 0.42, 0.045, GOLD)
    cyl((0, -1.75, BZ + 0.6), 0.3, 0.2, SOOT, 40)
    snow_cap((0, -1.75, BZ + 1.56), (0.62, 0.62, 0.05), seed=9, lumps=3)
    # steam dome + sand dome in gold
    cyl((0, -0.6, BZ + 0.8), 0.3, 0.3, GOLD, 40); ball((0, -0.6, BZ + 0.95), 0.3, GOLD, scale=(1, 1, 0.75), seg=32)
    cyl((0, 0.5, BZ + 0.78), 0.26, 0.26, GOLD, 40); ball((0, 0.5, BZ + 0.9), 0.26, GOLD, scale=(1, 1, 0.7), seg=32)
    # snow along the top of the boiler
    for k, y in enumerate((-1.2, -0.2, 0.9, 1.5)):
        snow_cap((rnd.uniform(-0.05, 0.05), y, BZ + BR - 0.02), (0.75, 0.75, 0.09), seed=k + 20, lumps=3)
    # headlamp on top of the smokebox
    cyl((0, -1.95, BZ + 0.95), 0.2, 0.36, SOOT, 32, rot=(D(90), 0, 0))
    torus((0, -2.14, BZ + 0.95), 0.2, 0.04, GOLD, rot=(D(90), 0, 0))
    ball((0, -2.1, BZ + 0.95), 0.17, LAMP, scale=(1, 0.5, 1), seg=24)
    snow_cap((0, -1.95, BZ + 1.15), (0.4, 0.42, 0.05), seed=31, lumps=2)
    # running boards and frame
    for s in (-1, 1):
        box((s * 0.98, 0.1, 0.92), (0.38, 4.3, 0.07), GREEN)
        box((s * 1.17, 0.1, 0.95), (0.03, 4.3, 0.04), GOLD)
    box((0, 0.2, 0.6), (1.3, 4.6, 0.4), SOOT)
    # buffer beam with headboard
    box((0, -2.35, 0.72), (2.2, 0.22, 0.38), RED)
    box((0, -2.47, 0.72), (2.25, 0.02, 0.05), GOLD)
    for s in (-1, 1):
        cyl((s * 0.78, -2.6, 0.72), 0.07, 0.3, IRON, 16, rot=(D(90), 0, 0)); cyl((s * 0.78, -2.76, 0.72), 0.16, 0.05, IRON, 24, rot=(D(90), 0, 0))
    # cowcatcher: gold slats in a wedge
    for k in range(9):
        x = -0.8 + k * 0.2
        box((x, -2.62, 0.3), (0.06, 0.06, 0.62), GOLD, rot=(D(-38), 0, 0))
    box((0, -2.82, 0.08), (1.8, 0.1, 0.06), GOLD)
    # wheels: big red drivers with gold rims, small leading wheels
    for y, r in ((-1.55, 0.36), (-0.35, 0.58), (0.95, 0.58)):
        for s in (-1, 1):
            cyl((s * 0.78, y, r + 0.02), r, 0.14, RED, 48, rot=(0, D(90), 0))
            torus((s * 0.86, y, r + 0.02), r - 0.02, 0.045, GOLD, rot=(0, D(90), 0))
            cyl((s * 0.87, y, r + 0.02), r * 0.25, 0.05, GOLD, 24, rot=(0, D(90), 0))
            for k in range(8):
                a = k * math.pi / 4
                box((s * 0.86, y + math.cos(a) * r * 0.5, r + 0.02 + math.sin(a) * r * 0.5), (0.03, 0.05, r * 0.95), GOLD, rot=(a - math.pi / 2, 0, 0))
    for s in (-1, 1):
        box((s * 0.95, 0.3, 0.6), (0.05, 1.5, 0.08), GOLD)                                  # coupling rod
        cyl((s * 0.82, -1.2, 0.8), 0.24, 0.8, GREEN, 32, rot=(D(90), 0, 0))                 # cylinder
        torus((s * 0.82, -1.6, 0.8), 0.24, 0.025, GOLD, rot=(D(90), 0, 0))
    # cab
    box((0, 2.35, 2.0), (2.0, 1.5, 2.3), RED)
    box((0, 2.35, 0.95), (2.05, 1.55, 0.12), GOLD)
    for s in (-1, 1):
        box((s * 1.005, 2.35, 2.35), (0.02, 0.8, 0.8), WIN)
        for d in (-0.42, 0.42):
            box((s * 1.02, 2.35 + d, 2.35), (0.03, 0.06, 0.9), GOLD)
        box((s * 1.02, 2.35, 2.78), (0.03, 0.9, 0.06), GOLD); box((s * 1.02, 2.35, 1.92), (0.03, 0.9, 0.06), GOLD)
        box((s * 1.02, 2.35, 2.35), (0.03, 0.03, 0.8), GOLD)
    for x in (-0.5, 0.5):                                                                    # front spectacle windows
        cyl((x, 1.595, 2.5), 0.22, 0.02, WIN, 32, rot=(D(90), 0, 0)); torus((x, 1.585, 2.5), 0.22, 0.03, GOLD, rot=(D(90), 0, 0))
    ball((0, 2.35, 3.15), 1.0, GREEN, scale=(1.25, 1.0, 0.18), seg=48)                       # curved roof
    snow_cap((0, 2.35, 3.28), (2.2, 1.8, 0.16), seed=41, lumps=7)
    # glow spilling from the cab
    li = bpy.data.lights.new('cabglow', 'POINT'); li.energy = 120; li.color = (1.0, 0.6, 0.25); li.shadow_soft_size = 0.4
    lo = bpy.data.objects.new('cabglow', li); sc.collection.objects.link(lo); lo.location = (0, 2.35, 2.3)
    if tender:
        box((0, 4.2, 1.6), (1.9, 2.0, 1.5), RED); box((0, 4.2, 0.95), (1.95, 2.05, 0.1), GOLD); box((0, 4.2, 2.35), (1.95, 2.05, 0.08), GOLD)
        snow_cap((0, 4.2, 2.42), (1.8, 1.9, 0.22), seed=55, lumps=8)
        for y in (3.6, 4.8):
            for s in (-1, 1):
                cyl((s * 0.78, y, 0.4), 0.38, 0.14, RED, 40, rot=(0, D(90), 0)); torus((s * 0.86, y, 0.4), 0.36, 0.04, GOLD, rot=(0, D(90), 0))
    # steam pouring back from the chimney
    puff_trail((0, -1.72, BZ + 1.62), (0.05, 0.7, 0.72), n=10, r0=0.2, grow=0.12)
    # headlamp light
    sl = bpy.data.lights.new('head', 'SPOT'); sl.energy = 900; sl.color = (1.0, 0.85, 0.6); sl.spot_size = D(50); sl.spot_blend = 0.6; sl.shadow_soft_size = 0.15
    so = bpy.data.objects.new('head', sl); sc.collection.objects.link(so); so.location = (0, -2.3, BZ + 0.95); so.rotation_euler = (D(100), 0, 0)
    return BZ

def track(y0=-12, y1=14):
    for s in (-1, 1):
        box((s * 0.78, (y0 + y1) / 2, 0.05), (0.08, y1 - y0, 0.1), STEEL)
    y = y0
    while y < y1:
        box((0, y, 0.0), (2.4, 0.3, 0.08), WOODS); y += 0.7

def ground(seed=2, path_clear=True, cam=None):
    rr = random.Random(seed)
    box((0, 0, -0.5), (80, 80, 1.0), SNOW)
    for k in range(70):                                                # drifts, kept off the rails
        x = rr.uniform(-14, 14); y = rr.uniform(-10, 30)
        if path_clear and abs(x) < 1.6: x += 3.2 * (1 if x >= 0 else -1)
        if cam and (Vector((x, y)) - Vector(cam[:2])).length < 5.5: continue
        ball((x, y, -0.05), 1.0, SNOW, scale=(rr.uniform(0.6, 2.2), rr.uniform(0.6, 2.0), rr.uniform(0.15, 0.45)), seg=20)

def distant_pines(seed=6, n=26, ymin=12, ymax=30):
    rr = random.Random(seed); DP = M('far_pine', (0.01, 0.06, 0.04), rough=0.9)
    for k in range(n):
        x = rr.uniform(-22, 22); y = rr.uniform(ymin, ymax); h = rr.uniform(2.5, 5.5)
        cone((x, y, h / 2), h * 0.32, 0.0, h, DP, 12); cone((x, y, h * 0.62), h * 0.22, 0.0, h * 0.5, SNOW, 12)

def bokeh(n=26, seed=8, ymin=12, ymax=22, z=(2.5, 9), spread=12, cam=None):
    """soft out-of-focus fairy lights: camera-facing discs, brighter rim like a real lens"""
    rr = random.Random(seed)
    cols = [(1.0, 0.45, 0.08), (1.0, 0.6, 0.12), (1.0, 0.16, 0.08), (0.15, 0.7, 0.2), (1.0, 0.55, 0.1)]
    for k in range(n):
        c = rr.choice(cols)
        m = bpy.data.materials.new('bk%d' % k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader'); em.inputs['Color'].default_value = (*c, 1); em.inputs['Strength'].default_value = rr.uniform(0.5, 1.4)
        tc = nt.nodes.new('ShaderNodeTexCoord'); ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
        nt.links.new(tc.outputs['Object'], ln.inputs[0])
        rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
        e[0].position = 0.0; e[0].color = (0.45, 0.45, 0.45, 1); e[1].position = 1.0; e[1].color = (0, 0, 0, 1)
        e2 = rp.color_ramp.elements.new(0.86); e2.color = (0.75, 0.75, 0.75, 1); e3 = rp.color_ramp.elements.new(0.95); e3.color = (0.6, 0.6, 0.6, 1)
        nt.links.new(ln.outputs['Value'], rp.inputs['Fac'])
        nt.links.new(rp.outputs['Color'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
        r = rr.uniform(0.35, 0.85); p = Vector((rr.uniform(-spread, spread), rr.uniform(ymin, ymax), rr.uniform(*z)))
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=1.0)
        o = G.mesh_obj('bokeh', bm); o.scale = (r, r, r); o.location = p; o.data.materials.append(m)
        o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
        if cam: o.rotation_euler = (Vector(cam) - p).to_track_quat('Z', 'Y').to_euler()

def snowfall(cam_loc, target, n=140, seed=12):
    rr = random.Random(seed); FL = M('flake', (1, 1, 1), emit=(0.9, 0.95, 1.0), strength=0.8, sss=0.5)
    c = Vector(cam_loc); t = Vector(target)
    for k in range(n):
        f = rr.uniform(0.12, 1.6)                      # 0..1 camera->subject, beyond 1 behind it
        p = c.lerp(t, f) + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))) * (1.0 + 4.5 * f)
        if p.z < 0.1: continue
        ball(p, rr.uniform(0.008, 0.02) * (0.6 + f), FL, seg=8)

def world(top=(0.004, 0.008, 0.035), horizon=(0.05, 0.045, 0.11), strength=1.0):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*horizon, 1); ramp.color_ramp.elements[1].color = (*top, 1)
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[1].position = 0.3
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength

def area(loc, energy, col, size, target):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
    o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def camera(loc, target, lens, fstop, focus):
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = loc; cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens; cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = focus
    cd.dof.aperture_blades = 0
    return cam

# ---------------- the cottage ----------------
def cottage():
    PLASTER = G.bumpify(M('plaster', (0.78, 0.66, 0.5), rough=0.85), 18, 0.25)
    TIMBER = M('timber', (0.13, 0.05, 0.025), rough=0.6)
    ROOF = G.bumpify(M('roof', (0.30, 0.04, 0.03), rough=0.55), 30, 0.2)
    BRICK = G.bumpify(M('brick', (0.32, 0.08, 0.05), rough=0.8), 12, 0.4)
    DOOR = M('door', (0.03, 0.14, 0.06), rough=0.35, coat=0.8)
    W, Dp, H = 2.8, 2.2, 1.9
    box((0, 0, H / 2), (W, Dp, H), PLASTER)
    # half-timbering on the front (-Y face)
    fy = -Dp / 2 - 0.03
    for x in (-W / 2 + 0.06, -0.55, 0.55, W / 2 - 0.06):
        box((x, fy, H / 2), (0.12, 0.08, H), TIMBER)
    box((0, fy, 0.08), (W + 0.1, 0.1, 0.16), TIMBER); box((0, fy, H - 0.05), (W + 0.1, 0.1, 0.12), TIMBER); box((0, fy, 1.0), (W, 0.08, 0.08), TIMBER)
    # gable front wall
    rise = 1.45
    import bmesh
    bm = bmesh.new(); pts = [(-W / 2, 0), (W / 2, 0), (0, rise)]
    vs = [bm.verts.new((x, 0, z)) for x, z in pts] + [bm.verts.new((x, Dp, z)) for x, z in pts]
    bm.faces.new(vs[:3][::-1]); bm.faces.new(vs[3:])
    for i in range(3):
        j = (i + 1) % 3; bm.faces.new((vs[i], vs[j], vs[j + 3], vs[i + 3]))
    g = G.mesh_obj('gable', bm); g.location = (0, -Dp / 2, H); g.data.materials.append(PLASTER)
    for x0, z0, x1, z1 in ((-W / 2, 0, 0, rise), (W / 2, 0, 0, rise)):
        L = math.hypot(x1 - x0, z1 - z0); a = math.atan2(z1 - z0, x1 - x0)
        box(((x0 + x1) / 2, fy, H + (z0 + z1) / 2), (L, 0.08, 0.1), TIMBER, rot=(0, -a, 0))
    # roof slabs with deep overhang, then thick snow on top
    slope = math.atan2(rise, W / 2); Lr = math.hypot(W / 2, rise); L = Lr + 0.55
    for s in (-1, 1):
        u = Vector((s * W / 2, 0, -rise)) / Lr; n = Vector((s * rise, 0, W / 2)) / Lr      # down-slope and outward normal
        ridge = Vector((0, 0, H + rise)); c = ridge + u * (L / 2 - 0.05)
        box(c + n * 0.08, (L, Dp + 0.9, 0.12), ROOF, rot=(0, s * slope, 0))
        box(c + n * 0.28, (L + 0.1, Dp + 1.0, 0.3), SNOW, rot=(0, s * slope, 0), sub=2, smooth=True)
        # rounded snow lip and icicles along the eave
        ex = s * (W / 2 + 0.55 * math.cos(slope) + 0.12); ez = H - 0.55 * math.sin(slope) + 0.22
        for k in range(14):
            y = -Dp / 2 - 0.45 + k * (Dp + 0.9) / 13
            ball((ex, y, ez), 0.15, SNOW, scale=(1.0, 1.4, 0.9), seg=14)
            if rnd.random() < 0.7:
                l = rnd.uniform(0.1, 0.35)
                cone((ex, y, ez - 0.1 - l / 2), 0.03, 0.002, l, M('ice', (0.8, 0.9, 1.0), rough=0.05, emit=(0.6, 0.8, 1.0), strength=0.4), 8)
    # front snow overhang lip along the gable edges
    for s in (-1, 1):
        for k in range(10):
            t = k / 9; x = s * (W / 2 + 0.5) * (1 - t); z = H + rise * t - 0.05 + 0.2
            ball((x * 1.0, -Dp / 2 - 0.5, z), 0.17, SNOW, scale=(1.3, 1.0, 1.0), seg=14)
    # chimney
    box((0.75, 0.3, H + rise * 0.9), (0.42, 0.42, 1.3), BRICK)
    box((0.75, 0.3, H + rise * 0.9 + 0.68), (0.52, 0.52, 0.1), BRICK)
    snow_cap((0.75, 0.3, H + rise * 0.9 + 0.76), (0.55, 0.55, 0.1), seed=3, lumps=2)
    puff_trail((0.75, 0.4, H + rise * 0.9 + 1.0), (0.45, 0.55, 0.75), n=7, r0=0.18, grow=0.08, seed=8)
    # windows: warm light, timber mullions, snow on the sills, little window boxes
    def window(x, z, w, h):
        box((x, fy - 0.01, z), (w, 0.03, h), WIN)
        box((x, fy - 0.04, z), (0.05, 0.04, h), TIMBER); box((x, fy - 0.04, z), (w, 0.04, 0.05), TIMBER)
        for dx in (-w / 2, w / 2): box((x + dx, fy - 0.04, z), (0.08, 0.06, h + 0.08), TIMBER)
        box((x, fy - 0.04, z + h / 2), (w + 0.12, 0.06, 0.08), TIMBER)
        box((x, fy - 0.12, z - h / 2 - 0.06), (w + 0.2, 0.22, 0.14), TIMBER)
        snow_cap((x, fy - 0.12, z - h / 2 + 0.02), (w + 0.25, 0.25, 0.06), seed=int(x * 10) + 5, lumps=3)
        li = bpy.data.lights.new('wl', 'AREA'); li.energy = 40; li.color = (1.0, 0.55, 0.2); li.size = w
        o = bpy.data.objects.new('wl', li); sc.collection.objects.link(o); o.location = (x, fy - 0.3, z); o.rotation_euler = (D(90), 0, 0)
    window(-0.98, 1.0, 0.6, 0.62); window(0.98, 1.0, 0.6, 0.62)
    # round attic window
    cyl((0, fy - 0.02, H + 0.55), 0.26, 0.03, WIN, 32, rot=(D(90), 0, 0)); torus((0, fy - 0.05, H + 0.55), 0.26, 0.05, TIMBER, rot=(D(90), 0, 0))
    box((0, fy - 0.06, H + 0.55), (0.04, 0.03, 0.5), TIMBER); box((0, fy - 0.06, H + 0.55), (0.5, 0.03, 0.04), TIMBER)
    # door with a wreath, gold knob, lantern
    box((0, fy - 0.02, 0.62), (0.7, 0.06, 1.2), DOOR); ball((0, fy - 0.02, 1.22), 1.0, DOOR, scale=(0.35, 0.03, 0.18), seg=24)
    box((0, fy - 0.06, 0.66), (0.86, 0.06, 1.34), TIMBER)
    ball((0.22, fy - 0.09, 0.6), 0.04, GOLD, seg=12)
    wreath((0, fy - 0.12, 0.98), 0.17, (D(90), 0, 0), seed=5)
    box((0, fy - 0.35, 0.03), (1.0, 0.5, 0.06), M('step', (0.3, 0.28, 0.27), rough=0.8))
    for s in (-1, 1):
        lx = s * 0.6
        cyl((lx, fy - 0.12, 1.45), 0.02, 0.2, IRON, 8, rot=(D(90), 0, 0))
        box((lx, fy - 0.22, 1.32), (0.14, 0.14, 0.2), IRON); box((lx, fy - 0.22, 1.32), (0.11, 0.15, 0.17), LAMP)
        cone((lx, fy - 0.22, 1.47), 0.12, 0.02, 0.1, IRON, 4, rot=(0, 0, D(45)))
        pl = bpy.data.lights.new('lan', 'POINT'); pl.energy = 25; pl.color = (1.0, 0.65, 0.3); pl.shadow_soft_size = 0.05
        po = bpy.data.objects.new('lan', pl); sc.collection.objects.link(po); po.location = (lx, fy - 0.36, 1.32)
    # garland of lights along the front eave
    for s in (-1, 1):
        for k in range(9):
            t = k / 8; x = s * (W / 2 + 0.3) * (1 - t); z = H + rise * t - 0.02
            ball((x, -Dp / 2 - 0.38, z), 0.045, G.bulb(G.BULB_COLS[(k + (s > 0)) % 5]), seg=10)
    G.fir_tree(Vector((2.75, 0.4, 0.0)), 3.4, seed=4)
    G.fir_tree(Vector((-2.6, 1.2, 0.0)), 2.6, seed=9)
    # snow around the base, a path to the door
    for k in range(18):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1.8, 2.4)
        x = math.cos(a) * r * 1.2; y = math.sin(a) * r
        if y < -0.8 and abs(x) < 0.8: continue
        ball((x, y, 0.0), 1.0, SNOW, scale=(rnd.uniform(0.4, 0.9), rnd.uniform(0.3, 0.6), rnd.uniform(0.15, 0.32)), seg=18)
    for k, (x, y) in enumerate(((-1.5, -1.35), (1.5, -1.35), (-1.2, 1.2), (1.3, 1.2))):
        ball((x, y, 0.0), 1.0, SNOW, scale=(0.7, 0.4, 0.3), seg=18)

# ---------------- scenes ----------------
if CONCEPT == 'engine':
    cam_loc, tgt = (4.4, -7.6, 1.05), (0.35, -0.2, 1.75)
    world(); ground(cam=cam_loc); track(); distant_pines(); bokeh(cam=cam_loc)
    locomotive(tender=False)
    camera(cam_loc, tgt, 50, 1.6, (Vector(tgt) - Vector(cam_loc)).length - 1.8)
    area((-5, -6, 6), 900, (1.0, 0.8, 0.6), 5, (0, 0, 1.5))           # warm key from the station side
    area((6, 6, 5), 1400, (0.45, 0.6, 1.0), 4, (0, 0, 1.5))           # cold moon rim
    area((3, -4, 0.5), 250, (1.0, 0.7, 0.45), 3, (0, -1, 1.2))         # bounce off the snow
    snowfall(cam_loc, tgt)
elif CONCEPT == 'side':
    cam_loc, tgt = (8.2, -3.6, 1.35), (0.3, 1.0, 1.85)
    world(); ground(cam=cam_loc); track(-14, 20); distant_pines(n=30); bokeh(n=30, cam=cam_loc)
    locomotive(tender=True)
    for s in (-1, 1):                                                  # gold lettering along the tender, framed panel
        box((s * 0.965, 4.2, 1.64), (0.02, 1.85, 0.95), GREEN)
        box((s * 0.962, 4.2, 1.64), (0.02, 1.93, 1.03), GOLD)
    text('CHRISTMAS', (0.985, 4.2, 1.84), 0.33, (D(90), 0, D(90)), depth=0.015)
    text('EXPRESS', (0.985, 4.2, 1.43), 0.33, (D(90), 0, D(90)), depth=0.015)
    camera(cam_loc, tgt, 40, 1.8, (Vector(tgt) - Vector(cam_loc)).length - 0.6)
    area((6, -6, 6), 1300, (1.0, 0.82, 0.62), 5, (0, 1, 1.5))
    area((-6, 8, 5), 1600, (0.45, 0.6, 1.0), 4, (0, 1, 1.5))
    area((5, 2, 0.4), 250, (1.0, 0.7, 0.45), 3, (0.8, 1, 1.0))
    snowfall(cam_loc, tgt)
elif CONCEPT == 'cottage':
    cam_loc, tgt = (3.0, -7.4, 1.1), (0.2, 0.0, 2.05)
    world(); ground(path_clear=False, cam=cam_loc); distant_pines(n=30, ymin=8); bokeh(n=26, ymin=9, cam=cam_loc)
    cottage()
    camera(cam_loc, tgt, 42, 1.8, (Vector(tgt) - Vector(cam_loc)).length - 1.0)
    area((-5, -5, 6), 700, (1.0, 0.8, 0.6), 5, (0, 0, 1.5))
    area((5, 6, 6), 1400, (0.45, 0.6, 1.0), 4, (0, 0, 2))
    snowfall(cam_loc, tgt, n=120)

# ---------------- render ----------------
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('GPU setup failed', e)
sc.cycles.max_bounces = 8; sc.cycles.volume_bounces = 1
sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('ICON SQUARE DONE', OUT)
