"""Aeris's North Pole Express ticket stand: a little snow-capped wooden booth sign on two posts, a red "TICKETS" plank,
a green felt board where the golden ticket is pinned (the TV draws the ticket there), and a warm lantern on a bracket.
build(loc, face) -> (objects, board_corners_world). Units: metres. Used by village_bg.py MODE 'stand'."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
D = math.radians


def _m(name, col, rough=0.5, metal=0.0, emit=None, strength=0.0, sss=0.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Sheen Weight'].default_value = sheen
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def _wood(name, col):
    m = _m(name, col, 0.7); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 8; wv.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (col[0] * 0.55, col[1] * 0.55, col[2] * 0.55, 1); ramp.color_ramp.elements[1].color = (*col, 1)
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def _link(o):
    bpy.context.scene.collection.objects.link(o) if o.name not in bpy.context.scene.collection.objects else None


def build(loc, face):
    """loc: ground point (x, y, z); face: a world point the sign should face (the camera)."""
    objs = []; sc = bpy.context.scene
    root = bpy.data.objects.new('stand_root', None); sc.collection.objects.link(root); root.location = loc
    d = Vector(face) - Vector(loc); root.rotation_euler = (0, 0, math.atan2(d.x, -d.y))    # local -Y faces the camera
    wood = _wood('stand_wood', (0.42, 0.22, 0.1)); green = _m('stand_green', (0.04, 0.16, 0.08), 0.55, sheen=0.3)
    felt = _m('stand_felt', (0.03, 0.09, 0.05), 0.95, sheen=1.0); gold = _m('stand_gold', (1.0, 0.66, 0.22), 0.25, 1.0)
    red = _m('stand_red', (0.55, 0.03, 0.03), 0.4); cream = _m('stand_cream', (1.0, 0.93, 0.78), 0.5)
    snow = _m('stand_snow', (0.93, 0.95, 1.0), 0.55, sss=0.5); iron = _m('stand_iron', (0.05, 0.05, 0.06), 0.4, 0.8)
    glass = _m('stand_lamp', (1.0, 0.8, 0.5), 0.1, emit=(1.0, 0.68, 0.32), strength=12.0)

    def box(c, s, m, bev=0.008, name='stand'):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = s
        if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 3
        o.data.materials.append(m); objs.append(o); return o
    def cyl(c, r, h, m, rot=(0, 0, 0), v=24, name='stand'):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, rotation=rot, vertices=v); o = bpy.context.object; o.name = name
        o.data.materials.append(m); bpy.ops.object.shade_smooth(); objs.append(o); return o
    def blob(c, s, m, name='stand_snow'):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=c, segments=24, ring_count=12); o = bpy.context.object; o.name = name; o.scale = s
        o.data.materials.append(m); bpy.ops.object.shade_smooth(); objs.append(o); return o

    W, BZ0, BZ1 = 0.62, 0.5, 0.92                          # board width, bottom, top
    for sx in (-1, 1):                                     # two square posts, sunk in a snow drift
        box((sx * (W / 2 + 0.03), 0, 0.6), (0.06, 0.06, 1.2), wood)
        blob((sx * (W / 2 + 0.03), 0, 0.02), (0.13, 0.11, 0.06), snow)
    box((0, 0, (BZ0 + BZ1) / 2), (W + 0.02, 0.05, BZ1 - BZ0 + 0.02), green, 0.012)          # board frame
    box((0, -0.028, (BZ0 + BZ1) / 2), (W - 0.08, 0.01, BZ1 - BZ0 - 0.07), felt, 0.002)      # felt where the ticket hangs
    for z in (BZ0 + 0.012, BZ1 - 0.012):                   # gold trim
        box((0, -0.03, z), (W - 0.02, 0.008, 0.012), gold, 0.002)
    for sx in (-1, 1):
        box((sx * (W / 2 - 0.01), -0.03, (BZ0 + BZ1) / 2), (0.012, 0.008, BZ1 - BZ0 - 0.02), gold, 0.002)
    box((0, 0, 1.02), (W + 0.1, 0.05, 0.13), red, 0.015, 'stand_plank')                      # TICKETS plank
    cu = bpy.data.curves.new('tix', 'FONT'); cu.body = 'TICKETS'; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 0.085; cu.extrude = 0.004
    try: cu.font = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Bodoni 72 Smallcaps Book.ttf')
    except Exception: pass
    cu.space_character = 1.15
    t = bpy.data.objects.new('stand_txt', cu); sc.collection.objects.link(t); t.location = (0, -0.03, 1.02); t.rotation_euler = (D(90), 0, 0)
    t.data.materials.append(cream); objs.append(t)
    for sx in (-1, 1): cyl((sx * (W / 2 + 0.02), -0.03, 1.02), 0.016, 0.01, gold, (D(90), 0, 0))        # brass rivets
    # little peaked roof with a thick cap of snow
    for sx in (-1, 1):
        r = box((sx * 0.2, 0, 1.17), (0.48, 0.16, 0.025), wood, 0.006, 'stand_roof'); r.rotation_euler = (0, D(sx * 24), 0)
    for sx in (-1, 1):                                     # one soft cap of snow on each slope, overhanging a little
        c = blob((sx * 0.2, 0, 1.215), (0.28, 0.12, 0.06), snow); c.rotation_euler = (0, D(sx * 24), 0)
    blob((0, 0, 1.3), (0.09, 0.12, 0.05), snow)
    blob((0, -0.06, 0.94), (0.3, 0.035, 0.022), snow)       # a line of snow on the board top
    # lantern on an iron bracket from the left post
    px_ = -(W / 2 + 0.03) + 0.2; lz = 0.1                  # lantern set down in the snow at the foot of the left post
    cyl((px_ - 0.2, -0.08, lz + 0.11), 0.004, 0.06, iron, v=8)
    cyl((px_ - 0.2, -0.08, lz + 0.065), 0.055, 0.018, iron)
    cyl((px_ - 0.2, -0.08, lz), 0.042, 0.11, glass)
    for a in range(4):
        aa = D(45 + 90 * a); cyl((px_ - 0.2 + 0.045 * math.cos(aa), -0.08 + 0.045 * math.sin(aa), lz), 0.005, 0.12, iron, v=8)
    cyl((px_ - 0.2, -0.08, lz - 0.065), 0.05, 0.02, iron)
    tor = bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.004, location=(px_ - 0.2, -0.08, lz + 0.15), rotation=(D(90), 0, 0)); objs.append(bpy.context.object); bpy.context.object.data.materials.append(iron)
    ld = bpy.data.lights.new('stand_lamp', 'POINT'); ld.energy = 14; ld.color = (1.0, 0.7, 0.38); ld.shadow_soft_size = 0.05
    lo = bpy.data.objects.new('stand_lamp', ld); sc.collection.objects.link(lo); lo.location = (px_ - 0.2, -0.16, lz + 0.05); objs.append(lo)
    for o in objs:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    hw, z0, z1 = (W - 0.08) / 2, BZ0 + 0.035, BZ1 - 0.035
    corners = [root.matrix_world @ Vector(c) for c in ((-hw, -0.034, z1), (hw, -0.034, z1), (hw, -0.034, z0), (-hw, -0.034, z0))]
    return root, objs, corners
