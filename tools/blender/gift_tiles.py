"""3D wrapped-gift tiles for the shelf (one per app), transparent PNGs. EEVEE, procedural.
Run: Blender -b --factory-startup --python tools/blender/gift_tiles.py -- <out_dir>
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True)
D = math.radians
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
sc = bpy.context.scene

# key: file name -> (paper colour, stripe colour, ribbon colour, ribbon metal)
GIFTS = {
    'ride':        ((0.55, 0.36, 0.08), (0.75, 0.52, 0.14), (0.45, 0.03, 0.02), 0.0),
    'netflix':     ((0.42, 0.01, 0.01), (0.55, 0.03, 0.03), (0.85, 0.62, 0.2), 0.9),
    'primevideo':  ((0.01, 0.12, 0.35), (0.03, 0.2, 0.5), (0.85, 0.88, 0.92), 0.9),
    'youtube':     ((0.85, 0.83, 0.8), (0.75, 0.05, 0.04), (0.6, 0.02, 0.02), 0.0),
    'jiohotstar':  ((0.04, 0.05, 0.3), (0.2, 0.08, 0.45), (0.85, 0.62, 0.2), 0.9),
    'appletv':     ((0.02, 0.02, 0.025), (0.08, 0.08, 0.09), (0.85, 0.88, 0.92), 0.9),
    'spotify':     ((0.04, 0.35, 0.12), (0.06, 0.5, 0.18), (0.02, 0.02, 0.02), 0.2),
    'applemusic':  ((0.75, 0.12, 0.3), (0.85, 0.3, 0.45), (0.92, 0.9, 0.86), 0.0),
    'carols':      ((0.02, 0.2, 0.08), (0.75, 0.62, 0.3), (0.5, 0.03, 0.03), 0.0),
    'about':       ((0.35, 0.22, 0.12), (0.3, 0.18, 0.1), (0.75, 0.68, 0.55), 0.0),
}

def set_in(n, k, v):
    if k in n.inputs: n.inputs[k].default_value = v

def paper(name, c1, c2):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    set_in(b, 'Roughness', 0.35); set_in(b, 'Coat Weight', 0.25)
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'DIAGONAL'
    set_in(wv, 'Scale', 7.0); nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.75; nt.links.new(wv.outputs['Fac'], gt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(gt.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (*c1, 1); mx.inputs[7].default_value = (*c2, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m

def plain(name, c, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*c, 1)); set_in(b, 'Roughness', 0.25 if metal else 0.4); set_in(b, 'Metallic', metal); set_in(b, 'Sheen Weight', 0.5)
    return m

def cube(loc, scale, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = scale
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 4
    o.data.materials.append(m); return o

def torus(loc, R, r, m, rot):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=48, minor_segments=16)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

# lights + camera (shared)
def area(loc, e, c, size, tgt=(0, 0, 0.4)):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = e; ld.color = c; ld.size = size
    o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-2, -3, 3), 260, (1.0, 0.75, 0.5), 2.0)
area((2.5, 2, 2.5), 300, (0.55, 0.68, 1.0), 1.5)
area((0, -4, 0.6), 40, (1.0, 0.85, 0.7), 3.0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; set_in(w.node_tree.nodes['Background'], 'Color', (0.02, 0.025, 0.04, 1))
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.ortho_scale = 1.55
cam.location = (1.6, -3.2, 2.1); cam.rotation_euler = (Vector((0, 0, 0.42)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); sh = bpy.context.object; sh.is_shadow_catcher = True

sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('gpu', e)
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 600, 500
sc.render.image_settings.color_mode = 'RGBA'

made = []
for key, (c1, c2, rc, rm) in GIFTS.items():
    for o in made: o.hide_render = True
    made = []
    P = paper('paper_' + key, c1, c2); R = plain('ribbon_' + key, rc, rm)
    made.append(cube((0, 0, 0.36), (1.1, 0.8, 0.72), P, 0.03))                      # box
    made.append(cube((0, 0, 0.73), (1.16, 0.86, 0.08), P, 0.02))                    # lid
    made.append(cube((0, 0, 0.375), (0.14, 0.82, 0.76), R))                          # ribbon around
    made.append(cube((0, 0, 0.375), (1.12, 0.14, 0.76), R))
    made.append(cube((0, 0, 0.775), (0.15, 0.88, 0.02), R)); made.append(cube((0, 0, 0.775), (1.18, 0.15, 0.02), R))
    for sx in (-1, 1):                                                               # bow loops + tails
        o = torus((0.13 * sx, 0, 0.86), 0.12, 0.035, R, (D(90), D(25 * sx), 0)); o.scale = (1.0, 0.6, 1.0); made.append(o)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0.82)); k = bpy.context.object; k.data.materials.append(R); made.append(k)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, f'gift-{key}.png'); bpy.ops.render.render(write_still=True)
    print('GIFT', key)
