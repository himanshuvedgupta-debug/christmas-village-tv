"""The North Pole Picture House, v2: the approved art-deco theatre, dressed for Christmas and rendered in LAYERS so the TV can
stack them in true depth order (nothing is faked with web effects):
  cards (DOM, under)  ->  back.png (whole set; the three frame openings are see-through, with the frame lip's shadow and the glass
  sheen baked in)  ->  lit0-2.png (each frame with its picture light turned up, feathered)  ->  plaque words (enamel in brass)
  ->  trav_l / trav_r (closed traveller curtains, slide into the wings)  ->  front.png (arch, swags, garland, wreath, marquee,
  tie-backs, trees, ropes, brass sign)  ->  marquee letters (cinema_letters.py) + bulb glows (TV).
Blender -b --factory-startup --python tools/blender/cinema2.py -- <tv assets dir> <layout.js> [samples]
"""
import bpy, bmesh, math, os, sys, json, random
import numpy as np
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); LAYOUT = os.path.abspath(argv[1])
SAMPLES = int(argv[2]) if len(argv) > 2 else 128
TMP = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'cine2'); os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
D = math.radians; sc = bpy.context.scene; R = random.Random(7)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
GROUP = {}                                                                      # object -> layer: back / front / travL / travR / plq:<word>


def tag(o, g):
    GROUP[o.name] = g; return o


def mat(name, col, rough=0.5, metal=0.0, emit=None, strength=0.0, sheen=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def gilt(name='gilt'):
    m = mat(name, (1.0, 0.62, 0.22), 0.3, 1.0); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (0.55, 0.3, 0.08, 1); rp.color_ramp.elements[1].color = (1.0, 0.7, 0.3, 1)
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.18; rr.inputs['To Max'].default_value = 0.45
    nt.links.new(nz.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m


def velvet(name, col):
    m = mat(name, col, 0.78, sheen=0.7); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Sheen Tint'].default_value = (1.0, 0.4, 0.35, 1); b.inputs['Sheen Roughness'].default_value = 0.35
    return m


def box(c, s, m, bev=0.01, rot=(0, 0, 0), g='back'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.scale = s
    if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 3
    o.data.materials.append(m); return tag(o, g)


def cyl(c, r, h, m, rot=(0, 0, 0), v=32, g='back'):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, rotation=rot, vertices=v); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return tag(o, g)


def ball(c, r, m, sub=2, g='back'):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=c, subdivisions=sub); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return tag(o, g)


def poly_slab(name, pts, y, depth, m, bev=0.006, g='back'):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for x, z in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
    return tag(o, g)


def band(cx, cz, wi, hi, t, y, depth, m, g='back', bev=0.008):
    """A rectangular moulding band: opening wi x hi, t wide, front face at y."""
    xo, zo = wi / 2 + t, hi / 2 + t; xi, zi = wi / 2, hi / 2
    o = [(cx - xo, cz - zo), (cx + xo, cz - zo), (cx + xo, cz + zo), (cx - xo, cz + zo)]
    i = [(cx - xi, cz - zi), (cx + xi, cz - zi), (cx + xi, cz + zi), (cx - xi, cz + zi)]
    return [poly_slab('band', [o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]], y, depth, m, bev, g) for k in range(4)]


def text(body, font, size, loc, m, g='back', spacing=1.0, extrude=0.004, maxw=None):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.font = font; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = spacing
    o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (D(90), 0, 0); o.data.materials.append(m)
    bpy.context.view_layer.update()
    if maxw and o.dimensions.x > maxw: s = maxw / o.dimensions.x; o.scale = (s, s, 1)
    return tag(o, g)


def curve_obj(pts, bevel, m, g='back'):
    cuv = bpy.data.curves.new('c', 'CURVE'); cuv.dimensions = '3D'; cuv.bevel_depth = bevel; cuv.bevel_resolution = 4
    sp = cuv.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new('c', cuv); sc.collection.objects.link(o); o.data.materials.append(m); return tag(o, g)


