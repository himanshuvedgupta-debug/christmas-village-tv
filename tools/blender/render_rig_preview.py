"""Render a character .blend as-is (front 3/4 + face) with our night lighting, for choosing a base rig.

Run:  Blender -b <rig.blend> --python tools/blender/render_rig_preview.py -- <out_dir> <name> [samples]
Scripts embedded in the .blend are not run (Blender's default auto-run protection stays on).
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, NAME = os.path.abspath(argv[0]), argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 64
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene

# bounds of everything that renders
pts = []
for ob in scene.objects:
    if ob.type in {'MESH', 'CURVES', 'CURVE'} and not ob.hide_render and ob.visible_get():
        pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
size = hi - lo
center = (lo + hi) / 2
H = size.z
print('BOUNDS', tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi))

# lights: turn off existing ones, add warm key / cool rims
for ob in scene.objects:
    if ob.type == 'LIGHT':
        ob.hide_render = True

def area(loc, energy, color, size, tgt):
    ld = bpy.data.lights.new('preview_area', 'AREA')
    L = bpy.data.objects.new('preview_area', ld); scene.collection.objects.link(L); L.location = loc
    L.data.energy = energy * H * H; L.data.color = color; L.data.size = size * H
    L.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

face = Vector((center.x, center.y, lo.z + H * 0.88))
area(center + Vector((-1.2 * H, -1.6 * H, 0.6 * H)), 120, (1.0, 0.7, 0.45), 0.8, face)
area(center + Vector((1.4 * H, 1.6 * H, 0.9 * H)), 380, (0.5, 0.66, 1.0), 0.5, center)
area(center + Vector((-1.4 * H, 1.4 * H, 0.6 * H)), 200, (0.5, 0.64, 1.0), 0.5, center)
area(center + Vector((0, -2.5 * H, 0.2 * H)), 18, (1.0, 0.85, 0.7), 1.5, face)

world = bpy.data.worlds.new('night'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.01, 0.018, 0.04, 1); bg.inputs['Strength'].default_value = 1.0

# camera
cam_data = bpy.data.cameras.new('preview_cam'); cam = bpy.data.objects.new('preview_cam', cam_data)
scene.collection.objects.link(cam); scene.camera = cam
tgt = bpy.data.objects.new('preview_tgt', None); scene.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

scene.render.engine = 'CYCLES'; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU fallback', e)
try:
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
scene.render.resolution_x, scene.render.resolution_y = 1000, 1250
scene.render.film_transparent = False

# characters usually face -Y in Blender
for view, loc, look, lens in [
    ('full', center + Vector((0.6 * H, -3.2 * H, 0.0)), center, 50),
    ('face', face + Vector((0.12 * H, -0.85 * H, 0.02 * H)), face, 85),
]:
    cam.location = loc; tgt.location = look; cam_data.lens = lens
    scene.render.filepath = os.path.join(OUT, f'{NAME}_{view}.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', scene.render.filepath)
