"""Christmas-village buildings, one per shelf app. Transparent PNGs with soft snow shadow (Cycles), procedural only.
Run: Blender -b --factory-startup --python tools/blender/village_tiles.py -- <out_dir> [samples] [only_key]
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True)
SAMPLES = int(argv[1]) if len(argv) > 1 else 48
ONLY = argv[2] if len(argv) > 2 else None
D = math.radians
random.seed(4)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
sc = bpy.context.scene

# ---------------- materials ----------------
def set_in(n, k, v):
    if k in n.inputs: n.inputs[k].default_value = v
MATS = {}
def M(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, sheen=0.0, coat=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1)); set_in(b, 'Roughness', rough); set_in(b, 'Metallic', metal)
    set_in(b, 'Sheen Weight', sheen); set_in(b, 'Coat Weight', coat)
    if emit: set_in(b, 'Emission Color', (*emit, 1)); set_in(b, 'Emission Strength', strength)
    MATS[name] = m; return m
def pattern(name, c1, c2, kind='planks', scale=12.0, rough=0.6):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    set_in(b, 'Roughness', rough)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if kind == 'brick':
        t = nt.nodes.new('ShaderNodeTexBrick'); set_in(t, 'Scale', scale); set_in(t, 'Color1', (*c1, 1)); set_in(t, 'Color2', (*[c * 0.85 for c in c1], 1))
        set_in(t, 'Mortar', (*c2, 1)); set_in(t, 'Mortar Size', 0.02); nt.links.new(tc.outputs['Object'], t.inputs['Vector'])
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else:
        t = nt.nodes.new('ShaderNodeTexWave'); t.bands_direction = 'Z' if kind == 'planks' else 'X'
        set_in(t, 'Scale', scale); set_in(t, 'Distortion', 1.5 if kind == 'planks' else 0.0)
        if kind == 'stripes': t.wave_profile = 'SAW'
        nt.links.new(tc.outputs['Object'], t.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
        if kind == 'stripes': r.color_ramp.interpolation = 'CONSTANT'; r.color_ramp.elements[1].position = 0.5
        nt.links.new(t.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    MATS[name] = m; return m

SNOW = M('snow', (0.86, 0.9, 0.97), rough=0.55, sheen=0.3)
WARM = M('warm_window', (1, 0.7, 0.4), emit=(1.0, 0.6, 0.26), strength=9)
BULB = M('bulb', (1, 0.85, 0.5), emit=(1.0, 0.8, 0.45), strength=18)
GOLD = M('gold', (0.85, 0.6, 0.2), rough=0.25, metal=1.0)
IRON = M('iron', (0.03, 0.03, 0.035), rough=0.4, metal=0.7)
WOOD = pattern('wood', (0.22, 0.12, 0.06), (0.32, 0.18, 0.09), 'planks', 14)
DARKWOOD = pattern('darkwood', (0.07, 0.04, 0.025), (0.12, 0.07, 0.04), 'planks', 14)

# ---------------- primitives ----------------
PARTS = []
def keep(o, m=None, smooth=False, bevel=0.0):
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    if m is not None: o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    PARTS.append(o); return o
def box(loc, size, m, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    return keep(o, m, bevel=bevel)
def cyl(loc, r, h, m, verts=32, rot=(0, 0, 0), smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=verts, rotation=rot); return keep(bpy.context.object, m, smooth)
def cone(loc, r1, r2, h, m, verts=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=h, location=loc, vertices=verts, rotation=rot); return keep(bpy.context.object, m, verts > 8)
def ball(loc, r, m, seg=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2); return keep(bpy.context.object, m, True)
def prism(loc, w, d, h, m, overhang=0.08):
    """Gable roof: triangular prism along X (ridge along X)."""
    me = bpy.data.meshes.new('roof'); bm = bmesh.new()
    x, y = w / 2 + overhang, d / 2 + overhang
    v = [bm.verts.new(p) for p in ((-x, -y, 0), (x, -y, 0), (x, 0, h), (-x, 0, h), (-x, y, 0), (x, y, 0))]
    for f in ((0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)):
        bm.faces.new([v[i] for i in f])
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('roof', me); sc.collection.objects.link(o); o.location = loc
    return keep(o, m)
def snowcap_gable(loc, w, d, h, overhang=0.08):
    o = prism((loc[0], loc[1], loc[2] + 0.02), w + 0.02, d + 0.02, h, SNOW, overhang); o.scale = (1.0, 1.0, 1.0)
    return o
def bulbs_along(p0, p1, n, cols=None, r=0.022):
    p0, p1 = Vector(p0), Vector(p1)
    for k in range(n):
        t = k / max(1, n - 1); p = p0.lerp(p1, t); p.z -= 0.06 * math.sin(math.pi * t) * (0 if cols is None else 1)
        if cols: ball(p, r, M('bulb_' + str(k % len(cols)), (1, 1, 1), emit=cols[k % len(cols)], strength=16), 10)
        else: ball(p, r, BULB, 10)
def window(loc, w, h, frame=IRON, glow=WARM, cross=True):
    box(loc, (w, 0.02, h), glow)
    box((loc[0], loc[1] - 0.012, loc[2] + h / 2), (w + 0.04, 0.03, 0.03), frame); box((loc[0], loc[1] - 0.012, loc[2] - h / 2), (w + 0.04, 0.03, 0.03), frame)
    if cross:
        box((loc[0], loc[1] - 0.014, loc[2]), (0.025, 0.02, h), frame); box((loc[0], loc[1] - 0.014, loc[2]), (w, 0.02, 0.025), frame)
def base(w=1.9, d=1.3):
    o = box((0, 0, 0.04), (w, d, 0.08), SNOW, bevel=0.04)
    for k in range(5):
        ball((random.uniform(-w / 2, w / 2) * 0.9, random.uniform(-d / 2, -d / 4), 0.07), random.uniform(0.05, 0.1), SNOW, 12).scale = (1.6, 1.0, 0.45)

# ---------------- buildings (front faces -Y) ----------------
def b_netflix():
    base()
    red = M('cinema_red', (0.42, 0.02, 0.02), rough=0.4, coat=0.3)
    box((0, 0.05, 0.62), (1.35, 0.8, 1.08), red, bevel=0.02)
    box((0, 0.05, 1.28), (0.75, 0.75, 0.3), red, bevel=0.02); box((0, 0.05, 1.5), (0.4, 0.7, 0.18), red, bevel=0.02)   # art-deco steps
    box((0, -0.38, 0.95), (1.45, 0.14, 0.24), M('marquee', (0.02, 0.02, 0.02), rough=0.3))
    bulbs_along((-0.7, -0.46, 1.08), (0.7, -0.46, 1.08), 15); bulbs_along((-0.7, -0.46, 0.83), (0.7, -0.46, 0.83), 15)
    box((0, -0.455, 0.955), (1.2, 0.01, 0.13), M('marquee_glow', (1, 0.9, 0.7), emit=(1.0, 0.85, 0.6), strength=6))
    box((0, -0.36, 0.38), (0.4, 0.04, 0.6), M('door_glow', (1, 0.6, 0.3), emit=(1.0, 0.55, 0.22), strength=7))
    for sx in (-1, 1):
        box((0.48 * sx, -0.36, 0.45), (0.26, 0.03, 0.42), GOLD); box((0.48 * sx, -0.375, 0.45), (0.2, 0.02, 0.34), M('poster', (0.5, 0.05, 0.05), emit=(0.9, 0.2, 0.1), strength=2.5))
    box((0.55, -0.45, 1.25), (0.08, 0.3, 0.8), red, bevel=0.01)                    # blade sign
    bulbs_along((0.55, -0.61, 0.9), (0.55, -0.61, 1.6), 8)
    box((0, -0.62, 0.085), (0.42, 0.5, 0.01), M('carpet', (0.5, 0.02, 0.03), rough=0.8, sheen=1.0))
    box((0, 0.05, 1.6), (0.42, 0.72, 0.03), SNOW); box((0, 0.05, 1.18), (1.37, 0.82, 0.03), SNOW)
def b_youtube():
    base()
    box((0, 0.05, 0.55), (1.3, 0.85, 0.95), WOOD, bevel=0.01)
    prism((0, 0.05, 1.02), 1.3, 0.85, 0.55, M('roof_red', (0.4, 0.03, 0.02), rough=0.6))
    snowcap = prism((0, 0.05, 1.05), 1.3, 0.85, 0.55, SNOW, 0.1); snowcap.scale.z = 0.92
    box((0, -0.39, 0.45), (0.8, 0.05, 0.55), M('stage_glow', (1, 0.6, 0.3), emit=(1.0, 0.5, 0.2), strength=5))
    for sx in (-1, 1):
        c = cyl((0.33 * sx, -0.44, 0.45), 0.09, 0.6, M('curtain', (0.45, 0.02, 0.03), rough=0.8, sheen=1.0), 16); c.scale = (1.0, 0.6, 1.0)
    box((0, -0.44, 0.79), (0.9, 0.06, 0.12), M('curtain', (0.45, 0.02, 0.03)))
    # glowing play-button window in the gable
    me = bpy.data.meshes.new('play'); bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-0.09, 0, -0.11), (-0.09, 0, 0.11), (0.12, 0, 0))]
    bm.faces.new(vs); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('play', me); sc.collection.objects.link(o); o.location = (0, -0.42, 1.22)
    keep(o, M('play_white', (1, 1, 1), emit=(1.0, 0.97, 0.9), strength=9))
    box((0, -0.41, 1.22), (0.36, 0.02, 0.26), M('play_red', (0.6, 0.02, 0.02), emit=(0.9, 0.05, 0.03), strength=3), bevel=0.04)
    bulbs_along((-0.72, -0.48, 1.03), (0.0, -0.48, 1.58), 9, [(1, .3, .2), (1, .8, .3), (.4, .7, 1), (.5, 1, .5)])
    bulbs_along((0.0, -0.48, 1.58), (0.72, -0.48, 1.03), 9, [(1, .8, .3), (.4, .7, 1), (.5, 1, .5), (1, .3, .2)])
def b_prime():
    base()
    blue = M('post_blue', (0.03, 0.13, 0.34), rough=0.45, coat=0.2)
    box((0, 0.05, 0.6), (1.3, 0.8, 1.05), blue, bevel=0.02)
    box((0, 0.05, 1.16), (1.42, 0.92, 0.08), M('trim_white', (0.85, 0.85, 0.82), rough=0.5)); box((0, 0.05, 1.22), (1.4, 0.9, 0.05), SNOW)
    cyl((0, -0.37, 0.95), 0.12, 0.04, M('clock_face', (1, 0.95, 0.85), emit=(1, 0.9, 0.7), strength=3), rot=(D(90), 0, 0))
    cyl((0, -0.39, 0.95), 0.135, 0.02, GOLD, rot=(D(90), 0, 0))
    window((-0.4, -0.36, 0.55), 0.3, 0.36); window((0.4, -0.36, 0.55), 0.3, 0.36)
    box((0, -0.36, 0.36), (0.3, 0.03, 0.55), WARM)
    # parcel sled
    box((0.55, -0.62, 0.14), (0.55, 0.32, 0.05), WOOD)
    for k, (x, z, s, col) in enumerate(((0.45, 0.24, 0.16, (0.6, 0.45, 0.25)), (0.66, 0.22, 0.13, (0.08, 0.2, 0.45)), (0.52, 0.38, 0.12, (0.6, 0.05, 0.05)))):
        box((x, -0.62, z), (s, s, s), M(f'parcel{k}', col, rough=0.6), bevel=0.01)
def b_hotstar():
    base()
    pav = M('pavilion_white', (0.8, 0.8, 0.82), rough=0.5); navy = M('stadium_navy', (0.04, 0.05, 0.28), rough=0.4)
    box((0, 0.1, 0.45), (1.3, 0.7, 0.75), pav, bevel=0.02)
    for k in range(5):
        box((-0.52 + k * 0.26, -0.26, 0.47), (0.04, 0.04, 0.8), navy)
    roof = box((0, -0.05, 0.92), (1.45, 1.0, 0.06), navy, rot=(D(-10), 0, 0)); box((0, -0.05, 0.96), (1.4, 0.95, 0.04), SNOW, rot=(D(-10), 0, 0))
    box((0, 0.1, 0.45), (1.0, 0.02, 0.4), WARM).location.y = -0.25
    box((0, 0.3, 1.25), (0.7, 0.1, 0.32), M('board_dark', (0.02, 0.02, 0.03)))
    box((0, 0.24, 1.25), (0.6, 0.02, 0.22), M('score', (1, 0.6, 0.1), emit=(1.0, 0.55, 0.1), strength=5))
    for sx in (-1, 1):
        cyl((0.78 * sx, 0.25, 0.85), 0.025, 1.6, IRON, 12)
        box((0.78 * sx, 0.22, 1.66), (0.3, 0.06, 0.2), M('flood', (1, 1, 1), emit=(0.9, 0.95, 1.0), strength=14))
    bulbs_along((-0.75, -0.55, 0.98), (0.75, -0.55, 0.98), 11, [(0.9, .2, .2), (1, .85, .2), (.2, .5, 1)], r=0.03)
def b_appletv():
    base()
    blk = pattern('black_timber', (0.02, 0.02, 0.022), (0.05, 0.05, 0.055), 'planks', 18, rough=0.5)
    box((0, 0.05, 0.6), (1.35, 0.85, 1.05), blk, bevel=0.01)
    box((0, 0.05, 1.16), (1.55, 1.05, 0.07), IRON); box((0, 0.05, 1.21), (1.5, 1.0, 0.04), SNOW)
    box((0.12, -0.38, 0.58), (0.95, 0.02, 0.86), M('glass_glow', (1, 0.75, 0.5), emit=(1.0, 0.68, 0.38), strength=6))
    for k in range(4):
        box((-0.35 + k * 0.32, -0.395, 0.58), (0.02, 0.02, 0.88), IRON)
    box((0.12, -0.395, 0.58), (0.97, 0.02, 0.02), IRON)
    box((-0.45, -0.6, 0.2), (0.12, 0.12, 0.25), IRON); ball((-0.45, -0.6, 0.36), 0.05, BULB)
def b_spotify():
    base()
    green = M('spot_green', (0.04, 0.32, 0.12), rough=0.45, coat=0.2)
    cyl((0, 0, 0.14), 0.8, 0.14, WOOD, 8, smooth=False); cyl((0, 0, 0.22), 0.82, 0.03, SNOW, 8, smooth=False)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        cyl((0.7 * math.cos(a), 0.7 * math.sin(a), 0.65), 0.03, 0.9, M('cream', (0.85, 0.8, 0.7)), 8)
    cone((0, 0, 1.28), 0.95, 0.05, 0.42, green, 8); cone((0, 0, 1.32), 0.9, 0.05, 0.38, SNOW, 8).scale = (1, 1, 0.8)
    bulbs_along((-0.75, -0.3, 1.08), (0.75, -0.3, 1.08), 12, [(.3, 1, .5), (1, .85, .3)])
    box((0, -0.05, 0.42), (0.18, 0.18, 0.32), DARKWOOD)
    box((0.05, -0.05, 0.6), (0.2, 0.2, 0.06), WOOD)
    cone((0.12, -0.15, 0.82), 0.16, 0.02, 0.35, GOLD, 24, rot=(D(-50), 0, D(20)))
    ld = bpy.data.lights.new('band', 'POINT'); ld.energy = 25; ld.color = (1, .7, .4); o = bpy.data.objects.new('band', ld); sc.collection.objects.link(o); o.location = (0, 0, 0.9); PARTS.append(o)
def b_applemusic():
    base()
    pink = M('shop_pink', (0.75, 0.25, 0.4), rough=0.45, coat=0.2); white = M('trim_white', (0.85, 0.85, 0.82))
    box((0, 0.05, 0.6), (1.2, 0.8, 1.05), pink, bevel=0.02)
    box((0, 0.05, 1.16), (1.3, 0.9, 0.08), white); box((0, 0.05, 1.22), (1.28, 0.88, 0.05), SNOW)
    box((0, -0.5, 0.82), (1.25, 0.32, 0.03), pattern('awning', (0.85, 0.3, 0.45), (0.95, 0.92, 0.9), 'stripes', 10), rot=(D(-28), 0, 0))
    box((-0.22, -0.36, 0.45), (0.6, 0.03, 0.5), M('display_glow', (1, 0.8, 0.85), emit=(1.0, 0.75, 0.7), strength=5))
    box((0.4, -0.36, 0.38), (0.26, 0.03, 0.56), WARM)
    ball((-0.22, -0.4, 0.55), 0.035, M('dancer_skin', (0.9, 0.7, 0.6))); cone((-0.22, -0.4, 0.45), 0.08, 0.01, 0.15, M('tutu', (0.95, 0.85, 0.9), sheen=1.0), 16)
    cyl((-0.22, -0.4, 0.33), 0.1, 0.06, GOLD)
def b_ride():
    base(1.7, 1.2)
    brick = pattern('brick', (0.36, 0.12, 0.07), (0.6, 0.55, 0.5), 'brick', 9)
    box((0, 0.05, 0.55), (1.0, 0.75, 0.95), brick, bevel=0.01)
    prism((0, 0.05, 1.02), 1.0, 0.75, 0.38, M('slate', (0.08, 0.1, 0.14), rough=0.5)); s = prism((0, 0.05, 1.05), 1.0, 0.75, 0.38, SNOW, 0.1); s.scale.z = 0.9
    window((0, -0.33, 0.6), 0.5, 0.36)
    box((0, -0.42, 0.4), (0.62, 0.12, 0.04), WOOD)
    cyl((0, -0.34, 1.12), 0.13, 0.05, M('clock_face', (1, 0.95, 0.85), emit=(1, 0.9, 0.7), strength=3), rot=(D(90), 0, 0))
    cyl((0, -0.37, 1.12), 0.15, 0.02, GOLD, rot=(D(90), 0, 0))
    cyl((0.7, -0.35, 0.65), 0.025, 1.2, IRON, 12); box((0.7, -0.35, 1.3), (0.12, 0.12, 0.16), M('lamp_glow', (1, .7, .4), emit=(1, .62, .28), strength=14))
    box((-0.6, -0.42, 0.25), (0.45, 0.14, 0.04), WOOD); box((-0.6, -0.35, 0.38), (0.45, 0.03, 0.22), WOOD)   # bench
def b_carols():
    base()
    white = M('chapel_white', (0.8, 0.78, 0.74), rough=0.6)
    box((0, 0.15, 0.55), (0.9, 0.9, 0.95), white, bevel=0.01)
    prism((0, 0.15, 1.02), 0.9, 0.9, 0.5, M('roof_green', (0.04, 0.15, 0.08)), 0.06)
    s = prism((0, 0.15, 1.04), 0.9, 0.9, 0.5, SNOW, 0.08); s.scale.z = 0.92
    box((0, -0.33, 0.6), (0.32, 0.32, 1.2), white, bevel=0.01)                      # tower
    cone((0, -0.33, 1.42), 0.27, 0.0, 0.5, M('roof_green', (0.04, 0.15, 0.08)), 4, rot=(0, 0, D(45)))
    cone((0, -0.33, 1.45), 0.25, 0.0, 0.45, SNOW, 4, rot=(0, 0, D(45))).scale = (1, 1, 0.9)
    cone((0, -0.33, 1.08), 0.07, 0.04, 0.1, GOLD, 16, rot=(D(180), 0, 0))
    box((0, -0.5, 0.3), (0.16, 0.02, 0.36), WARM)
    cols = [(0.9, 0.2, 0.2), (0.2, 0.5, 1.0), (1.0, 0.8, 0.2), (0.3, 0.9, 0.4)]
    for k, x in enumerate((-0.3, 0.3)):
        box((x, -0.31, 0.62), (0.14, 0.02, 0.36), M(f'stained{k}', (1, 1, 1), emit=cols[k * 2], strength=5))
    box((0, -0.5, 0.75), (0.12, 0.02, 0.2), M('stained_top', (1, 1, 1), emit=cols[2], strength=5))
def b_about():
    base()
    cream = M('cottage_cream', (0.75, 0.65, 0.5), rough=0.7)
    cyl((0, 0.05, 0.5), 0.55, 0.85, cream, 32)
    cone((0, 0.05, 1.18), 0.75, 0.04, 0.6, pattern('thatch', (0.3, 0.2, 0.08), (0.45, 0.32, 0.12), 'planks', 30), 32)
    cone((0, 0.05, 1.22), 0.7, 0.04, 0.52, SNOW, 32).scale = (1, 1, 0.85)
    cyl((0, -0.48, 0.32), 0.18, 0.05, M('door_green', (0.05, 0.22, 0.1), rough=0.5), 32, rot=(D(90), 0, 0)).scale = (1, 1.4, 1)
    ball((0.08, -0.52, 0.32), 0.022, GOLD)
    window((-0.3, -0.44, 0.6), 0.18, 0.18); window((0.32, -0.44, 0.6), 0.18, 0.18)
    box((0.3, 0.2, 1.3), (0.14, 0.14, 0.45), pattern('brick', (0.36, 0.12, 0.07), (0.6, 0.55, 0.5), 'brick', 9))
    box((0.3, 0.2, 1.54), (0.17, 0.17, 0.04), SNOW)
    cyl((-0.3, -0.62, 0.2), 0.02, 0.24, IRON, 8); box((-0.3, -0.62, 0.38), (0.1, 0.1, 0.14), M('lamp_glow', (1, .7, .4), emit=(1, .62, .28), strength=14))
    ld = bpy.data.lights.new('lant', 'POINT'); ld.energy = 8; ld.color = (1, .6, .3); o = bpy.data.objects.new('lant', ld); sc.collection.objects.link(o); o.location = (-0.3, -0.7, 0.4); PARTS.append(o)

BUILD = {'ride': b_ride, 'netflix': b_netflix, 'primevideo': b_prime, 'youtube': b_youtube, 'jiohotstar': b_hotstar,
         'appletv': b_appletv, 'spotify': b_spotify, 'applemusic': b_applemusic, 'carols': b_carols, 'about': b_about}

# ---------------- lights, camera, render ----------------
def area(loc, e, c, size, tgt=(0, 0, 0.6)):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = e; ld.color = c; ld.size = size
    o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-2.5, -3, 3.5), 220, (1.0, 0.72, 0.48), 2.5)
area((2.5, 2.5, 3.0), 380, (0.5, 0.65, 1.0), 2.0)
area((0, -4.5, 0.8), 30, (0.7, 0.8, 1.0), 4.0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; set_in(w.node_tree.nodes['Background'], 'Color', (0.03, 0.04, 0.08, 1))
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.ortho_scale = 2.35
cam.location = (1.5, -3.6, 2.2); cam.rotation_euler = (Vector((0, 0, 0.78)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('gpu', e)
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
sc.render.resolution_x, sc.render.resolution_y = 600, 600

for key, fn in BUILD.items():
    if ONLY and key != ONLY: continue
    for o in PARTS:
        o.hide_render = True
    PARTS = []
    fn()
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, f'house-{key}.png'); bpy.ops.render.render(write_still=True)
    print('HOUSE', key)