# ---------------- materials ----------------
GILT = gilt(); RED = velvet('velvet', (0.32, 0.01, 0.02)); TRAV = velvet('traveller', (0.3, 0.008, 0.015))
WOOD = mat('panel', (0.09, 0.035, 0.018), 0.45, coat=0.4); WOOD_L = mat('panel_light', (0.16, 0.07, 0.03), 0.4, coat=0.5)
BLACK = mat('board', (0.008, 0.008, 0.01), 0.35); FELT = mat('felt', (0.012, 0.012, 0.014), 0.95, sheen=0.4)
BULB = mat('bulb', (1.0, 0.9, 0.7), 0.2, emit=(1.0, 0.78, 0.45), strength=9.0)
CARPET = mat('carpet', (0.09, 0.008, 0.012), 0.9, sheen=0.6); ROPE = velvet('rope', (0.4, 0.02, 0.03))
BACKING = mat('backing', (0.02, 0.015, 0.012), 0.7)
ENAMEL = mat('enamel', (0.012, 0.01, 0.01), 0.25, coat=0.6)
LACQ = mat('lacquer', (0.035, 0.012, 0.008), 0.25, coat=1.0)
PINE = mat('pine', (0.012, 0.05, 0.022), 0.5, sheen=0.3); PINE2 = mat('pine2', (0.025, 0.075, 0.03), 0.45)
FROST = mat('frost', (0.85, 0.88, 0.95), 0.6, sheen=0.5)
FAIRY = mat('fairy', (1.0, 0.85, 0.6), 0.3, emit=(1.0, 0.72, 0.38), strength=14.0)
BAUB_R = mat('bauble_r', (0.45, 0.01, 0.02), 0.12, 0.3, coat=1.0); BAUB_G = mat('bauble_g', (1.0, 0.66, 0.25), 0.15, 1.0)
GLASS = mat('glass', (1, 1, 1), 0.04); GLASS.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
GLASS.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.5
CARPET.node_tree.nodes.new('ShaderNodeTexWave').wave_type = 'BANDS'

# ---------------- room ----------------
box((0, 1.2, 2.5), (12, 0.2, 7), WOOD, 0)
for k in range(-5, 6):
    box((k * 0.9, 1.08, 1.6), (0.82, 0.04, 2.6), WOOD_L, 0.01)
    box((k * 0.9 + 0.45, 1.06, 1.6), (0.012, 0.02, 2.6), GILT, 0)
box((0, 1.05, 0.25), (12, 0.1, 0.5), WOOD, 0.02); box((0, 1.0, 0.52), (12, 0.06, 0.04), GILT, 0.01)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, -4, 0)); tag(bpy.context.object, 'back').data.materials.append(CARPET)

# ---------------- proscenium (front layer) ----------------
AW, AH = 8.6, 4.15
outer = [(-AW / 2, -0.2), (-AW / 2, AH), (-AW / 2 + 0.4, AH), (-AW / 2 + 0.4, AH + 0.25), (-AW / 2 + 0.9, AH + 0.25), (-AW / 2 + 0.9, AH + 0.5),
         (AW / 2 - 0.9, AH + 0.5), (AW / 2 - 0.9, AH + 0.25), (AW / 2 - 0.4, AH + 0.25), (AW / 2 - 0.4, AH), (AW / 2, AH), (AW / 2, -0.2)]
t_ = 0.16
inner = [(-AW / 2 + t_, -0.2), (-AW / 2 + t_, AH - t_), (-AW / 2 + 0.4 + t_, AH - t_), (-AW / 2 + 0.4 + t_, AH + 0.25 - t_), (-AW / 2 + 0.9 + t_, AH + 0.25 - t_),
         (-AW / 2 + 0.9 + t_, AH + 0.5 - t_), (AW / 2 - 0.9 - t_, AH + 0.5 - t_), (AW / 2 - 0.9 - t_, AH + 0.25 - t_), (AW / 2 - 0.4 - t_, AH + 0.25 - t_),
         (AW / 2 - 0.4 - t_, AH - t_), (AW / 2 - t_, AH - t_), (AW / 2 - t_, -0.2)]
poly_slab('arch', outer + list(reversed(inner)), -0.6, 0.12, GILT, g='front')
box((0, -0.4, AH + 0.6), (AW - 1.6, 0.2, 0.9), WOOD, 0, g='front')                 # the wall above the arch opening (hides the traveller track)
for sx in (-1, 1): box((sx * (AW / 2 - 0.1), -0.4, 2.0), (0.4, 0.2, 4.6), WOOD, 0, g='front')   # the wings the travellers retreat into
for k in range(15):
    a = D(25 + k * 130 / 14); r0, r1 = 0.55, 1.15
    pts = [(r0 * math.cos(a - 0.04), r0 * math.sin(a - 0.04)), (r1 * math.cos(a - 0.015), r1 * math.sin(a - 0.015)),
           (r1 * math.cos(a + 0.015), r1 * math.sin(a + 0.015)), (r0 * math.cos(a + 0.04), r0 * math.sin(a + 0.04))]
    poly_slab('ray', [(x, z + AH - 0.65) for x, z in pts], -0.55, 0.04, GILT, 0.004, g='front')
