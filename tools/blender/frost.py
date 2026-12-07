"""Frost-crystal texture for the icon's window pane: faceted ice (Voronoi edges) plus feathery fern streaks
(noise-warped stretched Voronoi), denser toward the border. Greyscale 1024 PNG.
Blender -b --factory-startup --python tools/blender/frost.py -- <out.png>
"""
import bpy, sys, os
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_plane_add(size=2); pl = bpy.context.object
m = bpy.data.materials.new('frost'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
o_ = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); tc = N('ShaderNodeTexCoord')
# faceted ice
v1 = N('ShaderNodeTexVoronoi'); v1.feature = 'DISTANCE_TO_EDGE'; v1.inputs['Scale'].default_value = 26
L(tc.outputs['Object'], v1.inputs['Vector'])
r1 = N('ShaderNodeMapRange'); r1.inputs[1].default_value = 0.0; r1.inputs[2].default_value = 0.05; r1.inputs[3].default_value = 1; r1.inputs[4].default_value = 0.25
L(v1.outputs['Distance'], r1.inputs[0])
# fern streaks: warped, stretched cells
nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 6
L(tc.outputs['Object'], nz.inputs['Vector'])
mx = N('ShaderNodeMix'); mx.data_type = 'VECTOR'; mx.inputs[0].default_value = 0.35
L(tc.outputs['Object'], mx.inputs[4]); L(nz.outputs['Color'], mx.inputs[5])
mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 9, 1); L(mx.outputs[1], mp.inputs['Vector'])
v2 = N('ShaderNodeTexVoronoi'); v2.feature = 'DISTANCE_TO_EDGE'; L(mp.outputs['Vector'], v2.inputs['Vector'])
r2 = N('ShaderNodeMapRange'); r2.inputs[1].default_value = 0.0; r2.inputs[2].default_value = 0.08; r2.inputs[3].default_value = 1; r2.inputs[4].default_value = 0
L(v2.outputs['Distance'], r2.inputs[0])
add = N('ShaderNodeMath'); add.operation = 'MAXIMUM'; L(r1.outputs[0], add.inputs[0]); L(r2.outputs[0], add.inputs[1])
# fine sparkle grain
gr = N('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 400; L(tc.outputs['Object'], gr.inputs['Vector'])
mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(add.outputs[0], mul.inputs[0]); L(gr.outputs['Fac'], mul.inputs[1])
sc2 = N('ShaderNodeMath'); sc2.operation = 'MULTIPLY'; sc2.inputs[1].default_value = 1.8; L(mul.outputs[0], sc2.inputs[0])
L(sc2.outputs[0], em.inputs['Strength']); L(em.outputs[0], o_.inputs[0])
pl.data.materials.append(m)
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 2
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); cam.location = (0, 0, 3); sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 8
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = sc.render.resolution_y = 1024
sc.render.image_settings.color_mode = 'BW'; sc.render.filepath = out
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
bpy.ops.render.render(write_still=True); print('FROST DONE')
