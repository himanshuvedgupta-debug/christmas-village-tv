"""Art-deco lobby card for the North Pole Picture House: a deep-coloured card, gold deco border with corner fans,
a gold-foil emblem for the film, the title in gold and a small line (the film's year only: no streaming-service names, availability differs by country). 2:3, transparent edges.
Blender -b --factory-startup --python tools/blender/lobby_card.py -- <out.png> "<Title>" "<line>" <emblem> <r,g,b>
emblems: train, house, sleigh, snowman, star, tree, gift, reindeer
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TITLE, LINE, EMB = os.path.abspath(a[0]), a[1], a[2], a[3]
COL = tuple(float(v) for v in a[4].split(',')) if len(a) > 4 else (0.05, 0.08, 0.2)
D = math.radians; sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
W, H = 2.0, 3.0
SERIF = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Bodoni 72 Smallcaps Book.ttf')
BOLD = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Georgia Bold.ttf')


def mat(name, col, rough=0.5, metal=0.0, emit=None, strength=0.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m
GOLD = mat('gold', (1.0, 0.6, 0.2), 0.32, 1.0); GOLD_D = mat('gold_d', (0.8, 0.45, 0.13), 0.38, 1.0)
CARD = mat('card', COL, 0.7, sheen=0.4)
nt = CARD.node_tree; bs = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord')
grad = nt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.42, 0.3, 1)
mp.inputs['Location'].default_value = (0, 0.25, 0)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], grad.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (COL[0] * 0.25, COL[1] * 0.25, COL[2] * 0.25, 1); rp.color_ramp.elements[1].color = (min(1, COL[0] * 1.25), min(1, COL[1] * 1.25), min(1, COL[2] * 1.25), 1)
nt.links.new(grad.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], bs.inputs['Base Color'])


def slab(pts, z, depth, m, bev=0.004):
    me = bpy.data.meshes.new('s'); bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for x, y in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, depth))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('s', me); sc.collection.objects.link(o); o.data.materials.append(m)
    if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
    return o


def frame_band(w, h, t, z, m, depth=0.02):
    o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    i = [(-w / 2 + t, -h / 2 + t), (w / 2 - t, -h / 2 + t), (w / 2 - t, h / 2 - t), (-w / 2 + t, h / 2 - t)]
    for k in range(4):
        slab([o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]], z, depth, m)


def text(body, font, size, loc, m, spacing=1.0, extrude=0.01):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = spacing
    o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); o.location = loc; o.data.materials.append(m)
    bpy.context.view_layer.update()
    if o.dimensions.x > W - 0.4: s = (W - 0.4) / o.dimensions.x; o.scale = (s, s, 1)
    return o


def cyl(c, r, h, m, rot=(0, 0, 0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, rotation=rot, vertices=v); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def bx(c, s, m, bev=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s
    if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 3
    o.data.materials.append(m); return o


def star(cx, cy, r, z, m, depth=0.03):
    return slab([(cx + (r if i % 2 == 0 else r * 0.42) * math.cos(D(90 + i * 36)), cy + (r if i % 2 == 0 else r * 0.42) * math.sin(D(90 + i * 36))) for i in range(10)], z, depth, m, 0.006)


# card and deco border
bx((0, 0, -0.02), (W, H, 0.04), CARD, 0.02)
frame_band(W - 0.08, H - 0.08, 0.035, 0.0, GOLD)
frame_band(W - 0.2, H - 0.2, 0.012, 0.0, GOLD_D, 0.01)
for sx in (-1, 1):
    for sy in (-1, 1):                                                       # corner fans
        cx, cy = sx * (W / 2 - 0.1), sy * (H / 2 - 0.1)
        for k in range(5):
            a0 = D(180 + 90 * ((sx < 0) == (sy < 0)) + 0) if False else 0
            ang0 = math.atan2(-sy, -sx)
            aa = ang0 + D(-36 + k * 18)
            slab([(cx, cy), (cx + 0.32 * math.cos(aa - 0.06), cy + 0.32 * math.sin(aa - 0.06)), (cx + 0.32 * math.cos(aa + 0.06), cy + 0.32 * math.sin(aa + 0.06))], 0.0, 0.015, GOLD, 0.003)
# sunburst behind the emblem
EY = 0.35
for k in range(24):
    aa = D(k * 15); r0, r1 = 0.55, 0.8 + 0.1 * (k % 2)
    slab([(r0 * math.cos(aa - 0.03), EY + r0 * math.sin(aa - 0.03)), (r1 * math.cos(aa), EY + r1 * math.sin(aa)), (r0 * math.cos(aa + 0.03), EY + r0 * math.sin(aa + 0.03))], 0.0, 0.008, GOLD_D, 0.002)
bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.012, location=(0, EY, 0.01)); bpy.context.object.data.materials.append(GOLD)


def emblem(kind):
    z = 0.02
    if kind == 'train':                                                       # steam locomotive, side on
        cyl((-0.08, EY - 0.02, z + 0.06), 0.15, 0.62, GOLD, rot=(0, D(90), 0))          # boiler
        bx((0.32, EY + 0.06, z + 0.06), (0.24, 0.42, 0.12), GOLD)                       # cab
        bx((0.32, EY + 0.3, z + 0.06), (0.32, 0.05, 0.13), GOLD_D)                      # cab roof
        cyl((-0.28, EY + 0.2, z + 0.06), 0.045, 0.2, GOLD, rot=(D(90), 0, 0))           # funnel
        cyl((-0.28, EY + 0.32, z + 0.06), 0.08, 0.05, GOLD, rot=(D(90), 0, 0))
        cyl((0.02, EY + 0.15, z + 0.06), 0.05, 0.06, GOLD, rot=(D(90), 0, 0))           # dome
        for x, r in ((-0.3, 0.07), (-0.12, 0.07), (0.1, 0.1), (0.33, 0.1)):
            cyl((x, EY - 0.22 + (r - 0.07), z + 0.1), r, 0.04, GOLD_D); cyl((x, EY - 0.22 + (r - 0.07), z + 0.12), r * 0.35, 0.04, GOLD)
        slab([(-0.4, EY - 0.25), (-0.5, EY - 0.3), (-0.4, EY - 0.1)], z, 0.06, GOLD)    # cow-catcher
        for k in range(4): bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05 + 0.02 * k, location=(-0.32 - 0.12 * k, EY + 0.42 + 0.06 * k, z + 0.06)); bpy.context.object.data.materials.append(GOLD_D)
    elif kind == 'house':                                                     # snowy two-storey house with lit windows
        bx((0, EY - 0.1, z + 0.05), (0.62, 0.42, 0.1), GOLD)
        slab([(-0.4, EY + 0.1), (0.4, EY + 0.1), (0, EY + 0.45)], z, 0.12, GOLD_D)
        bx((0.18, EY + 0.32, z + 0.05), (0.08, 0.2, 0.1), GOLD)
        for x in (-0.16, 0.16):
            for y in (EY - 0.0, EY - 0.2):
                bx((x, y, z + 0.11), (0.1, 0.1, 0.02), mat('win', (1.0, 0.85, 0.5), 0.3, 0, (1.0, 0.75, 0.35), 4.0), 0.005)
        bx((0, EY - 0.22, z + 0.11), (0.1, 0.16, 0.02), GOLD_D)
        for k in range(6): star(-0.45 + 0.18 * k, EY - 0.42, 0.025, z, GOLD)               # footprints of stars
    elif kind == 'sleigh':
        slab([(-0.4, EY - 0.05), (0.25, EY - 0.05), (0.38, EY + 0.15), (0.3, EY + 0.25), (0.15, EY + 0.08), (-0.35, EY + 0.08)], z, 0.12, GOLD)
        for y in (EY - 0.18,):
            cuv = bpy.data.curves.new('r', 'CURVE'); cuv.dimensions = '3D'; cuv.bevel_depth = 0.022
            sp = cuv.splines.new('POLY'); pts = [(-0.45, y, z + 0.06), (0.35, y, z + 0.06), (0.45, y + 0.06, z + 0.06), (0.47, y + 0.14, z + 0.06)]
            sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
            o = bpy.data.objects.new('r', cuv); sc.collection.objects.link(o); o.data.materials.append(GOLD_D)
        for x in (-0.3, 0.2): bx((x, EY - 0.11, z + 0.06), (0.03, 0.12, 0.03), GOLD_D, 0.004)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(-0.12, EY + 0.18, z + 0.08)); bpy.context.object.data.materials.append(mat('sack', (0.5, 0.05, 0.05), 0.5))
        for k in range(3): star(-0.42 + 0.3 * k, EY + 0.4 + 0.05 * (k % 2), 0.04, z, GOLD)
    elif kind == 'snowman':
        for r, y in ((0.2, EY - 0.18), (0.15, EY + 0.1), (0.11, EY + 0.32)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(0, y, z + 0.05)); o = bpy.context.object; o.scale = (1, 1, 0.4); o.data.materials.append(GOLD); bpy.ops.object.shade_smooth()
        bx((0, EY + 0.46, z + 0.1), (0.14, 0.14, 0.05), GOLD_D); bx((0, EY + 0.4, z + 0.1), (0.24, 0.025, 0.05), GOLD_D)
    else:
        star(0, EY, 0.32, z, GOLD, 0.06)


emblem(EMB)
text(TITLE.upper(), BOLD, 0.2, (0, -0.72, 0.02), GOLD, 1.06, 0.015)
text(LINE.upper(), SERIF, 0.1, (0, -1.0, 0.02), GOLD_D, 1.3, 0.006)
text('NOW SHOWING', SERIF, 0.09, (0, 1.24, 0.02), GOLD_D, 1.5, 0.006)
bx((0, -0.86, 0.01), (0.9, 0.01, 0.01), GOLD_D, 0)

cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = H
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (0, 0, 6)
def area(loc, e, col, s):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = e; ld.color = col; ld.size = s
    o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-2.5, 2.5, 2.2), 170, (1.0, 0.82, 0.6), 1.5); area((2.5, -1.5, 2.5), 50, (0.7, 0.8, 1.0), 2.5)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (1.0, 0.7, 0.4, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 64
sc.render.resolution_x, sc.render.resolution_y = 380, 570; sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('CARD DONE', OUT)