for k in range(5):                                                              # velvet swag valance with gold fringe
    x = -AW / 2 + 0.85 + k * (AW - 1.7) / 4
    o = ball((x, -0.5, AH + 0.02), 1.0, RED, 3, g='front'); o.scale = (0.95, 0.2, 0.2)
    for t in range(14):
        cyl((x - 0.7 + t * 0.105, -0.58, AH - 0.36 - 0.06 * math.sin(math.pi * t / 13)), 0.012, 0.16, GILT, v=8, g='front')


def drape(x_in, x_out, z_top, z_bot, tie_z, open_k, y0, m, g, nu=90, nv=70, pleats=11, amp0=0.07, seed=0):
    """Pleated velvet: hangs from z_top; open_k=1 gathers it toward x_out at tie_z (a tie-back), 0 hangs straight (a traveller)."""
    rr = random.Random(seed); ph0 = [rr.uniform(0, 6.28) for _ in range(3)]
    me = bpy.data.meshes.new('drape'); bm = bmesh.new(); grid = []
    for j in range(nv + 1):
        z = z_top + (z_bot - z_top) * j / nv; row = []
        gg = math.exp(-((z - tie_z) / 0.9) ** 2) * open_k
        for i in range(nu + 1):
            u = i / nu; x_full = x_out + (x_in - x_out) * u
            x = x_full + (x_out - x_full) * gg * 0.78 + (x_out - x_full) * open_k * 0.25 * (1 - gg)
            ph = u * 2 * math.pi * pleats + 0.9 * math.sin(u * 6.1 + ph0[0]) + 0.5 * math.sin(u * 15.3 + ph0[1])
            amp = (amp0 + 0.05 * gg) * (1 + 0.35 * math.sin(u * 9.7 + ph0[2])) * (1 + 0.25 * (j / nv) * (1 - open_k))   # deeper folds toward the hem
            y = amp * math.sin(ph) * (1 - 0.3 * u * gg) + 0.12 * gg * math.sin(math.pi * u)
            row.append(bm.verts.new((x, y0 + y, z)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    gc = [[tuple(v.co) for v in r] for r in grid]
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('drape', me); sc.collection.objects.link(o); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    s = o.modifiers.new('sub', 'SUBSURF'); s.levels = 1; s.render_levels = 1
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.02
    tag(o, g); return o, gc


drape(-1.6, -AW / 2 + 0.15, AH - 0.1, 0.0, 1.5, 1.0, -0.45, RED, 'front', seed=1)
drape(1.6, AW / 2 - 0.15, AH - 0.1, 0.0, 1.5, 1.0, -0.45, RED, 'front', seed=2)
for sx in (-1, 1):                                                              # gold rope tie-backs with tassels
    bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.03, location=(sx * (AW / 2 - 0.55), -0.6, 1.5), rotation=(D(90), 0, 0))
    tor = tag(bpy.context.object, 'front'); tor.scale = (1.0, 1.0, 0.5); tor.data.materials.append(GILT)
    ball((sx * (AW / 2 - 0.35), -0.66, 1.3), 0.07, GILT, g='front'); cyl((sx * (AW / 2 - 0.35), -0.66, 1.12), 0.06, 0.28, GILT, v=24, g='front')

# ---------------- traveller curtains (closed), hanging behind the marquee and in front of the frames ----------------
TY = -0.22
for side, g in ((-1, 'travL'), (1, 'travR')):
    x_in, x_out = side * -0.03, side * (AW / 2 + 0.05)                         # they overlap a little at centre stage
    o, grid = drape(x_in, x_out, AH + 0.45, 0.025, 0, 0.0, TY, TRAV, g, nu=200, nv=40, pleats=15, amp0=0.075, seed=3 + side)
    for k in range(260):                                                        # bullion fringe along the hem
        u = (k + 0.5) / 260; row = grid[-1]; v = row[min(len(row) - 1, int(u * (len(row) - 1)))]
        cyl((v[0], v[1] - 0.025, 0.09 - 0.012 * (k % 3)), 0.007, 0.13, GILT, v=6, g=g)
    pts = [(grid[-2][i][0], grid[-2][i][1] - 0.03, 0.17) for i in range(0, len(grid[-2]), 2)]
    curve_obj(pts, 0.018, GILT, g)                                              # braid above the fringe

# ---------------- marquee (front layer): letters are placed by the TV on the felt rows ----------------
MW, MH, MZ = 4.4, 0.8, 3.1
box((0, -0.42, MZ), (MW + 0.3, 0.18, MH + 0.3), GILT, 0.03, g='front')
box((0, -0.52, MZ), (MW, 0.04, MH), FELT, 0.004, g='front')
ROWS = [(0.12, MZ + 0.205), (0.26, MZ - 0.13), (0.12, MZ - 0.325)]             # (cap height, baseline z): small / big / small
RAIL = mat('rail', (0.6, 0.6, 0.62), 0.3, 1.0)
for hgt, base in ROWS:
    box((0, -0.548, base - 0.006), (MW - 0.08, 0.016, 0.012), RAIL, 0.002, g='front')
BULBS = []
for i in range(26):
    x = -MW / 2 - 0.08 + i * (MW + 0.16) / 25
    for z in (MZ + MH / 2 + 0.08, MZ - MH / 2 - 0.08): ball((x, -0.53, z), 0.04, BULB, 1, g='front'); BULBS.append((x, -0.57, z))
for j in range(1, 5):
    z = MZ - MH / 2 + j * MH / 5
    for x in (-MW / 2 - 0.08, MW / 2 + 0.08): ball((x, -0.53, z), 0.04, BULB, 1, g='front'); BULBS.append((x, -0.57, z))
BODONI = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Bodoni 72 Smallcaps Book.ttf')
box((0, -0.67, MZ + MH / 2 + 0.27), (2.9, 0.06, 0.2), BLACK, 0.01, g='front')   # in front of the swag fringe, so the name reads cleanly
text('THE NORTH POLE PICTURE HOUSE', BODONI, 0.13, (0, -0.705, MZ + MH / 2 + 0.27), mat('mq_gold', (1.0, 0.75, 0.4), 0.3, 0.0, (1.0, 0.7, 0.35), 3.0), 'front', 1.2, 0.01)

# ---------------- three lobby-card frames: the card face is see-through (the TV's card shows from underneath) ----------------
FW, FH, FZ, FX = 1.1, 1.65, 1.55, 1.62
LIP = 0.025; OPW, OPH = FW - 2 * LIP, FH - 2 * LIP
frames, lamps = [], []
for k, x in enumerate((-FX, 0.0, FX)):
    band(x, FZ, OPW, OPH, 0.05, 0.75, 0.07, GILT)                               # inner stepped lip
    band(x, FZ, OPW + 0.1, OPH + 0.1, 0.14, 0.70, 0.12, GILT, bev=0.02)         # main moulding, standing proud
    for sx in (-1, 1):
        poly_slab('ear', [(x + sx * (OPW / 2 + 0.24), FZ + OPH / 2 + 0.24), (x + sx * (OPW / 2 + 0.36), FZ + OPH / 2 + 0.36), (x + sx * (OPW / 2 + 0.12), FZ + OPH / 2 + 0.36)], 0.70, 0.05, GILT, 0.003)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 0.84, FZ), rotation=(D(90), 0, 0)); cp = tag(bpy.context.object, 'card')
    cp.scale = (FW, FH, 1); cp.is_shadow_catcher = True; cp.data.materials.append(BACKING)   # the card's face: catches the lip's shadow
    box((x, 0.88, FZ), (FW + 0.3, 0.04, FH + 0.3), BACKING, 0)
    pz = FZ - OPH / 2 - 0.19 - 0.09                                             # brass plaque hanging under the frame
    box((x, 0.71, pz), (0.86, 0.025, 0.17), GILT, 0.012)
    for sx in (-1, 1): ball((x + sx * 0.38, 0.695, pz), 0.012, GILT, 1)
    lm = mat('lamp%d' % k, (1.0, 0.85, 0.6), 0.3, 0.0, (1.0, 0.75, 0.45), 2.0)  # picture light: brass hood + glowing strip
    hz = FZ + OPH / 2 + 0.36
    cyl((x, 0.56, hz), 0.045, FW * 0.75, GILT, rot=(0, D(90), 0))
    box((x, 0.6, hz - 0.035), (FW * 0.7, 0.03, 0.012), lm, 0.003)
    for sx in (-1, 1): cyl((x + sx * 0.25, 0.7, hz - 0.02), 0.012, 0.26, GILT, rot=(D(90), 0, 0), v=8)
    ld = bpy.data.lights.new('pic%d' % k, 'SPOT'); ld.color = (1.0, 0.8, 0.55); ld.spot_size = D(75); ld.spot_blend = 0.75; ld.shadow_soft_size = 0.08
    lo = bpy.data.objects.new('pic%d' % k, ld); sc.collection.objects.link(lo); lo.location = (x, 0.55, hz - 0.06)
    lo.rotation_euler = (Vector((x, 0.84, FZ - 0.15)) - Vector(lo.location)).to_track_quat('-Z', 'Y').to_euler()
    lamps.append((ld, lm)); frames.append((x, FZ, pz))
