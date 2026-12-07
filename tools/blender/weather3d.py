"""Animated 3D weather icon (clear night / partly cloudy): cratered glowing moon, a volumetric cloud drifting across it
in a seamless loop, twinkling stars. Cycles, transparent PNG frames.
Blender -b --factory-startup --python tools/blender/weather3d.py -- <out_dir> [frames] [size] [samples]
"""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); N = int(argv[1]) if len(argv) > 1 else 48; SIZE = int(argv[2]) if len(argv) > 2 else 256; SAMP = int(argv[3]) if len(argv) > 3 else 32
D = math.radians; sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

# ---- moon: warm emissive body, crater relief, soft limb darkening ----
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.78, location=(0.32, 0.6, 0.32))
moon = bpy.context.object
for p in moon.data.polygons: p.use_smooth = True
m = bpy.data.materials.new('moon'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (1.0, 0.86, 0.6, 1); b.inputs['Roughness'].default_value = 0.85
b.inputs['Emission Color'].default_value = (1.0, 0.78, 0.45, 1); b.inputs['Emission Strength'].default_value = 0.25
vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 4; vo.feature = 'SMOOTH_F1' if hasattr(vo, 'feature') else 'F1'
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18; nz.inputs['Detail'].default_value = 10
mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'; nt.links.new(vo.outputs['Distance'], mx.inputs[0]); nt.links.new(nz.outputs['Fac'], mx.inputs[1])
bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.9; nt.links.new(mx.outputs[0], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.42, 0.3, 0.18, 1); cr.color_ramp.elements[1].color = (0.85, 0.68, 0.42, 1)
nt.links.new(vo.outputs['Distance'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
moon.data.materials.append(m)
# halo: a large emissive-volume sphere around the moon
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.25, location=(0.32, 0.6, 0.32)); halo = bpy.context.object
hm = bpy.data.materials.new('halo'); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear()
pv = hn.nodes.new('ShaderNodeVolumePrincipled'); ho = hn.nodes.new('ShaderNodeOutputMaterial')
pv.inputs['Density'].default_value = 0.0; pv.inputs['Emission Strength'].default_value = 0.0; pv.inputs['Emission Color'].default_value = (1.0, 0.75, 0.4, 1)
hn.links.new(pv.outputs[0], ho.inputs['Volume']); halo.data.materials.append(hm)

# ---- volumetric cloud: metaball body -> mesh, Principled Volume with noise-eroded density ----
def cloud(name, puffs, loc, s):
    mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = 0.04
    o = bpy.data.objects.new(name, mb); sc.collection.objects.link(o)
    for co, r in puffs:
        e = mb.elements.new(); e.co = (co[0] * s, co[1] * s, co[2] * s); e.radius = r * s; e.stiffness = 1.6
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.select_set(False)
    o.location = loc
    cm = bpy.data.materials.new(name + 'v'); cm.use_nodes = True; cn = cm.node_tree; cn.nodes.clear()
    v = cn.nodes.new('ShaderNodeVolumePrincipled'); out = cn.nodes.new('ShaderNodeOutputMaterial')
    v.inputs['Color'].default_value = (1, 1, 1, 1); v.inputs['Anisotropy'].default_value = 0.3
    v.inputs['Emission Strength'].default_value = 0.12; v.inputs['Emission Color'].default_value = (0.85, 0.9, 1.0, 1)
    tc = cn.nodes.new('ShaderNodeTexCoord'); n = cn.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.2; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = 0.6
    cn.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = cn.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.38; mr.inputs[2].default_value = 0.62; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 12
    cn.links.new(n.outputs['Fac'], mr.inputs[0]); cn.links.new(mr.outputs[0], v.inputs['Density'])
    cn.links.new(v.outputs[0], out.inputs['Volume']); o.data.materials.append(cm)
    return o
c1 = cloud('c1', [((-0.6, 0, 0), 0.55), ((0, 0, 0.28), 0.75), ((0.65, 0, 0.05), 0.6), ((1.1, 0, -0.12), 0.42), ((0.2, 0, -0.18), 0.6), ((-1.05, 0, -0.15), 0.4)], (-0.3, -0.2, -0.45), 0.85)
c2 = cloud('c2', [((-0.3, 0, 0), 0.4), ((0.2, 0, 0.15), 0.5), ((0.6, 0, -0.02), 0.35)], (1.15, 0.2, 0.95), 0.6)

stars = []
sm = bpy.data.materials.new('star'); sm.use_nodes = True; sb = sm.node_tree.nodes['Principled BSDF']
sb.inputs['Emission Color'].default_value = (1, 0.95, 0.8, 1); sb.inputs['Emission Strength'].default_value = 25
for p in ((-1.45, 1.0, 1.25), (1.8, 1.0, -0.1), (-1.15, 1.0, -1.3), (-0.4, 1.0, 1.6)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=p); s_ = bpy.context.object; s_.data.materials.append(sm); stars.append(s_)
for f in range(1, N + 1):
    u = 2 * math.pi * (f - 1) / N
    c1.location.x = -0.3 + 0.32 * math.sin(u); c1.location.z = -0.45 + 0.05 * math.sin(2 * u); c1.keyframe_insert('location', frame=f)
    c2.location.x = 1.15 - 0.22 * math.sin(u + 1.3); c2.keyframe_insert('location', frame=f)
    for k, s_ in enumerate(stars):
        v = 0.018 + 0.03 * max(0, math.sin(u * 2 + k * 1.7)) ** 2; s_.scale = (v, v, v); s_.keyframe_insert('scale', frame=f)
for o in bpy.data.objects:
    ad = o.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, 'fcurves', []):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def area(loc, energy, col, size):
    ld = bpy.data.lights.new('l', 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
    o = bpy.data.objects.new('l', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-4.5, -2.5, 2.5), 800, (1.0, 0.9, 0.8), 2)
area((0, -5, 1), 200, (0.9, 0.92, 1.0), 6)
area((3, 3, 1), 500, (0.5, 0.65, 1.0), 3)
ml = bpy.data.lights.new('moonlight', 'POINT'); ml.energy = 0; ml.color = (1.0, 0.75, 0.45); ml.shadow_soft_size = 0.8
mo = bpy.data.objects.new('ml', ml); sc.collection.objects.link(mo); mo.location = (0.32, 0.2, 0.32)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.2, 0.25, 0.55, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 56; cam.location = (0.15, -6.5, 0.1); cam.rotation_euler = (Vector((0.2, 0, 0.12)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU?', ex)
sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.volume_step_rate = 2.0
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
os.makedirs(OUT, exist_ok=True); sc.frame_start, sc.frame_end = 1, N
if N == 1: sc.frame_set(1); sc.render.filepath = os.path.join(OUT, 'still.png'); bpy.ops.render.render(write_still=True)
else: sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('WEATHER DONE')
