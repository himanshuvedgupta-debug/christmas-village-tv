"""Furry 3D portraits for the widgets, Cycles + strand hair (Principled Hair BSDF), transparent.
  pearl : golden retriever, honey fur combed back, feathered ears, wet nose, happy tongue, pearl collar
  yuki  : white Turkish Angora, long silky fur, blue + amber eyes, pink nose and inner ears, whiskers, red collar + gold bell
Blender -b --factory-startup --python tools/blender/fur_portrait.py -- <pearl|yuki> <out.png> [size] [samples]
"""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
KIND, OUT = argv[0], os.path.abspath(argv[1]); SIZE = int(argv[2]) if len(argv) > 2 else 512; SAMPLES = int(argv[3]) if len(argv) > 3 else 96
D = math.radians; sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def mat(name, col, rough=0.5, coat=0.0, sss=0.0, emit=None, es=0.0, metal=0.0, bump=0.0, bscale=60):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Subsurface Weight'].default_value = sss
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if bump:
        nt = m.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = bscale; nz.inputs['Detail'].default_value = 8
        bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
        nt.links.new(nz.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m


def hairmat(name, melanin, redness, rough=0.32, tint=(1, 1, 1)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    try: h.parametrization = 'MELANIN'
    except Exception: pass
    for k, v in (('Melanin', melanin), ('Melanin Redness', redness), ('Roughness', rough), ('Radial Roughness', 0.4), ('Coat', 0.15), ('Random Roughness', 0.2), ('Random Color', 0.12)):
        if k in h.inputs: h.inputs[k].default_value = v
    if 'Tint' in h.inputs: h.inputs['Tint'].default_value = (*tint, 1)
    nt.links.new(h.outputs[0], o.inputs[0]); return m


def metaobj(name, elems, res=0.025):
    mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = res
    o = bpy.data.objects.new(name, mb); sc.collection.objects.link(o)
    for co, size, rot in elems:
        e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = co; e.size_x, e.size_y, e.size_z = size; e.radius = 1.0; e.stiffness = 2.0
        if rot: e.rotation = __import__('mathutils').Euler(rot).to_quaternion()
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.select_set(False)
    bpy.ops.object.shade_smooth() if False else None
    for p in o.data.polygons: p.use_smooth = True
    return o


def ball(loc, scale, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def groom(o, skin, fur, count, length, weight_fn, align=(0, 0.6, -0.45), clump=0.35, rough=0.012, kink=0.0):
    """Strand fur with density and length painted by weight_fn(vertex co) -> (density, length factor)."""
    o.data.materials.append(skin); o.data.materials.append(fur)
    dg = o.vertex_groups.new(name='density'); lg = o.vertex_groups.new(name='length')
    for v in o.data.vertices:
        d, l = weight_fn(v.co); dg.add([v.index], max(0.0, min(1.0, d)), 'REPLACE'); lg.add([v.index], max(0.0, min(1.0, l)), 'REPLACE')
    ps = o.modifiers.new('fur', 'PARTICLE_SYSTEM').particle_system; s = ps.settings
    s.type = 'HAIR'; s.count = count; s.hair_length = length; s.use_advanced_hair = True
    s.normal_factor = length; s.object_align_factor = tuple(a * length for a in align); s.factor_random = 0.08 * length
    s.child_type = 'INTERPOLATED'
    for k_, v_ in (('rendered_child_count', 24), ('child_percent', 2), ('child_display_percent', 2), ('child_nbr', 2)):
        try: setattr(s, k_, v_)
        except Exception: pass
    s.clump_factor = clump; s.clump_shape = -0.2; s.roughness_1 = rough; s.roughness_1_size = 0.6; s.roughness_endpoint = rough * 1.5; s.roughness_end_shape = 1.0
    s.child_length = 1.0; s.child_length_threshold = 0.2
    if kink: s.kink = 'WAVE'; s.kink_amplitude = kink; s.kink_frequency = 3.0
    s.material_slot = fur.name
    s.root_radius = 1.0; s.tip_radius = 0.0; s.radius_scale = 0.0045; s.use_close_tip = True
    s.hair_step = 6; s.display_step = 3; s.render_step = 5
    ps.vertex_group_density = 'density'; ps.vertex_group_length = 'length'
    return ps


def near(co, p, r): return max(0.0, 1.0 - (Vector(co) - Vector(p)).length / r)


if KIND == 'pearl':                                           # matched to the user's photo of Pearl
    skin = mat('pskin', (0.88, 0.74, 0.52), rough=0.7)
    fur = hairmat('pfur', 0.12, 0.5, rough=0.3)
    head = metaobj('head', [((0, 0.08, 0.1), (0.46, 0.55, 0.4), None),            # skull: flatter, longer
                            ((0, -0.32, 0.08), (0.3, 0.22, 0.26), None),           # brow stop
                            ((0.15, -0.36, 0.2), (0.11, 0.1, 0.07), None), ((-0.15, -0.36, 0.2), (0.11, 0.1, 0.07), None),   # soft brows
                            ((0, -0.62, -0.12), (0.25, 0.34, 0.23), None),          # muzzle
                            ((0, -0.86, -0.15), (0.2, 0.22, 0.17), None),          # muzzle tip, tapered
                            ((0.2, -0.2, -0.12), (0.24, 0.25, 0.24), None), ((-0.2, -0.2, -0.12), (0.24, 0.25, 0.24), None),
                            ((0, 0.28, -0.6), (0.52, 0.5, 0.55), None), ((0, -0.05, -0.8), (0.48, 0.42, 0.42), None)])
    eyes = [(0.165, -0.43, 0.1), (-0.165, -0.43, 0.1)]; nose = (0, -1.06, -0.08); mouth = (0, -0.85, -0.3)
    def wf(co):
        d = 1.0 - max(near(co, eyes[0], 0.11), near(co, eyes[1], 0.11)) * 1.3 - near(co, nose, 0.14) * 1.4 - near(co, mouth, 0.2) * 1.2
        face = max(0.0, min(1.0, (-co.y - 0.1) / 0.5))                    # 0 at back of head, 1 on the muzzle
        l = 0.12 + 0.5 * max(0.0, min(1.0, (-co.z - 0.35) / 0.55))        # long feathering only on neck / chest
        return d, max(0.06, l * (1 - 0.7 * face) + 0.15 * (1 - face))
    groom(head, skin, fur, 15000, 0.2, wf, align=(0, 0.55, -0.75), clump=0.4, kink=0.003)
    ears = metaobj('ears', [((0.4, 0.08, -0.12), (0.1, 0.24, 0.34), (D(-8), D(-10), D(-8))), ((-0.4, 0.08, -0.12), (0.1, 0.24, 0.34), (D(-8), D(10), D(8)))])
    groom(ears, skin, hairmat('pear', 0.17, 0.6, rough=0.3), 3500, 0.09, lambda co: (1.0, 0.5 + 0.5 * max(0.0, -co.z - 0.15) / 0.35), align=(0, 0.2, -0.9), clump=0.55, kink=0.008)
    for e in eyes:                                                        # almond, dark, set into the head
        o = ball(e, (0.074, 0.04, 0.058), mat('piris', (0.32, 0.15, 0.05), rough=0.02, coat=1.0, sss=0.3)); o.rotation_euler = (0, D(14 if e[0] > 0 else -14), 0)
        ball((e[0] * 1.02, e[1] - 0.03, e[2] + 0.002), (0.045, 0.014, 0.042), mat('ppupil', (0.01, 0.008, 0.006), rough=0.02, coat=1.0))
        ball((e[0] * 1.03 + 0.014, e[1] - 0.04, e[2] + 0.022), (0.014, 0.006, 0.014), mat('glint', (1, 1, 1), emit=(1, 1, 1), es=10))
    ball(nose, (0.085, 0.06, 0.06), mat('pnose', (0.03, 0.02, 0.02), rough=0.18, coat=1.0, bump=0.35, bscale=90))
    ball((0, -0.82, -0.27), (0.13, 0.2, 0.05), mat('mouth', (0.12, 0.03, 0.03), rough=0.6))                 # open mouth shadow
    t = ball((0, -0.92, -0.38), (0.075, 0.14, 0.025), mat('tongue', (0.92, 0.38, 0.45), rough=0.3, sss=0.4, coat=0.7)); t.rotation_euler = (D(-55), 0, 0)
    pearl = mat('pearl', (0.97, 0.94, 0.9), rough=0.12, coat=1.0, sss=0.2)
    for k in range(20):                                          # a fine pearl collar half-hidden in the neck fur (her name)
        a = D(-85 + k * 170 / 19); ball((0.5 * math.sin(a), -0.47 * math.cos(a) + 0.1, -0.98 + 0.04 * math.cos(a)), (0.035,) * 3, pearl, 24)
    cam_loc, tgt, lens = (-1.9, -3.3, 0.5), (-0.22, -0.28, -0.32), 50
else:
    skin = mat('yskin', (0.95, 0.88, 0.86), rough=0.7)
    fur = hairmat('yfur', 0.0, 0.0, rough=0.26)
    head = metaobj('head', [((0, 0, 0.05), (0.5, 0.46, 0.43), None), ((0.25, -0.2, -0.1), (0.27, 0.25, 0.24), None), ((-0.25, -0.2, -0.1), (0.27, 0.25, 0.24), None),
                            ((0, -0.36, -0.08), (0.17, 0.15, 0.13), None), ((0, 0.15, -0.55), (0.55, 0.5, 0.48), None), ((0, -0.1, -0.7), (0.5, 0.42, 0.38), None)])
    eyes = [(0.17, -0.355, 0.07), (-0.17, -0.355, 0.07)]; nose = (0, -0.5, -0.02); mouth = (0, -0.47, -0.14)
    def wf(co):
        d = 1.0 - max(near(co, eyes[0], 0.16), near(co, eyes[1], 0.16)) * 1.3 - near(co, nose, 0.09) * 1.3 - near(co, mouth, 0.08)
        face = max(0.0, min(1.0, (-co.y - 0.15) / 0.3)) * max(0.0, 1 - abs(co.x) / 0.35) * (1.0 if co.z > -0.3 else 0.0)
        l = (0.3 + 0.7 * max(0.0, min(1.0, (-co.z + 0.05) / 0.6)) + 0.5 * max(0.0, abs(co.x) - 0.3)) * (1 - 0.75 * face)   # short face, silky ruff
        return d, l
    groom(head, skin, fur, 10000, 0.2, wf, align=(0, 0.45, -0.35), clump=0.5, kink=0.006)
    pink = mat('ypink', (0.96, 0.6, 0.66), rough=0.55, sss=0.5)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.17, depth=0.36, location=(0.3 * sx, 0.04, 0.47))
        ear = bpy.context.object; ear.rotation_euler = (D(-10), D(22 * sx), 0); ear.data.materials.append(skin)
        for p in ear.data.polygons: p.use_smooth = True
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.12, depth=0.28, location=(0.3 * sx, -0.07, 0.45))
        inner = bpy.context.object; inner.rotation_euler = (D(-10), D(22 * sx), 0); inner.data.materials.append(pink)
        groom(ear, skin, fur, 900, 0.035, lambda co: (1.0 if co.y > -0.02 else 0.0, 1.0), align=(0, 0.6, 0.2), clump=0.6)
        e = eyes[0 if sx > 0 else 1]
        ball(e, (0.11, 0.045, 0.105), mat('yeye%d' % sx, (0.3, 0.5, 0.78), rough=0.02, coat=1.0, sss=0.3))     # big round pale-blue eyes, like the photo
        ball((e[0], e[1] - 0.04, e[2]), (0.07, 0.01, 0.075), mat('pupil', (0.01, 0.01, 0.01), rough=0.02, coat=1.0))
        ball((e[0] + 0.035, e[1] - 0.055, e[2] + 0.04), (0.02, 0.006, 0.02), mat('glint', (1, 1, 1), emit=(1, 1, 1), es=8))
        for k in range(3):                                       # whiskers
            cu = bpy.data.curves.new('wh', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0025; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(1)
            p0 = Vector((0.1 * sx, -0.47, -0.08 - 0.03 * k)); p1 = Vector((0.62 * sx, -0.35, -0.02 - 0.09 * k))
            for bp, pt in zip(sp.bezier_points, (p0, p1)): bp.co = pt; bp.handle_left_type = bp.handle_right_type = 'AUTO'
            wo = bpy.data.objects.new('wh', cu); sc.collection.objects.link(wo); cu.materials.append(mat('whisk', (0.95, 0.95, 0.95), rough=0.3))
    ball(nose, (0.05, 0.03, 0.035), mat('ynose', (0.95, 0.55, 0.62), rough=0.3, coat=0.6, sss=0.3))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.04, location=(0, -0.02, -0.5))
    t = bpy.context.object; t.rotation_euler = (D(75), 0, 0); t.data.materials.append(mat('collar', (0.02, 0.02, 0.025), rough=0.4, coat=0.5))
    ball((0, -0.44, -0.63), (0.07,) * 3, mat('bell', (0.85, 0.85, 0.88), rough=0.12, metal=1.0))
    ball((0.12, -0.42, -0.58), (0.07, 0.02, 0.06), mat('tag', (0.92, 0.88, 0.78), rough=0.4))
    cam_loc, tgt, lens = (0.9, -3.6, 0.35), (0, -0.05, -0.05), 62

# ---- Disney-style lighting: warm key, cool rim pair, soft fill ----
def area(loc, energy, col, size):
    ld = bpy.data.lights.new('l', 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
    o = bpy.data.objects.new('l', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-2.5, -3.2, 2.4), 420, (1.0, 0.86, 0.7), 2.5)
area((2.6, 2.2, 1.8), 520, (0.6, 0.75, 1.0), 1.5)
area((-2.4, 2.4, 1.2), 300, (1.0, 0.75, 0.5), 1.5)
area((1.5, -3.5, -1.2), 90, (0.85, 0.9, 1.0), 4)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.3, 0.35, 0.6, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35

cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = lens; cam.location = cam_loc; cam.rotation_euler = (Vector(tgt) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU?', ex)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.45 if KIND == 'yuki' else 0.1
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = OUT
bpy.ops.render.render(write_still=True); print('FUR DONE', OUT)