PLAQUE_WORDS = ['TONIGHT', 'FAMILY PICK', 'ALSO SHOWING']
try: PLQF = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Copperplate.ttc')       # the engraver's face
except Exception: PLQF = BODONI
for wd in PLAQUE_WORDS:
    for (x, z, pz) in frames: text(wd, PLQF, 0.105, (x, 0.6955, pz - 0.004), ENAMEL, 'plq:' + wd, 1.08, 0.0015, maxw=0.76)

# ---------------- Christmas dressing ----------------
def sprig_mesh(name, n=16, seed=0):
    rr = random.Random(seed); bm = bmesh.new()
    for k in range(n):
        d = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.2, 1))).normalized(); L = rr.uniform(0.05, 0.085)
        side = d.orthogonal().normalized() * 0.004; side2 = d.cross(side).normalized() * 0.004
        b0 = bm.verts.new(side); b1 = bm.verts.new(-side * 0.5 + side2); b2 = bm.verts.new(-side * 0.5 - side2); tp = bm.verts.new(d * L)
        for f in ((b0, b1, tp), (b1, b2, tp), (b2, b0, tp)): bm.faces.new(f)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me
SPRIGS = [sprig_mesh('sprig%d' % i, seed=i) for i in range(4)]


def sprig(loc, normal, g, scale=1.0, frost=0.0):
    me = SPRIGS[R.randrange(4)]; o = bpy.data.objects.new('sp', me); sc.collection.objects.link(o)
    if not o.data.materials: o.data.materials.append(PINE)
    o.location = loc; q = Vector(normal).to_track_quat('Z', 'Y'); o.rotation_euler = (q.to_euler().to_matrix() @ Euler((0, 0, R.uniform(0, 6.28))).to_matrix()).to_euler()
    o.scale = (scale, scale, scale)
    if R.random() < 0.35: o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = PINE2
    if R.random() < frost: o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = FROST
    return tag(o, g)


