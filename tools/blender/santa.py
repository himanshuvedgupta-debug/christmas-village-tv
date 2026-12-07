"""Santa's sleigh and eight reindeer flying (side view, heading right), 16-frame gallop loop, transparent PNGs.
Toy-village style to match the street: chunky shapes, warm lantern glow, moonlit rim light.
Blender -b --factory-startup --python tools/blender/santa.py -- <out_dir> [preview]
"""
import bpy, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); PREVIEW = len(argv) > 1
N = 16; D = math.radians; sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def mat(name, col, rough=0.6, metal=0.0, emit=None, es=0.0, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m
def blob(loc, s, m, parent=None, rot=None, seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc); o = bpy.context.object; o.scale = s
    if rot: o.rotation_euler = rot
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    if parent: bpy.context.view_layer.update(); mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
    return o
def pivot(loc, parent=None):
    e = bpy.data.objects.new('p', None); sc.collection.objects.link(e); e.location = loc
    if parent: bpy.context.view_layer.update(); mw = e.matrix_world.copy(); e.parent = parent; e.matrix_world = mw
    return e
def cyl(a, b, r, m, parent=None):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(m)
    if parent: bpy.context.view_layer.update(); mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
    return o

FUR = mat('fur', (0.42, 0.24, 0.12), rough=0.8, sheen=0.6); BELLY = mat('belly', (0.85, 0.72, 0.55), rough=0.8, sheen=0.6)
ANT = mat('antler', (0.75, 0.62, 0.42), rough=0.6); DARK = mat('hoof', (0.08, 0.05, 0.04), rough=0.4)
RED = mat('red', (0.75, 0.04, 0.05), rough=0.35, coat=0.8); GOLD = mat('gold', (1.0, 0.72, 0.3), rough=0.2, metal=1.0)
WHITE = mat('white', (0.95, 0.94, 0.9), rough=0.8, sheen=0.8); SKIN = mat('skin', (0.95, 0.7, 0.58), rough=0.5)
NOSE = mat('rudolph', (1.0, 0.15, 0.1), emit=(1.0, 0.1, 0.05), es=8); SACK = mat('sack', (0.55, 0.38, 0.2), rough=0.9)
STRAP = mat('strap', (0.45, 0.06, 0.05), rough=0.5)

root = pivot((0, 0, 0)); legs = []; heads = []
for i in range(8):                                   # four pairs, the leader (red nose) at the front
    col, row = i // 2, i % 2
    x = 2.6 + col * 1.05; y = -0.25 + row * 0.5; ph = col * 0.9 + row * 0.35
    body = pivot((x, y, 0.55), root)
    blob((x, y, 0.55), (0.36, 0.14, 0.15), FUR, body); blob((x - 0.02, y, 0.5), (0.3, 0.12, 0.1), BELLY, body)
    hp = pivot((x + 0.3, y, 0.66), body)
    blob((x + 0.38, y, 0.76), (0.07, 0.07, 0.13), FUR, hp, rot=(0, D(-30), 0))
    blob((x + 0.46, y, 0.86), (0.12, 0.08, 0.08), FUR, hp); blob((x + 0.57, y, 0.84), (0.05, 0.045, 0.04), NOSE if i < 2 else DARK, hp)
    for s_ in (-1, 1):
        cyl((x + 0.44, y + 0.05 * s_, 0.92), (x + 0.38, y + 0.12 * s_, 1.12), 0.012, ANT, hp)
        cyl((x + 0.4, y + 0.1 * s_, 1.04), (x + 0.48, y + 0.13 * s_, 1.12), 0.009, ANT, hp)
    heads.append((hp, ph))
    for lx, side in ((0.22, -1), (0.25, 1), (-0.2, -1), (-0.17, 1)):
        lp = pivot((x + lx, y + 0.06 * side, 0.5), body)
        cyl((x + lx, y + 0.06 * side, 0.5), (x + lx, y + 0.06 * side, 0.22), 0.028, FUR, lp)
        blob((x + lx, y + 0.06 * side, 0.2), (0.035, 0.03, 0.025), DARK, lp)
        legs.append((lp, ph + (0 if lx > 0 else math.pi) + (0.25 if side > 0 else 0), lx > 0))
    cyl((x - 0.1, y, 0.62), (x + 0.15, y, 0.62), 0.03, STRAP, body)      # harness band
    legs.append((body, ph, None))
# reins from the sleigh to the team
for row in (-0.25, 0.25): cyl((1.35, row * 0.6, 0.85), (5.6, row, 0.66), 0.008, GOLD, root)
# sleigh: curved red body, gold trim and runners
sl = pivot((0.6, 0, 0.5), root)
blob((0.6, 0, 0.55), (0.75, 0.42, 0.3), RED, sl); blob((1.25, 0, 0.75), (0.18, 0.4, 0.3), RED, sl)
blob((0.6, 0, 0.82), (0.72, 0.4, 0.05), GOLD, sl)
for s_ in (-1, 1):
    cyl((-0.2, 0.32 * s_, 0.1), (1.35, 0.32 * s_, 0.1), 0.025, GOLD, sl); cyl((1.35, 0.32 * s_, 0.1), (1.55, 0.32 * s_, 0.3), 0.025, GOLD, sl)
    cyl((0.2, 0.32 * s_, 0.1), (0.25, 0.32 * s_, 0.32), 0.02, GOLD, sl); cyl((1.0, 0.32 * s_, 0.1), (0.95, 0.32 * s_, 0.32), 0.02, GOLD, sl)
blob((0.15, 0, 1.0), (0.38, 0.32, 0.32), SACK, sl)                      # toy sack
for k, c in enumerate(((0.2, 0.6, 0.9), (0.95, 0.75, 0.2), (0.3, 0.75, 0.35))): blob((0.05 + 0.18 * k, 0.1 - 0.1 * k, 1.3), (0.1, 0.1, 0.1), mat('toy%d' % k, c, rough=0.4), sl)
# Santa
sp = pivot((0.8, 0, 0.9), root)
blob((0.8, 0, 1.05), (0.28, 0.26, 0.3), RED, sp); blob((0.8, 0, 0.9), (0.29, 0.27, 0.05), mat('belt', (0.05, 0.04, 0.03), rough=0.3), sp)
blob((0.92, 0, 1.45), (0.14, 0.13, 0.14), SKIN, sp); blob((1.0, 0, 1.35), (0.1, 0.13, 0.12), WHITE, sp)      # head + beard
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.15, depth=0.32, location=(0.88, 0, 1.68)); hat = bpy.context.object; hat.rotation_euler = (0, D(-35), 0); hat.data.materials.append(RED)
bpy.context.view_layer.update(); mw = hat.matrix_world.copy(); hat.parent = sp; hat.matrix_world = mw
blob((0.92, 0, 1.56), (0.16, 0.15, 0.04), WHITE, sp); blob((0.72, 0, 1.78), (0.05, 0.05, 0.05), WHITE, sp)
arm = pivot((0.95, 0, 1.2), sp); cyl((0.95, 0, 1.2), (1.3, 0, 1.05), 0.06, RED, arm); blob((1.32, 0, 1.04), (0.06, 0.06, 0.06), WHITE, arm)
sp.location.z -= 0.2                                  # seated down in the sleigh
# lantern on the sleigh front
lan = blob((1.45, 0, 0.98), (0.05, 0.05, 0.07), mat('lantern', (1, 0.8, 0.4), emit=(1.0, 0.7, 0.3), es=30), sl)
ll = bpy.data.lights.new('lan', 'POINT'); ll.energy = 40; ll.color = (1.0, 0.7, 0.35); lo = bpy.data.objects.new('lan', ll); sc.collection.objects.link(lo); lo.location = (1.5, -0.3, 1.0)

