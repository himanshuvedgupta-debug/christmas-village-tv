"""Yuki, full body with real strand fur (Cycles): white Turkish Angora sitting on a red velvet cushion, long silky coat,
big chest ruff, plume tail wrapped round her paws, pale-blue eyes, pink nose and inner ears, red satin ribbon with a bow
and a golden bell. Built in local units (ground = z 0, facing -y) under one root empty; moving parts are separate
objects pivoting at their roots so the loop can blink, twitch an ear, tilt the head and sway the tail.
"""
import bpy, math
from mathutils import Vector, Euler

D = math.radians


def _sc():
    return bpy.context.scene


def mat(name, col, rough=0.5, coat=0.0, sss=0.0, emit=None, es=0.0, metal=0.0, sheen=0.0, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Subsurface Weight'].default_value = sss
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if aniso and 'Anisotropic' in b.inputs: b.inputs['Anisotropic'].default_value = aniso
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m


def hairmat(name, rough=0.28):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    try: h.parametrization = 'MELANIN'
    except Exception: pass
    for k, v in (('Melanin', 0.0), ('Melanin Redness', 0.0), ('Roughness', rough), ('Radial Roughness', 0.45), ('Coat', 0.2), ('Random Roughness', 0.25), ('Random Color', 0.08)):
        if k in h.inputs: h.inputs[k].default_value = v
    if 'Tint' in h.inputs: h.inputs['Tint'].default_value = (0.97, 0.985, 1.0, 1)
    nt.links.new(h.outputs[0], o.inputs[0]); return m


def metaobj(name, elems, res=0.006, origin=(0, 0, 0)):
    mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = res
    o = bpy.data.objects.new(name, mb); _sc().collection.objects.link(o)
    for co, size, rot in elems:
        e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = (co[0] - origin[0], co[1] - origin[1], co[2] - origin[2])
        e.size_x, e.size_y, e.size_z = size; e.radius = 1.0; e.stiffness = 2.0
        if rot: e.rotation = Euler(rot).to_quaternion()
    for ob in list(bpy.context.view_layer.objects):
        if ob: ob.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    have = set(bpy.data.objects.keys()); bpy.ops.object.convert(target='MESH')
    o = bpy.data.objects.get(name) if bpy.data.objects.get(name) and bpy.data.objects[name].type == 'MESH' else None
    if o is None: o = next(bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - have if bpy.data.objects[n].type == 'MESH')
    o.select_set(False)
    for p in o.data.polygons: p.use_smooth = True
    o.location = origin
    return o


def ball(loc, scale, m, seg=32, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.object; o.scale = scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    if parent: keep(o, parent)
    return o


def keep(o, parent):
    bpy.context.view_layer.update(); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()


def groom(o, skin, fur, count, length, weight_fn, align=(0, 0.3, -0.6), clump=0.45, rough=0.004, kink=0.0, radius=0.0011, children=14, normal=1.0, curl=False):
    o.data.materials.append(skin); o.data.materials.append(fur)
    dg = o.vertex_groups.new(name='density'); lg = o.vertex_groups.new(name='length')
    for v in o.data.vertices:
        d, l = weight_fn(v.co); dg.add([v.index], max(0.0, min(1.0, d)), 'REPLACE'); lg.add([v.index], max(0.0, min(1.0, l)), 'REPLACE')
    ps = o.modifiers.new('fur', 'PARTICLE_SYSTEM').particle_system; s = ps.settings
    s.type = 'HAIR'; s.count = count; s.hair_length = length; s.use_advanced_hair = True
    s.normal_factor = length * normal; s.object_align_factor = tuple(a * length for a in align); s.factor_random = 0.1 * length
    s.child_type = 'INTERPOLATED'
    for k_, v_ in (('rendered_child_count', children), ('child_percent', 2), ('child_display_percent', 2), ('child_nbr', 2)):
        try: setattr(s, k_, v_)
        except Exception: pass
    s.clump_factor = clump; s.clump_shape = -0.25; s.roughness_1 = rough; s.roughness_1_size = 0.5; s.roughness_endpoint = rough * 2; s.roughness_end_shape = 1.0
    s.child_length = 1.0; s.child_length_threshold = 0.25
    if kink: s.kink = 'CURL' if curl else 'WAVE'; s.kink_amplitude = kink; s.kink_frequency = 3.5 if curl else 2.5
    s.material_slot = fur.name
    s.root_radius = 1.0; s.tip_radius = 0.0; s.radius_scale = radius; s.use_close_tip = True
    s.hair_step = 6; s.display_step = 3; s.render_step = 5
    ps.vertex_group_density = 'density'; ps.vertex_group_length = 'length'
    return ps


def near(co, p, r): return max(0.0, 1.0 - (Vector(co) - Vector(p)).length / r)


def build(loc, rot_z, scale, cushion=True):
    """Returns (root, parts). parts: head, ears[2], lids[2], tail, plus 'all' (every object, for holdout bookkeeping)."""
    before = set(bpy.data.objects.keys())
    root = bpy.data.objects.new('yuki_fur_root', None); _sc().collection.objects.link(root)
    skin = mat('yk_skin', (0.96, 0.92, 0.9), rough=0.7, sss=0.2)
    fur = hairmat('yk_fur')
    pink = mat('yk_pink', (0.98, 0.5, 0.6), rough=0.5, sss=0.5)

    # ---- body: upright sit, deep chest, haunches spread, front legs together ----
    body = metaobj('yk_body', [((0, 0.06, 0.17), (0.12, 0.16, 0.17), (D(-22), 0, 0)), ((0, 0.13, 0.085), (0.15, 0.15, 0.09), None),
                               ((0, -0.03, 0.26), (0.105, 0.085, 0.12), None), ((0, -0.05, 0.33), (0.075, 0.07, 0.07), None),
                               ((0.045, -0.075, 0.11), (0.03, 0.03, 0.11), None), ((-0.045, -0.075, 0.11), (0.03, 0.03, 0.11), None),
                               ((0.05, -0.115, 0.022), (0.035, 0.05, 0.025), None), ((-0.05, -0.115, 0.022), (0.035, 0.05, 0.025), None)])
    chest = (0, -0.09, 0.27)
    def wf_body(co):
        paws = max(near(co, (0.05, -0.13, 0.02), 0.05), near(co, (-0.05, -0.13, 0.02), 0.05))
        ruff = near(co, chest, 0.11)
        l = 0.45 + 0.55 * ruff + 0.25 * max(0.0, (co.y - 0.1) / 0.15) - 0.35 * paws
        front_low = max(0.0, min(1.0, (0.2 - co.z) / 0.14)) * max(0.0, min(1.0, (0.02 - co.y) / 0.08))   # legs and paws: short, so they read
        return 1.0, l * (1 - 0.7 * front_low)
    groom(body, skin, fur, 20000, 0.045, wf_body, align=(0, 0.15, -0.35), clump=0.2, rough=0.01, kink=0.006, normal=1.0, children=18, curl=True)

    # ---- head: round Angora skull, full cheeks, short muzzle; pivots at the neck ----
    hc = (0, -0.075, 0.43); neck = (0, -0.04, 0.36)
    head = metaobj('yk_head', [(hc, (0.12, 0.11, 0.105), None),
                               ((0.05, hc[1] - 0.05, hc[2] - 0.035), (0.06, 0.055, 0.05), None), ((-0.05, hc[1] - 0.05, hc[2] - 0.035), (0.06, 0.055, 0.05), None),
                               ((0, hc[1] - 0.09, hc[2] - 0.035), (0.036, 0.034, 0.028), None)], origin=neck)
    eyes = [(0.045, hc[1] - 0.088, hc[2] + 0.012), (-0.045, hc[1] - 0.088, hc[2] + 0.012)]
    nose = (0, hc[1] - 0.125, hc[2] - 0.018); mouth = (0, hc[1] - 0.12, hc[2] - 0.048)
    def wf_head(co):
        w = Vector(co) + Vector(neck)
        d = 1.0 - max(near(w, eyes[0], 0.04), near(w, eyes[1], 0.04)) * 1.6 - near(w, nose, 0.02) * 1.4 - near(w, mouth, 0.018)
        face = max(0.0, min(1.0, (-(w.y - hc[1]) - 0.02) / 0.05)) * max(0.0, 1 - abs(w.x) / 0.085)
        cheek = max(0.0, abs(w.x) - 0.06) / 0.05
        return d, (0.35 + 0.5 * min(1.0, cheek) + 0.35 * max(0.0, (hc[2] - w.z) / 0.08)) * (1 - 0.7 * face)
    groom(head, skin, fur, 6000, 0.03, wf_head, align=(0, 0.5, -0.5), clump=0.6, kink=0.0008, radius=0.0008, normal=0.5)
    eye_m = mat('yk_eye', (0.45, 0.72, 1.0), rough=0.02, coat=1.0, sss=0.2, emit=(0.35, 0.6, 1.0), es=0.6)
    lids = []
    for k, e in enumerate(eyes):
        sx = 1 if e[0] > 0 else -1
        ball(e, (0.029, 0.009, 0.023), eye_m, parent=head).rotation_euler = (0, D(-10 * sx), D(-12 * sx))
        ball((e[0], e[1] - 0.008, e[2]), (0.008, 0.002, 0.019), mat('yk_pupil', (0.005, 0.005, 0.008), rough=0.02, coat=1.0), parent=head)
        ball((e[0] + 0.008 * sx, e[1] - 0.01, e[2] + 0.009), (0.005, 0.0015, 0.005), mat('yk_glint', (1, 1, 1), emit=(1, 1, 1), es=6), parent=head)
        lid = ball((e[0], e[1] - 0.003, e[2] + 0.004), (0.033, 0.015, 0.027), mat('yk_lid', (0.97, 0.95, 0.93), rough=0.8, sheen=1.0), parent=head)
        lid.scale = (0.033, 0.015, 0.0001); lids.append(lid)                     # open; scaled up in z to blink
    ball(nose, (0.011, 0.007, 0.007), mat('yk_nose', (0.96, 0.56, 0.64), rough=0.3, coat=0.6, sss=0.3), parent=head)
    wh = mat('yk_whisker', (0.97, 0.97, 0.97), rough=0.3)
    for sx in (-1, 1):
        for k in range(3):
            cu = bpy.data.curves.new('ykw', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0007; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(1)
            p0 = Vector((0.02 * sx, mouth[1] - 0.002, mouth[2] + 0.012 - 0.006 * k)); p1 = Vector((0.13 * sx, mouth[1] + 0.03, mouth[2] + 0.025 - 0.02 * k))
            for bp, pt in zip(sp.bezier_points, (p0, p1)): bp.co = pt; bp.handle_left_type = bp.handle_right_type = 'AUTO'
            wo = bpy.data.objects.new('ykw', cu); _sc().collection.objects.link(wo); cu.materials.append(wh); keep(wo, head)
    ears = []
    for sx in (1, -1):
        base = (0.068 * sx, hc[1] + 0.012, hc[2] + 0.062)
        piv = bpy.data.objects.new('yk_ear_piv', None); _sc().collection.objects.link(piv); piv.location = base; keep(piv, head)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.04, depth=0.085, location=(base[0], base[1], base[2] + 0.034))
        ear = bpy.context.object; ear.rotation_euler = (D(-8), D(24 * sx), 0); ear.data.materials.append(skin)
        for p in ear.data.polygons: p.use_smooth = True
        if False: groom(ear, skin, fur, 200, 0.005, lambda co: (1.0 if co.y > -0.004 else 0.25, 1.0), align=(0, 0.5, 0.4), clump=0.6, radius=0.0007)
        keep(ear, piv)
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.031, depth=0.068, location=(base[0], base[1] - 0.013, base[2] + 0.029))
        inn = bpy.context.object; inn.rotation_euler = (D(-8), D(24 * sx), 0); inn.data.materials.append(pink); keep(inn, piv)
        if False: bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.006, depth=0.03, location=(base[0], base[1] - 0.016, base[2] + 0.078))   # Angora ear-tip tuft
        if False: tuft = bpy.context.object; tuft.rotation_euler = (D(-8), D(20 * sx), 0); tuft.data.materials.append(mat('yk_tuft', (0.98, 0.97, 0.96), rough=0.9, sheen=1.0)); keep(tuft, piv)
        ears.append(piv)

    # ---- plume tail: rises from the back and sweeps round the front paws; pivots at its root ----
    troot = (0.033, 0.217, 0.04)
    els = []
    for k in range(14):
        u = k / 13.0; a = D(80 - 205 * u); r = 0.19                      # from her back, round the right side, across the front paws
        p = (r * math.cos(a), 0.03 + r * math.sin(a), 0.05 + 0.025 * math.sin(math.pi * u))
        s_ = 0.03 + 0.022 * math.sin(math.pi * min(1.0, u * 1.25))
        els.append((p, (s_, s_, s_ * 0.85), None))
    tail = metaobj('yk_tail', els, origin=troot)
    groom(tail, skin, fur, 3500, 0.05, lambda co: (1.0, 0.6 + 0.4 * min(1.0, Vector(co).length / 0.25)),
          align=(0, 0, 0.9), clump=0.7, kink=0.0015, normal=0.4)

    # ---- red satin ribbon with a bow, golden bell ----
    satin = mat('yk_ribbon', (0.62, 0.015, 0.035), rough=0.28, sheen=0.6, coat=0.3)
    gold = mat('yk_gold', (1.0, 0.72, 0.3), rough=0.16, metal=1.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.017, location=(0, -0.05, 0.345))
    col_ = bpy.context.object; col_.rotation_euler = (D(68), 0, 0); col_.scale = (1.0, 1.0, 0.75); col_.data.materials.append(satin)
    for p in col_.data.polygons: p.use_smooth = True
    bc = (0, -0.125, 0.33)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.008, location=(bc[0] + 0.028 * sx, bc[1], bc[2] + 0.004))
        lp = bpy.context.object; lp.rotation_euler = (D(90), D(25 * sx), 0); lp.scale = (1.0, 0.6, 1.0); lp.data.materials.append(satin)
        for p in lp.data.polygons: p.use_smooth = True
        tl = ball((bc[0] + 0.014 * sx, bc[1] - 0.004, bc[2] - 0.025), (0.008, 0.003, 0.02), satin); tl.rotation_euler = (0, D(-18 * sx), 0)
    ball(bc, (0.009, 0.007, 0.009), satin)
    bell = ball((0, bc[1] - 0.006, bc[2] - 0.036), (0.022, 0.022, 0.022), gold)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.022, minor_radius=0.002, location=(0, bc[1] - 0.006, bc[2] - 0.036))
    rim = bpy.context.object; rim.data.materials.append(gold)
    ball((0, bc[1] - 0.027, bc[2] - 0.044), (0.008, 0.0015, 0.0022), mat('yk_slot', (0.05, 0.03, 0.01), rough=0.5))

    # ---- red velvet cushion with gold piping and tassels ----
    cush = []
    if cushion:
        velvet = mat('yk_velvet', (0.22, 0.008, 0.018), rough=0.7, sheen=0.45)
        cu_ = ball((0, 0.05, -0.012), (0.3, 0.28, 0.045), velvet, seg=48); cush.append(cu_)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.04, location=(0, 0.05, -0.012))
        pip_ = bpy.context.object; pip_.scale = (0.3, 0.28, 0.3); pip_.data.materials.append(gold); cush.append(pip_)
        for qx, qy in ((0.21, -0.15), (-0.21, -0.15), (0.21, 0.25), (-0.21, 0.25)):
            cush.append(ball((qx, qy, -0.03), (0.012, 0.012, 0.022), gold))

    new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    for o in new:
        if o is root or o.parent is not None: continue
        keep(o, root)
    root.location = (loc[0], loc[1], loc[2]); root.rotation_euler = (0, 0, rot_z); root.scale = (scale,) * 3
    bpy.context.view_layer.update()
    return root, {'head': head, 'ears': ears, 'lids': lids, 'tail': tail, 'cushion': cush, 'all': new}


