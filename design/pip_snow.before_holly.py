"""Turn the Blender Studio 'Snow' rig (CC-BY, Blender Foundation) into Pip the lantern elf, then render.

Run:  Blender -b assets-src/rigs/snow/Snow/snow_v4.2.blend --python tools/blender/pip_snow.py -- <out_dir> <samples> <views> [stages]
  views:  comma list of hero,face,scene,front,side
  stages: comma list (default all): pose,face,ears,skin,outfit,props,set
Credit: Snow Rig (CC) Blender Foundation | studio.blender.org. Modified into "Pip".
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
SAMPLES = int(argv[1]) if len(argv) > 1 else 32
VIEWS = argv[2].split(',') if len(argv) > 2 else ['front']
STAGES = set(argv[3].split(',')) if len(argv) > 3 else {'pose', 'face', 'ears', 'skin', 'outfit', 'props', 'set'}
RES_SCALE = float(os.environ.get('PIP_RES', '1.0'))
os.makedirs(OUT, exist_ok=True)
random.seed(3)
import json
V = json.loads(os.environ.get('VILLAGER', '{}'))     # villager variant: proportions, skin, hair, colours

scene = bpy.context.scene
rig = bpy.data.objects['RIG-Snow']
P = rig.pose.bones
props = P['Properties']
D = math.radians

def bone_world(name, head=True):
    b = P[name]
    return rig.matrix_world @ (b.head if head else b.tail)

def set_in(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value

# ======================= POSE =======================
def pose():
    for side in ('left', 'right'):
        props[f'ik_{side}_upperarm'] = 0.0
    def rot(name, x=0, y=0, z=0):
        b = P[name]; b.rotation_mode = 'XYZ'; b.rotation_euler = Euler((D(x), D(y), D(z)), 'XYZ')
    for k in list(props.keys()):
        if k.startswith('ik_') and 'finger' in k:
            props[k] = 0.0
    A = dict(POSE)
    for side, curl in (('L', 70), ('R', 30)):
        for f in ('Index', 'Middle', 'Ring', 'Pinky'):
            for j, k in ((1, 0.8), (2, 1.0), (3, 0.7)):
                A[f'FK-Finger_{f}{j}.{side}'] = (curl * k, 0, 0)
        A[f'FK-Finger_Thumb2.{side}'] = (curl * 0.4, 0, 0)
    for name, r in A.items():
        if name in P:
            rot(name, *r)
    bpy.context.view_layer.update()

# arm rotations tuned by test renders (degrees, bone-local XYZ)
POSE = {
    'Head': (-4, 0, 6), 'FK-Chest': (0, 4, -3),
    'FK-UpperArm.L': (0, 0, -66),  'FK-Forearm.L': (-22, 0, 0),
    'FK-UpperArm.R': (0, 0, 64),   'FK-Forearm.R': (-30, 0, 0),
}

def report_arms():
    for n in ('DEF-Hand.L', 'DEF-Hand.R', 'FK-UpperArm.L', 'FK-UpperArm.R'):
        if n in P:
            print('BONE', n, tuple(round(v, 3) for v in bone_world(n)), tuple(round(v, 3) for v in bone_world(n, False)))


# ======================= MATERIAL HELPERS =======================
def new_mat(name, color, rough=0.6, sheen=0.0, metal=0.0, emit=None, strength=0.0, sss=0.0):
    color = tuple(V.get('colors', {}).get(name, color))
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1)); set_in(b, 'Roughness', rough); set_in(b, 'Sheen Weight', sheen)
    set_in(b, 'Sheen Roughness', 0.35); set_in(b, 'Metallic', metal); set_in(b, 'Subsurface Weight', sss)
    if emit:
        set_in(b, 'Emission Color', (*emit, 1)); set_in(b, 'Emission Strength', strength)
    return m

def add_bump(m, height_socket, strength, distance=0.002):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    bn = nt.nodes.new('ShaderNodeBump'); set_in(bn, 'Strength', strength); set_in(bn, 'Distance', distance)
    if b.inputs['Normal'].is_linked:
        nt.links.new(b.inputs['Normal'].links[0].from_socket, bn.inputs['Normal'])
    nt.links.new(height_socket, bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])

def knit(m, rows=420.0, fuzz=0.5, strength=0.55):
    """Knit stitches: brick texture gives V-ish stitch cells in rows, noise adds wool fuzz."""
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); set_in(br, 'Scale', rows); set_in(br, 'Mortar Size', 0.08)
    set_in(br, 'Mortar Smooth', 0.9); br.offset = 0.5; br.squash = 1.0
    set_in(br, 'Brick Width', 0.5); set_in(br, 'Row Height', 0.3)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 2200.0); set_in(nz, 'Detail', 6.0)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'
    nt.links.new(nz.outputs['Fac'], mix.inputs[0]); mix.inputs[1].default_value = fuzz
    nt.links.new(br.outputs['Fac'], mix.inputs[2])
    add_bump(m, mix.outputs[0], strength, 0.003)

def knit_radial(m, columns=90.0, rows=260.0, strength=0.6, z_axis=True):
    """Knit columns around the object's Z axis (V-stitch look on caps/scarves) + rows + fuzz."""
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    grad = nt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'RADIAL'; nt.links.new(tc.outputs['Object'], grad.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; nt.links.new(grad.outputs['Fac'], a.inputs[0]); a.inputs[1].default_value = columns * 6.2832
    zr = nt.nodes.new('ShaderNodeMath'); zr.operation = 'MULTIPLY'; nt.links.new(sep.outputs['Z'], zr.inputs[0]); zr.inputs[1].default_value = rows * 6.2832
    # V stitch: |sin(column)| shifted by row phase
    ph = nt.nodes.new('ShaderNodeMath'); ph.operation = 'SINE'; nt.links.new(zr.outputs[0], ph.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; nt.links.new(ph.outputs[0], add.inputs[0]); add.inputs[1].default_value = 0.9
    nt.links.new(a.outputs[0], add.inputs[2])
    sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'; nt.links.new(add.outputs[0], sn.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(sn.outputs[0], ab.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 2200.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; nt.links.new(nz.outputs['Fac'], mx.inputs[0]); mx.inputs[1].default_value = 0.4
    nt.links.new(ab.outputs[0], mx.inputs[2])
    add_bump(m, mx.outputs[0], strength, 0.003)

def color_by(m, builder):
    """builder(nt, coord_socket) -> colour socket feeding Base Color."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(builder(nt, tc.outputs['Object']), b.inputs['Base Color'])

def mix_rgb(nt, fac, a, b):
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    if isinstance(fac, float): mx.inputs[0].default_value = fac
    else: nt.links.new(fac, mx.inputs[0])
    for i, c in ((6, a), (7, b)):
        if isinstance(c, tuple): mx.inputs[i].default_value = (*c, 1)
        else: nt.links.new(c, mx.inputs[i])
    return mx.outputs[2]

def band(nt, coord, z0, z1, soft=0.002):
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(coord, sep.inputs[0])
    a = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(sep.outputs['Z'], a.inputs['Value'])
    a.inputs['From Min'].default_value = z0 - soft; a.inputs['From Max'].default_value = z0 + soft
    b = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(sep.outputs['Z'], b.inputs['Value'])
    b.inputs['From Min'].default_value = z1 + soft; b.inputs['From Max'].default_value = z1 - soft
    m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'
    nt.links.new(a.outputs[0], m.inputs[0]); nt.links.new(b.outputs[0], m.inputs[1])
    return m.outputs[0], sep

GREEN, CREAM, RED, GOLD = (0.035, 0.20, 0.07), (0.80, 0.74, 0.60), (0.42, 0.03, 0.02), (0.75, 0.52, 0.12)
GREEN, CREAM, RED = tuple(V.get('green', GREEN)), tuple(V.get('cream', CREAM)), tuple(V.get('red', RED))

def jumper_pattern(nt, co):
    """Green jumper with our own fair-isle chest band: red band with cream snowflake dots, cream pin-stripes, gold diamonds."""
    col = (0.035, 0.20, 0.07)
    redband, sep = band(nt, co, 1.215, 1.335)
    out = mix_rgb(nt, redband, GREEN, RED)
    for z in (1.20, 1.35):
        st, _ = band(nt, co, z - 0.006, z + 0.006, 0.0015)
        out = mix_rgb(nt, st, out, CREAM)
    # snowflake dots inside the red band
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); set_in(vor, 'Scale', 38.0); nt.links.new(co, vor.inputs['Vector'])
    dot = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(vor.outputs['Distance'], dot.inputs['Value'])
    dot.inputs['From Min'].default_value = 0.16; dot.inputs['From Max'].default_value = 0.12
    dm = nt.nodes.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'
    nt.links.new(dot.outputs[0], dm.inputs[0]); nt.links.new(redband, dm.inputs[1])
    out = mix_rgb(nt, dm.outputs[0], out, CREAM)
    # gold diamonds in the green just below the band
    wav = nt.nodes.new('ShaderNodeTexWave'); wav.wave_type = 'BANDS'; wav.bands_direction = 'X'; wav.wave_profile = 'TRI'
    set_in(wav, 'Scale', 22.0); nt.links.new(co, wav.inputs['Vector'])
    zz, _ = band(nt, co, 1.15, 1.19)
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'GREATER_THAN'; nt.links.new(wav.outputs['Fac'], d.inputs[0]); d.inputs[1].default_value = 0.72
    dd = nt.nodes.new('ShaderNodeMath'); dd.operation = 'MULTIPLY'; nt.links.new(d.outputs[0], dd.inputs[0]); nt.links.new(zz, dd.inputs[1])
    return mix_rgb(nt, dd.outputs[0], out, GOLD)

def assign(obname, m):
    ob = bpy.data.objects[obname]
    for sl in ob.material_slots:
        sl.material = m

# ======================= GEOMETRY HELPERS =======================
def pull(obj, center, radius, offset, cond=lambda co: True, scale_from=None, scale=0.0):
    me = obj.data; mw = obj.matrix_world; inv3 = mw.inverted().to_3x3()
    keys = me.shape_keys.key_blocks if me.shape_keys else []
    center = Vector(center); offset = Vector(offset); moved = 0
    for i, v in enumerate(me.vertices):
        cw = mw @ v.co
        d = (cw - center).length
        if d >= radius or not cond(cw):
            continue
        w = (1 - (d / radius) ** 2) ** 2
        delta = offset * w
        if scale_from is not None:
            delta = delta + (cw - Vector(scale_from)) * scale * w
        dl = inv3 @ delta
        v.co += dl
        for kb in keys:
            kb.data[i].co += dl
        moved += 1
    me.update()
    return moved

ELF_SCALE, HEAD_SCALE, LEG_SCALE = V.get('scale', 0.72), V.get('head', 1.16), V.get('leg', 0.78)

def curled_toes():
    leather = bpy.data.materials['pip_boot']
    for sx in (1, -1):
        x = 0.082 * sx
        tube([(x, -0.19, 0.035), (x, -0.25, 0.06), (x, -0.27, 0.11), (x, -0.235, 0.135), (x, -0.215, 0.11)],
             [1.0, 0.75, 0.5, 0.32, 0.22], 0.032, leather, 'toe_curl')
        sphere((x, -0.215, 0.11), 0.012, bpy.data.materials['pip_brass'] if 'pip_brass' in bpy.data.materials else leather, name='toe_bell')

def parent_and_scale():
    bpy.context.view_layer.update()
    head_parts = ('cap', 'cap_brim', 'cap_tail', 'pompom', 'moustache')
    for ob in list(scene.objects):
        if ob.parent is not None or ob == rig or ob.name.startswith(('pip_cam', 'pip_tgt', 'pip_key', 'pip_rim', 'pip_fill', 'pip_moon')):
            continue
        if not (ob.name.split('.')[0] in head_parts or ob.name.startswith(('cuff_', 'handle', 'Cylinder', 'Cone', 'Cube', 'toe_', 'pip_lantern', 'scarf_'))):
            continue
        mw = ob.matrix_world.copy()
        ob.parent = rig
        if ob.name.split('.')[0] in head_parts:
            ob.parent_type = 'BONE'; ob.parent_bone = 'Head'
        elif ob.name.startswith(('cuff_L', 'handle', 'Cylinder', 'Cone', 'Cube', 'pip_lantern')):
            ob.parent_type = 'BONE'; ob.parent_bone = 'DEF-Wrist.L'
        elif ob.name.startswith('scarf_'):
            ob.parent_type = 'BONE'; ob.parent_bone = 'DEF-Chest'
        elif ob.name.startswith('cuff_R'):
            ob.parent_type = 'BONE'; ob.parent_bone = 'DEF-Wrist.R'
        elif ob.name.startswith('toe_'):
            ob.parent_type = 'BONE'; ob.parent_bone = 'DEF-Toes.L' if (ob.matrix_world @ Vector(ob.bound_box[0])).x + ob.dimensions.x / 2 > 0 else 'DEF-Toes.R'
        bpy.context.view_layer.update()
        ob.matrix_world = mw
    bpy.context.view_layer.update()
    foot0 = min(bone_world('DEF-Foot.L').z, bone_world('DEF-Foot.R').z)
    # elf proportions: shorter legs (FK), bigger head, smaller overall
    for side, s_ in (('left', 'L'), ('right', 'R')):
        props[f'ik_{side}_thigh'] = 0.0
    bpy.context.view_layer.update()
    for s_ in ('L', 'R'):
        P[f'FK-Thigh.{s_}'].scale = (1.0, LEG_SCALE, 1.0)
        P[f'FK-Foot.{s_}'].scale = (1.0, 1.0 / LEG_SCALE, 1.0)
    P['Head'].scale = (HEAD_SCALE,) * 3
    if 'Neck' in P: P['Neck'].scale = tuple(V.get('neck', (0.85, 1.4, 0.85)))       # long thin elf neck
    rig.scale = (ELF_SCALE,) * 3
    bpy.context.view_layer.update()
    foot1 = min(bone_world('DEF-Foot.L').z, bone_world('DEF-Foot.R').z)
    rig.location.z -= foot1 - foot0 * ELF_SCALE
    bpy.context.view_layer.update()
    print('ELF height ~', round(bone_world('Head', False).z, 3), 'm  foot drop', round(foot1 - foot0 * ELF_SCALE, 3))

def link_new(ob):
    if ob.name not in scene.collection.objects:
        scene.collection.objects.link(ob)
    return ob

def fin(ob, m, sub=1):
    if hasattr(ob.data, 'materials'):
        ob.data.materials.append(m)
    if ob.type == 'MESH':
        for p in ob.data.polygons: p.use_smooth = True
        if sub:
            md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    return ob

def tube(points, radii, bevel, m, name='tube'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 8; cu.resolution_u = 24; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, p, r in zip(sp.bezier_points, points, radii):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = r
    ob = bpy.data.objects.new(name, cu); link_new(ob); ob.data.materials.append(m)
    return ob

def lathe(profile, m, center=(0, 0), name='lathe', sub=1, steps=72):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(r, 0, z) for r, z in profile], [(i, i + 1) for i in range(len(profile) - 1)], [])
    ob = bpy.data.objects.new(name, me); link_new(ob); ob.location = (center[0], center[1], 0)
    sc = ob.modifiers.new('screw', 'SCREW'); sc.steps = steps; sc.render_steps = steps; sc.use_smooth_shade = True; sc.use_merge_vertices = True
    if sub:
        sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = sub; sd.render_levels = sub
    ob.data.materials.append(m)
    return ob

def torus(loc, R, r, m, rot=(0, 0, 0), name='torus'):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=64, minor_segments=20)
    ob = bpy.context.object; ob.name = name
    return fin(ob, m, 1)

def sphere(loc, r, m, scale=(1, 1, 1), name='sphere', seg=32, sub=1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    return fin(ob, m, sub)

def fuzz(ob, count=4000, length=0.006, mat=None):
    """Short wool fibres (legacy hair particles) for a soft knitted silhouette."""
    ps = ob.modifiers.new('fuzz', 'PARTICLE_SYSTEM').particle_system
    st = ps.settings; st.type = 'HAIR'; st.count = count; st.hair_length = length
    for k, v in (('use_advanced_hair', True), ('child_type', 'INTERPOLATED'), ('rendered_child_count', 6),
                 ('child_percent', 6), ('root_radius', 0.6), ('tip_radius', 0.1), ('radius_scale', 0.0015),
                 ('brownian_factor', 0.004)):
        if hasattr(st, k):
            try: setattr(st, k, v)
            except Exception as e: print('fuzz skip', k, e)
    return ps

# ======================= FACE: elf ears, bigger nose, gentle smile =======================
def face():
    head = bpy.data.objects['GEO-snow-head']
    for sx in ((1, -1) if V.get('ears', True) else ()):
        tip = (0.131 * sx, 0.008, 1.656)
        n = pull(head, tip, 0.08, (0.15 * sx, 0.05, 0.075), cond=lambda c, sx=sx: c.x * sx > 0.104)
        print('ear verts moved', n)
    n = pull(head, (0.0, -0.186, 1.572), 0.072, (0, -0.03, -0.012), cond=lambda c: c.y < -0.12,
             scale_from=(0.0, -0.15, 1.568), scale=1.05)
    print('nose verts moved', n)
    # flatten the hair bun so the knit cap sits snugly
    hair = bpy.data.objects['GEO-snow-hair_base']
    mw = hair.matrix_world; inv = mw.inverted()
    keys = hair.data.shape_keys.key_blocks if hair.data.shape_keys else []
    for i, v in enumerate(hair.data.vertices):
        c = mw @ v.co
        if c.z > 1.74:
            nc = Vector((c.x * 0.85, c.y * 0.85 - 0.01, 1.74 + (c.z - 1.74) * 0.15))
            dl = inv.to_3x3() @ (nc - c); v.co += dl
            for kb in keys: kb.data[i].co += dl
    hair.data.update()

def smile():
    def nudge(name, d):
        if name in P:
            pb = P[name]; m = pb.matrix.copy(); m.translation += Vector(d); pb.matrix = m
            bpy.context.view_layer.update()
    nudge('ACT-Lips_Corner.L', (0.007, -0.004, 0.013))
    nudge('ACT-Lips_Corner.R', (-0.007, -0.004, 0.013))
    nudge('MSTR-Eyelid_Upper.L', (0, 0, 0.003))
    nudge('MSTR-Eyelid_Upper.R', (0, 0, 0.003))
    nudge('MSTR-Eyebrow.L', (0, 0, 0.004))
    nudge('MSTR-Eyebrow.R', (0, 0, 0.006))  # one brow a little higher: asymmetry reads as personality

# ======================= SKIN: freckles + rosy nose and cheeks =======================
PALE = tuple(V.get('skin', (0.96, 0.74, 0.64)))
def paleify(nt, src):
    """Re-tone the skin texture to a pale peach-pink while keeping its detail (luminance drives the shading)."""
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(src, bw.inputs['Color'])
    mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(bw.outputs['Val'], mr.inputs['Value'])
    mr.inputs['From Min'].default_value = 0.02; mr.inputs['From Max'].default_value = 0.3
    mr.inputs['To Min'].default_value = 0.72; mr.inputs['To Max'].default_value = 1.08
    cm = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(mr.outputs[0], cm.inputs[i]) for i in range(3)]
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    nt.links.new(cm.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*PALE, 1)
    return mx.outputs[2]

def tone_other_skin():
    for name, col in (('snow.skin_darker', (0.85, 0.6, 0.52)), ('snow.skin_upper_lip', (0.8, 0.45, 0.42)), ('snow.skin_lower_lip', (0.85, 0.5, 0.46))):
        m = bpy.data.materials.get(name)
        if not m: continue
        bs = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
        if not bs: continue
        b = bs[0]
        for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
        set_in(b, 'Base Color', (*col, 1))
        sk = b.inputs.get('Subsurface Weight')
        if sk is not None: sk.default_value = 0.3

def skin():
    m = bpy.data.materials['snow.skin']; nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
    base = paleify(nt, src) if src else None
    tc = nt.nodes.new('ShaderNodeTexCoord'); co = tc.outputs['Object']
    def dist_mask(center, r0, r1):
        vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'DISTANCE'
        nt.links.new(co, vm.inputs[0]); vm.inputs[1].default_value = center
        mr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(vm.outputs['Value'], mr.inputs['Value'])
        mr.inputs['From Min'].default_value = r0; mr.inputs['From Max'].default_value = r1
        mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
        return mr.outputs[0]
    rosy = nt.nodes.new('ShaderNodeMath'); rosy.operation = 'MAXIMUM'
    nt.links.new(dist_mask((0.0, -0.235, 1.556), 0.035, 0.085), rosy.inputs[0])
    cheeks = nt.nodes.new('ShaderNodeMath'); cheeks.operation = 'MAXIMUM'
    nt.links.new(dist_mask((0.075, -0.13, 1.55), 0.005, 0.045), cheeks.inputs[0])
    nt.links.new(dist_mask((-0.075, -0.13, 1.55), 0.005, 0.045), cheeks.inputs[1])
    nt.links.new(cheeks.outputs[0], rosy.inputs[1])
    rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; nt.links.new(rosy.outputs[0], rs.inputs[0]); rs.inputs[1].default_value = V.get('rosy', 0.55)
    col = mix_rgb(nt, rs.outputs[0], base, (0.9, 0.36, 0.34)) if base else None
    # freckles across nose bridge and cheeks
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); set_in(vor, 'Scale', 260.0); set_in(vor, 'Randomness', 1.0)
    nt.links.new(co, vor.inputs['Vector'])
    fr = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(vor.outputs['Distance'], fr.inputs['Value'])
    fr.inputs['From Min'].default_value = 0.22; fr.inputs['From Max'].default_value = 0.12
    area_mask = dist_mask((0.0, -0.16, 1.57), 0.03, 0.09)
    fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; nt.links.new(fr.outputs[0], fm.inputs[0]); nt.links.new(area_mask, fm.inputs[1])
    fm2 = nt.nodes.new('ShaderNodeMath'); fm2.operation = 'MULTIPLY'; nt.links.new(fm.outputs[0], fm2.inputs[0]); fm2.inputs[1].default_value = V.get('freckles', 0.55)
    if col:
        out = mix_rgb(nt, fm2.outputs[0], col, (0.10, 0.04, 0.02))
        nt.links.new(out, b.inputs['Base Color'])
    # auburn hair, brows
    h = bpy.data.materials['snow.hair']
    hb = [n for n in h.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if hb:
        for l in list(hb[0].inputs['Base Color'].links): h.node_tree.links.remove(l)
        set_in(hb[0], 'Base Color', (*V.get('hair', (0.16, 0.05, 0.02)), 1))

# ======================= OUTFIT =======================
def outfit():
    jumper = new_mat('pip_jumper', GREEN, rough=0.85, sheen=1.0); color_by(jumper, jumper_pattern); knit(jumper, 260, 0.5, 0.7)
    assign('GEO-snow-shirt', jumper)
    sleeve = new_mat('pip_sleeve', GREEN, rough=0.85, sheen=1.0); knit(sleeve, 260, 0.5, 0.7)
    body = bpy.data.objects['GEO-snow-body']
    body.data.materials.append(sleeve)
    idx = len(body.material_slots) - 1
    body.material_slots[idx].link = 'OBJECT'; body.material_slots[idx].material = sleeve
    wx = abs((rig.matrix_world @ rig.data.bones['DEF-Wrist.L'].head_local).x)
    n = 0
    for p in body.data.polygons:
        c = body.matrix_world @ p.center
        if 0.17 < abs(c.x) < wx - 0.012 and c.z > 1.2:
            p.material_index = idx; n += 1
    print('sleeve faces', n, 'wrist x', round(wx, 3))
    cord = new_mat('pip_corduroy', (0.13, 0.065, 0.03), rough=0.8, sheen=0.7)
    wv = cord.node_tree.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; set_in(wv, 'Scale', 320.0)
    tc = cord.node_tree.nodes.new('ShaderNodeTexCoord'); cord.node_tree.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    add_bump(cord, wv.outputs['Fac'], 0.35, 0.002)
    assign('GEO-snow-pants', cord)
    leather = new_mat('pip_boot', (0.16, 0.075, 0.035), rough=0.38)
    nz = leather.node_tree.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 400.0)
    add_bump(leather, nz.outputs['Fac'], 0.12)
    for o in ('GEO-snow-shoes_base', 'GEO-snow-shoes_parts'):
        assign(o, leather)
    assign('GEO-snow-shoes_bottom', new_mat('pip_sole', (0.03, 0.02, 0.015), rough=0.6))
    return jumper, leather

def cap_and_collar(jumper_mat):
    capm = new_mat('pip_cap', RED, rough=0.85, sheen=1.0); knit_radial(capm, 70, 120, 0.7)
    cuffm = new_mat('pip_cap_cuff', CREAM, rough=0.9, sheen=1.0)
    rib = cuffm.node_tree.nodes.new('ShaderNodeTexWave'); rib.bands_direction = 'Z'; set_in(rib, 'Scale', 260.0)
    tcc = cuffm.node_tree.nodes.new('ShaderNodeTexCoord'); cuffm.node_tree.links.new(tcc.outputs['Object'], rib.inputs['Vector'])
    add_bump(cuffm, rib.outputs['Fac'], 0.7, 0.003)
    cx, cy = 0.0, -0.025
    hat = V.get('hat', 'cap')
    if os.environ.get('PIP_HAT') == 'conductor':          # Aeris as the North Pole Express ticket master
        conductor_cap(cx, cy); return
    if hat != 'cap' and hat != 'bobble':
        villager_hat(hat, cx, cy, capm, cuffm)
        villager_body(); return
    cap = lathe([(0.158, 1.668), (0.162, 1.70), (0.152, 1.75), (0.122, 1.792), (0.07, 1.818), (0.0, 1.824)], capm, (cx, cy), 'cap')
    fuzz(cap, 6000, 0.004)
    brim = torus((cx, cy, 1.675), 0.157, 0.017, cuffm, name='cap_brim'); brim.scale = (1, 1, 1.9)
    tail = tube([(cx, cy + 0.02, 1.80), (cx + 0.01, cy + 0.08, 1.90), (cx + 0.09, cy + 0.17, 1.93), (cx + 0.17, cy + 0.20, 1.84)],
                [1.0, 0.72, 0.42, 0.16], 0.095, capm, 'cap_tail')
    if hat == 'bobble':
        bpy.data.objects.remove(tail); pom = sphere((cx, cy, 1.86), 0.085, cuffm, name='pompom'); fuzz(pom, 5000, 0.016)
        for sx in (1, -1): sphere((cx + 0.15 * sx, cy + 0.01, 1.62), 1.0, capm, scale=(0.03, 0.06, 0.08), name='cap_brim')
    else:
        pom = sphere((cx + 0.18, cy + 0.20, 1.81), 0.045, cuffm, name='pompom'); fuzz(pom, 3000, 0.012)
    villager_body()

def conductor_cap(cx, cy):
    """Navy kepi with a gold braid band, red piping, a glossy black peak and a gold star badge; his elf ears stay free."""
    nv = new_mat('cond_navy', (0.035, 0.05, 0.16), rough=0.55, sheen=0.5); knit(nv, 700, 0.25, 0.25)
    gold = new_mat('cond_gold', (1.0, 0.66, 0.22), rough=0.22, metal=1.0)
    red = new_mat('cond_red', (0.5, 0.02, 0.03), rough=0.45)
    lathe([(0.162, 1.662), (0.166, 1.70), (0.172, 1.76), (0.184, 1.815), (0.18, 1.828), (0.12, 1.832), (0.0, 1.834)], nv, (cx, cy), 'cap')
    torus((cx, cy, 1.69), 0.166, 0.009, gold, name='cap_brim')
    torus((cx, cy, 1.722), 0.169, 0.005, gold, name='cap_brim')
    torus((cx, cy, 1.824), 0.182, 0.007, red, name='cap_brim')
    pk = sphere((cx, cy - 0.185, 1.672), 1.0, new_mat('peak_black', (0.012, 0.012, 0.014), rough=0.1), scale=(0.14, 0.105, 0.012), name='cap_tail')
    pk.rotation_euler = (D(-16), 0, 0)
    st = [(cx + (0.03 if i % 2 == 0 else 0.013) * math.cos(D(90 + i * 36)), 1.775 + (0.03 if i % 2 == 0 else 0.013) * math.sin(D(90 + i * 36))) for i in range(10)]
    me = bpy.data.meshes.new('badge'); bm = bmesh.new(); vs = [bm.verts.new((x, cy - 0.178, z)) for x, z in st]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0.012, 0))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cap_tail', me); link_new(o); o.data.materials.append(gold)
    torus((cx, cy - 0.176, 1.775), 0.036, 0.004, gold, name='cap_brim', rot=(D(90), 0, 0))


def villager_hat(hat, cx, cy, capm, cuffm):
    if hat == 'toque':                                    # baker: tall puffed white toque
        w = new_mat('toque_white', (0.95, 0.94, 0.9), rough=0.7, sheen=0.6)
        lathe([(0.16, 1.66), (0.165, 1.72), (0.17, 1.82), (0.2, 1.9), (0.21, 1.96), (0.17, 2.01), (0.0, 2.03)], w, (cx, cy), 'cap')
        torus((cx, cy, 1.68), 0.162, 0.02, w, name='cap_brim')
    elif hat == 'flatcap':                                # grandpa: tweed flat cap with a short brim
        tw = new_mat('tweed', V.get('hatcol', (0.25, 0.2, 0.14)), rough=0.9, sheen=0.5); knit(tw, 500, 0.6, 0.4)
        lathe([(0.168, 1.67), (0.17, 1.71), (0.15, 1.76), (0.09, 1.79), (0.0, 1.8)], tw, (cx, cy + 0.01), 'cap')
        sphere((cx, cy - 0.15, 1.69), 1.0, tw, scale=(0.14, 0.09, 0.018), name='cap_brim')
    elif hat == 'peaked':                                 # postman: peaked cap with a gold band
        nv = new_mat('post_navy', V.get('hatcol', (0.04, 0.06, 0.2)), rough=0.6, sheen=0.3)
        lathe([(0.163, 1.67), (0.165, 1.75), (0.18, 1.8), (0.17, 1.82), (0.0, 1.83)], nv, (cx, cy), 'cap')
        torus((cx, cy, 1.69), 0.165, 0.012, new_mat('pip_brass', (0.82, 0.58, 0.26), rough=0.25, metal=1.0), name='cap_brim')
        sphere((cx, cy - 0.17, 1.675), 1.0, new_mat('peak_black', (0.02, 0.02, 0.02), rough=0.25), scale=(0.12, 0.08, 0.012), name='cap_tail')
    elif hat == 'earmuffs':                               # singer: fluffy earmuffs, hair free
        band = new_mat('muff_band', (0.15, 0.15, 0.17), rough=0.4, metal=0.5)
        torus((cx, cy + 0.02, 1.63), 0.19, 0.011, band, name='cap', rot=(D(90), 0, 0))
        for sx in (1, -1):
            m = sphere((cx + 0.16 * sx, cy + 0.01, 1.6), 0.06, cuffm, name='pompom'); fuzz(m, 3000, 0.014)
    elif hat == 'headscarf':                              # granny: knitted headscarf tied under the chin
        lathe([(0.0, 1.85), (0.1, 1.83), (0.165, 1.76), (0.185, 1.66), (0.17, 1.56), (0.12, 1.47)], capm, (cx, cy + 0.03), 'cap')
        sphere((cx, cy - 0.12, 1.43), 0.035, capm, name='cap_tail')
        sphere((cx, cy + 0.03, 1.72), 1.0, new_mat('bun_grey', V.get('hair', (0.8, 0.8, 0.82)), rough=0.6), scale=(0.0, 0.0, 0.0), name='cap_brim')

def villager_body():
    jm = bpy.data.materials.get('pip_jumper')
    if V.get('scarf', True): make_scarf()
    if V.get('belly') and not V.get('coat'):              # round tummy under the jumper
        sphere((0, -0.03, 1.06), 1.0, jm, scale=(0.19 * V['belly'], 0.17 * V['belly'], 0.2), name='scarf_belly')
    if V.get('coat'):                                     # long coat / skirt falling from the chest to the knees
        cm = new_mat('coat', V['coat'], rough=0.8, sheen=0.6); knit(cm, 600, 0.3, 0.3)
        b = V.get('belly', 1.0)
        lathe([(0.06, 1.47), (0.12, 1.44), (0.19, 1.37), (0.2, 1.25), (0.17 * b + 0.03, 1.08), (0.17 * b + 0.04, 0.95), (0.22, 0.75), (0.25, 0.55), (0.255, 0.5)], cm, (0, -0.01), 'scarf_coat')
        for sx in (1, -1): sphere((0.17 * sx, -0.01, 1.37), 0.06, cm, name='scarf_shoulder')
        sl = bpy.data.materials.get('pip_sleeve')          # the arms are the coat's own sleeves (same cloth), not jumper arms stuck on top
        for nm in ('pip_sleeve', 'pip_jumper'):            # jumper under the coat takes the coat cloth too (no coloured shoulder patch)
            sl = bpy.data.materials.get(nm)
            if sl: set_in(sl.node_tree.nodes['Principled BSDF'], 'Base Color', (*V['coat'], 1)); [sl.node_tree.links.remove(l) for l in list(sl.node_tree.links) if l.to_socket.name == 'Base Color']
        for z in (1.2, 1.05, 0.9): sphere((0, -0.175, z), 0.014, new_mat('pip_brass', (0.82, 0.58, 0.26), rough=0.25, metal=1.0), name='scarf_button')
    if V.get('moustache'):
        mm = new_mat('moustache', V.get('hair', (0.8, 0.8, 0.8)), rough=0.8, sheen=0.6)
        for sx in (1, -1):
            o = sphere((0.035 * sx, -0.215, 1.515), 1.0, mm, scale=(0.045, 0.02, 0.016), name='moustache'); o.rotation_euler = (0, D(-18 * sx), 0); fuzz(o, 1500, 0.006)


def make_scarf():
    """Striped knit scarf: a wrap around the neck and two ribbon tails blowing out sideways, fluttering (Wave modifier)."""
    scarfm = new_mat('pip_scarf', RED, rough=0.9, sheen=1.0)
    def stripes(nt, co):
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(co, sep.inputs[0])
        w = nt.nodes.new('ShaderNodeMath'); w.operation = 'ADD'; nt.links.new(sep.outputs['X'], w.inputs[0]); nt.links.new(sep.outputs['Z'], w.inputs[1])
        w2 = nt.nodes.new('ShaderNodeMath'); w2.operation = 'MULTIPLY'; nt.links.new(w.outputs[0], w2.inputs[0]); w2.inputs[1].default_value = 22.0
        f = nt.nodes.new('ShaderNodeMath'); f.operation = 'FRACT'; nt.links.new(w2.outputs[0], f.inputs[0])
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; nt.links.new(f.outputs[0], g.inputs[0]); g.inputs[1].default_value = 0.62
        return mix_rgb(nt, g.outputs[0], RED, CREAM)
    color_by(scarfm, stripes); knit_radial(scarfm, 60, 90, 0.5)
    wrap = torus((0, 0.01, 1.402), 0.074, 0.03, scarfm, name='scarf_wrap', rot=(D(-12), 0, 0)); wrap.scale = (1.08, 1.0, 1.2)
    fuzz(wrap, 2500, 0.004)
    dg = bpy.context.evaluated_depsgraph_get()
    for i, (pts, width) in enumerate((
        ([(0.05, -0.065, 1.385), (0.15, -0.05, 1.40), (0.29, 0.03, 1.45), (0.43, 0.10, 1.49), (0.55, 0.14, 1.50)], 0.05),
        ([(0.04, -0.06, 1.365), (0.13, -0.04, 1.35), (0.25, 0.04, 1.38), (0.36, 0.11, 1.40)], 0.042))):
        cu = bpy.data.curves.new(f'scarf_tail{i}', 'CURVE'); cu.dimensions = '3D'
        cu.extrude = width; cu.bevel_depth = 0.006; cu.bevel_resolution = 2; cu.resolution_u = 20
        sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
        for bp, p_ in zip(sp.bezier_points, pts):
            bp.co = p_; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.tilt = 0.0
        cob = bpy.data.objects.new(f'tmp_tail{i}', cu); link_new(cob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(cob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(cob)
        ob = bpy.data.objects.new(f'scarf_tail{i}', me); link_new(ob); fin(ob, scarfm, 1)
        wv = ob.modifiers.new('flutter', 'WAVE'); wv.use_normal = True; wv.height = 0.012; wv.width = 0.12
        wv.speed = 0.005; wv.narrowness = 1.2; wv.time_offset = -i * 6; wv.start_position_x = 0.05; wv.use_x = True; wv.use_y = False
        wv.falloff_radius = 0.0

def props_after_pose():
    """Wrist cuffs and the brass lantern, placed from the posed wrist bones."""
    brass = new_mat('pip_brass', (0.82, 0.58, 0.26), rough=0.25, metal=1.0)
    glass = new_mat('pip_glass', (1.0, 0.55, 0.2), rough=0.25, emit=(1.0, 0.47, 0.13), strength=16)
    cuffm = bpy.data.materials.get('pip_cap_cuff')
    for side in ('L', 'R'):
        h = bone_world('DEF-Wrist.' + side); t = bone_world('DEF-Wrist.' + side, False)
        d = (t - h).normalized()
        if cuffm:
            c = torus(h - d * 0.012, 0.042, 0.016, bpy.data.materials['pip_sleeve'], name='cuff_' + side)
            c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    h = bone_world('DEF-Wrist.L', False)
    L = h + Vector((0.015, -0.02, -0.17))
    tube([L + Vector((-0.035, 0, 0.09)), L + Vector((0, 0, 0.15)), L + Vector((0.035, 0, 0.09))], [1, 1, 1], 0.005, brass, 'handle')
    for z, r in ((0.075, 0.055), (-0.07, 0.05)):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.018, location=L + Vector((0, 0, z)), vertices=24); fin(bpy.context.object, brass, 0)
    bpy.ops.mesh.primitive_cone_add(radius1=0.05, radius2=0.012, depth=0.05, location=L + Vector((0, 0, 0.105)), vertices=24); fin(bpy.context.object, brass, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=L); g = bpy.context.object; g.scale = (0.07, 0.07, 0.13); fin(g, glass, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=L); f = bpy.context.object; f.scale = (0.078, 0.078, 0.135)
    w = f.modifiers.new('wire', 'WIREFRAME'); w.thickness = 0.06; fin(f, brass, 0)
    light('lantern', 'POINT', L, 55, (1.0, 0.55, 0.22), 0.02)

# ======================= SET: snowy platform at night =======================
def night_set():
    snow = new_mat('pip_snow', (0.42, 0.48, 0.62), rough=0.5, sss=0.25)
    nz = snow.node_tree.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 40.0); add_bump(snow, nz.outputs['Fac'], 0.3)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 5, 0)); g = bpy.context.object
    g.modifiers.new('sub', 'SUBSURF').levels = 3
    tex = bpy.data.textures.new('pip_snowdisp', 'CLOUDS'); tex.noise_scale = 0.8
    dm = g.modifiers.new('disp', 'DISPLACE'); dm.texture = tex; dm.strength = 0.04; dm.mid_level = 1.0
    g.data.materials.append(snow)
    warm = new_mat('pip_bokeh_w', (1, .6, .3), emit=(1.0, 0.55, 0.22), strength=30)
    cool = new_mat('pip_bokeh_c', (.6, .7, 1), emit=(0.55, 0.68, 1.0), strength=10)
    flake = new_mat('pip_flake', (.9, .93, 1), emit=(0.8, 0.86, 1.0), strength=0.7)
    for i in range(24):
        sphere((random.uniform(-6, 6), random.uniform(7, 12), random.uniform(0.4, 3.2)), random.uniform(0.05, 0.12),
               warm if random.random() < 0.75 else cool, seg=12, sub=0, name='bokeh')
    for i in range(220):
        sphere((random.uniform(-2.2, 2.2), random.uniform(-2.0, 4.0), random.uniform(0.05, 2.6)), random.uniform(0.004, 0.01),
               flake, seg=8, sub=0, name='flake')
    w = scene.world; nt = w.node_tree
    vol = nt.nodes.new('ShaderNodeVolumePrincipled'); set_in(vol, 'Density', 0.006); set_in(vol, 'Color', (0.75, 0.82, 1.0, 1))
    nt.links.new(vol.outputs['Volume'], nt.nodes['World Output'].inputs['Volume'])
    # station lamp post beside Pip, for scale and a warm practical light
    iron = new_mat('pip_iron', (0.03, 0.035, 0.04), rough=0.35, metal=0.8)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=2.7, location=(-0.85, 0.55, 1.1), vertices=24); bpy.context.object.scale.z = 0.82; fin(bpy.context.object, iron, 0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.12, location=(-0.85, 0.55, 0.06), vertices=24); fin(bpy.context.object, iron, 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.85, 0.55, 2.38)); lg = bpy.context.object; lg.scale = (0.2, 0.2, 0.3)
    fin(lg, bpy.data.materials['pip_glass'] if 'pip_glass' in bpy.data.materials else warm, 0)
    bpy.ops.mesh.primitive_cone_add(radius1=0.19, radius2=0.03, depth=0.16, location=(-0.85, 0.55, 2.61), vertices=24); fin(bpy.context.object, iron, 0)
    light('lamp', 'POINT', (-0.85, 0.55, 2.36), 220, (1.0, 0.62, 0.3), 0.08)
    light('moon', 'SPOT', (0, 3, 5), 110, (0.55, 0.68, 1.0), 0.3, (0, 0, 1.0)).data.spot_size = D(40)

# ======================= RENDER =======================
def setup_render():
    scene.render.engine = 'CYCLES'; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'METAL'; pr.get_devices()
        for d in pr.devices: d.use = True
        scene.cycles.device = 'GPU'
    except Exception as e:
        print('GPU fallback', e)
    try:
        scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    for ob in scene.objects:
        if ob.type == 'LIGHT' and not ob.name.startswith('pip_'):
            ob.hide_render = True

def light(name, kind, loc, energy, color, size=1.0, tgt=None):
    ld = bpy.data.lights.new('pip_' + name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA': ld.size = size
    else: ld.shadow_soft_size = size
    L = bpy.data.objects.new('pip_' + name, ld); scene.collection.objects.link(L); L.location = loc
    if tgt is not None:
        L.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return L

def basic_lights():
    face = bone_world('Head') + Vector((0, -0.05, 0.08))
    light('key', 'AREA', (-1.2, -1.8, 2.2), 70, (1.0, 0.7, 0.45), 1.0, face)
    light('rim', 'AREA', (1.5, 1.6, 2.4), 340, (0.5, 0.66, 1.0), 0.6, (0, 0, 1.2))
    light('rim2', 'AREA', (-1.6, 1.4, 2.0), 140, (0.5, 0.64, 1.0), 0.6, (0, 0, 1.2))
    light('fill', 'AREA', (0.2, -3.0, 1.4), 6, (1.0, 0.85, 0.7), 2.0, face)
    w = bpy.data.worlds.new('pip_night'); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.008, 0.015, 0.035, 1)

def render_views():
    cd = bpy.data.cameras.new('pip_cam'); cam = bpy.data.objects.new('pip_cam', cd)
    scene.collection.objects.link(cam); scene.camera = cam
    t = bpy.data.objects.new('pip_tgt', None); scene.collection.objects.link(t)
    c = cam.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    head = bone_world('Head')
    k = rig.scale.x
    face = head + Vector((0, -0.08, 0.1)) * k * HEAD_SCALE
    V3 = lambda x, y, z: Vector((x * k, y * k, z * k))
    cfg = {
        'front': (V3(0, -4.2, 1.0), V3(0, 0, 0.95), 50, None, (900, 1200)),
        'side':  (V3(4.2, -0.2, 1.0), V3(0, 0, 0.95), 50, None, (900, 1200)),
        'hero':  (Vector((0.55, -2.3, 1.42)), Vector((0, 0, 0.66)), 50, face, (1200, 1500)),
        'face':  (face + V3(0.22, -1.05, 0.04), face, 85, face, (1200, 1500)),
        'scene': (Vector((-0.6, -3.7, 1.35)), Vector((-0.35, 0, 1.2)), 30, face, (1920, 1080)),
    }
    for v in VIEWS:
        loc, look, lens, focus, res = cfg[v]
        cam.location = loc; t.location = look; cd.lens = lens
        cd.dof.use_dof = focus is not None
        if focus is not None:
            cd.dof.aperture_fstop = 2.4; cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length
        scene.render.resolution_x, scene.render.resolution_y = int(res[0] * RES_SCALE), int(res[1] * RES_SCALE)
        scene.render.filepath = os.path.join(OUT, f'pip_{v}.png')
        bpy.ops.render.render(write_still=True)
        print('RENDERED', scene.render.filepath)


# ======================= ANIMATION (sprite loops for the TV) =======================
ANIM = os.environ.get('PIP_ANIM', '')
FRAMES = 48

def key(name, rot, f):
    pb = P[name]; pb.rotation_mode = 'XYZ'; pb.rotation_euler = Euler([D(a) for a in rot], 'XYZ')
    pb.keyframe_insert('rotation_euler', frame=f)

def ease(x):
    return x * x * (3 - 2 * x)

ANIM_FRAMES = {'sing': 48, 'skid': 18, 'ask': 48, 'walk': 28, 'idle': 48, 'wave': 48, 'run': 24, 'sit': 24, 'sitloop': 48, 'present': 48, 'doze': 48, 'snowball': 48, 'ticket': 48}

def lerp(a, b, k):
    return a + (b - a) * k

def seg(f, f0, f1):
    """0..1 eased progress of frame f between f0 and f1."""
    return ease(max(0.0, min(1.0, (f - f0) / float(max(1, f1 - f0)))))

def frame_pose(kind, f, n, sit_drop):
    """Return ({bone: (x, y, z) degrees}, {bone: (x, y, z) location}) for one frame."""
    if kind == 'ticket': kind = 'present'                 # ticket master: the approved present move, holding out the golden ticket
    t = (f - 1) / float(n); w = 2 * math.pi * t
    b = dict(POSE)
    R = {k: list(v) for k, v in b.items()}
    for k in ('FK-Thigh.L', 'FK-Thigh.R', 'FK-Knee.L', 'FK-Knee.R'):
        R[k] = [0.0, 0.0, 0.0]
    L = {'TORSO-Spine': [0.0, 0.0, 0.0]}
    def add(bone, x=0, y=0, z=0):
        r = R.setdefault(bone, [0.0, 0.0, 0.0]); r[0] += x; r[1] += y; r[2] += z
    def STRAIGHT_ARMS():
        add('FK-UpperArm.L', 0, 0, -9); add('FK-UpperArm.R', 0, 0, 9); add('FK-Forearm.L', 18); add('FK-Forearm.R', 25)
    def breathe(amount=1.4, nod=1.6):
        add('FK-Chest', amount * math.sin(w)); add('Head', nod * math.sin(w + 0.7), 0, 1.2 * math.sin(w))
    if kind == 'sing':                                    # caroller: sways to the beat, head nods, mouth sings, book held up / hands clasped
        breathe(1.0, 1.4)
        add('FK-Chest', 2 * math.sin(2 * w), 3 * math.sin(2 * w), 7 * math.sin(w)); add('Head', 7 * math.sin(2 * w + 0.6), 4 * math.sin(w), 9 * math.sin(w + 0.4))
        L['TORSO-Spine'][1] = 0.012 * abs(math.sin(2 * w))                  # little bounce on every beat
        if V: STRAIGHT_ARMS()                                                # arms hang straight and relaxed at the sides (user: physics)
        add('FK-UpperArm.L', 0, 0, 2 * math.sin(2 * w)); add('FK-UpperArm.R', 0, 0, -2 * math.sin(2 * w))
    elif kind == 'idle':
        if V: STRAIGHT_ARMS()
        breathe(); add('FK-UpperArm.L', 0, 0, 1.2 * math.sin(w + 1)); add('FK-UpperArm.R', 0, 0, -1.2 * math.sin(w + 2))
        add('Head', 0, 0, 6 * math.sin(w)); add('Head', 0, 5 * math.sin(w), 0)     # curious elf head tilt
    elif kind == 'wave':
        breathe()
        up = seg(f, 1, 10) * (1 - seg(f, 38, 48)); osc = 14 * math.sin(2 * math.pi * 2 * (f - 10) / 28.0) if 10 < f < 38 else 0
        add('FK-UpperArm.R', 0, 0, (-38 - b['FK-UpperArm.R'][2]) * up + osc * 0.6)
        add('FK-Forearm.R', (-35 - b['FK-Forearm.R'][0]) * up, 0, osc)
    elif kind == 'walk':                                  # unhurried stroll: small stride, soft bob, relaxed arms
        s_ = math.sin(w)
        add('FK-Thigh.L', -22 * s_); add('FK-Thigh.R', 22 * s_)
        add('FK-Knee.L', 6 + 28 * max(0.0, math.sin(w - 1.2)))
        add('FK-Knee.R', 6 + 28 * max(0.0, math.sin(w + math.pi - 1.2)))
        holds = bool(V.get('prop'))                       # the hand holding a cane/tray/book stays steady, carried in front
        add('FK-UpperArm.L', -10 * s_, 0, -10); add('FK-Forearm.L', 16)                # arms hang straight close to the body, gentle swing
        if holds: add('FK-UpperArm.R', 10, 0, 10); add('FK-Forearm.R', -6)
        else: add('FK-UpperArm.R', 10 * s_, 0, 10); add('FK-Forearm.R', 22)
        add('Head', 1.5 * math.sin(2 * w), 0, 2 * math.sin(w))
        L['TORSO-Spine'][1] = -0.012 * abs(math.cos(w))
    elif kind == 'run':
        s_ = math.sin(w)
        add('FK-Thigh.L', -38 * s_); add('FK-Thigh.R', 38 * s_)
        add('FK-Knee.L', 20 + 45 * (0.5 - 0.5 * math.cos(w - 1.3)))
        add('FK-Knee.R', 20 + 45 * (0.5 - 0.5 * math.cos(w + math.pi - 1.3)))
        add('FK-UpperArm.R', 32 * s_); add('FK-UpperArm.L', -18 * s_)
        add('FK-Forearm.R', -45); add('FK-Forearm.L', -25)
        add('FK-Chest', 6); add('Head', -4 + 2 * math.sin(2 * w))
        L['TORSO-Spine'][1] = -0.035 * abs(math.cos(w))
    elif kind in ('sit', 'sitloop'):
        k = 1.0 if kind == 'sitloop' else seg(f, 4, 20)
        hop = 0.0 if kind == 'sitloop' else 0.06 * math.sin(math.pi * min(1.0, f / 10.0))
        L['TORSO-Spine'][1] = lerp(0, sit_drop, k) + hop
        swing = 16 * math.sin(w) if kind == 'sitloop' else 0
        # sitting on a snowy step, legs hanging over the front edge
        add('FK-Thigh.L', -86 * k); add('FK-Thigh.R', -86 * k)
        add('FK-Knee.L', 86 * k + swing); add('FK-Knee.R', 86 * k - swing)
        add('FK-UpperArm.L', 22 * k); add('FK-Forearm.L', -20 * k)
        add('FK-UpperArm.R', 28 * k, 0, -10 * k); add('FK-Forearm.R', -28 * k)
        if kind == 'sitloop':
            breathe(1.0, 2.5)
    elif kind == 'skid':                                  # arrives at speed: plants the front foot, leans back, arms fling out, settles
        k = 1 - seg(f, 4, 18); hit = seg(f, 1, 4)
        add('FK-Chest', -20 * hit * k); add('Head', 8 * hit * k)
        add('FK-Thigh.L', -48 * hit * k); add('FK-Knee.L', 8 * hit * k)
        add('FK-Thigh.R', 30 * hit * k); add('FK-Knee.R', 55 * hit * k)
        add('FK-UpperArm.L', -40 * hit * k, 0, 35 * hit * k); add('FK-UpperArm.R', -40 * hit * k, 0, -35 * hit * k)
        add('FK-Forearm.L', -20 * hit * k); add('FK-Forearm.R', -20 * hit * k)
        L['TORSO-Spine'][1] = -0.06 * hit * k + 0.015 * math.sin(math.pi * seg(f, 12, 18))
    elif kind == 'ask':                                   # turns to camera: head tilt, hand to chin, one brow up
        up = seg(f, 1, 10) * (1 - seg(f, 40, 48))
        breathe(1.0, 1.0)
        add('Head', 3 * up, 12 * up, 6 * up * math.sin(w))
        add('FK-UpperArm.R', 58 * up, 0, -22 * up); add('FK-Forearm.R', -118 * up)
        add('FK-UpperArm.L', 10 * up, 0, 6 * up); add('FK-Forearm.L', -30 * up)
        add('FK-Chest', 3 * up, 0, -4 * up)
    elif kind == 'present':
        breathe()
        L['TORSO-Spine'][1] = 0.05 * math.sin(math.pi * min(1.0, f / 9.0)) if f <= 9 else 0.0   # hop of joy
        back = seg(f, 1, 12) * (1 - seg(f, 12, 24)); fwd = seg(f, 14, 26)
        add('FK-UpperArm.R', -45 * back + 80 * fwd, 0, -12 * fwd)
        add('FK-Forearm.R', -55 * back + (-25 - b['FK-Forearm.R'][0]) * fwd)
        add('FK-Chest', 0, 0, 12 * back - 4 * fwd)
        add('Head', -3 * fwd, 0, 4 * fwd)
        if f > 26:
            add('FK-UpperArm.R', 3 * math.sin(2 * math.pi * (f - 26) / 22.0))
    elif kind == 'doze':
        L['TORSO-Spine'][1] = sit_drop
        add('FK-Thigh.L', -86); add('FK-Thigh.R', -86); add('FK-Knee.L', 86); add('FK-Knee.R', 86)
        add('FK-UpperArm.L', 22); add('FK-Forearm.L', -20); add('FK-UpperArm.R', 28, 0, -10); add('FK-Forearm.R', -28)
        add('FK-Chest', 6 + 3.0 * math.sin(w)); add('Head', -22 + 5 * math.sin(w - 0.6), 0, 8)
    elif kind == 'snowball':
        breathe()
        wind = seg(f, 1, 16) * (1 - seg(f, 16, 22)); throw = seg(f, 16, 22) * (1 - seg(f, 30, 46))
        add('FK-UpperArm.R', -55 * wind + 85 * throw, 0, (-20 - b['FK-UpperArm.R'][2]) * wind * 0.8)
        add('FK-Forearm.R', -95 * wind + (-10 - b['FK-Forearm.R'][0]) * throw)
        add('FK-Chest', 0, 0, 14 * wind - 12 * throw)
        add('FK-Thigh.L', -12 * throw); add('FK-Knee.L', 10 * throw)
    return R, L

def gift_box(sc, n):
    red = new_mat('pip_gift', (0.5, 0.03, 0.03), rough=0.35, sheen=0.3)
    gold = new_mat('pip_ribbon', (0.85, 0.6, 0.15), rough=0.25, metal=0.6)
    hw = bone_world('DEF-Wrist.R', False)
    c = hw + Vector((0, -0.07, 0.02)) * rig.scale.x
    parts = []
    bpy.ops.mesh.primitive_cube_add(size=0.13 * rig.scale.x, location=c); parts.append(fin(bpy.context.object, red, 0))
    for sx, sy in ((0.135, 0.02), (0.02, 0.135)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object
        o.scale = (sx * rig.scale.x, sy * rig.scale.x, 0.134 * rig.scale.x); parts.append(fin(o, gold, 0))
    for sx in (-1, 1):
        parts.append(torus(c + Vector((0.02 * sx, 0, 0.075)) * 1.0, 0.022 * rig.scale.x, 0.008 * rig.scale.x, gold, rot=(0, D(90), D(30 * sx)), name='bow'))
    return parts

def ticket_props():
    """The golden ticket, held up where the gift would be."""
    k = rig.scale.x; gold = new_mat('tk_gold', (1.0, 0.6, 0.18), rough=0.28, metal=1.0); ink = new_mat('tk_ink', (0.25, 0.1, 0.02), rough=0.5)
    c = bone_world('DEF-Wrist.R', False) + Vector((0, -0.02, -0.06)) * k
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); t = bpy.context.object; t.scale = (0.11 * k, 0.24 * k, 0.005 * k); fin(t, gold, 0)          # lies flat at rest: faces the camera once the arm is held out
    bpy.ops.mesh.primitive_cube_add(size=1, location=c + Vector((0, -0.003, 0.0)) * k); b_ = bpy.context.object; b_.location = c + Vector((0, 0, -0.004)) * k; b_.scale = (0.025 * k, 0.12 * k, 0.002 * k); fin(b_, ink, 0)
    return [t, b_]

def snowballs():
    snowm = new_mat('pip_snowball', (0.85, 0.9, 1.0), rough=0.6, sss=0.4)
    hw = bone_world('DEF-Wrist.R', False)
    held = sphere(hw + Vector((0, -0.03, 0)), 0.045, snowm, name='snowball_held')
    fly = sphere(hw, 0.045, snowm, name='snowball_fly')
    return held, fly

def attach(objs, bone):
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
        bpy.context.view_layer.update(); o.matrix_world = mw

def vis(objs, f, on):
    for o in objs:
        o.hide_render = not on; o.keyframe_insert('hide_render', frame=f)


FACE_BONES = ('ACT-Lips_Corner.L', 'ACT-Lips_Corner.R', 'MSTR-Eyebrow.L', 'MSTR-Eyebrow.R', 'MSTR-Eyelid_Upper.L', 'MSTR-Eyelid_Upper.R')

def face_curve(kind, f, n):
    """Per-frame expression: {bone: (dx, dy, dz) armature-space offset}, jaw_open_degrees."""
    t = (f - 1) / float(n); w = 2 * math.pi * t
    smile, brow, lid, jaw, smirk = 0.006, 0.0, 0.0, 0.0, 0.0
    if kind in ('present', 'ticket'):
        ex = seg(f, 8, 18) * (1 - 0.6 * seg(f, 32, 44))       # excitement peaks as the gift comes out
        smile = 0.006 + 0.017 * ex; brow = 0.013 * ex; lid = 0.005 * ex; jaw = 15 * ex * (0.7 + 0.3 * math.sin(f * 0.9))
    elif kind == 'wave':
        hp = seg(f, 1, 8) * (1 - seg(f, 40, 48)); smile = 0.006 + 0.01 * hp; brow = 0.008 * hp; jaw = 4 * hp
    elif kind == 'snowball':
        wind = seg(f, 1, 14) * (1 - seg(f, 18, 22)); laugh = seg(f, 20, 26) * (1 - seg(f, 36, 46))
        smirk = 0.014 * wind; smile = 0.006 + 0.012 * laugh; brow = 0.01 * laugh - 0.004 * wind
        jaw = 13 * laugh * (0.6 + 0.4 * abs(math.sin(f * 1.3)))
    elif kind == 'skid':
        ex = seg(f, 1, 4) * (1 - 0.7 * seg(f, 10, 18)); brow = 0.014 * ex; lid = 0.006 * ex; jaw = 14 * ex; smile = 0.004 + 0.008 * seg(f, 12, 18)
    elif kind == 'ask':
        up = seg(f, 1, 10) * (1 - seg(f, 40, 48)); smile = 0.007 + 0.004 * up; brow = 0.004 * up; smirk = 0.02 * up; jaw = 3 * up
    elif kind in ('sitloop', 'idle'):
        smile = 0.007 + 0.002 * math.sin(w)
    elif kind == 'sing':                                  # happy singing: four sung syllables per loop, brows lifted
        smile = 0.012 + 0.003 * math.sin(w); brow = 0.007; jaw = 3 + 11 * max(0.0, math.sin(4 * w))
    d = {
        'ACT-Lips_Corner.L': (smile * 0.5, -smile * 0.3, smile + smirk * 0.2),
        'ACT-Lips_Corner.R': (-smile * 0.5, -smile * 0.3, smile + smirk),
        'MSTR-Eyebrow.L': (0, 0, brow - smirk * 0.3),
        'MSTR-Eyebrow.R': (0, 0, brow + smirk * 0.4),
        'MSTR-Eyelid_Upper.L': (0, 0, lid), 'MSTR-Eyelid_Upper.R': (0, 0, lid),
    }
    return d, jaw

def face_keys(kind, n):
    """Convert armature-space offsets to each bone's local location (linear map measured once) and keyframe them."""
    bpy.context.view_layer.update()
    lin = {}
    for bn in FACE_BONES:
        if bn not in P: continue
        pb = P[bn]; base_m = pb.matrix.copy(); loc0 = pb.location.copy(); cols = []
        for ax in range(3):
            m = base_m.copy(); dv = Vector((0, 0, 0)); dv[ax] = 0.01; m.translation += dv; pb.matrix = m
            bpy.context.view_layer.update(); cols.append((pb.location - loc0) / 0.01)
            pb.location = loc0; bpy.context.view_layer.update()
        lin[bn] = (loc0, cols)
    jaw = P.get('Jaw')
    jaw0 = tuple(jaw.rotation_euler) if jaw else None
    for f in range(1, n + 1):
        d, jdeg = face_curve(kind, f, n)
        for bn, (loc0, cols) in lin.items():
            dx, dy, dz = d.get(bn, (0, 0, 0))
            P[bn].location = loc0 + cols[0] * dx + cols[1] * dy + cols[2] * dz
            P[bn].keyframe_insert('location', frame=f)
        if jaw:
            jaw.rotation_mode = 'XYZ'; jaw.rotation_euler = Euler((jaw0[0] + D(jdeg), jaw0[1], jaw0[2]), 'XYZ')
            jaw.keyframe_insert('rotation_euler', frame=f)

def animate(kind):
    if os.environ.get('MIXAMO') == '1':
        import sys; sys.path.insert(0, 'tools/blender'); global mr; import mixamo_retarget as mr
    n = ANIM_FRAMES[kind]
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = n; sc.render.fps = 24
    hips = bone_world('Hips') if 'Hips' in P else bone_world('TORSO-Spine')
    ground = rig.location.z
    seat_z = ground + 0.5 * (hips.z - ground) + 0.02
    sit_drop = -(hips.z - seat_z) / rig.scale.x
    if kind in ('run', 'walk', 'skid') or (V and kind == 'snowball'):
        rig.rotation_euler.z = D(70 if (V and kind == 'snowball') else 45 if (V and kind == "walk") else 90)     # villagers walk in 3/4 view; snowball kids throw sideways     # villagers walk in 3/4 view, turned a little toward us
    if kind in ('sit', 'sitloop', 'doze'):
        gb = new_mat('pip_step', (0.3, 0.13, 0.05), rough=0.7)
        nz = gb.node_tree.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 120.0); add_bump(gb, nz.outputs['Fac'], 0.3)
        sn = new_mat('pip_step_snow', (0.92, 0.95, 1.0), rough=0.6, sss=0.4)
        h = seat_z - ground - 0.03
        bpy.ops.mesh.primitive_cube_add(size=1, location=(hips.x, hips.y + 0.1, ground + h / 2)); st = bpy.context.object
        st.scale = (0.62, 0.42, h); bv = st.modifiers.new('bv', 'BEVEL'); bv.width = 0.03; bv.segments = 3; fin(st, gb, 0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(hips.x, hips.y + 0.1, ground + h + 0.01)); cap = bpy.context.object
        cap.scale = (0.36, 0.24, 0.05); fin(cap, sn, 1)
        for dx in (-0.25, 0.0, 0.25):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(hips.x + dx, hips.y - 0.1, ground + h)); fin(bpy.context.object, sn, 1)
    extra = []
    if kind == 'present':
        extra = gift_box(sc, n); attach(extra, 'DEF-Wrist.R')
    if kind == 'snowball':
        held, fly = snowballs(); attach([held], 'DEF-Wrist.R')
    if kind == 'ticket':
        extra = ticket_props(); attach(extra, 'DEF-Wrist.R')
    bones = set()
    frames = {}
    for f in range(1, n + 1):
        R, L = frame_pose(kind, f, n, sit_drop); frames[f] = (R, L); bones |= set(R)
    if os.environ.get('MIXAMO') == '1':                   # motion capture for the 7 approved moves (old keyed motion stays as the fallback)
        if kind in mr.CLIPS:
            bpy.context.view_layer.update()
            frames = mr.frames(kind, n, rig, P, V, POSE, frame_pose, sit_drop)
            for f in frames: bones |= set(frames[f][0])
    for f in range(1, n + 1):
        R, L = frames[f]
        for bn in bones:
            if bn in P:
                key(bn, R.get(bn, POSE.get(bn, (0, 0, 0))), f)
        for bn, loc in L.items():
            P[bn].location = loc; P[bn].keyframe_insert('location', frame=f)
    if os.environ.get('MIXAMO') == '1' and kind in mr.CLIPS: mr.ground_fix(kind, n, P, sc, bpy); mr.keep_props(rig, P, sc, bpy)
    if kind in ('present', 'wave', 'snowball', 'sitloop', 'idle', 'skid', 'ask', 'sing', 'ticket'):
        face_keys(kind, n)
    if kind in ('present', 'ticket'):
        vis(extra, 1, False); vis(extra, 13, True)
    if kind == 'snowball':
        vis([held], 1, True); vis([held], 21, False)
        vis([fly], 1, False)
        if not V: vis([fly], 21, True); vis([fly], 31, False)          # villager kids: the flying ball is composited in 2D toward the other kid
        sc.frame_set(21); bpy.context.view_layer.update()
        start = bone_world('DEF-Wrist.R', False)
        fly.parent = None
        for f, k in ((21, 0.0), (31, 1.0)):
            fly.location = start.lerp(Vector((0.5, -2.7, 0.98)), k); fly.scale = (1 + 2.5 * k,) * 3
            fly.keyframe_insert('location', frame=f); fly.keyframe_insert('scale', frame=f)
    if kind == 'doze':
        for side in ('L', 'R'):
            nm = f'MSTR-Eyelid_Upper.{side}'
            if nm in P:
                pb = P[nm]; m = pb.matrix.copy(); m.translation += Vector((0, 0, -0.012)) * rig.scale.x; pb.matrix = m
                bpy.context.view_layer.update()
                for f in (1, n): pb.keyframe_insert('location', frame=f)
    sc.frame_set(1)

