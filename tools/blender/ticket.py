"""The golden North Pole Express ticket (36 punch stars, BELIEVE) and the brass conductor's punch, seen from above.
Renders, into <out>:  ticket_dim.png, ticket_lit.png (letters glowing), ticket_holes.png (every star punched),
punch_open.png, punch_shut.png, star_chad.png, layout.json (pixel boxes for letters and holes).
Blender -b --factory-startup --python tools/blender/ticket.py -- <out> [preview]
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); PREVIEW = len(argv) > 1
os.makedirs(OUT, exist_ok=True)
D = math.radians; sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
W, H = 2.4, 1.0; CX = 0.21                         # ticket size (scene units); CX = centre of the area right of the stub
PX = 440                                             # pixels per unit -> ticket 1056 x 440 px
RW, RH = 1120, 500
FONT_SERIF = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Georgia Bold.ttf')
FONT_SC = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Bodoni 72 Smallcaps Book.ttf')
LETTER_DAYS = [1, 7, 13, 19, 25, 31, 36]             # B lights today (19 Nov), the last E on Christmas Eve


def mat(name, col, rough=0.4, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def gold_foil(name, base=(1.0, 0.74, 0.32), rough=0.28, pattern=True):
    m = mat(name, base, rough, 1.0); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 2
    st = nt.nodes.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (1, 60, 1)          # brushed foil streaks
    nt.links.new(tc.outputs['Object'], st.inputs['Vector']); nt.links.new(st.outputs['Vector'], nz.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.002
    if pattern:                                                                                      # guilloche waves pressed into the foil
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 3.2
        wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 1
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'
        k1 = nt.nodes.new('ShaderNodeMath'); k1.operation = 'MULTIPLY'; k1.inputs[1].default_value = 0.35
        nt.links.new(wv.outputs['Fac'], k1.inputs[0]); nt.links.new(nz.outputs['Fac'], mx.inputs[0]); nt.links.new(k1.outputs[0], mx.inputs[1])
        nt.links.new(mx.outputs[0], bump.inputs['Height']); bump.inputs['Strength'].default_value = 0.25
    else:
        nt.links.new(nz.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def outline_pts(w, h, r, notch):
    """Rounded ticket outline with a half-round notch in the middle of each short side."""
    pts = []
    def arc(cx, cy, rr, a0, a1, n=10):
        for i in range(n + 1):
            a = D(a0 + (a1 - a0) * i / n); pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    x, y = w / 2, h / 2
    arc(x - r, -y + r, r, -90, 0); arc(x, 0, notch, -90, -270, 16); arc(x - r, y - r, r, 0, 90)
    arc(-x + r, y - r, r, 90, 180); arc(-x, 0, notch, 90, -90, 16); arc(-x + r, -y + r, r, 180, 270)
    return pts


def slab(name, pts, z0, depth, m, bevel=0.01):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((p[0], p[1], z0)) for p in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, depth)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3; bv.limit_method = 'ANGLE'
    return o


def curve_line(name, pts, m, depth, z, cyclic=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = depth; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], p[1], z, 1)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.data.materials.append(m); return o


def text(body, font, size, loc, m, rot=0.0, extrude=0.004, align='CENTER', spacing=1.0):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = 'CENTER'; cu.space_character = spacing
    o = bpy.data.objects.new('t_' + body[:8], cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot)
    o.data.materials.append(m); return o


def star_pts(cx, cy, r_out, r_in, n=5, rot=90):
    return [(cx + (r_out if i % 2 == 0 else r_in) * math.cos(D(rot + i * 180 / n)),
             cy + (r_out if i % 2 == 0 else r_in) * math.sin(D(rot + i * 180 / n))) for i in range(2 * n)]


# ---------------- the ticket ----------------
gold = gold_foil('foil', (1.0, 0.56, 0.14), 0.34); gold_hi = gold_foil('foil_rim', (1.0, 0.66, 0.22), 0.2, False)
ink = mat('ink', (0.16, 0.07, 0.02), 0.55)                       # deep brown printed ink
red_ink = mat('red_ink', (0.45, 0.04, 0.03), 0.5)
dim_l = mat('letter_dim', (0.3, 0.12, 0.03), 0.4, 0.6)
lit_l = mat('letter_lit', (1.0, 0.95, 0.8), 0.3, 0.0, (1.0, 0.72, 0.3), 14.0)
body = slab('ticket', outline_pts(W, H, 0.06, 0.11), 0.0, 0.02, gold)
rim = curve_line('rim', outline_pts(W - 0.09, H - 0.09, 0.04, 0.085), gold_hi, 0.008, 0.022)
inner = curve_line('inner', outline_pts(W - 0.15, H - 0.15, 0.03, 0.065), ink, 0.0025, 0.022)
SX = -0.78                                                          # perforated stub line on the left
for i in range(22):
    y = -0.42 + i * 0.04
    bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.004, location=(SX, y, 0.021)); bpy.context.object.data.materials.append(ink)
text('ADMIT ONE', FONT_SC, 0.1, (-0.985, 0.0, 0.021), red_ink, D(90))
text('No. 1225', FONT_SC, 0.065, (-0.875, 0.0, 0.021), ink, D(90))
text('THE NORTH POLE EXPRESS', FONT_SC, 0.12, (CX, 0.355, 0.021), ink, spacing=1.15)
for sx in (-1, 1):                                                 # little stars either side of the title
    slab('ts', star_pts(CX + sx * 0.86, 0.36, 0.03, 0.013), 0.02, 0.004, red_ink, 0)
LY = 0.11
letters = []
for ch in 'BELIEVE':
    letters.append(text(ch, FONT_SERIF, 0.3, (0, LY, 0.021), dim_l, extrude=0.008))
bpy.context.view_layer.update()
GAP = 0.07; widths = [o.dimensions.x for o in letters]; total = sum(widths) + GAP * 6; x = CX - total / 2; LXS = []
for o, wd in zip(letters, widths):
    o.location.x = x + wd / 2; LXS.append(x + wd / 2); x += wd + GAP
text('valid until christmas eve', FONT_SC, 0.06, (CX, -0.11, 0.021), ink, spacing=1.2)
HOLES = []                                                           # 36 printed star outlines in two rows
for r_ in range(2):
    for c in range(18):
        x = CX - 8.5 * 0.0882 + c * 0.0882; y = -0.235 - r_ * 0.13; HOLES.append((x, y))
        curve_line('so', star_pts(x, y, 0.035, 0.015), ink, 0.0022, 0.022)
day_m = ink
for d in (1, 18):                                                   # tiny day numbers under the first and last of each row
    pass

# ---------------- render setup ----------------
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = RW / PX
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (0, 0, 5)
def area(name, loc, energy, col, size):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('key', (-2.4, 1.6, 1.3), 320, (1.0, 0.85, 0.62), 1.2)
area('fill', (1.8, -1.2, 1.6), 90, (0.65, 0.75, 1.0), 2.5)
area('spec', (0.9, 1.4, 2.4), 40, (1.0, 0.9, 0.7), 0.5)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.12, 0.07, 0.03, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 64
try: sc.eevee.use_raytracing = True
except Exception: pass
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
def shot(name, glow=False):
    sc.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
def px(x, y):
    return [round(RW / 2 + x * PX), round(RH / 2 - y * PX)]

shot('ticket_dim.png')
if PREVIEW:
    for o in letters: o.data.materials[0] = lit_l
    shot('ticket_lit.png'); print('TICKET PREVIEW DONE'); raise SystemExit
for o in letters: o.data.materials[0] = lit_l
shot('ticket_lit.png')
for o in letters: o.data.materials[0] = dim_l
# every star punched clean through, with a dark card behind so the holes read as holes
cutter = []
for (x, y) in HOLES:
    c = slab('cut', star_pts(x, y, 0.033, 0.014), -0.05, 0.12, ink, 0); c.display_type = 'WIRE'; c.hide_render = True; cutter.append(c)
bpy.ops.object.select_all(action='DESELECT')
for c in cutter: c.select_set(True)
bpy.context.view_layer.objects.active = cutter[0]; bpy.ops.object.join(); cut = bpy.context.object
bo = body.modifiers.new('punch', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'
backing = slab('backing', outline_pts(W - 0.2, H - 0.2, 0.03, 0.06), -0.06, 0.01, mat('card', (0.03, 0.035, 0.06), 0.8), 0)
shot('ticket_holes.png')
backing.hide_render = True; body.hide_render = True
for o in list(sc.objects):
    if o.type in ('MESH', 'CURVE', 'FONT') and o.name != 'ticket': o.hide_render = True

# punched-out star chad (gold both sides), on its own
chad = slab('chad', star_pts(0, 0, 0.033, 0.014), 0.0, 0.02, gold, 0.003)
sc.render.resolution_x = sc.render.resolution_y = 64; cd.ortho_scale = 64 / PX; chad.rotation_euler = (D(20), D(-15), D(10))
shot('star_chad.png'); chad.hide_render = True

# ---------------- the brass punch (scissor-style conductor's punch, lying flat) ----------------
brass = mat('brass', (0.95, 0.68, 0.32), 0.22, 1.0); steel = mat('steel', (0.72, 0.74, 0.78), 0.18, 1.0)
grip = mat('grip', (0.35, 0.05, 0.04), 0.35)
PIV = Vector((0, 0.42, 0))
def arm(sign, open_deg):
    """One arm: jaw ahead of the pivot, curved handle behind it with a red grip. Rotated about the pivot."""
    parts = []
    jaw = [(sign * 0.02, 0.42), (sign * 0.07, 0.5), (sign * 0.06, 0.64), (sign * 0.0, 0.7), (-sign * 0.01, 0.64), (-sign * 0.005, 0.46)]
    parts.append(slab('jaw', jaw, 0.0, 0.03, brass, 0.006))
    hp = [(sign * (0.02 + 0.07 * (k / 10) ** 1.4), 0.42 - 0.75 * k / 10) for k in range(11)]
    parts.append(curve_line('handle', hp, brass, 0.022, 0.015, cyclic=False))
    gp = hp[5:]; parts.append(curve_line('grip', gp, grip, 0.03, 0.015, cyclic=False))
    if sign > 0:                                    # the star die on the upper jaw
        parts.append(slab('die', star_pts(0.0, 0.62, 0.03, 0.013), 0.03, 0.012, steel, 0.003))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.01, location=(0.0, 0.62, 0.031)); ring = bpy.context.object; ring.data.materials.append(brass); parts.append(ring)
    piv = bpy.data.objects.new('arm', None); sc.collection.objects.link(piv); piv.location = PIV
    for p in parts:
        p.hide_render = False; p.parent = piv; p.matrix_parent_inverse = Matrix.Translation(-PIV)
    piv.rotation_euler = (0, 0, D(sign * open_deg)); return piv, parts
a1, p1 = arm(1, 0); a2, p2 = arm(-1, 0)
bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.06, location=(0, 0.42, 0.02)); rv = bpy.context.object; rv.data.materials.append(steel)
sc.render.resolution_x, sc.render.resolution_y = 360, 560; cd.ortho_scale = 560 / PX; cam.location = (0, 0.12, 5)
for nm, ang in (('punch_shut.png', 0), ('punch_open.png', 14)):
    a1.rotation_euler = (0, 0, D(-ang)); a2.rotation_euler = (0, 0, D(ang)); bpy.context.view_layer.update(); shot(nm)

json.dump({'size': [RW, RH], 'px_per_unit': PX,
           'holes': [px(x, y) for x, y in HOLES], 'hole_r': round(0.04 * PX),
           'letters': [px(lx, LY) for lx in LXS], 'letter_box': [round(0.2 * PX), round(0.32 * PX)],
           'letter_days': LETTER_DAYS,
           'punch': {'size': [360, 560], 'die': [180, round(280 - (0.62 - 0.12) * PX)], 'px_per_unit': PX}},
          open(os.path.join(OUT, 'layout.json'), 'w'), indent=1)
print('TICKET DONE')
