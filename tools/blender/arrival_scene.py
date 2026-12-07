"""Opening scene: the Christmas Express arrives at a snowy night platform (EEVEE, 8 s = 192 frames @24fps).

Run:  Blender -b --factory-startup --python tools/blender/arrival_scene.py -- <out_dir> [still|anim] [res_scale] [still_frame]
Procedural only (no downloaded assets).
"""
import bpy, sys, os, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); MODE = argv[1] if len(argv) > 1 else 'still'
RES = float(argv[2]) if len(argv) > 2 else 1.0
STILL_F = int(argv[3]) if len(argv) > 3 else 120
os.makedirs(OUT, exist_ok=True)
random.seed(5)
N = 192; STOP = 150
D = math.radians

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
sc = bpy.context.scene

def set_in(n, k, v):
    if k in n.inputs: n.inputs[k].default_value = v

def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1)); set_in(b, 'Roughness', rough); set_in(b, 'Metallic', metal)
    if emit: set_in(b, 'Emission Color', (*emit, 1)); set_in(b, 'Emission Strength', strength)
    return m

def obj_setup(o, m, parent=None, smooth=False, bevel=0.0):
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    if m: o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o

def box(loc, size, m, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    return obj_setup(o, m, parent, bevel=bevel)

def cyl(loc, r, depth, m, parent=None, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    return obj_setup(bpy.context.object, m, parent, smooth=True)

def sphere(loc, r, m, parent=None, seg=12):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    return obj_setup(bpy.context.object, m, parent, smooth=True)

# ---------- materials ----------
NAVY = mat('livery_navy', (0.05, 0.10, 0.20), rough=0.28, metal=0.35)
OXBLOOD = mat('livery_trim', (0.22, 0.025, 0.02), rough=0.35)
BRASS = mat('brass', (0.8, 0.55, 0.22), rough=0.25, metal=1.0)
IRON = mat('iron', (0.02, 0.022, 0.025), rough=0.45, metal=0.8)
SOOT = mat('soot', (0.015, 0.015, 0.018), rough=0.6, metal=0.4)
WINDOW = mat('window_warm', (1, 0.7, 0.4), emit=(1.0, 0.6, 0.26), strength=14)
HEAD = mat('headlamp', (1, 0.95, 0.8), emit=(1.0, 0.92, 0.75), strength=60)
SNOW = mat('snow', (0.6, 0.66, 0.78), rough=0.5)
PLAT = mat('platform', (0.12, 0.12, 0.13), rough=0.7)
FLAKE = mat('flake', (1, 1, 1), emit=(0.85, 0.9, 1.0), strength=3)
LAMPG = mat('lamp_glass', (1, 0.7, 0.4), emit=(1.0, 0.62, 0.28), strength=30)
BOKEH = mat('bokeh', (1, 0.6, 0.3), emit=(1.0, 0.55, 0.22), strength=20)

# ---------- ground, track, platform ----------
box((0, 30, -0.05), (60, 120, 0.1), SNOW)
for x in (-0.72, 0.72):
    box((x, 30, 0.08), (0.08, 120, 0.12), IRON)
for y in range(-20, 90, 1):
    box((0, y, 0.02), (2.4, 0.22, 0.06), mat('sleeper', (0.06, 0.04, 0.03), rough=0.8) if y == -20 else bpy.data.materials['sleeper'])
box((4.6, 30, 0.5), (5.0, 120, 1.0), PLAT)
box((2.15, 30, 1.0), (0.25, 120, 0.04), mat('edge_line', (0.75, 0.6, 0.15), rough=0.5))
box((4.6, 30, 1.03), (5.0, 120, 0.04), SNOW)
for y in range(-8, 70, 9):
    cyl((5.6, y, 2.7), 0.06, 3.4, IRON)
    box((5.6, y, 4.5), (0.35, 0.35, 0.5), LAMPG)
    bpy.ops.mesh.primitive_cone_add(radius1=0.32, radius2=0.05, depth=0.25, location=(5.6, y, 4.85), vertices=24); obj_setup(bpy.context.object, IRON)
    ld = bpy.data.lights.new('platlamp', 'POINT'); ld.energy = 700; ld.color = (1.0, 0.62, 0.3); ld.shadow_soft_size = 0.2
    L = bpy.data.objects.new('platlamp', ld); sc.collection.objects.link(L); L.location = (5.6, y, 4.4)
# station canopy edge and distant town lights
box((6.5, 30, 5.6), (3.2, 120, 0.15), IRON)
for k in range(60):
    sphere((random.uniform(-40, 40), random.uniform(80, 110), random.uniform(0.5, 9)), random.uniform(0.15, 0.4), BOKEH, seg=8)

# ---------- the train (parented to an animated empty) ----------
train = bpy.data.objects.new('train', None); sc.collection.objects.link(train)
def carriage(y0, length=13.0):
    box((0, y0 + length / 2, 2.0), (2.9, length, 2.2), NAVY, train, bevel=0.06)
    box((0, y0 + length / 2, 1.05), (2.92, length, 0.25), OXBLOOD, train)
    box((0, y0 + length / 2, 3.12), (2.75, length + 0.1, 0.12), SOOT, train)
    cyl((0, y0 + length / 2, 3.05), 1.45, length, SOOT, train, rot=(D(90), 0, 0), verts=40).scale = (1, 1, 1)
    bpy.context.object.scale = (1.0, 0.28, 1.0)
    box((0, y0 + length / 2, 3.42), (2.2, length - 0.4, 0.12), SNOW, train, bevel=0.05)
    for k in range(9):
        yy = y0 + 0.9 + k * (length - 1.8) / 8.0
        for sx in (-1, 1):
            box((sx * 1.46, yy, 2.35), (0.03, 0.9, 0.75), WINDOW, train)
    for yy in (y0 + 2.0, y0 + length - 2.0):
        for sx in (-1, 1):
            for dy in (-0.6, 0.6):
                cyl((sx * 1.2, yy + dy, 0.5), 0.45, 0.15, IRON, train, rot=(0, D(90), 0))
def locomotive(y0):
    cyl((0, y0 + 4.0, 2.3), 1.15, 7.0, NAVY, train, rot=(D(90), 0, 0), verts=40)
    for yy in (y0 + 1.5, y0 + 3.5, y0 + 5.5):
        cyl((0, yy, 2.3), 1.18, 0.12, BRASS, train, rot=(D(90), 0, 0), verts=40)
    cyl((0, y0 + 0.35, 2.3), 1.05, 0.7, SOOT, train, rot=(D(90), 0, 0), verts=40)       # smokebox front
    cyl((0, y0 + 1.4, 3.9), 0.32, 1.4, SOOT, train)                                     # chimney
    cyl((0, y0 + 3.6, 3.55), 0.45, 0.6, BRASS, train)                                   # dome
    box((0, y0 + 9.0, 2.6), (2.9, 3.2, 3.2), NAVY, train, bevel=0.05)                   # cab
    box((0, y0 + 9.0, 4.25), (3.2, 3.6, 0.15), SOOT, train)
    for sx in (-1, 1): box((sx * 1.46, y0 + 8.8, 3.1), (0.03, 1.2, 0.9), WINDOW, train)
    box((0, y0 + 9.0, 4.36), (2.6, 3.0, 0.1), SNOW, train)
    for k in range(7):                                                                   # cow-catcher: slanted iron bars
        box((-1.05 + k * 0.35, y0 - 0.55, 0.55), (0.08, 0.9, 0.08), IRON, train, rot=(D(-40), 0, 0))
    box((0, y0 - 0.2, 0.95), (2.4, 0.15, 0.12), IRON, train)
    box((0, y0 - 0.15, 1.15), (2.6, 0.3, 0.25), OXBLOOD, train, bevel=0.03)              # buffer beam
    cyl((0, y0 - 0.02, 3.2), 0.28, 0.25, BRASS, train, rot=(D(90), 0, 0))
    hl = sphere((0, y0 - 0.12, 3.2), 0.2, HEAD, train)
    for k, yy in enumerate((y0 + 2.0, y0 + 4.0, y0 + 6.0)):
        for sx in (-1, 1):
            cyl((sx * 1.2, yy, 0.85), 0.8, 0.18, IRON, train, rot=(0, D(90), 0))
    # headlight beam
    sd = bpy.data.lights.new('headbeam', 'SPOT'); sd.energy = 6000; sd.color = (1.0, 0.9, 0.7); sd.spot_size = D(22); sd.spot_blend = 0.5
    so = bpy.data.objects.new('headbeam', sd); sc.collection.objects.link(so); so.parent = train
    so.location = (0, y0 - 0.3, 3.2); so.rotation_euler = (D(95), 0, 0)
    return (0, y0 + 1.4, 4.6)
stack = locomotive(0.0)
for i in range(3):
    carriage(11.2 + i * 13.6)

def train_y(f):
    if f >= STOP: return -1.0
    t = (f - 1) / float(STOP - 1)
    return -1.0 + 70.0 * (1 - t) ** 2.2
for f in range(1, N + 1, 2):
    train.location.y = train_y(f); train.keyframe_insert('location', frame=f)

# ---------- steam puffs (volumetric spheres) from the chimney, plus a hiss burst at the stop ----------
steam = mat('steam', (1, 1, 1))
nt = steam.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
pv = nt.nodes.new('ShaderNodeVolumePrincipled'); set_in(pv, 'Density', 1.2); set_in(pv, 'Color', (0.85, 0.88, 0.95, 1))
nt.links.new(pv.outputs['Volume'], nt.nodes['Material Output'].inputs['Volume'])
for k in range(26):
    born = 1 + k * 7
    o = sphere(stack, 0.4, steam, seg=16)
    life = 60
    for f, kk in ((born - 1, 0.0), (born, 0.05), (born + life // 2, 0.6), (born + life, 1.0)):
        if f < 1: continue
        ty = train_y(min(f, N))
        drift = Vector((0.4 * kk, 3.0 * kk * (1 if f < STOP else 0.3), 2.6 * kk))
        o.location = Vector((stack[0], stack[1] + ty, stack[2])) + drift
        sz = 0.001 if kk == 0 else (0.4 + 2.2 * kk)
        o.scale = (sz, sz, sz)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
for k in range(10):   # hiss burst along the wheels when the train stops
    o = sphere((random.choice((-1.6, 1.6)), random.uniform(-0.5, 8), 0.6), 0.5, steam, seg=16)
    for f, sz in ((STOP - 2, 0.001), (STOP + 4, 1.2), (N, 2.8)):
        o.scale = (sz, sz, sz); o.keyframe_insert('scale', frame=f)

# ---------- falling snow (two stacked tiles slide one tile per scene; looping not needed here) ----------
snow_root = bpy.data.objects.new('snow_root', None); sc.collection.objects.link(snow_root)
for k in range(700):
    p = (random.uniform(-6, 9), random.uniform(-10, 30), random.uniform(0, 8))
    f = sphere(p, random.uniform(0.012, 0.03), FLAKE, snow_root, seg=6)
snow_root.keyframe_insert('location', frame=1)
snow_root.location.z = -3.0; snow_root.keyframe_insert('location', frame=N)

# warm light over the track where the train stops, and a cool rim from behind
for y, e, c in ((0.0, 4000, (1.0, 0.7, 0.45)), (14.0, 3000, (1.0, 0.7, 0.45))):
    al = bpy.data.lights.new('track_key', 'AREA'); al.energy = e; al.size = 6; al.color = c
    ao = bpy.data.objects.new('track_key', al); sc.collection.objects.link(ao); ao.location = (4.0, y, 8.0)
    ao.rotation_euler = (Vector((0, y + 2, 1.5)) - ao.location).to_track_quat('-Z', 'Y').to_euler()
rl = bpy.data.lights.new('rim', 'AREA'); rl.energy = 5000; rl.size = 10; rl.color = (0.5, 0.65, 1.0)
ro = bpy.data.objects.new('rim', rl); sc.collection.objects.link(ro); ro.location = (-8, 30, 9)
ro.rotation_euler = (Vector((0, 5, 2)) - ro.location).to_track_quat('-Z', 'Y').to_euler()
# ---------- world / render ----------
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
set_in(world.node_tree.nodes['Background'], 'Color', (0.03, 0.05, 0.11, 1))
vol = world.node_tree.nodes.new('ShaderNodeVolumePrincipled'); set_in(vol, 'Density', 0.005); set_in(vol, 'Anisotropy', 0.6)
set_in(vol, 'Color', (0.8, 0.86, 1.0, 1))
world.node_tree.links.new(vol.outputs['Volume'], world.node_tree.nodes['World Output'].inputs['Volume'])
md = bpy.data.lights.new('moon', 'SUN'); md.energy = 1.6; md.color = (0.55, 0.68, 1.0)
mo = bpy.data.objects.new('moon', md); sc.collection.objects.link(mo); mo.rotation_euler = (D(50), D(-20), D(160))

for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.render.engine = eng; break
    except Exception:
        pass
ee = sc.eevee
for k, v in (('taa_render_samples', 12), ('use_raytracing', True), ('volumetric_tile_size', '8'), ('volumetric_samples', 32),
             ('use_volumetric_shadows', True), ('volumetric_end', 70.0)):
    if hasattr(ee, k):
        try: setattr(ee, k, v)
        except Exception as e: print('skip', k, e)
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
sc.render.resolution_x, sc.render.resolution_y = int(1920 * RES), int(1080 * RES)
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = N

cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 32
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f, cl, tl in ((1, (3.6, -9.5, 2.0), (-0.5, 20, 2.4)), (STOP, (3.9, -8.6, 1.9), (-0.3, 4, 2.4)), (N, (3.9, -8.3, 1.9), (-0.3, 3, 2.4))):
    cam.location = cl; tgt.location = tl
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)

if MODE == 'still':
    sc.frame_set(STILL_F); sc.render.filepath = os.path.join(OUT, f'arrival_{STILL_F}.png'); bpy.ops.render.render(write_still=True)
else:
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('ARRIVAL DONE', OUT)