def render_anim(kind):
    out = os.path.join(OUT, kind); os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    # shadow catcher so Pip casts a soft shadow onto whatever tile he stands on
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, rig.location.z + 0.002)); sh = bpy.context.object; sh.is_shadow_catcher = True
    cd = bpy.data.cameras.new('pip_sprite_cam'); cam = bpy.data.objects.new('pip_sprite_cam', cd); link_new(cam); sc.camera = cam
    cam.location = (0.55, -3.3, 1.05); cd.lens = 62
    tgt = Vector((0.08, 0, 0.74))
    if os.environ.get('PIP_FACECAM'):
        hz = bone_world('Head').z + 0.08; cam.location = (0.12, -1.1, hz + 0.02); cd.lens = 85; tgt = Vector((0, 0, hz))
    ICON = os.environ.get('PIP_ICON')
    if ICON:                                                # app-icon portrait: head and waving hand, cinematic rim light
        hz = bone_world('Head').z
        cam.location = (0.3, -1.9, hz + 0.06); cd.lens = 100; tgt = Vector((-0.14, 0, hz + 0.08))
        cd.dof.use_dof = True; cd.dof.focus_distance = 1.9; cd.dof.aperture_fstop = 2.8
        for nm, loc, e, col, s in (('icon_rim', (-1.2, 1.4, hz + 0.6), 45, (1.0, 0.72, 0.38), 0.8),
                                   ('icon_rim2', (1.3, 1.2, hz + 0.3), 30, (0.55, 0.7, 1.0), 0.8),
                                   ('icon_key', (-0.9, -1.5, hz + 0.5), 22, (1.0, 0.72, 0.48), 1.2)):
            ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = e; ld.color = col; ld.size = s
            lo = bpy.data.objects.new(nm, ld); link_new(lo); lo.location = loc
            lo.rotation_euler = (Vector((0, 0, hz)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.rotation_euler = (tgt - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = int(600 * RES_SCALE), int(900 * RES_SCALE)
    if ICON: sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.frame_step = int(os.environ.get('PIP_STEP', '1'))
    sc.render.filepath = os.path.join(out, 'f_')
    if os.environ.get('PIP_DEBUG'):
        exec(open('/tmp/dbg.py').read()); return
    bpy.ops.render.render(animation=True)
    print('RENDERED ANIM', out)


def probe():
    """Render small front+side images for test poses given in PIP_PROBE (JSON list)."""
    import json
    tests = json.loads(os.environ['PIP_PROBE'])
    out = os.path.join(OUT, 'probe'); os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene; sc.cycles.samples = 4; sc.render.resolution_x, sc.render.resolution_y = 240, 360
    cd = bpy.data.cameras.new('probe_cam'); cam = bpy.data.objects.new('probe_cam', cd); link_new(cam); sc.camera = cam; cd.lens = 40
    base = {n: tuple(P[n].rotation_euler) for n in P.keys()}
    for t in tests:
        for n, r in base.items():
            P[n].rotation_euler = r
        for n in ('TORSO-Spine',):
            P[n].location = (0, 0, 0)
        for n, r in t.get('rot', {}).items():
            pb = P[n]; pb.rotation_mode = 'XYZ'
            pb.rotation_euler = Euler([a + D(b) for a, b in zip(base[n], r)], 'XYZ')
        for n, l in t.get('loc', {}).items():
            P[n].location = l
        bpy.context.view_layer.update()
        for v, loc in (('front', (0, -3.4, 0.8)), ('side', (3.4, 0, 0.8))):
            cam.location = loc; cam.rotation_euler = (Vector((0, 0, 0.65)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(out, f"{t['name']}_{v}.png"); bpy.ops.render.render(write_still=True)
    print('PROBE DONE', out)


def villager_prop(kind):
    """Something in the right hand so each villager reads at a glance (parented to the wrist)."""
    w = bone_world('DEF-Wrist.R'); x, y, z = w.x, w.y - 0.02, w.z - 0.06
    brown = new_mat('prop_wood', (0.25, 0.13, 0.05), rough=0.6)
    if kind == 'cane':
        lathe([(0.012, 0.0), (0.012, z)], brown, (x, y), 'cuff_R_cane'); torus((x + 0.035, y, z + 0.01), 0.035, 0.012, brown, name='cuff_R_hook', rot=(D(90), 0, 0))
    elif kind == 'pie':
        lathe([(0.0, z - 0.02), (0.17, z - 0.02), (0.17, z - 0.01)], new_mat('tray_silver', (0.7, 0.7, 0.72), rough=0.2, metal=1.0), (x, y - 0.12), 'cuff_R_tray')
        lathe([(0.0, z + 0.05), (0.1, z + 0.045), (0.13, z + 0.02), (0.13, z - 0.01)], new_mat('pie_crust', (0.75, 0.45, 0.15), rough=0.6), (x, y - 0.12), 'cuff_R_pie')
    elif kind == 'book':
        o = sphere((x - 0.03, y - 0.08, z + 0.02), 1.0, new_mat('songbook', (0.5, 0.04, 0.05), rough=0.5), scale=(0.08, 0.02, 0.11), name='cuff_R_book', sub=0)
        o.rotation_euler = (D(-30), 0, D(20))
    elif kind == 'satchel':
        lathe([(0.0, 0.85), (0.13, 0.85), (0.14, 0.98), (0.13, 1.1), (0.0, 1.1)], new_mat('satchel', (0.35, 0.18, 0.07), rough=0.5), (0.2, -0.02), 'scarf_satchel').scale = (1, 0.4, 1)
        for l in range(3): sphere((0.2, -0.08, 1.12 - 0.05 * l), 1.0, new_mat('letter', (0.95, 0.92, 0.85), rough=0.6), scale=(0.08, 0.004, 0.05), name='scarf_letter', sub=0)
    elif kind == 'basket':
        lathe([(0.0, z - 0.2), (0.1, z - 0.2), (0.13, z - 0.1), (0.12, z - 0.09)], new_mat('wicker', (0.55, 0.36, 0.15), rough=0.8), (x, y), 'cuff_R_basket')
        torus((x, y, z - 0.07), 0.11, 0.008, new_mat('wicker', (0.55, 0.36, 0.15)), name='cuff_R_handle', rot=(D(90), 0, 0))
        for k in range(3): sphere((x - 0.04 + 0.04 * k, y, z - 0.1), 0.035, new_mat('apple_red', (0.6, 0.03, 0.03), rough=0.3), name='cuff_R_apple')
    elif kind == 'candycane':
        cc = new_mat('cane_stripe', (0.9, 0.1, 0.1), rough=0.3, sheen=0.3)
        lathe([(0.016, z - 0.15), (0.016, z + 0.35)], cc, (x, y - 0.04), 'cuff_R_cane')
        torus((x + 0.05, y - 0.04, z + 0.35), 0.05, 0.016, cc, name='cuff_R_hook', rot=(D(90), 0, 0))

# ======================= MAIN =======================
setup_render()
basic_lights()
jm = None
if 'ears' in STAGES or 'face' in STAGES:
    face()
if 'skin' in STAGES:
    skin(); tone_other_skin()
if 'outfit' in STAGES:
    jm, _ = outfit()
    cap_and_collar(jm)
if 'pose' in STAGES:
    pose()
if 'face' in STAGES:
    smile()
if V.get('prop'):
    villager_prop(V['prop'])
if V and 'pose' in STAGES:                                 # knitted mittens + cuffs: soft, natural hands at every angle
    mt = new_mat('mitten', tuple(V.get('red', RED)), rough=0.9, sheen=1.0); knit(mt, 400, 0.4, 0.5)
    for side in ('L', 'R'):
        h_ = bone_world('DEF-Wrist.' + side); t_ = bone_world('DEF-Wrist.' + side, False); d_ = (t_ - h_).normalized()
        q_ = d_.to_track_quat('Z', 'Y').to_euler()
        m_ = sphere(h_ + d_ * 0.045, 1.0, mt, scale=(0.05, 0.044, 0.065), name='cuff_' + side + '_mitten'); m_.rotation_euler = q_
        c_ = torus(h_ - d_ * 0.01, 0.04, 0.016, bpy.data.materials.get('coat') or mt, name='cuff_' + side + '_cuff'); c_.rotation_euler = q_
if 'props' in STAGES and 'outfit' in STAGES and V.get('props', True):
    props_after_pose()
    curled_toes()
parent_and_scale()
if 'set' in STAGES:
    night_set()
report_arms()
if os.environ.get('PIP_PROBE'):
    probe()
elif ANIM:
    animate(ANIM)
    if os.environ.get('MIXAMO_DRY'):
        import mixamo_retarget as mr; mr.check(ANIM, ANIM_FRAMES[ANIM], rig, P, bpy.context.scene, bpy)
    else: render_anim(ANIM)
else:
    render_views()
