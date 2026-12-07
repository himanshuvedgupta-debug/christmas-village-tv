"""3D widget icons, rendered transparent.
  weather : glossy crescent moon, two puffy SSS clouds drifting across it in a seamless loop, twinkling stars  (frames)
  cat     : Yuki's head (white Angora, odd eyes, pink ears, red collar + gold bell), 3/4 portrait
  dog     : the village dog's head (scruffy brown, floppy ears, red collar), 3/4 portrait
Blender -b --factory-startup --python tools/blender/icons3d.py -- <kind> <out_dir> [frames]
"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ginger_lib as G
from ginger_lib import D

argv = sys.argv[sys.argv.index('--') + 1:]
KIND, OUT = argv[0], os.path.abspath(argv[1]); FR = int(argv[2]) if len(argv) > 2 else 0
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def furmat(name, col, scale=140, bump=0.45, sss=0.35):
    m = G.M(name, col, rough=0.85, sheen=1.0, sss=sss); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 10
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = bump
    nt.links.new(nz.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal']); return m


def cone(loc, r, d, m, rot):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r, depth=d, location=loc)
    o = bpy.context.object; o.rotation_euler = rot; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def ball(loc, sc_, m, seg=32): return G.ball(loc, 1.0, m, scale=sc_, seg=seg)


def light(kind, loc, energy, col, size=1.0, tgt=(0, 0, 0)):
    ld = bpy.data.lights.new(kind, kind); ld.energy = energy; ld.color = col
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new(kind, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


cam_loc, cam_tgt, lens = (0, -6, 0), (0, 0, 0), 50
if KIND == 'weather':
    moon = G.M('moon', (1.0, 0.78, 0.4), rough=0.35, emit=(1.0, 0.68, 0.28), strength=3.5, coat=0.6)
    nt = moon.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value = 7
    bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = 0.25
    nt.links.new(nz.outputs['Distance'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    # crescent = sphere minus offset sphere (boolean)
    ball((0.3, 0.4, 0.35), (0.85,) * 3, moon, 64)
    cloud = G.M('cloud', (1, 1, 1), rough=0.6, sss=0.6, sheen=0.6)
    def puff(cx, cz, s):
        root = bpy.data.objects.new('cloud', None); sc.collection.objects.link(root); root.location = (cx, -0.6, cz)
        for dx, dz, r in ((-0.55, 0, 0.38), (-0.1, 0.18, 0.52), (0.45, 0.05, 0.42), (0.85, -0.08, 0.3), (0.15, -0.12, 0.4)):
            o = G.ball((dx * s, 0, dz * s), 1.0, cloud, scale=(r * s, r * s * 0.9, r * s), seg=40)
            o.parent = root
        return root
    c1 = puff(-0.25, -0.45, 1.1); c2 = puff(1.05, 0.95, 0.5)
    star = G.M('star', (1, 1, 1), emit=(1, 0.95, 0.8), strength=12)
    stars = [G.ball(p, 1.0, star, scale=(0.045,) * 3, seg=10) for p in ((-1.35, 0.5, 1.15), (1.55, 0.5, -0.1), (-1.0, 0.5, -1.25))]
    N = max(FR, 1)
    for f in range(1, N + 1):
        u = 2 * math.pi * (f - 1) / N
        c1.location.x = -0.25 + 0.3 * math.sin(u); c1.location.z = -0.45 + 0.04 * math.sin(2 * u); c1.keyframe_insert('location', frame=f)
        c2.location.x = 1.05 - 0.2 * math.sin(u + 1.3); c2.keyframe_insert('location', frame=f)
        for k, s_ in enumerate(stars):
            v = 0.03 + 0.03 * max(0, math.sin(u * 2 + k * 2.1)); s_.scale = (v, v, v); s_.keyframe_insert('scale', frame=f)
    light('AREA', (-3, -4, 4), 900, (1.0, 0.9, 0.8), 3)
    light('AREA', (3, 2, -1), 500, (0.5, 0.65, 1.0), 3)
    lens = 40; cam_tgt = (0.2, 0, 0.1)
elif KIND == 'cat':
    fur = furmat('yfur', (0.97, 0.97, 0.95)); pink = G.M('pink', (0.95, 0.6, 0.65), rough=0.6, sss=0.3)
    ball((0, 0, 0), (0.62, 0.55, 0.52), fur)                         # head
    for sx in (-1, 1):
        ball((0.36 * sx, -0.18, -0.16), (0.24, 0.22, 0.22), fur)    # cheek ruffs
        cone((0.34 * sx, 0.05, 0.56), 0.24, 0.6, fur, (D(-8), D(22 * sx), 0))
        cone((0.34 * sx, -0.03, 0.54), 0.15, 0.42, pink, (D(-8), D(22 * sx), 0))
        eye = G.M('eye%d' % sx, (0.1, 0.45, 0.9) if sx < 0 else (0.9, 0.62, 0.12), rough=0.03, coat=1.0)
        ball((0.21 * sx, -0.47, 0.06), (0.12, 0.06, 0.1), eye)
        ball((0.21 * sx, -0.52, 0.06), (0.03, 0.02, 0.085), G.M('pupil', (0.01, 0.01, 0.01), rough=0.03))
        ball((0.25 * sx, -0.535, 0.1), (0.022, 0.01, 0.022), G.M('glint', (1, 1, 1), emit=(1, 1, 1), strength=6))
    ball((0, -0.56, -0.08), (0.17, 0.12, 0.12), fur)                 # muzzle
    ball((0, -0.62, -0.03), (0.055, 0.035, 0.04), pink)              # nose
    ball((0, 0.1, -0.62), (0.62, 0.5, 0.35), fur)                    # chest ruff
    bpy.ops.mesh.primitive_torus_add(major_radius=0.4, minor_radius=0.05, location=(0, -0.05, -0.42))
    t = bpy.context.object; t.rotation_euler = (D(78), 0, 0); t.data.materials.append(G.M('collar', (0.85, 0.04, 0.05), rough=0.3, coat=0.8))
    ball((0, -0.46, -0.55), (0.09,) * 3, G.M('bell', (1.0, 0.75, 0.3), rough=0.15, metal=1.0))
    cam_loc, cam_tgt, lens = (1.6, -5.2, 0.6), (0, 0, -0.02), 80
elif KIND == 'dog':
    fur = furmat('dfur', (0.62, 0.33, 0.13), scale=90, bump=0.5); belly = furmat('dbelly', (0.92, 0.8, 0.62), scale=90, bump=0.4)
    ear = furmat('dear', (0.4, 0.2, 0.08), scale=90); dark = G.M('dnose', (0.03, 0.02, 0.02), rough=0.2, coat=1.0)
    ball((0, 0, 0), (0.55, 0.52, 0.5), fur)
    ball((0, -0.5, -0.15), (0.3, 0.38, 0.24), belly)                 # snout
    ball((0, -0.86, -0.06), (0.1, 0.07, 0.08), dark)                 # nose
    ball((0, -0.62, -0.32), (0.16, 0.12, 0.07), G.M('tongue', (0.95, 0.4, 0.45), rough=0.4, sss=0.3))
    for sx in (-1, 1):
        e = ball((0.5 * sx, 0.05, -0.05), (0.14, 0.12, 0.42), ear); e.rotation_euler = (D(-10), D(-18 * sx), 0)
        ball((0.2 * sx, -0.42, 0.18), (0.075, 0.05, 0.08), G.M('deye', (0.05, 0.03, 0.02), rough=0.03, coat=1.0))
        ball((0.22 * sx, -0.465, 0.21), (0.016, 0.01, 0.016), G.M('glint', (1, 1, 1), emit=(1, 1, 1), strength=6))
        ball((0.2 * sx, -0.4, 0.3), (0.09, 0.03, 0.025), dark)       # brows
    ball((0, 0.1, -0.6), (0.55, 0.45, 0.3), fur)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.06, location=(0, -0.02, -0.45))
    t = bpy.context.object; t.rotation_euler = (D(78), 0, 0); t.data.materials.append(G.M('collar', (0.85, 0.04, 0.05), rough=0.3, coat=0.8))
    ball((0.0, -0.48, -0.6), (0.08, 0.025, 0.08), G.M('tag', (1.0, 0.75, 0.3), rough=0.15, metal=1.0))
    cam_loc, cam_tgt, lens = (-1.7, -5.0, 0.7), (0, -0.15, -0.08), 78
if KIND in ('cat', 'dog'):
    light('AREA', (-2.5, -4, 3), 700, (1.0, 0.88, 0.75), 3, (0, 0, 0))
    light('AREA', (2.5, 3, 2), 900, (0.55, 0.7, 1.0), 2, (0, 0, 0))
    light('AREA', (0, -5, -2), 150, (1.0, 0.8, 0.6), 4, (0, 0, 0))

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.25, 0.3, 0.6, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = lens; cam.location = cam_loc; cam.rotation_euler = (Vector(cam_tgt) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 48
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 256
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
os.makedirs(OUT, exist_ok=True)
if FR:
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad and ad.action:
            for fc in getattr(ad.action, 'fcurves', []):
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sc.frame_start, sc.frame_end = 1, FR; sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
else:
    sc.render.filepath = os.path.join(OUT, KIND + '.png'); bpy.ops.render.render(write_still=True)
print('ICON3D DONE', KIND)
