"""Closed house curtain for the North Pole Picture House entrance: one half (left) of a pleated red velvet drape with a gold
fringe, the same velvet as cinema.py. The TV mirrors it for the right half and parts the two (transform only).
Blender -b --factory-startup --python tools/blender/cinema_curtain.py -- <out.jpg>
Writes a 980x1080 opaque image (the two halves overlap 40 px in the middle).
"""
import bpy, bmesh, math, os, sys
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1]); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
W, H = 9.8, 10.8                                                               # scene units = px / 100


def mat(name, col, rough=0.5, metal=0.0, sheen=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen
    return m
RED = mat('velvet', (0.3, 0.008, 0.015), 0.8, sheen=0.55); b = RED.node_tree.nodes['Principled BSDF']
b.inputs['Sheen Tint'].default_value = (1.0, 0.3, 0.25, 1); b.inputs['Sheen Roughness'].default_value = 0.35
GILT = mat('gilt', (1.0, 0.62, 0.22), 0.3, 1.0)

# the drape: deep vertical pleats, a little irregular, slightly swagged toward the hem
me = bpy.data.meshes.new('drape'); bm = bmesh.new(); nu, nv = 220, 60; grid = []
x0, x1, z0, z1 = -0.4, W + 0.4, -0.3, H + 0.3
for j in range(nv + 1):
    z = z0 + (z1 - z0) * j / nv; row = []
    for i in range(nu + 1):
        u = i / nu; x = x0 + (x1 - x0) * u
        ph = u * 2 * math.pi * 11 + 1.1 * math.sin(u * 7.3) + 0.6 * math.sin(u * 17.1 + 1.0)   # uneven pleat widths, like real cloth
        amp = 0.5 + 0.18 * math.sin(u * 13.0 + 2.0) + 0.12 * (1 - z / H)        # pleats a touch deeper near the hem
        row.append(bm.verts.new((x, amp * math.sin(ph) + 0.15 * math.sin(u * 2 * math.pi * 3), z)))
    grid.append(row)
for j in range(nv):
    for i in range(nu):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bm.to_mesh(me); bm.free(); dr = bpy.data.objects.new('drape', me); sc.collection.objects.link(dr); dr.data.materials.append(RED)
for p in dr.data.polygons: p.use_smooth = True
dr.modifiers.new('sub', 'SUBSURF').render_levels = 1

# gold bullion fringe along the hem
def surf(u, z):
    ph = u * 2 * math.pi * 11 + 1.1 * math.sin(u * 7.3) + 0.6 * math.sin(u * 17.1 + 1.0)
    return (0.5 + 0.18 * math.sin(u * 13.0 + 2.0) + 0.12 * (1 - z / H)) * math.sin(ph) + 0.15 * math.sin(u * 2 * math.pi * 3)
for k in range(420):                                                            # fine bullion strands, hanging just in front of the cloth
    x = x0 + (x1 - x0) * (k + 0.5) / 420; u = (x - x0) / (x1 - x0); y = surf(u, 0.4) - 0.06
    bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.5, location=(x, y, 0.35 - 0.03 * (k % 3)), vertices=6); bpy.context.object.data.materials.append(GILT)
for k in range(nu):                                                             # braid that follows the pleats
    u = (k + 0.5) / nu; x = x0 + (x1 - x0) * u
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(x, surf(u, 0.65) - 0.05, 0.65), segments=8, ring_count=6); bpy.context.object.data.materials.append(GILT)

cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = H
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (W / 2, -20, H / 2); cam.rotation_euler = (math.radians(90), 0, 0)


def light(kind, loc, rot, energy, col, size=1.0, spot=None):
    ld = bpy.data.lights.new('l', kind); ld.energy = energy; ld.color = col
    if kind == 'AREA': ld.size = size
    if kind == 'SPOT': ld.spot_size = spot; ld.spot_blend = 0.6; ld.shadow_soft_size = size
    o = bpy.data.objects.new('l', ld); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
light('AREA', (3.0, -9, 12), (50, 0, -15), 1100, (1.0, 0.78, 0.55), 5)               # soft house light from above
light('SPOT', (W - 1.5, -8, -2.5), (-65, 0, 0), 14000, (1.0, 0.68, 0.38), 1.0, math.radians(70))   # footlights: brightest low and toward centre stage
light('AREA', (W + 5, -5, 5.5), (90, 0, 50), 900, (1.0, 0.74, 0.5), 3)            # raking warm light across the seam so its folds model
light('AREA', (W / 2, -4, 0.2), (80, 0, 0), 350, (1.0, 0.8, 0.5), 12)               # footlight strip catching the gold fringe
light('AREA', (-4, -6, 6), (90, 0, -60), 250, (0.6, 0.65, 1.0), 4)                # cool rim from the outer side so the folds read
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.01, 0.01, 1)
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d_ in pr.devices: d_.use = True
    sc.cycles.device = 'GPU'
except Exception as ex: print('GPU?', ex)
sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 980, 1080
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 86
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('CURTAIN DONE', OUT)
