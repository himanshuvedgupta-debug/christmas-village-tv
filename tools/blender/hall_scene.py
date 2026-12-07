"""Christmas Express home background: a lamplit railway departure hall at night (EEVEE).
Seamless 10 s loop (240 frames @24fps): camera drift is a sine that returns to start; snow tiles repeat; lights twinkle on a 240-frame cycle.

Run:  Blender -b --factory-startup --python tools/blender/hall_scene.py -- <out_dir> [still|anim] [res_scale]
Procedural only (no downloaded assets).
"""
import bpy, sys, os, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); MODE = argv[1] if len(argv) > 1 else 'still'
RES = float(argv[2]) if len(argv) > 2 else 1.0
os.makedirs(OUT, exist_ok=True)
random.seed(11)
N = 144
D = math.radians

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
sc = bpy.context.scene

def set_in(n, k, v):
    if k in n.inputs: n.inputs[k].default_value = v

def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1)); set_in(b, 'Roughness', rough); set_in(b, 'Metallic', metal)
    if emit: set_in(b, 'Emission Color', (*emit, 1)); set_in(b, 'Emission Strength', strength)
    return m

def box(loc, size, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    o.data.materials.append(m); return o

def cyl(loc, r, depth, m, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def sphere(loc, r, m, seg=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

# ---------- materials ----------
WALL = mat('wall', (0.10, 0.055, 0.035), rough=0.75)
WALL_LOW = mat('wainscot', (0.05, 0.025, 0.015), rough=0.45)
BRASS = mat('brass', (0.8, 0.55, 0.22), rough=0.25, metal=1.0)
IRON = mat('iron', (0.02, 0.022, 0.025), rough=0.4, metal=0.8)
NIGHT = mat('window_night', (0.0, 0.0, 0.0), emit=(0.05, 0.11, 0.3), strength=1.6)
FLAKE = bpy.data.materials.new('flake'); FLAKE.use_nodes = True
_nt = FLAKE.node_tree; _nt.nodes.clear()
_out = _nt.nodes.new('ShaderNodeOutputMaterial'); _em = _nt.nodes.new('ShaderNodeEmission'); _em.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1); _em.inputs['Strength'].default_value = 2.5
_tr = _nt.nodes.new('ShaderNodeBsdfTransparent'); _mx = _nt.nodes.new('ShaderNodeMixShader')
_geo = _nt.nodes.new('ShaderNodeNewGeometry'); _sep = _nt.nodes.new('ShaderNodeSeparateXYZ'); _nt.links.new(_geo.outputs['Position'], _sep.inputs[0])
def _m(op, a, b=None):
    n = _nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: _nt.links.new(v, n.inputs[i])
    return n.outputs[0]
_zm = _m('MULTIPLY', _m('GREATER_THAN', _sep.outputs['Z'], 1.25), _m('LESS_THAN', _sep.outputs['Z'], 5.0))
_xm = None
for _c in (-4.2, 0.0, 4.2):
    _w = _m('LESS_THAN', _m('ABSOLUTE', _m('SUBTRACT', _sep.outputs['X'], _c)), 1.12)
    _xm = _w if _xm is None else _m('MAXIMUM', _xm, _w)
_mask = _m('MULTIPLY', _zm, _xm)
_nt.links.new(_mask, _mx.inputs[0]); _nt.links.new(_tr.outputs[0], _mx.inputs[1]); _nt.links.new(_em.outputs[0], _mx.inputs[2])
_nt.links.new(_mx.outputs[0], _out.inputs['Surface'])
try:
    FLAKE.surface_render_method = 'BLENDED'
except Exception:
    pass
LAMP = mat('lamp_glow', (1, 0.7, 0.4), emit=(1.0, 0.62, 0.28), strength=25)
PINE = mat('pine', (0.01, 0.07, 0.03), rough=0.8)
RED = mat('ribbon', (0.45, 0.02, 0.02), rough=0.4)
STAR = mat('star', (1, 0.8, 0.3), emit=(1.0, 0.75, 0.3), strength=30)
# floor: wood planks via wave texture, glossy for reflections
FLOOR = mat('floor', (0.12, 0.06, 0.03), rough=0.18)
nt = FLOOR.node_tree; b = nt.nodes['Principled BSDF']
wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; set_in(wv, 'Scale', 3.0); set_in(wv, 'Distortion', 4.0); set_in(wv, 'Detail', 6.0)
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.06, 0.028, 0.012, 1); ramp.color_ramp.elements[1].color = (0.16, 0.08, 0.035, 1)
nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

# ---------- architecture ----------
W, DEP, H = 14.0, 9.0, 7.5   # hall width, depth (back wall at y=DEP), height
box((0, DEP / 2, -0.05), (W, DEP + 6, 0.1), FLOOR)
box((0, DEP, H / 2), (W, 0.3, H), WALL)                       # back wall
box((0, DEP - 0.17, 0.6), (W, 0.06, 1.2), WALL_LOW)           # wainscot
for sx in (-1, 1):
    box((sx * W / 2, DEP / 2, H / 2), (0.3, DEP + 6, H), WALL)
box((0, DEP / 2, H), (W, DEP + 6, 0.2), WALL)                  # ceiling
# arched windows: night glass + iron mullions + brass frame + wreath
for i, x in enumerate((-4.2, 0.0, 4.2)):
    wdt, top = 2.4, 5.6
    box((x, DEP - 0.2, 3.2), (wdt, 0.04, 4.0), NIGHT)
    cyl((x, DEP - 0.2, 5.2), wdt / 2, 0.04, NIGHT, rot=(D(90), 0, 0), verts=48)
    for dx in (-wdt / 3, 0, wdt / 3):
        box((x + dx, DEP - 0.3, 3.6), (0.05, 0.05, 4.8), IRON)
    for z in (2.0, 3.4, 4.8):
        box((x, DEP - 0.3, z), (wdt, 0.05, 0.05), IRON)
    for sx in (-1, 1):
        box((x + sx * wdt / 2, DEP - 0.3, 3.0), (0.14, 0.12, 4.2), BRASS)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.13, location=(x, DEP - 0.42, 5.2), rotation=(D(90), 0, 0))
    wr = bpy.context.object; wr.data.materials.append(PINE)
    sphere((x, DEP - 0.57, 4.62), 0.12, RED)
    for k in range(10):
        a = 2 * math.pi * k / 10
        sphere((x + 0.55 * math.cos(a), DEP - 0.54, 5.2 + 0.55 * math.sin(a)), 0.035, LAMP if k % 2 else RED)
