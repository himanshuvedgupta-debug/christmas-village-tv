"""Builds Pip the lantern elf in Blender and renders design stills.

Run:  Blender -b --factory-startup --python tools/blender/pip_model.py -- <out_dir> [samples]
Everything is procedural (no downloaded assets), so it is free and reproducible.
"""
import bpy, sys, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'design/pip')
SAMPLES = int(argv[1]) if len(argv) > 1 else 96
os.makedirs(OUT, exist_ok=True)

# ---------- clean scene ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
scene = bpy.context.scene

# ---------- materials ----------
def set_in(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value

def mat(name, color, rough=0.5, metal=0.0, sss=0.0, sheen=0.0, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1))
    set_in(b, 'Roughness', rough)
    set_in(b, 'Metallic', metal)
    set_in(b, 'Subsurface Weight', sss)
    set_in(b, 'Subsurface Radius', (0.9, 0.35, 0.2))
    set_in(b, 'Subsurface Scale', 0.08)
    set_in(b, 'Sheen Weight', sheen)
    set_in(b, 'Coat Weight', coat)
    if emit:
        set_in(b, 'Emission Color', (*emit, 1))
        set_in(b, 'Emission Strength', strength)
    return m

def add_bump(m, scale=40.0, strength=0.15):
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    noise = nt.nodes.new('ShaderNodeTexNoise')
    set_in(noise, 'Scale', scale)
    set_in(noise, 'Detail', 8.0)
    bump = nt.nodes.new('ShaderNodeBump')
    set_in(bump, 'Strength', strength)
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def stripes(name, c1, c2, scale=9.0):
    m = mat(name, c1, rough=0.8, sheen=0.4)
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    math_n = nt.nodes.new('ShaderNodeMath'); math_n.operation = 'MULTIPLY'; math_n.inputs[1].default_value = scale
    frac = nt.nodes.new('ShaderNodeMath'); frac.operation = 'FRACT'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], math_n.inputs[0])
    nt.links.new(math_n.outputs[0], frac.inputs[0])
    nt.links.new(frac.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

SKIN = mat('skin', (0.93, 0.66, 0.52), rough=0.45, sss=0.35)
CHEEK = mat('cheek', (0.92, 0.45, 0.42), rough=0.5, sss=0.3)
COAT = add_bump(mat('coat', (0.025, 0.15, 0.065), rough=0.75, sheen=0.8), 60, 0.12)
RED = add_bump(mat('knit_red', (0.42, 0.025, 0.018), rough=0.85, sheen=0.6), 90, 0.25)
FUR = add_bump(mat('fur', (0.92, 0.88, 0.80), rough=0.95, sheen=1.0), 140, 0.45)
BRASS = mat('brass', (0.85, 0.62, 0.28), rough=0.28, metal=1.0)
LEATHER = mat('leather', (0.10, 0.05, 0.03), rough=0.55, coat=0.3)
BOOT = mat('boot', (0.24, 0.12, 0.06), rough=0.5, coat=0.4)
EYE_W = mat('eye_white', (0.95, 0.94, 0.92), rough=0.15, coat=1.0)
IRIS = mat('iris', (0.10, 0.05, 0.03), rough=0.1, coat=1.0)
SPARK = mat('spark', (1, 1, 1), emit=(1, 1, 1), strength=8)
HAIR = add_bump(mat('hair', (0.30, 0.15, 0.07), rough=0.6), 120, 0.3)
LIPS = mat('lips', (0.45, 0.12, 0.10), rough=0.5)
GLASS = mat('lantern_glass', (1.0, 0.55, 0.2), rough=0.2, emit=(1.0, 0.45, 0.12), strength=7)
LEGS = stripes('stockings', (0.90, 0.86, 0.76), (0.55, 0.07, 0.05))
SNOW = add_bump(mat('snow', (0.42, 0.48, 0.6), rough=0.55, sss=0.2), 30, 0.35)

# ---------- helpers ----------
def finish(ob, m, subsurf=2, smooth=True):
    ob.data.materials.append(m)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if subsurf:
        mod = ob.modifiers.new('sub', 'SUBSURF')
        mod.levels = subsurf
        mod.render_levels = subsurf
    return ob

def sphere(loc, r, m, scale=(1, 1, 1), sub=1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
    ob = bpy.context.object
    ob.scale = scale
    return finish(ob, m, sub)

def torus(loc, R, r, m, rot=(0, 0, 0), sub=1):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=64, minor_segments=24)
    return finish(bpy.context.object, m, sub)

def cone(loc, r1, r2, depth, m, rot=(0, 0, 0), sub=2):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=48)
    return finish(bpy.context.object, m, sub)