for f in range(1, N + 2):
    p = 2 * math.pi * (f - 1) / N
    for ob, ph, front in legs:
        if front is None:                            # body: soft bounding bob
            ob.location.z = 0.05 * math.sin(p + ph); ob.keyframe_insert('location', frame=f); continue
        ob.rotation_euler = (0, D(42 * math.sin(p + ph) + (-10 if front else 12)), 0); ob.keyframe_insert('rotation_euler', frame=f)
    for hp, ph in heads: hp.rotation_euler = (0, D(-6 * math.sin(p + ph + 0.8)), 0); hp.keyframe_insert('rotation_euler', frame=f)
    sl.location.z = 0.03 * math.sin(p + 1.3); sl.keyframe_insert('location', frame=f)
    arm.rotation_euler = (0, D(12 * math.sin(p * 2)), 0); arm.keyframe_insert('rotation_euler', frame=f)   # Santa waves
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, 'fcurves', []):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def light(kind, loc, energy, col, size=1.0):
    ld = bpy.data.lights.new(kind, kind); ld.energy = energy; ld.color = col
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new(kind, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((3, 0, 0.6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('AREA', (1, -6, 4), 1500, (1.0, 0.85, 0.7), 6)
light('AREA', (4, 5, 3), 2500, (0.55, 0.7, 1.0), 4)                  # cool moonlit rim from behind
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.2, 0.25, 0.55, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 7.6
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (3.4, -12, 1.9); cam.rotation_euler = (D(84), 0, 0)
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 32
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = 760, 280
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.frame_start, sc.frame_end, sc.render.fps = 1, N, 24
os.makedirs(OUT, exist_ok=True)
if PREVIEW: sc.frame_set(4); sc.render.filepath = os.path.join(OUT, 'preview.png'); bpy.ops.render.render(write_still=True)
else: sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('SANTA DONE')