# columns
for x in (-6.2, -2.1, 2.1, 6.2):
    cyl((x, DEP - 0.5, H / 2), 0.28, H, WALL_LOW, verts=24)
    cyl((x, DEP - 0.5, 0.15), 0.38, 0.3, BRASS, verts=24)

# ---------- snow outside: two stacked identical tiles that slide down one tile-height per loop ----------
snow_root = bpy.data.objects.new('snow_root', None); sc.collection.objects.link(snow_root)
TILE = 4.4
flakes = []
for k in range(260):
    x = random.choice((-4.2, 0.0, 4.2)) + random.uniform(-1.15, 1.15); z = random.uniform(0, TILE); y = DEP - random.uniform(0.22, 0.27)
    for dz in (0, TILE):
        f = sphere((x, y, z + dz + 1.2), random.uniform(0.012, 0.028), FLAKE, seg=6); f.parent = snow_root
snow_root.location.z = 0; snow_root.keyframe_insert('location', frame=1)
snow_root.location.z = -TILE; snow_root.keyframe_insert('location', frame=N + 1)
for fc in snow_root.animation_data.action.fcurves if hasattr(snow_root.animation_data.action, 'fcurves') else []:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
# backdrop outside: dark blue sky with faint distant lights
box((0, DEP + 3.2, 3.5), (W, 0.1, 9), mat('sky', (0, 0, 0), emit=(0.03, 0.07, 0.16), strength=1.0))
for k in range(30):
    sphere((random.uniform(-6, 6), DEP + 3.0, random.uniform(0.5, 2.0)), random.uniform(0.04, 0.08), LAMP, seg=8)

# ---------- pendant lamps (warm key light with haze) ----------
for x, y in ((-4.2, 5.5), (0, 4.6), (4.2, 5.5), (-2.1, 2.6), (2.1, 2.6)):
    cyl((x, y, H - 0.9), 0.008, 1.8, IRON)
    bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.08, depth=0.32, location=(x, y, H - 1.95), vertices=32)
    c = bpy.context.object; c.data.materials.append(BRASS)
    sphere((x, y, H - 2.08), 0.13, LAMP)
    ld = bpy.data.lights.new('pend', 'SPOT'); ld.energy = 1600; ld.color = (1.0, 0.62, 0.3); ld.spot_size = D(75); ld.spot_blend = 0.6
    ld.shadow_soft_size = 0.15
    L = bpy.data.objects.new('pend', ld); sc.collection.objects.link(L); L.location = (x, y, H - 2.1); L.rotation_euler = (0, 0, 0)
    pd = bpy.data.lights.new('pend_fill', 'POINT'); pd.energy = 60; pd.color = (1.0, 0.6, 0.3)
    P = bpy.data.objects.new('pend_fill', pd); sc.collection.objects.link(P); P.location = (x, y, H - 2.0)