def limb(p1, p2, r, m):
    p1, p2 = Vector(p1), Vector(p2)
    v = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=(p1 + p2) / 2, vertices=32)
    ob = bpy.context.object
    ob.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    finish(ob, m, 1)
    sphere(p1, r, m)
    sphere(p2, r, m)
    return ob

def curve(points, radii, bevel, m, name='curve'):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = bevel
    cu.bevel_resolution = 10
    cu.resolution_u = 24
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, p, r in zip(sp.bezier_points, points, radii):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = r
    ob = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(ob)
    ob.data.materials.append(m)
    return ob

def lathe(profile, m, name='lathe', sub=1):
    me = bpy.data.meshes.new(name)
    verts = [(r, 0, z) for r, z in profile]
    edges = [(i, i + 1) for i in range(len(verts) - 1)]
    me.from_pydata(verts, edges, [])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    sc = ob.modifiers.new('screw', 'SCREW'); sc.steps = 64; sc.render_steps = 64; sc.use_smooth_shade = True; sc.use_merge_vertices = True
    if sub:
        sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = sub; sd.render_levels = sub
    ob.data.materials.append(m)
    return ob

def tube(points, r, m, name='tube'):
    return curve(points, [1.0] * len(points), r, m, name)

# ---------- Pip (faces -Y, Z up, about 3.3 units tall) ----------
# boots with curled toes
for sx in (-1, 1):
    sphere((0.22 * sx, -0.06, 0.12), 1, BOOT, scale=(0.2, 0.36, 0.13))
    torus((0.22 * sx, -0.40, 0.2), 0.07, 0.035, BOOT, rot=(0, math.radians(90), 0))
    tube([(0.2 * sx, 0, 0.16), (0.2 * sx, 0, 0.6)], 0.1, LEGS, 'leg')

# coat, hem fur, belt, buttons
lathe([(0.0, 0.50), (0.60, 0.50), (0.66, 0.58), (0.60, 0.80), (0.50, 1.05), (0.43, 1.30), (0.38, 1.47), (0.0, 1.50)], COAT, 'coat')
torus((0, 0, 0.53), 0.64, 0.075, FUR)
torus((0, 0, 0.97), 0.53, 0.05, LEATHER)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.575, 0.97))
buckle = bpy.context.object
buckle.scale = (0.16, 0.03, 0.13)
w = buckle.modifiers.new('wire', 'WIREFRAME'); w.thickness = 0.25
finish(buckle, BRASS, 0, smooth=False)
for z in (1.13, 1.27, 1.40):
    r = {1.13: 0.47, 1.27: 0.43, 1.40: 0.40}[z]
    sphere((0, -r - 0.01, z), 0.035, BRASS)

# scarf
torus((0, 0, 1.49), 0.36, 0.11, RED, sub=2)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.22, -0.38, 1.25), rotation=(0.15, 0, -0.25))
tail = bpy.context.object
tail.scale = (0.13, 0.05, 0.42)
finish(tail, RED, 2)

# arms: Pip's left (+X) holds the lantern low, right (-X) waves
tube([(0.36, 0, 1.40), (0.60, -0.06, 1.12), (0.66, -0.14, 0.88)], 0.1, COAT, 'armL')
sphere((0.66, -0.15, 0.80), 0.1, RED, scale=(1, 1, 1.1))
tube([(-0.36, 0, 1.40), (-0.68, -0.05, 1.60), (-0.78, -0.10, 1.94)], 0.1, COAT, 'armR')
sphere((-0.79, -0.11, 2.03), 0.1, RED, scale=(1, 1, 1.1))
for sx in (-1, 1):
    torus((0.64 * sx if sx > 0 else -0.77, -0.13 if sx > 0 else -0.09, 0.9 if sx > 0 else 1.92), 0.1, 0.04, FUR,
          rot=(0, 0, 0))

# lantern hanging from the left hand
LX, LY, LZ = 0.70, -0.18, 0.52
torus((LX, LY, LZ + 0.22), 0.07, 0.012, BRASS, rot=(math.radians(90), 0, 0))
bpy.ops.mesh.primitive_cube_add(size=1, location=(LX, LY, LZ))
frame = bpy.context.object
frame.scale = (0.17, 0.17, 0.24)
w = frame.modifiers.new('wire', 'WIREFRAME'); w.thickness = 0.12
finish(frame, BRASS, 0, smooth=False)
bpy.ops.mesh.primitive_cube_add(size=1, location=(LX, LY, LZ))
glass = bpy.context.object
glass.scale = (0.15, 0.15, 0.22)
finish(glass, GLASS, 0, smooth=False)
cone((LX, LY, LZ + 0.17), 0.13, 0.03, 0.1, BRASS, sub=0)
cone((LX, LY, LZ - 0.14), 0.11, 0.11, 0.04, BRASS, sub=0)
bpy.ops.object.light_add(type='POINT', location=(LX, LY, LZ))
lamp = bpy.context.object
lamp.data.energy = 180
lamp.data.color = (1.0, 0.62, 0.3)
lamp.data.shadow_soft_size = 0.05

