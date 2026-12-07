"""A scruffy little village dog (original design) bounding through the snow: 16-frame gallop, side view, transparent PNGs.
Usage: blender -b --factory-startup --python tools/blender/dog.py -- <out_dir> [preview]
"""
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); PREVIEW = len(argv) > 1
N = 16                                      # one gallop stride at 24 fps (0.67 s)
D = math.radians
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def mat(name, col, rough=0.8, bump=0.0, sheen=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = sheen
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 3
    if bump:                                # scruffy fur: fine noise bump + colour break-up
        nt = m.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90; nz.inputs['Detail'].default_value = 8
        bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
        nt.links.new(nz.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(nz.outputs['Fac'], mx.inputs[0])
        mx.inputs[6].default_value = (*[c * 0.75 for c in col], 1); mx.inputs[7].default_value = (*[min(1, c * 1.2) for c in col], 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m


FUR = mat('fur', (0.62, 0.33, 0.13), bump=0.5, sheen=0.8)
BELLY = mat('belly', (0.92, 0.8, 0.62), bump=0.4, sheen=0.8)
DARK = mat('nose', (0.03, 0.02, 0.02), rough=0.25)
EYE = mat('eye', (0.02, 0.015, 0.01), rough=0.05)
COLLAR = mat('collar', (0.8, 0.05, 0.04), rough=0.4)
GOLD = mat('tag', (0.9, 0.65, 0.2), rough=0.2)


def blob(loc, scale, m, parent=None, name='part'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    if parent: keep_world(o, parent)
    return o


def keep_world(o, parent):
    mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw


def pivot(name, loc, parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent; e.location = Vector(loc) - parent.matrix_world.translation
    return e


# ---- body (runs toward +X, camera looks from -Y) ----
root = pivot('root', (0, 0, 0.42))
body = blob((0, 0, 0.42), (0.36, 0.17, 0.17), FUR, root, 'body')
blob((0.02, 0, 0.36), (0.3, 0.14, 0.11), BELLY, root, 'belly')
chest = blob((0.24, 0, 0.47), (0.17, 0.16, 0.18), FUR, root, 'chest')
headp = pivot('headp', (0.36, 0, 0.6), root)
blob((0.42, 0, 0.66), (0.16, 0.14, 0.14), FUR, headp, 'head')
blob((0.56, 0, 0.62), (0.1, 0.08, 0.07), BELLY, headp, 'snout')
blob((0.655, 0, 0.645), (0.032, 0.035, 0.028), DARK, headp, 'nose')
for sy in (-1, 1):
    blob((0.5, 0.075 * sy, 0.71), (0.022, 0.016, 0.026), EYE, headp, 'eye')
    blob((0.515, 0.088 * sy, 0.725), (0.006, 0.004, 0.006), mat('glint', (1, 1, 1), emit=(1, 1, 1)), headp, 'glint')
    blob((0.5, 0.075 * sy, 0.75), (0.03, 0.012, 0.01), DARK, headp, 'brow')
ears = []
for sy in (-1, 1):
    ep = pivot('earp', (0.44, 0.11 * sy, 0.78), headp)
    e = blob((0.43, 0.14 * sy, 0.7), (0.045, 0.02, 0.1), mat('ear', (0.4, 0.2, 0.08), bump=0.4), ep, 'ear'); e.rotation_euler = (D(20 * sy), D(-25), 0)
    ears.append(ep)
blob((0.36, 0, 0.52), (0.05, 0.15, 0.13), COLLAR, root, 'collar')
blob((0.4, -0.13, 0.46), (0.03, 0.01, 0.03), GOLD, root, 'tag')
tailp = pivot('tailp', (-0.34, 0, 0.5), root)
t = blob((-0.44, 0, 0.6), (0.04, 0.04, 0.13), FUR, tailp, 'tail'); t.rotation_euler = (0, D(-40), 0)

legs = {}
for name, x, sy in (('FL', 0.22, -1), ('FR', 0.26, 1), ('BL', -0.24, -1), ('BR', -0.2, 1)):
    hp = pivot('hip' + name, (x, 0.08 * sy, 0.42), root)
    blob((x, 0.08 * sy, 0.25), (0.05, 0.048, 0.17), FUR, hp, 'leg')
    blob((x + 0.03, 0.08 * sy, 0.09), (0.06, 0.045, 0.035), BELLY, hp, 'paw')
    legs[name] = hp

# ---- gallop: rotary gallop, legs swing about Y, body pitches and bobs, ears and tail lag behind ----
PH = {'FL': 0.0, 'FR': 0.12, 'BL': 0.5, 'BR': 0.62}
for f in range(1, N + 2):
    p = 2 * math.pi * (f - 1) / N
    for k, hp in legs.items():
        a = p + 2 * math.pi * PH[k]
        hp.rotation_euler = (0, D(38 * math.sin(a) + (8 if k[0] == 'B' else -6)), 0); hp.keyframe_insert('rotation_euler', frame=f)
    root.location.z = 0.42 + 0.07 * max(0.0, math.sin(p + 0.8)); root.rotation_euler = (0, D(7 * math.sin(p + 2.2)), 0)
    root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
    headp.rotation_euler = (0, D(-5 * math.sin(p + 2.6)), 0); headp.keyframe_insert('rotation_euler', frame=f)
    for ep in ears:
        ep.rotation_euler = (0, D(35 + 25 * math.sin(p + 1.4)), 0); ep.keyframe_insert('rotation_euler', frame=f)
    tailp.rotation_euler = (D(25 * math.sin(2 * p)), D(10 * math.sin(p)), 0); tailp.keyframe_insert('rotation_euler', frame=f)
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, 'fcurves', []):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---- lighting to match the street: warm key, blue-violet fill, cool rim ----
def light(kind, loc, rot, energy, col, size=1.0):
    ld = bpy.data.lights.new(kind, kind); ld.energy = energy; ld.color = col
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new(kind, ld); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
light('SUN', (0, 0, 5), (D(55), 0, D(-30)), 3.0, (1.0, 0.85, 0.7))
light('AREA', (-1.5, 1.5, 1.4), (D(-60), 0, D(-140)), 120, (0.6, 0.75, 1.0), 2)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.2, 0.22, 0.45, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6

cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 70; cam.location = (0.05, -4.2, 0.62); cam.rotation_euler = (D(88), 0, 0)
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 32
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = 520, 360
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.frame_start, sc.frame_end, sc.render.fps = 1, N, 24
os.makedirs(OUT, exist_ok=True)
if PREVIEW:
    sc.frame_set(3); sc.render.filepath = os.path.join(OUT, 'preview.png'); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('DOG DONE', OUT)