def animate(parts, nframes, fps):
    """Seamless loop: blink at 1.0 s and 4.6 s, left ear twitch at 2.3 s, head tilt 3.0-4.4 s, tail sway all the way through."""
    head, ears, lids, tail = parts['head'], parts['ears'], parts['lids'], parts['tail']
    T = nframes / float(fps)
    def bump(t, t0, dur):                                    # 0 -> 1 -> 0 smoothly over [t0, t0+dur]
        if t < t0 or t > t0 + dur: return 0.0
        return math.sin(math.pi * (t - t0) / dur) ** 2
    h0 = head.rotation_euler.copy(); t0r = tail.rotation_euler.copy(); e0 = [e.rotation_euler.copy() for e in ears]
    for f in range(nframes + 1):
        t = f / float(fps); fr = f + 1
        blink = max(bump(t, 1.0, 0.22), bump(t, 4.6, 0.22))
        for ld in lids: ld.scale = (0.033, 0.015, 0.0001 + 0.027 * blink); ld.keyframe_insert('scale', frame=fr)
        tw = bump(t, 2.3, 0.18) - 0.45 * bump(t, 2.48, 0.16)
        ears[0].rotation_euler = (e0[0].x - D(14) * tw, e0[0].y + D(10) * tw, e0[0].z + D(18) * tw); ears[0].keyframe_insert('rotation_euler', frame=fr)
        ears[1].rotation_euler = e0[1]; ears[1].keyframe_insert('rotation_euler', frame=fr)
        tilt = bump(t, 3.0, 1.4)
        head.rotation_euler = (h0.x + D(3) * tilt, h0.y + D(9) * tilt, h0.z + D(6) * tilt); head.keyframe_insert('rotation_euler', frame=fr)
        sw = math.sin(2 * math.pi * t / T)
        tail.rotation_euler = (t0r.x + D(2.5) * math.sin(4 * math.pi * t / T), t0r.y, t0r.z + D(7) * sw); tail.keyframe_insert('rotation_euler', frame=fr)
    for o in [head, tail] + list(ears) + list(lids):
        ad = o.animation_data
        if ad and ad.action:
            for fc in getattr(ad.action, 'fcurves', []):
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
