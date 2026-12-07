"""Pip v2: film-style proportions, sculpted face, fabric/knit materials and cinematic night lighting.

Run:  Blender -b --factory-startup --python tools/blender/pip_v2.py -- <out_dir> [samples]
Procedural only (no downloaded assets).
"""
import bpy, sys, math, os, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'design/pip-v2')
SAMPLES = int(argv[1]) if len(argv) > 1 else 128
os.makedirs(OUT, exist_ok=True)
random.seed(7)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
scene = bpy.context.scene

# ---------------- materials ----------------
def set_in(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value

def mat(name, color, rough=0.5, metal=0.0, sss=0.0, sheen=0.0, emit=None, strength=0.0, coat=0.0, sss_radius=(0.9, 0.35, 0.2)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1)); set_in(b, 'Roughness', rough); set_in(b, 'Metallic', metal)
    set_in(b, 'Subsurface Weight', sss); set_in(b, 'Subsurface Radius', sss_radius); set_in(b, 'Subsurface Scale', 0.06)
    set_in(b, 'Sheen Weight', sheen); set_in(b, 'Sheen Roughness', 0.4); set_in(b, 'Coat Weight', coat)
    if emit:
        set_in(b, 'Emission Color', (*emit, 1)); set_in(b, 'Emission Strength', strength)
    return m