def path_pts(ctrl, n):
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(ctrl) - 1); k = min(int(t), len(ctrl) - 2); f = t - k
        out.append(Vector(ctrl[k]).lerp(Vector(ctrl[k + 1]), f))
    return out


def garland(ctrl, g='front', density=40, lights=8, baubles=0.6):
    L = sum((Vector(ctrl[i + 1]) - Vector(ctrl[i])).length for i in range(len(ctrl) - 1)); n = max(2, int(L * density))
    P = path_pts(ctrl, n); curve_obj([tuple(p) for p in P], 0.045, PINE, g)
    for i, p in enumerate(P):
        for k in range(3):
            a = R.uniform(0, 6.28); nrm = Vector((math.cos(a) * 0.3, -abs(math.sin(a)) - 0.2, math.sin(a)))
            sprig(p + nrm.normalized() * 0.03, nrm, g, R.uniform(0.9, 1.25), 0.08)
        if i % max(1, int(density / lights)) == 0: ball(p + Vector((R.uniform(-0.03, 0.03), -0.07, R.uniform(-0.04, 0.04))), 0.016, FAIRY, 1, g)
        if R.random() < baubles / density * 3: ball(p + Vector((0, -0.08, -0.05)), 0.035, BAUB_R if R.random() < 0.6 else BAUB_G, 2, g)
    return P


def swag(x0, x1, z, sag, y, n=9):
    return [(x0 + (x1 - x0) * i / (n - 1), y, z - sag * math.sin(math.pi * i / (n - 1))) for i in range(n)]
anch = [-AW / 2 + 0.25] + [-AW / 2 + 0.85 + k * (AW - 1.7) / 4 for k in range(5)] + [AW / 2 - 0.25]
gy = -0.74
for a, b in zip(anch[:-1], anch[1:]): garland(swag(a, b, AH - 0.1, 0.16, gy))   # tucked under the swags, clear of the marquee
for sx in (-1, 1): garland([(sx * (AW / 2 - 0.08), gy, AH - 0.1), (sx * (AW / 2 - 0.06), gy, AH - 1.0), (sx * (AW / 2 - 0.09), gy, AH - 1.55)])   # tails down the columns

# wreath on the crown, haloed by the gilt sunburst, with a red velvet bow
WC = Vector((0, -0.78, AH + 0.05)); WR = 0.235
bpy.ops.mesh.primitive_torus_add(major_radius=WR, minor_radius=0.06, location=WC, rotation=(D(90), 0, 0)); tag(bpy.context.object, 'front').data.materials.append(PINE)
for k in range(260):
    a = R.uniform(0, 6.28); b = R.uniform(-1.2, 2.2); ctr = WC + Vector((math.cos(a) * WR, 0, math.sin(a) * WR))
    nrm = Vector((math.cos(a) * math.cos(b), -math.sin(b) - 0.1, math.sin(a) * math.cos(b)))
    sprig(ctr + nrm.normalized() * 0.05, nrm, 'front', R.uniform(0.8, 1.1), 0.1)
