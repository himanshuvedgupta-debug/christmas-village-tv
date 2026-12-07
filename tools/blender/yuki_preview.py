"""Close-up turnaround of yuki_cat for look development. Blender -b --factory-startup --python tools/blender/yuki_preview.py -- <out.png> [samples]"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import yuki_cat
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); S = int(argv[1]) if len(argv) > 1 else 48
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
root, parts = yuki_cat.build((0, 0, 0), math.radians(28), 1.0)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.03)); fl = bpy.context.object
m = bpy.data.materials.new('snow'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.85, 0.88, 0.95, 1); fl.data.materials.append(m)
def L(loc, e, col, size=1.0):
    ld = bpy.data.lights.new('l', 'AREA'); ld.energy = e; ld.color = col; ld.size = size
    o = bpy.data.objects.new('l', ld); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, 0.25)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
L((-1.2, -1.8, 1.6), 120, (1.0, 0.88, 0.75)); L((0.8, 1.5, 1.2), 90, (0.7, 0.8, 1.0), 0.6); L((1.5, -1.5, 0.4), 30, (0.8, 0.85, 1.0), 2)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.12, 0.14, 0.3, 1)
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 70
d = Vector((-0.17, -0.98, 0.02)).normalized(); cam.location = Vector((0, 0, 0.36)) + d * 2.3 + Vector((0, 0, 0.1))
cam.rotation_euler = (Vector((0, 0, 0.36)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for dv in pr.devices: dv.use = True
sc.cycles.device = 'GPU'; sc.cycles.samples = S; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 420, 560; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = 0.7
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('PREVIEW DONE')
