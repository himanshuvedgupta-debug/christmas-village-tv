"""The North Pole Picture House: an old-style cinema front for the movie picks (full-screen panel, 1920x1080).
Gilded art-deco arch, tied-back red velvet curtains, a bulb-lit marquee letter board, three gilded lobby-card frames on a
panelled wall, velvet ropes on brass posts, warm footlights. The TV writes the film titles and places the lobby cards.
Blender -b --factory-startup --python tools/blender/cinema.py -- <out_dir> [still|curtains]
Writes cinema.png (+ cinema.json with the screen boxes of the marquee board and the three frames).
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); MODE = argv[1] if len(argv) > 1 else 'still'
os.makedirs(OUT, exist_ok=True); D = math.radians; sc = bpy.context.scene; R = random.Random(5)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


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
    m = mat(name, col, 0.75, sheen=1.0); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Sheen Tint'].default_value = (1.0, 0.55, 0.5, 1); b.inputs['Sheen Roughness'].default_value = 0.35
    return m


def box(c, s, m, bev=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object; o.scale = s
    if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 3
    o.data.materials.append(m); return o


def cyl(c, r, h, m, rot=(0, 0, 0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, rotation=rot, vertices=v); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def ball(c, r, m, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=c, subdivisions=sub); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def poly_slab(name, pts, y, depth, m, bev=0.006):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for x, z in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    if bev: b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
    return o


def curtain(side, x_in, x_out, z_top, z_bot, tie_z, open_k, m):
    """Pleated velvet drape hanging from z_top, gathered toward the outer side at tie_z (open_k=1 fully tied back)."""
    nu, nv = 90, 70; me = bpy.data.meshes.new('drape'); bm = bmesh.new(); grid = []
    for j in range(nv + 1):
        z = z_top + (z_bot - z_top) * j / nv; row = []
        g = math.exp(-((z - tie_z) / 0.9) ** 2) * open_k                     # gather strongest at the tie-back
        for i in range(nu + 1):
            u = i / nu; x_full = x_out + (x_in - x_out) * u
            x = x_full + (x_out - x_full) * g * 0.78 + (x_out - x_full) * open_k * 0.25 * (1 - g)
            amp = 0.07 + 0.05 * g; y = amp * math.sin(u * 2 * math.pi * 11 + 0.3 * j / nv) * (1 - 0.3 * u * g)
            y += 0.12 * g * math.sin(math.pi * u)                            # the gathered cloth bunches forward
            row.append(bm.verts.new((x, y - 0.02 * (1 - j / nv) * 0, z)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('drape', me); sc.collection.objects.link(o); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    s = o.modifiers.new('sub', 'SUBSURF'); s.levels = 1; s.render_levels = 1
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.02
    return o


# ---------------- materials ----------------
GILT = gilt(); RED = velvet('velvet', (0.32, 0.01, 0.02)); RED_D = velvet('velvet_dark', (0.18, 0.005, 0.01))
WOOD = mat('panel', (0.09, 0.035, 0.018), 0.45, coat=0.4); WOOD_L = mat('panel_light', (0.16, 0.07, 0.03), 0.4, coat=0.5)
BLACK = mat('board', (0.008, 0.008, 0.01), 0.35); FELT = mat('felt', (0.02, 0.02, 0.025), 0.9, sheen=0.5)
BULB = mat('bulb', (1.0, 0.9, 0.7), 0.2, emit=(1.0, 0.78, 0.45), strength=9.0)
CARPET = mat('carpet', (0.09, 0.008, 0.012), 0.9, sheen=0.6); ROPE = velvet('rope', (0.4, 0.02, 0.03))
CARD = mat('card', (0.06, 0.06, 0.08), 0.6)
nz_c = CARPET.node_tree.nodes.new('ShaderNodeTexWave'); nz_c.wave_type = 'BANDS'; nz_c.inputs['Scale'].default_value = 6

# ---------------- set ----------------
box((0, 1.2, 2.5), (12, 0.2, 7), WOOD, 0)                                    # back wall (dark wood)
for k in range(-5, 6):                                                        # vertical wood panels with gilt pinstripes
    box((k * 0.9, 1.08, 1.6), (0.82, 0.04, 2.6), WOOD_L, 0.01)
    box((k * 0.9 + 0.45, 1.06, 1.6), (0.012, 0.02, 2.6), GILT, 0)
box((0, 1.05, 0.25), (12, 0.1, 0.5), WOOD, 0.02)                              # dado rail
box((0, 1.0, 0.52), (12, 0.06, 0.04), GILT, 0.01)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, -4, 0)); fl = bpy.context.object; fl.data.materials.append(CARPET)

# proscenium: stepped art-deco arch (gilt) framing everything
def deco_arch(w, h, steps, y, depth, t):
    pts_o, pts_i = [], []
    for s_ in range(steps + 1):
        f = s_ / steps
        pts_o += [(-w / 2 - 0.0 + f * 0.0, 0)]
    # outer outline: rectangle with stepped crown
    outer = [(-w / 2, -0.2), (-w / 2, h), (-w / 2 + 0.4, h), (-w / 2 + 0.4, h + 0.25), (-w / 2 + 0.9, h + 0.25), (-w / 2 + 0.9, h + 0.5),
             (w / 2 - 0.9, h + 0.5), (w / 2 - 0.9, h + 0.25), (w / 2 - 0.4, h + 0.25), (w / 2 - 0.4, h), (w / 2, h), (w / 2, -0.2)]
    inner = [(-w / 2 + t, -0.2), (-w / 2 + t, h - t), (-w / 2 + 0.4 + t, h - t), (-w / 2 + 0.4 + t, h + 0.25 - t), (-w / 2 + 0.9 + t, h + 0.25 - t),
             (-w / 2 + 0.9 + t, h + 0.5 - t), (w / 2 - 0.9 - t, h + 0.5 - t), (w / 2 - 0.9 - t, h + 0.25 - t), (w / 2 - 0.4 - t, h + 0.25 - t),
             (w / 2 - 0.4 - t, h - t), (w / 2 - t, h - t), (w / 2 - t, -0.2)]
    poly_slab('arch_o', outer + list(reversed(inner)), y, depth, GILT)       # an inverted-U band: open in the middle
    return outer
AW, AH = 8.6, 4.15
deco_arch(AW, AH, 3, -0.6, 0.12, 0.16)
for k in range(15):                                                           # sunburst rays above the marquee
    a = D(25 + k * 130 / 14); r0, r1 = 0.55, 1.15
    pts = [(r0 * math.cos(a - 0.04), r0 * math.sin(a - 0.04)), (r1 * math.cos(a - 0.015), r1 * math.sin(a - 0.015)),
           (r1 * math.cos(a + 0.015), r1 * math.sin(a + 0.015)), (r0 * math.cos(a + 0.04), r0 * math.sin(a + 0.04))]
    poly_slab('ray', [(x, z + AH - 0.65) for x, z in pts], -0.55, 0.04, GILT, 0.004)
ball((0, -0.62, AH + 0.38), 0.13, GILT, 3)                                     # boss at the crown
# valance: swagged velvet across the top with gold fringe
for k in range(5):
    x = -AW / 2 + 0.85 + k * (AW - 1.7) / 4
    o = ball((x, -0.5, AH + 0.02), 1.0, RED, 3); o.scale = (0.95, 0.2, 0.2)
    for t in range(14):
        cyl((x - 0.7 + t * 0.105, -0.58, AH - 0.36 - 0.06 * math.sin(math.pi * t / 13)), 0.012, 0.16, GILT, v=8)
# curtains, tied back with gold rope and tassels
CL = curtain(-1, -1.6, -AW / 2 + 0.15, AH - 0.1, 0.0, 1.5, 1.0, RED); CL.location.y = -0.45
CR = curtain(1, 1.6, AW / 2 - 0.15, AH - 0.1, 0.0, 1.5, 1.0, RED); CR.location.y = -0.45
for sx in (-1, 1):
    t = bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.03, location=(sx * (AW / 2 - 0.55), -0.6, 1.5), rotation=(D(90), 0, 0)); tor = bpy.context.object
    tor.scale = (1.0, 1.0, 0.5); tor.data.materials.append(GILT)
    ball((sx * (AW / 2 - 0.35), -0.66, 1.3), 0.07, GILT); cyl((sx * (AW / 2 - 0.35), -0.66, 1.12), 0.06, 0.28, GILT, v=24)

# marquee: lit canopy with a black letter board (titles are written by the TV)
MW, MH, MZ = 4.4, 0.8, 3.05
box((0, -0.42, MZ), (MW + 0.3, 0.18, MH + 0.3), GILT, 0.03)
box((0, -0.52, MZ), (MW, 0.04, MH), BLACK, 0.004)
for z in (MZ - MH / 2 + 0.24, MZ, MZ + MH / 2 - 0.24):                     # letter rails
    box((0, -0.545, z - 0.1), (MW - 0.1, 0.012, 0.012), mat('rail', (0.05, 0.05, 0.055), 0.4, 0.6), 0)
nb = 0
for i in range(26):                                                           # bulbs around the canopy
    x = -MW / 2 - 0.08 + i * (MW + 0.16) / 25
    for z in (MZ + MH / 2 + 0.08, MZ - MH / 2 - 0.08): ball((x, -0.53, z), 0.04, BULB, 1); nb += 1
for j in range(6):
    z = MZ - MH / 2 + j * MH / 5
    for x in (-MW / 2 - 0.08, MW / 2 + 0.08): ball((x, -0.53, z), 0.04, BULB, 1)
cu = bpy.data.curves.new('mq', 'FONT'); cu.body = 'THE NORTH POLE PICTURE HOUSE'; cu.align_x = 'CENTER'; cu.size = 0.13; cu.extrude = 0.01; cu.space_character = 1.2
try: cu.font = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Bodoni 72 Smallcaps Book.ttf')
except Exception: pass
t = bpy.data.objects.new('mq', cu); sc.collection.objects.link(t); t.location = (0, -0.56, MZ + MH / 2 + 0.24); t.rotation_euler = (D(90), 0, 0)
box((0, -0.5, MZ + MH / 2 + 0.27), (2.9, 0.06, 0.2), BLACK, 0.01)
t.data.materials.append(mat('mq_gold', (1.0, 0.75, 0.4), 0.3, 0.0, (1.0, 0.7, 0.35), 3.0))

# three gilded lobby-card frames (2:3) with picture lights
FW, FH, FZ, FX = 1.1, 1.65, 1.5, 1.62
frames = []
for k, x in enumerate((-FX, 0.0, FX)):
    big = 1.0; w, h = FW, FH; z = FZ
    box((x, 0.85, z), (w + 0.2, 0.08, h + 0.2), GILT, 0.035)
    box((x, 0.8, z), (w + 0.06, 0.04, h + 0.06), mat('mat_dark', (0.03, 0.02, 0.015), 0.6), 0.005)
    box((x, 0.78, z), (w, 0.02, h), CARD, 0)
    for sx in (-1, 1):                                                       # little deco ears on the frame
        poly_slab('ear', [(x + sx * (w / 2 + 0.1), z + h / 2 + 0.1), (x + sx * (w / 2 + 0.2), z + h / 2 + 0.2), (x + sx * (w / 2 + 0.02), z + h / 2 + 0.2)], 0.8, 0.05, GILT, 0.003)
    box((x, 0.74, z - h / 2 - 0.035), (0.6, 0.03, 0.11), GILT, 0.01)            # brass plaque on the frame (label written by the TV)
    cyl((x, 0.62, z + h / 2 + 0.22), 0.03, w * 0.7, GILT, rot=(0, D(90), 0))  # picture light
    ld = bpy.data.lights.new('pic', 'SPOT'); ld.energy = 120; ld.color = (1.0, 0.82, 0.6); ld.spot_size = D(70); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.1
    lo = bpy.data.objects.new('pic', ld); sc.collection.objects.link(lo); lo.location = (x, 0.45, z + h / 2 + 0.25); lo.rotation_euler = (D(25), 0, 0)
    frames.append((x, 0.77, z, w, h))
# velvet ropes on brass posts in front
for k, x in enumerate((-2.9, -1.0, 1.0, 2.9)):
    cyl((x, -1.6, 0.45), 0.035, 0.9, GILT); ball((x, -1.6, 0.93), 0.07, GILT); cyl((x, -1.6, 0.02), 0.16, 0.04, GILT)
for a, b in ((-2.9, -1.0), (1.0, 2.9)):
    pts = [Vector((a + (b - a) * u, -1.6, 0.86 - 0.28 * math.sin(math.pi * u))) for u in [i / 12 for i in range(13)]]
    cuv = bpy.data.curves.new('rope', 'CURVE'); cuv.dimensions = '3D'; cuv.bevel_depth = 0.03; cuv.bevel_resolution = 4
    sp = cuv.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    ro = bpy.data.objects.new('rope', cuv); sc.collection.objects.link(ro); ro.data.materials.append(ROPE)

# ---------------- light & camera ----------------
def area(loc, energy, col, size, tgt=(0, 0, 1.6)):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
    o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area((0, -3.5, 0.15), 260, (1.0, 0.62, 0.32), 6.0)                           # footlights
area((-4, -5, 5), 160, (1.0, 0.8, 0.6), 3.0)                                  # warm key
area((5, -4, 3), 70, (0.6, 0.7, 1.0), 4.0)                                    # cool fill
area((0, -1.0, 4.4), 120, (1.0, 0.75, 0.45), 4.0, (0, 0, 3.0))                # on the marquee and arch top
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.01, 0.01, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3
cd = bpy.data.cameras.new('c'); cd.lens = 32; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -9.2, 2.15); cam.rotation_euler = (D(88.5), 0, 0)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d_ in pr.devices: d_.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU?', ex)
sc.cycles.samples = int(os.environ.get('CIN_SAMPLES', '96')); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'
bpy.context.view_layer.update()
def scr(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return [round(v.x * 1920), round((1 - v.y) * 1080)]
info = {'board': scr((-MW / 2, -0.55, MZ + MH / 2)) + scr((MW / 2, -0.55, MZ - MH / 2)),
        'frames': [scr((x - w / 2, y, z + h / 2)) + scr((x + w / 2, y, z - h / 2)) for (x, y, z, w, h) in frames],
        'plaques': [scr((x - 0.3, 0.72, z - h / 2 + 0.02)) + scr((x + 0.3, 0.72, z - h / 2 - 0.09)) for (x, y, z, w, h) in frames]}
json.dump(info, open(os.path.join(OUT, 'cinema.json'), 'w'))
sc.render.filepath = os.path.join(OUT, 'cinema.png'); bpy.ops.render.render(write_still=True)
print('CINEMA DONE', info)