def bump(m, kind='noise', scale=40.0, strength=0.15, distortion=0.0):
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    if kind == 'wave':
        tex = nt.nodes.new('ShaderNodeTexWave'); tex.wave_type = 'BANDS'; tex.bands_direction = 'Z'
        set_in(tex, 'Scale', scale); set_in(tex, 'Distortion', distortion); out = tex.outputs['Fac']
    else:
        tex = nt.nodes.new('ShaderNodeTexNoise'); set_in(tex, 'Scale', scale); set_in(tex, 'Detail', 10.0)
        set_in(tex, 'Distortion', distortion); out = tex.outputs['Fac']
    bn = nt.nodes.new('ShaderNodeBump'); set_in(bn, 'Strength', strength)
    prev = b.inputs['Normal'].links[0].from_node if b.inputs['Normal'].is_linked else None
    nt.links.new(out, bn.inputs['Height'])
    if prev is not None:
        nt.links.new(prev.outputs['Normal'], bn.inputs['Normal'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m

SKIN = mat('skin', (0.86, 0.58, 0.45), rough=0.42, sss=0.45)
bump(SKIN, 'noise', 220, 0.015)
LID = SKIN
CHEEK = mat('cheek', (0.86, 0.52, 0.43), rough=0.45, sss=0.4)
LIP = mat('lip', (0.62, 0.27, 0.24), rough=0.35, sss=0.3)
TUNIC = mat('tunic', (0.30, 0.018, 0.014), rough=0.7, sheen=1.0)
bump(TUNIC, 'noise', 6, 0.18, 2.0); bump(TUNIC, 'noise', 160, 0.06)
TIGHTS = mat('tights', (0.025, 0.10, 0.045), rough=0.75, sheen=0.6)
bump(TIGHTS, 'wave', 90, 0.08)
KNIT = mat('knit', (0.04, 0.17, 0.08), rough=0.9, sheen=0.8)
bump(KNIT, 'wave', 70, 0.35, 3.0); bump(KNIT, 'noise', 200, 0.1)
HAT = mat('hat', (0.30, 0.018, 0.014), rough=0.75, sheen=1.0)
bump(HAT, 'noise', 5, 0.2, 2.5); bump(HAT, 'noise', 180, 0.05)
FUR = mat('fur', (0.88, 0.84, 0.76), rough=0.95, sheen=1.0)
bump(FUR, 'noise', 260, 0.55, 1.0); bump(FUR, 'noise', 25, 0.25)
BRASS = mat('brass', (0.82, 0.58, 0.26), rough=0.25, metal=1.0)
bump(BRASS, 'noise', 80, 0.05)
LEATHER = mat('leather', (0.09, 0.045, 0.025), rough=0.45, coat=0.35)
bump(LEATHER, 'noise', 120, 0.12)
BOOT = mat('boot', (0.20, 0.10, 0.05), rough=0.4, coat=0.5)
bump(BOOT, 'noise', 90, 0.1)
EYE_W = mat('eye_white', (0.92, 0.9, 0.86), rough=0.08, coat=1.0, sss=0.2)
IRIS = mat('iris', (0.16, 0.08, 0.03), rough=0.05, coat=1.0)
PUPIL = mat('pupil', (0.01, 0.01, 0.01), rough=0.05, coat=1.0)
SPARK = mat('spark', (1, 1, 1), emit=(1, 0.95, 0.9), strength=10)
HAIR = mat('hair', (0.22, 0.11, 0.05), rough=0.55, sheen=0.5)
bump(HAIR, 'wave', 120, 0.4, 6.0)
GLASS = mat('glass', (1.0, 0.55, 0.2), rough=0.25, emit=(1.0, 0.48, 0.14), strength=9)
SNOW = mat('snow', (0.55, 0.62, 0.75), rough=0.5, sss=0.3, sss_radius=(0.4, 0.5, 0.7))
bump(SNOW, 'noise', 18, 0.35); bump(SNOW, 'noise', 300, 0.15)
FLAKE = mat('flake', (0.9, 0.93, 1.0), emit=(0.8, 0.86, 1.0), strength=0.6)
WARM_BOKEH = mat('bokeh_warm', (1, 0.6, 0.3), emit=(1.0, 0.55, 0.22), strength=25)
COOL_BOKEH = mat('bokeh_cool', (0.6, 0.7, 1), emit=(0.55, 0.68, 1.0), strength=8)

# ---------------- helpers ----------------
def finish(ob, m, sub=2, smooth=True):
    ob.data.materials.append(m)
    if smooth and hasattr(ob.data, 'polygons'):
        for p in ob.data.polygons:
            p.use_smooth = True
    if sub:
        md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    return ob

def sphere(loc, r, m, scale=(1, 1, 1), sub=1, seg=48, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(6, seg // 2), rotation=rot)
    ob = bpy.context.object; ob.scale = scale
    return finish(ob, m, sub)

def torus(loc, R, r, m, rot=(0, 0, 0), sub=1):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=72, minor_segments=24)
    return finish(bpy.context.object, m, sub)

def cone(loc, r1, r2, depth, m, rot=(0, 0, 0), sub=2):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=48)
    return finish(bpy.context.object, m, sub)

def curve(points, radii, bevel, m, name='curve'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 10; cu.resolution_u = 24; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p, r in zip(sp.bezier_points, points, radii):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = r
    ob = bpy.data.objects.new(name, cu); scene.collection.objects.link(ob); ob.data.materials.append(m)
    return ob

def tube(points, r, m, name='tube', radii=None):
    return curve(points, radii or [1.0] * len(points), r, m, name)

def lathe(profile, m, name='lathe', sub=1):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(r, 0, z) for r, z in profile], [(i, i + 1) for i in range(len(profile) - 1)], [])
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    sc = ob.modifiers.new('screw', 'SCREW'); sc.steps = 72; sc.render_steps = 72; sc.use_smooth_shade = True; sc.use_merge_vertices = True
    if sub:
        sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = sub; sd.render_levels = sub
    ob.data.materials.append(m)
    return ob

def cube(loc, scale, m, rot=(0, 0, 0), wire=None, sub=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object; ob.scale = scale
    if wire:
        w = ob.modifiers.new('wire', 'WIREFRAME'); w.thickness = wire
    return finish(ob, m, sub, smooth=False)

# ---------------- Pip (faces -Y, Z up, ~3.35 tall) ----------------
# boots with curled toes
for sx in (-1, 1):
    x = 0.17 * sx
    sphere((x, -0.06, 0.1), 1, BOOT, scale=(0.15, 0.3, 0.11))
    tube([(x, -0.3, 0.1), (x, -0.43, 0.17), (x, -0.42, 0.29), (x, -0.34, 0.27)], 0.05, BOOT, 'toe', [1.0, 0.8, 0.5, 0.25])
    sphere((x, -0.34, 0.27), 0.022, BRASS)  # bell on the curl
    tube([(x, 0, 0.17), (x * 1.05, -0.02, 0.55), (x, 0, 0.92)], 0.095, TIGHTS, 'leg')
    torus((x, -0.02, 0.2), 0.1, 0.035, FUR)  # boot cuff

# tunic with flared hem, fur trim, belt
lathe([(0.0, 0.84), (0.52, 0.84), (0.56, 0.90), (0.50, 1.10), (0.42, 1.35), (0.38, 1.62), (0.34, 1.85), (0.28, 1.97), (0.0, 1.99)], TUNIC, 'tunic')
torus((0, 0, 0.87), 0.55, 0.065, FUR, sub=2)
torus((0, 0, 1.30), 0.415, 0.045, LEATHER)
cube((0, -0.455, 1.30), (0.13, 0.03, 0.11), BRASS, wire=0.22)
for z, r in ((1.47, 0.40), (1.62, 0.38), (1.77, 0.355)):
    sphere((0, -r - 0.005, z), 0.028, BRASS)
# vertical front placket line for tailoring
tube([(0, -0.43, 1.40), (0, -0.39, 1.70), (0, -0.33, 1.94)], 0.012, LEATHER, 'placket')

# knitted scarf + tails
torus((0, 0, 1.99), 0.25, 0.095, KNIT, sub=2)
tube([(0.12, -0.24, 1.96), (0.16, -0.36, 1.75), (0.13, -0.42, 1.52)], 0.07, KNIT, 'scarf_tail', [1.0, 0.95, 0.9])
tube([(0.06, -0.25, 1.95), (0.02, -0.38, 1.80), (0.05, -0.44, 1.62)], 0.065, KNIT, 'scarf_tail2', [1.0, 0.9, 0.85])

# arms: left (+X) holds the lantern, right (-X) waves
tube([(0.30, 0, 1.86), (0.47, -0.05, 1.58), (0.54, -0.15, 1.33)], 0.085, TUNIC, 'armL', [1.0, 0.9, 0.8])
torus((0.54, -0.15, 1.31), 0.085, 0.035, FUR, rot=(0.3, 0, 0))
sphere((0.55, -0.17, 1.22), 0.075, SKIN, scale=(1, 0.9, 1.15))
sphere((0.50, -0.22, 1.24), 0.032, SKIN)
tube([(-0.30, 0, 1.86), (-0.55, -0.06, 2.02), (-0.60, -0.12, 2.32)], 0.085, TUNIC, 'armR', [1.0, 0.9, 0.8])
torus((-0.60, -0.12, 2.34), 0.085, 0.035, FUR)
sphere((-0.60, -0.13, 2.45), 0.075, SKIN, scale=(1, 0.75, 1.2))
sphere((-0.53, -0.15, 2.42), 0.03, SKIN)
for i, dx in enumerate((-0.035, -0.012, 0.012, 0.035)):
    tube([(-0.60 + dx, -0.14, 2.5), (-0.60 + dx * 1.3, -0.15, 2.58 - abs(dx) * 0.6)], 0.019, SKIN, 'finger')

# lantern
LX, LY, LZ = 0.56, -0.2, 0.98
tube([(LX - 0.06, LY, LZ + 0.17), (LX, LY, LZ + 0.26), (LX + 0.06, LY, LZ + 0.17)], 0.01, BRASS, 'handle')
cube((LX, LY, LZ), (0.13, 0.13, 0.19), BRASS, wire=0.1)
cube((LX, LY, LZ), (0.115, 0.115, 0.17), GLASS)
cone((LX, LY, LZ + 0.13), 0.1, 0.025, 0.08, BRASS, sub=0)
cone((LX, LY, LZ - 0.11), 0.085, 0.085, 0.03, BRASS, sub=0)
bpy.ops.object.light_add(type='POINT', location=(LX, LY, LZ))
lamp = bpy.context.object; lamp.data.energy = 140; lamp.data.color = (1.0, 0.58, 0.26); lamp.data.shadow_soft_size = 0.04

# head: egg skull + jaw, sculpted features
HZ = 2.38
sphere((0, 0.02, HZ + 0.04), 0.4, SKIN, scale=(0.93, 0.95, 1.05))
sphere((0, -0.1, HZ - 0.17), 0.27, SKIN, scale=(1.0, 0.95, 0.8))
sphere((0, 0.02, HZ - 0.36), 0.11, SKIN, scale=(1, 1, 1.1))  # neck
for sx in (-1, 1):
    ex = 0.135 * sx
    # ears: long, pointed, swept back
    cone((0.37 * sx, 0.06, HZ + 0.05), 0.085, 0.006, 0.42, SKIN, rot=(math.radians(-18), math.radians(68 * sx), 0), sub=2)
    # cheeks (soft, low contrast)
    sphere((0.19 * sx, -0.25, HZ - 0.1), 0.08, CHEEK, scale=(1, 0.5, 0.7))
    # eye sockets: white, iris, pupil, catch-light
    sphere((ex, -0.315, HZ + 0.05), 0.08, EYE_W, scale=(1, 0.75, 1.05))
    sphere((ex, -0.372, HZ + 0.045), 0.05, IRIS, scale=(1, 0.5, 1.05))
    sphere((ex, -0.392, HZ + 0.045), 0.024, PUPIL, scale=(1, 0.5, 1))
    sphere((ex - 0.02, -0.4, HZ + 0.075), 0.011, SPARK, sub=0, seg=12)
    # upper eyelid (heavy lid gives a less toy-like look)
    sphere((ex, -0.305, HZ + 0.08), 0.085, LID, scale=(1.05, 0.72, 0.5))
    # brows
    tube([(ex - 0.08 * sx, -0.36, HZ + 0.15), (ex, -0.39, HZ + 0.19), (ex + 0.08 * sx, -0.36, HZ + 0.17)], 0.022, HAIR, 'brow', [0.7, 1.0, 0.6])
    # sideburn tufts
    sphere((0.3 * sx, -0.12, HZ + 0.2), 0.09, HAIR, scale=(0.6, 0.9, 1.1))
# nose: bridge + rounded tip
sphere((0, -0.37, HZ - 0.02), 0.05, SKIN, scale=(0.9, 1.0, 1.6))
sphere((0, -0.42, HZ - 0.08), 0.062, SKIN, scale=(1.05, 1.0, 0.95))
for sx in (-1, 1):
    sphere((0.045 * sx, -0.39, HZ - 0.105), 0.03, SKIN)
# mouth: smile line, lower lip, chin dimple
tube([(-0.1, -0.33, HZ - 0.22), (0, -0.37, HZ - 0.26), (0.1, -0.33, HZ - 0.215)], 0.014, LIP, 'smile', [0.6, 1.0, 0.6])
sphere((0, -0.335, HZ - 0.285), 0.04, LIP, scale=(1.1, 0.35, 0.35))
sphere((0, -0.27, HZ - 0.33), 0.06, SKIN, scale=(1.1, 0.8, 0.6))  # chin

# stocking cap: fur band + long tapered, drooping cone + pompom
torus((0, 0, HZ + 0.28), 0.37, 0.085, FUR, sub=2)
curve([(0, 0.0, HZ + 0.27), (0.0, 0.07, HZ + 0.66), (0.14, 0.24, HZ + 0.95), (0.42, 0.30, HZ + 0.88), (0.56, 0.27, HZ + 0.62)],
      [1.0, 0.62, 0.36, 0.2, 0.06], 0.37, HAT, 'hat')
sphere((0.57, 0.27, HZ + 0.54), 0.1, FUR, sub=2)

# ---------------- set: snowy platform at night ----------------
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6, 0))
ground = bpy.context.object
ground.modifiers.new('sub', 'SUBSURF').levels = 3
disp_tex = bpy.data.textures.new('snowdisp', 'CLOUDS'); disp_tex.noise_scale = 1.2
d = ground.modifiers.new('disp', 'DISPLACE'); d.texture = disp_tex; d.strength = 0.08
ground.data.materials.append(SNOW)