for k in range(14):
    a = k / 14 * 6.28 + 0.2; ball(WC + Vector((math.cos(a) * (WR + 0.02), -0.09, math.sin(a) * (WR + 0.02))), 0.017, FAIRY, 1, 'front')
for k in range(7):
    a = k / 7 * 6.28 + 0.6; ball(WC + Vector((math.cos(a) * (WR - 0.05), -0.08, math.sin(a) * (WR - 0.05))), 0.03, BAUB_G if k % 2 else BAUB_R, 2, 'front')
BOW = velvet('bow', (0.42, 0.01, 0.02)); bz = WC.z + WR - 0.03   # bow on top, so nothing hangs over the sign
for sx in (-1, 1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.025, location=(sx * 0.08, WC.y - 0.12, bz + 0.02), rotation=(D(90), D(sx * 20), 0))
    o = tag(bpy.context.object, 'front'); o.scale = (1.2, 0.7, 1); o.data.materials.append(BOW); bpy.ops.object.shade_smooth()
    poly_slab('tail', [(sx * 0.02, bz), (sx * 0.06, bz), (sx * 0.13, bz - 0.17), (sx * 0.105, bz - 0.14), (sx * 0.08, bz - 0.18)], WC.y - 0.11, 0.015, BOW, g='front')
ball((0, WC.y - 0.14, bz + 0.02), 0.04, BOW, 2, 'front').scale = (1, 0.8, 0.85)


def tree(cx, cy, H=1.45, Rb=0.5, g='front'):
    base = 0.32                                                                  # sits in a brass pot
    cyl((cx, cy, base / 2), 0.2, base, GILT, v=32, g=g); cyl((cx, cy, base + 0.015), 0.23, 0.03, GILT, v=32, g=g)
    cyl((cx, cy, 0.01), 0.17, 0.02, GILT, v=32, g=g)
    bpy.ops.mesh.primitive_cone_add(radius1=Rb * 0.8, depth=H, location=(cx, cy, base + H / 2), vertices=24); tag(bpy.context.object, g).data.materials.append(PINE)
    for k in range(700):
        h = R.random() ** 0.8 * H; rad = Rb * (1 - h / H) * R.uniform(0.8, 1.05) + 0.02; a = R.uniform(0, 6.28)
        p = Vector((cx + math.cos(a) * rad, cy + math.sin(a) * rad, base + h)); nrm = Vector((math.cos(a), math.sin(a), -0.25))
        sprig(p, nrm, g, R.uniform(1.0, 1.4) * (1.1 - 0.4 * h / H), 0.12 * (h / H))
    for k in range(34):                                                          # baubles and warm lights spiralling up
        h = (k + 0.5) / 34 * H * 0.9; a = k * 2.4; rad = Rb * (1 - h / H) + 0.05
        ball((cx + math.cos(a) * rad, cy + math.sin(a) * rad, base + h), 0.035 if k % 3 else 0.045, BAUB_R if k % 2 else BAUB_G, 2, g)
    for k in range(60):
        h = (k + 0.5) / 60 * H * 0.95; a = k * 0.9 + 1.0; rad = Rb * (1 - h / H) + 0.06
        ball((cx + math.cos(a) * rad, cy + math.sin(a) * rad, base + h), 0.014, FAIRY, 1, g)
    pts = []
    for k in range(10):
        a = D(90 + k * 36); r = 0.11 if k % 2 == 0 else 0.045; pts.append((cx + r * math.cos(a), base + H + 0.08 + r * math.sin(a)))
    poly_slab('star', pts, cy - 0.02, 0.03, mat('star', (1.0, 0.75, 0.35), 0.25, 1.0, (1.0, 0.75, 0.4), 1.5), 0.004, g)
for sx in (-1, 1): tree(sx * 3.3, -1.15, 1.15, 0.42)   # behind the outer posts, fully on screen

# velvet ropes on brass posts
for x in (-2.9, -0.62, 0.62, 2.9):                                            # inner posts sit in the gaps between frames, clear of the plaques
    cyl((x, -1.6, 0.45), 0.035, 0.9, GILT, g='front'); ball((x, -1.6, 0.93), 0.07, GILT, g='front'); cyl((x, -1.6, 0.02), 0.16, 0.04, GILT, g='front')
