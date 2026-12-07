"""Marquee letters for the North Pole Picture House: white acrylic letter-board letters (DIN Condensed), lit from the bulbs above,
each with its own soft shadow on the felt. Rendered at exactly the size they appear on the TV's board, in two sizes, into one atlas.
Blender -b --factory-startup --python tools/blender/cinema_letters.py -- <atlas.png> <letters.js> <px per unit> <cap height u>... (small, big, medium)
The TV sets the letters on the board's rails with plain drawImage (no live scaling).
"""
import bpy, math, os, sys, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a = sys.argv[sys.argv.index('--') + 1:]; OUT, JS, PXU, CAPS = os.path.abspath(a[0]), os.path.abspath(a[1]), float(a[2]), [float(v) for v in a[3:]]
sc = bpy.context.scene; D = math.radians
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
FONT = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf')
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789·!'&:-.,?"
W = 2048; M = 8 / PXU                                                            # 6 px margin round every letter for its shadow

m = bpy.data.materials.new('acrylic'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.93, 0.9, 0.84, 1); b.inputs['Roughness'].default_value = 0.3; b.inputs['Coat Weight'].default_value = 0.6
b.inputs['Subsurface Weight'].default_value = 0.3; b.inputs['Emission Color'].default_value = (1.0, 0.82, 0.6, 1); b.inputs['Emission Strength'].default_value = 0.12


def glyph(ch, size):
    cu = bpy.data.curves.new('g', 'FONT'); cu.body = ch; cu.font = FONT; cu.size = size; cu.extrude = 0.006; cu.bevel_depth = 0.0015
    cu.align_x = 'LEFT'; cu.align_y = 'BOTTOM_BASELINE'
    o = bpy.data.objects.new('g', cu); sc.collection.objects.link(o); o.rotation_euler = (D(90), 0, 0); o.data.materials.append(m); return o
probe = glyph('H', 1.0); bpy.context.view_layer.update(); H1 = probe.dimensions.y; bpy.data.objects.remove(probe)

placed, x, z = [], 0.0, 0.0
for si, cap in enumerate(CAPS):
    size = cap / H1; rowh = cap * 1.45 + 2 * M
    if x > 0: x = 0.0; z -= rowh_prev
    for ch in CHARS:
        o = glyph(ch, size); bpy.context.view_layer.update(); w = max(o.dimensions.x, cap * 0.2)
        if x + w + 2 * M > W / PXU: x = 0.0; z -= rowh
        o.location = (x + M, 0, z - M - cap * 1.15); placed.append((si, ch, o, x, z, w, rowh, cap)); x += w + 2 * M + 0.01
    rowh_prev = rowh
H = int(math.ceil((-z + rowh_prev) * PXU)) + 2
bpy.ops.mesh.primitive_plane_add(size=1, location=(W / PXU / 2, 0.035, (-H / PXU) / 2), rotation=(D(90), 0, 0)); pl = bpy.context.object
pl.scale = (W / PXU + 1, H / PXU + 1, 1); pl.is_shadow_catcher = True
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = max(W, H) / PXU
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (W / PXU / 2, -5, -H / PXU / 2); cam.rotation_euler = (D(90), 0, 0)
ld = bpy.data.lights.new('k', 'SUN'); ld.energy = 5.0; ld.angle = D(8); ld.color = (1.0, 0.88, 0.7)           # the bulb row above: same light on every letter,
lo = bpy.data.objects.new('k', ld); sc.collection.objects.link(lo); lo.rotation_euler = (D(55), 0, 0)               # each shadow falls just below its letter
ld2 = bpy.data.lights.new('f', 'SUN'); ld2.energy = 0.8; ld2.angle = D(20); ld2.color = (1.0, 0.75, 0.5)          # warm footlight bounce from below
lo2 = bpy.data.objects.new('f', ld2); sc.collection.objects.link(lo2); lo2.rotation_euler = (D(130), 0, 0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.15
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.film_transparent = True; sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d_ in pr.devices: d_.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU?', ex)
sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
bpy.context.view_layer.update()


def px(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return v.x * W, (1 - v.y) * H
sizes = [{'cap': round(c * PXU, 1), 'g': {}} for c in CAPS]
for si, ch, o, x, z, w, rowh, cap in placed:
    x0, y0 = px((x, 0, z)); x1, y1 = px((x + w + 2 * M, 0, z - rowh)); bx, by = px(o.location)   # cell, then the letter's baseline origin
    il = px((o.location.x + min(c[0] for c in o.bound_box), 0, 0))[0]; ir = px((o.location.x + max(c[0] for c in o.bound_box), 0, 0))[0]   # the ink itself, not the advance
    X0, Y0 = int(round(x0)), int(round(y0))
    sizes[si]['g'][ch] = [X0, Y0, int(round(x1)) - X0, int(round(y1)) - Y0, round(il - X0, 1), round(by - Y0, 1), round(ir - il, 1)]   # sx sy sw sh, ink-left x / baseline y in cell, ink width
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
open(JS, 'w').write('/* generated by tools/blender/cinema_letters.py: marquee letter atlas (assets/cinema/letters.png) */\nwindow.CINE_LETTERS = ' + json.dumps({'sizes': sizes}) + ';\n')
print('LETTERS DONE', W, H)