# head
HZ = 2.02
sphere((0, 0, HZ), 0.56, SKIN, scale=(1, 0.97, 0.95), sub=1)
for sx in (-1, 1):
    # ears: long pointed, angled out and up
    cone((0.6 * sx, 0.02, HZ + 0.06), 0.13, 0.01, 0.5, SKIN,
         rot=(0, math.radians(65 * sx), math.radians(-12 * sx)), sub=2)
    sphere((0.3 * sx, -0.43, HZ - 0.15), 0.1, CHEEK, scale=(1, 0.5, 0.8))
    # eyes
    ex = 0.19 * sx
    sphere((ex, -0.45, HZ + 0.06), 0.13, EYE_W, scale=(1, 0.6, 1.15))
    sphere((ex, -0.515, HZ + 0.04), 0.085, IRIS, scale=(1, 0.5, 1.1))
    sphere((ex - 0.03, -0.555, HZ + 0.09), 0.022, SPARK, sub=0)
    # brows
    curve([(ex - 0.11, -0.47, HZ + 0.26), (ex, -0.5, HZ + 0.30), (ex + 0.11, -0.47, HZ + 0.27)], [1, 1, 0.8], 0.022, HAIR, 'brow')
sphere((0, -0.56, HZ - 0.07), 0.085, CHEEK, scale=(1, 0.9, 0.9))
curve([(-0.12, -0.5, HZ - 0.22), (0, -0.55, HZ - 0.29), (0.12, -0.5, HZ - 0.22)], [0.8, 1, 0.8], 0.018, LIPS, 'smile')
for x in (-0.3, -0.12, 0.08, 0.27):
    sphere((x, -0.38, HZ + 0.36), 0.12, HAIR, scale=(1.2, 0.8, 0.6))

# hat: fur band + long drooping tapered cone + pompom
torus((0, 0, HZ + 0.38), 0.5, 0.11, FUR, sub=2)
hat = curve([(0, 0, HZ + 0.36), (0.02, 0.06, HZ + 0.95), (0.25, 0.22, HZ + 1.35), (0.62, 0.22, HZ + 1.22)],
            [1.0, 0.62, 0.3, 0.06], 0.49, COAT, 'hat')
sphere((0.68, 0.22, HZ + 1.17), 0.15, FUR, sub=2)

# ---------- ground ----------
bpy.ops.mesh.primitive_circle_add(radius=4, fill_type='NGON', location=(0, 0, 0))
ground = bpy.context.object
ground.data.materials.append(SNOW)

# ---------- lighting: warm lantern key, cool moonlight rim, soft warm fill ----------
world = bpy.data.worlds.new('night'); scene.world = world
world.use_nodes = True
set_in(world.node_tree.nodes['Background'], 'Color', (0.006, 0.012, 0.03, 1))
set_in(world.node_tree.nodes['Background'], 'Strength', 1.0)

def area(name, loc, energy, color, size, target=(0, 0, 1.6)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    L = bpy.context.object
    L.name = name
    L.data.energy = energy
    L.data.color = color
    L.data.size = size
    d = Vector(target) - Vector(loc)
    L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return L

area('key_warm', (-2.6, -3.2, 3.4), 170, (1.0, 0.72, 0.45), 2.2)
area('rim_moon', (2.8, 3.0, 3.6), 1400, (0.55, 0.7, 1.0), 1.5)
area('rim_moon2', (-3.0, 2.6, 2.6), 500, (0.5, 0.65, 1.0), 1.5)
area('fill', (0.5, -5, 1.2), 35, (1.0, 0.85, 0.7), 4)

# ---------- render settings ----------
scene.render.engine = 'CYCLES'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU setup failed, using CPU:', e)
scene.render.resolution_x = 1200
scene.render.resolution_y = 1500
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Filmic' if 'Filmic' in [v for v in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items.keys()] else scene.view_settings.view_transform
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
except Exception:
    pass

cam_data = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = bpy.data.objects.new('target', None)
scene.collection.objects.link(target)
tc = cam.constraints.new('TRACK_TO'); tc.target = target; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
cam_data.dof.use_dof = True
cam_data.dof.focus_object = target
cam_data.dof.aperture_fstop = 4.0

VIEWS = [
    ('pip_hero', (1.9, -6.4, 1.9), (0, 0, 1.65), 55),
    ('pip_side', (6.6, -0.6, 1.8), (0, 0, 1.65), 55),
    ('pip_face', (0.7, -3.0, 2.2), (0, -0.3, 2.05), 85),
]
for name, loc, tgt, lens in VIEWS:
    cam.location = loc
    target.location = tgt
    cam_data.lens = lens
    scene.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)
