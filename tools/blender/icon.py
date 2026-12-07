"""Christmas Express app icon: a glass snow globe holding the village's own fir tree, a tiny glowing cottage and gifts,
on a gold-and-red base. Rendered on a transparent film; tools/icon_build.sh adds the frosted-glass tile behind it.
Blender -b --factory-startup --python tools/blender/icon.py -- <out_dir> [frames]
"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ginger_lib as G
from ginger_lib import D

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0]); FRAMES = int(argv[1]) if len(argv) > 1 else 0
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

# ---- inside the globe ----
G.snow_base(3.3, 3.0)
G.fir_tree(Vector((0.1, 0.3, 0.05)), 2.7, seed=3)
GIFTS = [((-0.85, -0.55), (0.85, 0.08, 0.07), 0.22), ((-0.45, -0.95), (0.2, 0.55, 0.85), 0.16), ((0.85, -0.7), (0.95, 0.75, 0.2), 0.2)]
for (x, y), c, s in GIFTS:
    G.box((x, y, s / 2 + 0.05), (s, s, s), G.M('gift%.1f' % x, c, rough=0.35, coat=0.6), rot=(0, 0, D(random.uniform(-25, 25))))
    G.box((x, y, s / 2 + 0.05), (s * 1.02, s * 0.2, s * 1.02), G.M('ribbon', (1, 0.95, 0.85), rough=0.3))

# ---- the globe: thin glass as fresnel reflection over transparency (robust in EEVEE) ----
gm = bpy.data.materials.new('globe'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.12
tr.inputs['Color'].default_value = (0.97, 0.99, 1.0, 1)
nt.links.new(lw.outputs['Fresnel'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
gm.blend_method = 'BLEND' if hasattr(gm, 'blend_method') else None
try: gm.surface_render_method = 'BLENDED'
except Exception: pass
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=2.05, location=(0, 0, 1.25))
gs = bpy.context.object; gs.data.materials.append(gm); bpy.ops.object.shade_smooth()

# ---- base: polished red lacquer drum with a gold band ----
red = G.M('base_red', (0.55, 0.02, 0.04), rough=0.25, coat=1.0)
gold = G.M('base_gold', (1.0, 0.72, 0.3), rough=0.22, metal=0.7)
G.cyl((0, 0, -0.55), 1.75, 0.9, red, 96)
G.cyl((0, 0, -0.12), 1.8, 0.14, gold, 96)
G.cyl((0, 0, -1.0), 1.95, 0.12, gold, 96)

# ---- magic: falling snow inside the globe + gold sparkle swirl around it ----
snowm = G.M('flake', (1, 1, 1), emit=(1, 1, 1), strength=1.5)
spark = G.M('spark', (1, 0.85, 0.5), emit=(1.0, 0.62, 0.15), strength=9)
rng = random.Random(5); N = max(FRAMES, 1)
flakes = []
for k in range(70):
    r = 1.75 * rng.random() ** 0.5; a = rng.uniform(0, 6.283)
    p = Vector((r * math.cos(a), r * math.sin(a), rng.uniform(0.2, 3.0)))
    fo = G.ball(p, 1.0, snowm, scale=(0.025,) * 3, seg=8); flakes.append((fo, p, rng.uniform(0, 1)))
sparks = []
for k in range(60):
    so = G.ball((0, 0, 0), 1.0, spark, scale=(0.012 + 0.045 * (1 - k / 60) ** 2,) * 3, seg=8); sparks.append((so, k / 60))
for f in range(1, N + 1):
    u = (f - 1) / N
    for ob, p, ph in flakes:                               # one seamless fall per loop, drifting
        z = 0.2 + ((p.z - 0.2 - 2.8 * (u + ph)) % 2.8)
        ob.location = (p.x + 0.08 * math.sin(6.283 * (u + ph)), p.y, z); ob.keyframe_insert('location', frame=f)
    for ob, t in sparks:                                   # a comet trail spiralling round the globe
        a = 6.283 * (u - t * 0.35); h = 1.25 + 1.4 * math.sin(a * 1.0 + 0.6)
        ob.location = (2.35 * math.cos(a), 2.35 * math.sin(a), h); ob.keyframe_insert('location', frame=f)
        ob.hide_render = False
for ob in bpy.data.objects:
    ad = ob.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, 'fcurves', []):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---- light: warm key, cool rim, glow inside ----
def light(kind, loc, energy, col, size=1.0, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(kind, kind); ld.energy = energy; ld.color = col
    if kind == 'AREA': ld.size = size
    else: ld.shadow_soft_size = size
    ob = bpy.data.objects.new(kind, ld); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = rot
light('AREA', (-4, -5, 6), 2500, (1.0, 0.85, 0.7), 4, (D(50), 0, D(-40)))
light('AREA', (5, 3, 4), 1800, (0.45, 0.6, 1.0), 3, (D(60), 0, D(125)))
light('POINT', (0, -0.8, 1.3), 120, (1.0, 0.7, 0.4), 0.5)
light('AREA', (0, -3, 7), 700, (1, 1, 1), 1.2, (D(25), 0, 0))     # crisp highlight on the glass
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.85, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9

cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 70; cam.location = (0, -13.5, 2.6); cam.rotation_euler = (D(84), 0, 0)
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 64 if not FRAMES else 24
try: sc.eevee.use_raytracing = True
except Exception: pass
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 1024
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
os.makedirs(OUT, exist_ok=True)
if FRAMES:
    sc.frame_start, sc.frame_end, sc.render.fps = 1, FRAMES, 24
    sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
else:
    sc.frame_set(1); sc.render.filepath = os.path.join(OUT, 'globe.png'); bpy.ops.render.render(write_still=True)
print('ICON DONE')