# ---------- Christmas tree (right) with twinkling lights ----------
TX, TY = 5.6, 7.4
for k, (z, r) in enumerate(((0.9, 1.5), (2.0, 1.2), (3.0, 0.9), (3.9, 0.6))):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.05, depth=1.6, location=(TX, TY, z + 0.5), vertices=40)
    t = bpy.context.object; t.data.materials.append(PINE)
cyl((TX, TY, 0.25), 0.18, 0.5, WALL_LOW)
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.22, location=(TX, TY, 5.0)); bpy.context.object.data.materials.append(STAR)
cols = [(1.0, 0.25, 0.2), (1.0, 0.75, 0.3), (0.4, 0.7, 1.0), (0.5, 1.0, 0.5)]
for k in range(70):
    z = random.uniform(0.6, 4.6); r = max(0.1, (4.9 - z) / 4.3 * 1.45); a = random.uniform(0, 2 * math.pi)
    m = mat(f'bulb{k}', (1, 1, 1), emit=cols[k % 4], strength=12)
    s = sphere((TX + r * math.cos(a), TY + r * math.sin(a), z), 0.045, m, seg=8)
    em = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    ph = random.uniform(0, 2 * math.pi); cyc = random.choice((1, 2, 3))
    for f in range(1, N + 2, 8):
        em.default_value = 6 + 10 * (0.5 + 0.5 * math.sin(ph + 2 * math.pi * cyc * (f - 1) / N))
        em.keyframe_insert('default_value', frame=f)
# warm glow on the floor near the tree
pt = bpy.data.lights.new('tree_glow', 'POINT'); pt.energy = 300; pt.color = (1.0, 0.6, 0.3)
po = bpy.data.objects.new('tree_glow', pt); sc.collection.objects.link(po); po.location = (TX - 1.6, TY - 2.4, 2.2)
# soft warm fill from the front so walls and floor read
fa = bpy.data.lights.new('front_fill', 'AREA'); fa.energy = 900; fa.size = 8; fa.color = (1.0, 0.72, 0.45)
fo = bpy.data.objects.new('front_fill', fa); sc.collection.objects.link(fo); fo.location = (0, -1.5, 6.5); fo.rotation_euler = (D(35), 0, 0)
# cool moonlight spilling through the windows
for x in (-4.2, 0.0, 4.2):
    md = bpy.data.lights.new('moon_win', 'SPOT'); md.energy = 1200; md.color = (0.5, 0.65, 1.0); md.spot_size = D(30); md.spot_blend = 0.8
    mo = bpy.data.objects.new('moon_win', md); sc.collection.objects.link(mo); mo.location = (x, DEP + 1.5, 6.5)
    mo.rotation_euler = (Vector((x * 0.8, 2.5, 0)) - mo.location).to_track_quat('-Z', 'Y').to_euler()
# benches (silhouettes) left
for x in (-4.6, -2.4):
    box((x, 4.0, 0.45), (1.6, 0.45, 0.08), WALL_LOW, bevel=0.02)
    box((x, 4.2, 0.75), (1.6, 0.06, 0.6), WALL_LOW, bevel=0.02)
    for dx in (-0.7, 0.7):
        box((x + dx, 4.0, 0.22), (0.06, 0.4, 0.45), IRON)

# ---------- world, haze, render ----------
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
set_in(world.node_tree.nodes['Background'], 'Color', (0.02, 0.03, 0.06, 1))
vol = world.node_tree.nodes.new('ShaderNodeVolumePrincipled'); set_in(vol, 'Density', 0.008); set_in(vol, 'Anisotropy', 0.5)
world.node_tree.links.new(vol.outputs['Volume'], world.node_tree.nodes['World Output'].inputs['Volume'])

for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng; break
    except Exception:
        pass
ee = sc.eevee
for k, v in (('taa_render_samples', 12), ('use_raytracing', True), ('volumetric_tile_size', '8'), ('volumetric_samples', 32),
             ('use_shadows', True), ('use_volumetric_shadows', True), ('use_bloom', True), ('volumetric_end', 40.0)):
    if hasattr(ee, k):
        try: setattr(ee, k, v)
        except Exception as e: print('skip', k, e)
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
sc.render.resolution_x, sc.render.resolution_y = int(1920 * RES), int(1080 * RES)
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = N

# camera: slow seamless drift
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 28
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt); tgt.location = (0.3, DEP, 3.4)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f in range(1, N + 2, 6):
    t = (f - 1) / N
    cam.location = (0.9 * math.sin(2 * math.pi * t), -2.6 + 0.35 * math.sin(4 * math.pi * t), 2.1 + 0.12 * math.cos(2 * math.pi * t))
    cam.keyframe_insert('location', frame=f)

if MODE == 'still':
    sc.frame_set(1); sc.render.filepath = os.path.join(OUT, 'hall_still.png'); bpy.ops.render.render(write_still=True)
else:
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('HALL DONE', OUT)