# distant warm windows and lamps (become soft bokeh with shallow depth of field)
for i in range(26):
    x = random.uniform(-9, 9); y = random.uniform(9, 16); z = random.uniform(0.8, 4.5)
    sphere((x, y, z), random.uniform(0.08, 0.18), WARM_BOKEH if random.random() < 0.75 else COOL_BOKEH, sub=0, seg=12)
# falling snow
for i in range(260):
    x = random.uniform(-3.5, 3.5); y = random.uniform(-3.0, 7.0); z = random.uniform(0.1, 4.6)
    sphere((x, y, z), random.uniform(0.008, 0.02), FLAKE, sub=0, seg=8)

# world: deep blue night + light mist
world = bpy.data.worlds.new('night'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; set_in(bg, 'Color', (0.004, 0.009, 0.022, 1)); set_in(bg, 'Strength', 1.0)
vol = world.node_tree.nodes.new('ShaderNodeVolumePrincipled')
set_in(vol, 'Density', 0.0035); set_in(vol, 'Color', (0.75, 0.82, 1.0, 1)); set_in(vol, 'Anisotropy', 0.35)
world.node_tree.links.new(vol.outputs['Volume'], world.node_tree.nodes['World Output'].inputs['Volume'])

def area(name, loc, energy, color, size, target=(0, 0, 2.0)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L = bpy.context.object; L.name = name
    L.data.energy = energy; L.data.color = color; L.data.size = size
    L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return L

area('key_warm', (-2.2, -3.0, 2.6), 160, (1.0, 0.66, 0.38), 1.6)
area('moon_rim', (2.6, 3.2, 4.2), 1500, (0.5, 0.66, 1.0), 1.2)
area('moon_rim2', (-2.8, 2.8, 3.4), 900, (0.48, 0.62, 1.0), 1.2)
area('face_fill', (0.4, -4.5, 2.5), 25, (1.0, 0.82, 0.68), 3.0, target=(0, 0, 2.4))
bpy.ops.object.light_add(type='SPOT', location=(0, 4, 7))
moon = bpy.context.object; moon.data.energy = 700; moon.data.color = (0.55, 0.68, 1.0); moon.data.spot_size = math.radians(40)
moon.rotation_euler = (Vector((0, 0, 1.5)) - moon.location).to_track_quat('-Z', 'Y').to_euler()

# ---------------- render ----------------
scene.render.engine = 'CYCLES'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.volume_step_rate = 4.0
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for dv in prefs.devices:
        dv.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU setup failed, using CPU:', e)
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
except Exception:
    pass

cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam); scene.camera = cam
target = bpy.data.objects.new('target', None); scene.collection.objects.link(target)
tc = cam.constraints.new('TRACK_TO'); tc.target = target; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
cam_data.dof.use_dof = True

VIEWS = [  # name, camera, look-at, lens, f-stop, focus distance target, resolution
    ('pip_hero', (1.5, -6.0, 1.7), (0, 0, 1.75), 55, 2.2, (0, -0.3, 2.3), (1200, 1500)),
    ('pip_face', (0.55, -2.4, 2.45), (0, -0.25, 2.33), 85, 2.0, (0, -0.4, 2.4), (1200, 1500)),
    ('pip_scene', (-2.2, -7.6, 1.2), (0.2, 0, 1.6), 40, 2.8, (0, -0.3, 2.0), (1920, 1080)),
]
for name, loc, tgt, lens, fstop, focus, res in VIEWS:
    cam.location = loc; target.location = tgt; cam_data.lens = lens
    cam_data.dof.aperture_fstop = fstop
    cam_data.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)