for a, b in ((-2.9, -0.62), (0.62, 2.9)):
    curve_obj([(a + (b - a) * u, -1.6, 0.86 - 0.28 * math.sin(math.pi * u)) for u in [i / 12 for i in range(13)]], 0.03, ROPE, 'front')

# the brass usher's sign: how to use the remote, engraved
SY, SZ, SW, SH = -3.0, 0.5, 2.7, 0.26
box((0, SY, SZ), (SW, 0.03, SH), LACQ, 0.01, g='front')
band(0, SZ, SW, SH, 0.03, SY - 0.02, 0.04, GILT, 'front', 0.006)
cyl((0, SY + 0.03, SZ / 2 - 0.1), 0.02, SZ - 0.1, GILT, g='front'); cyl((0, SY + 0.03, 0.01), 0.18, 0.02, GILT, g='front')
GOLDTXT = mat('goldtxt', (1.0, 0.72, 0.35), 0.28, 1.0, (1.0, 0.7, 0.35), 0.6)
st = text('CHOOSE A FILM    ·    OK  OPENS ITS APP    ·    BACK  TO THE STREET', BODONI, 0.105, (0.12, SY - 0.017, SZ - 0.005), GOLDTXT, 'front', 1.12, 0.003, maxw=SW - 0.5)
bpy.context.view_layer.update(); tx0 = st.location.x - st.dimensions.x / 2
for k, d_ in enumerate((-1, 1)):                                                # little left / right arrows
    cx = tx0 - 0.27 + k * 0.12
    poly_slab('arr', [(cx - d_ * 0.04, SZ + 0.04), (cx - d_ * 0.04, SZ - 0.04), (cx + d_ * 0.04, SZ)], SY - 0.02, 0.006, GOLDTXT, 0.002, 'front')

# ---------------- lights ----------------
def area(loc, energy, col, size, tgt=(0, 0, 1.6)):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
    o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area((0, -3.5, 0.15), 260, (1.0, 0.6, 0.3), 6.0)                                # footlights
area((-4, -5, 5), 150, (1.0, 0.78, 0.55), 3.0)                                   # warm key
area((5, -4, 3), 45, (0.6, 0.7, 1.0), 4.0)                                       # cool winter fill (moonlight through the doors)
area((0, -1.2, 4.6), 110, (1.0, 0.72, 0.42), 4.0, (0, 0, 3.0))                   # on the marquee and crown
area((0, -6, 3.2), 25, (1.0, 0.85, 0.7), 1.5, (0, 0.8, 1.5))                     # a soft glint for the frame glass
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.03, 0.015, 0.01, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3
cd = bpy.data.cameras.new('c'); cd.lens = 32; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -9.2, 2.15); cam.rotation_euler = (D(88.5), 0, 0)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = 100
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d_ in pr.devices: d_.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU?', ex)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
bpy.context.view_layer.update()


def scr(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return [v.x * 1920, (1 - v.y) * 1080]


def rect(pts):
    s = [scr(p) for p in pts]; xs = [a[0] for a in s]; ys = [a[1] for a in s]
    return [int(math.floor(min(xs))), int(math.floor(min(ys))), int(math.ceil(max(xs))), int(math.ceil(max(ys)))]


# ---------------- passes ----------------
def setup(layer, lamp_e, plaque=None):
    for o in bpy.data.objects:
        if o.type in ('LIGHT', 'CAMERA'): continue
        g = GROUP.get(o.name, 'back')
        if g.startswith('plq:'): o.hide_render = (g != 'plq:' + str(plaque)); o.is_holdout = False; continue
        if layer == 'back': o.hide_render = g in ('travL', 'travR'); o.is_holdout = False
        elif layer == 'front': o.hide_render = g in ('travL', 'travR', 'card', 'glass'); o.is_holdout = g not in ('front',)
        elif layer in ('travL', 'travR'): o.hide_render = g != layer; o.is_holdout = False
    for ld, lm in lamps:
        ld.energy = lamp_e; lm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.0 + lamp_e / 20


def render(path, border=None):
    sc.render.use_border = bool(border); sc.render.use_crop_to_border = False
    if border: sc.render.border_min_x, sc.render.border_max_x = border[0] / 1920, border[2] / 1920; sc.render.border_min_y, sc.render.border_max_y = 1 - border[3] / 1080, 1 - border[1] / 1080
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print('PASS', path)


def load(path):
    im = bpy.data.images.load(path); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4); bpy.data.images.remove(im); return np.flipud(a)


