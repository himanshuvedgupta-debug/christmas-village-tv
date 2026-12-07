"""A snowball bursting on impact (side view, ball travelling +x), transparent PNG frames at 30 fps, 1 px = 1/160 m to match
the snowball-fight lane on street 2. Packed snow breaks into a few chunks that arc and fall, a fan of fine powder sprays
back and sideways, and a soft mist blooms and fades. Chunks that reach the snow stop and melt into it.
Blender -b --factory-startup --python tools/blender/snowburst.py -- <out_dir> [preview]
"""
import bpy, math, os, sys, random
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); PREVIEW = len(argv) > 1
FPS, N = 30, 24; D = math.radians; sc = bpy.context.scene; R = random.Random(11)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
HIT = Vector((0.0, 0.0, 0.58)); G = 9.8


def mat(name, col, rough=0.8, sss=0.0, alpha=1.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Alpha'].default_value = alpha
    b.inputs['Sheen Weight'].default_value = 0.6
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m


def rock(r, m, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=HIT)
    o = bpy.context.object
    for v in o.data.vertices: v.co *= 0.75 + 0.45 * R.random()           # lumpy packed-snow chunk
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(m); return o


def fly(o, v, spin, t_end, shrink_from, ground=0.02):
    """Ballistic path with drag; stops on the ground and sinks/fades from shrink_from (s)."""
    p = HIT.copy(); vel = v.copy(); s0 = o.scale.copy(); landed = None
    for f in range(N + 1):
        t = f / FPS
        if f:
            for _ in range(4):
                dt = 1 / FPS / 4
                if landed is None:
                    vel.z -= G * dt; vel *= (1 - 1.6 * dt); p += vel * dt
                    if p.z <= ground: p.z = ground; landed = t
        o.location = p; o.rotation_euler = (spin[0] * t, spin[1] * t, spin[2] * t)
        k = 1.0
        if landed is not None: k = max(0.0, 1 - (t - landed) / 0.35)
        if t > shrink_from: k = min(k, max(0.0, 1 - (t - shrink_from) / max(0.05, t_end - shrink_from)))
        o.scale = s0 * max(0.001, k)
        o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('rotation_euler', frame=f + 1); o.keyframe_insert('scale', frame=f + 1)


snow = mat('chunk', (0.93, 0.95, 1.0), rough=0.7, sss=0.4)
# packed chunks: mostly thrown back toward the thrower and up, then they drop
for k in range(9):
    a = D(R.uniform(95, 250)); el = D(R.uniform(-15, 55)); sp = R.uniform(1.2, 2.6)
    v = Vector((math.cos(a) * math.cos(el), R.uniform(-0.6, 0.6), math.sin(el))) * sp
    fly(rock(R.uniform(0.025, 0.05), snow), v, (R.uniform(-9, 9), R.uniform(-9, 9), R.uniform(-9, 9)), 0.8, 0.55)
# fine powder grains: a wide fan, fast, drag-heavy, fading
grain = mat('grain', (0.95, 0.97, 1.0), rough=0.6, sss=0.3, emit=0.15)
for k in range(70):
    a = D(R.uniform(60, 300)); el = D(R.uniform(-30, 70)); sp = R.uniform(1.0, 3.6)
    v = Vector((math.cos(a) * math.cos(el), R.uniform(-1, 1), math.sin(el))) * sp
    fly(rock(R.uniform(0.006, 0.014), grain, sub=1), v, (0, 0, 0), R.uniform(0.35, 0.7), R.uniform(0.12, 0.3))
# mist: soft spheres that bloom outward and fade (alpha keyframed)
for k in range(14):
    m = mat('mist%d' % k, (0.96, 0.97, 1.0), rough=1.0, sss=0.0, alpha=0.0, emit=0.08)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=HIT)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    d = Vector((R.uniform(-1, 0.35), R.uniform(-0.4, 0.4), R.uniform(-0.35, 0.6))).normalized(); dist = R.uniform(0.08, 0.2)
    r1 = R.uniform(0.05, 0.1); nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    lw = nt.nodes.new('ShaderNodeLayerWeight'); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'
    nt.links.new(lw.outputs['Facing'], inv.inputs[1]); nt.links.new(inv.outputs[0], pw.inputs[0]); nt.links.new(pw.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], bs.inputs['Alpha'])
    a_ = mu.inputs[1]                                                   # soft edges: no visible sphere rims
    for f in range(N + 1):
        t = f / FPS; e = 1 - math.exp(-t / 0.12)
        o.location = HIT + d * dist * e + Vector((0, 0, -0.05 * t)); r = 0.02 + r1 * e; o.scale = (r, r, r * 0.85)
        a_.default_value = 0.0 if f == 0 else 0.7 * math.exp(-t / 0.18) * min(1.0, t / 0.03)
        o.keyframe_insert('location', frame=f + 1); o.keyframe_insert('scale', frame=f + 1); a_.keyframe_insert('default_value', frame=f + 1)

# night street light: cool moon key from above-left, warm shop glow from the right, soft sky fill
def light(kind, loc, energy, col, size=1.0):
    ld = bpy.data.lights.new('l', kind); ld.energy = energy; ld.color = col
    if kind == 'AREA': ld.size = size
    o = bpy.data.objects.new('l', ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (HIT - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('AREA', (-2, -3, 3.5), 160, (0.75, 0.82, 1.0), 2.5)
light('AREA', (2.5, -2, 1.2), 70, (1.0, 0.72, 0.45), 2.0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.25, 0.3, 0.55, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6

cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 1.6
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-0.15, -6, 0.55); cam.rotation_euler = (D(90), 0, 0)
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try: sc.render.engine = eng; break
    except Exception: pass
sc.eevee.taa_render_samples = 48
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = 256, 192     # 1.6 m x 1.2 m at 160 px/m
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.frame_start, sc.frame_end, sc.render.fps = 1, N, FPS
os.makedirs(OUT, exist_ok=True)
if PREVIEW:
    for f in (2, 4, 7, 12):
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, 'preview_%02d.png' % f); bpy.ops.render.render(write_still=True)
else: sc.render.filepath = os.path.join(OUT, 'b_'); bpy.ops.render.render(animation=True)
print('BURST DONE')