def save(a, path):
    h, w = a.shape[:2]; im = bpy.data.images.new('o', w, h, alpha=True); im.pixels.foreach_set(np.flipud(a).astype(np.float32).ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


# layout (screen px), from the scene itself
card_r = [rect([(x - FW / 2, 0.84, FZ + FH / 2), (x + FW / 2, 0.84, FZ - FH / 2)]) for (x, z, pz) in frames]
open_r = [rect([(x - OPW / 2, 0.75, FZ + OPH / 2), (x + OPW / 2, 0.75, FZ - OPH / 2)]) for (x, z, pz) in frames]
lit_r = [rect([(x - OPW / 2 - 0.5, 0.7, FZ + OPH / 2 + 0.55), (x + OPW / 2 + 0.5, 0.7, FZ - OPH / 2 - 0.2)]) for (x, z, pz) in frames]
plq_r = [rect([(x - 0.45, 0.70, pz + 0.1), (x + 0.45, 0.70, pz - 0.1)]) for (x, z, pz) in frames]
board = rect([(-MW / 2, -0.54, MZ + MH / 2), (MW / 2, -0.54, MZ - MH / 2)])
pxu = (scr((1, -0.55, MZ))[0] - scr((0, -0.55, MZ))[0])
rows = [{'cap': round(h * pxu, 1), 'base': round(scr((0, -0.55, b))[1], 1)} for h, b in ROWS]
clip = rect([(-(AW / 2 - t_), TY, AH - t_), ((AW / 2 - t_), TY, -0.05)])   # the arch's inner edge: nothing of the travellers shows above it
row_band = [0, min(r[1] for r in lit_r) - 4, 1920, max(max(r[3] for r in lit_r), max(r[3] for r in plq_r)) + 4]

setup('back', 22); render(os.path.join(TMP, 'back.png'))
setup('back', 200); render(os.path.join(TMP, 'lit.png'), row_band)
for wd in PLAQUE_WORDS: setup('back', 22, wd); render(os.path.join(TMP, 'plq_%s.png' % wd), [0, min(r[1] for r in plq_r) - 2, 1920, max(r[3] for r in plq_r) + 2])
setup('front', 22); render(os.path.join(TMP, 'front.png'))
setup('travL', 22); render(os.path.join(TMP, 'travL.png'))
setup('travR', 22); render(os.path.join(TMP, 'travR.png'))

# ---------------- cut the layers for the TV ----------------
back = load(os.path.join(TMP, 'back.png')); save(back, os.path.join(OUT, 'back.png'))
lit = load(os.path.join(TMP, 'lit.png')); out = {}
for k, r in enumerate(lit_r):
    x0, y0, x1, y1 = r; c = lit[y0:y1, x0:x1].copy(); h, w = c.shape[:2]; F = 36.0
    yy, xx = np.mgrid[0:h, 0:w]; fe = np.minimum.reduce([xx / F, (w - 1 - xx) / F, yy / F, (h - 1 - yy) / F]).clip(0, 1)
    fe = fe * fe * (3 - 2 * fe)                                                 # smoothstep feather: no edge when it fades in
    c[..., 3] = fe * (back[y0:y1, x0:x1, 3] > 0.995)                            # never over the see-through openings
    save(c, os.path.join(OUT, 'lit%d.png' % k))
for wd in PLAQUE_WORDS:
    p = load(os.path.join(TMP, 'plq_%s.png' % wd))
    for k, r in enumerate(plq_r):
        x0, y0, x1, y1 = r; save(p[y0:y1, x0:x1], os.path.join(OUT, 'plq_%s_%d.png' % (wd.split()[0].lower(), k)))
save(load(os.path.join(TMP, 'front.png')), os.path.join(OUT, 'front.png'))
trav = {}
for nm in ('travL', 'travR'):
    a = load(os.path.join(TMP, nm + '.png')); ys, xs = np.nonzero(a[..., 3] > 0.01)
    x0, x1, y0, y1 = max(clip[0], int(xs.min())), min(clip[2], int(xs.max()) + 1), int(ys.min()), int(ys.max()) + 1
    save(a[y0:y1, x0:x1], os.path.join(OUT, nm.lower() + '.png')); trav[nm] = [x0, y0, x1, y1]
L = {'board': board, 'rows': rows, 'cards': card_r, 'openings': open_r, 'lit': lit_r, 'plaques': plq_r, 'clip': clip, 'trav': trav,
     'bulbs': [[round(v, 1) for v in scr(b)] for b in BULBS], 'pxu': round(pxu, 2)}
open(LAYOUT, 'w').write('/* generated by tools/blender/cinema2.py: screen boxes of the Picture House layers */\nwindow.CINE = ' + json.dumps(L) + ';\n')
print('CINEMA2 DONE', json.dumps(L)[:600])
