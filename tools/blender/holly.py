"""Holly, the North Pole Express ticket master: a female elf built on the Blender Studio 'Snow' rig (CC-BY, Blender Foundation).

Reuses every helper from pip_snow.py (read-only: its MAIN block is not run), then dresses the rig as Holly:
auburn braids, freckles, pointed ears, navy-and-gold conductor coat with a skirted hem, the approved conductor cap,
red/cream striped stockings, little fur-cuffed boots, and a brass ticket punch in her left hand.
Same rig, same proportions and the same keyed 'ticket' motion as Aeris, so frame 26 is still the hold-up beat.

Run:
  stills:  Blender -b assets-src/rigs/snow/Snow/snow_v4.2.blend --python tools/blender/holly.py -- design/holly 64 front,side,face
  anim:    PIP_ANIM=ticket Blender -b ... --python tools/blender/holly.py -- design/holly-anim 32
Credit: Snow Rig (CC) Blender Foundation | studio.blender.org. Modified into "Holly".
"""
import os, sys, math
_here = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_here, 'pip_snow.py')).read()
_src = _src.split('# ======================= MAIN')[0]
_argv = sys.argv[sys.argv.index('--') + 1:]
if len(_argv) < 3: sys.argv += ['x'] * (3 - len(_argv))           # pip_snow's arg parsing wants <views>
os.environ.pop('PIP_HAT', None)
exec(compile(_src, os.path.join(_here, 'pip_snow.py'), 'exec'), globals())
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

HVIEWS = _argv[2].split(',') if len(_argv) > 2 else ['front', 'side']
AUBURN = (0.36, 0.085, 0.03)
V['hair'] = AUBURN; V['freckles'] = 0.8; V['rosy'] = 0.62; V['neck'] = (0.9, 1.22, 0.9)
NAVY, GOLDC = (0.022, 0.034, 0.12), (1.0, 0.66, 0.22)
STRIPE_RED, STRIPE_CREAM = (0.48, 0.03, 0.035), (0.86, 0.80, 0.66)

# ---------------- measuring the (rest-pose) body so clothes fit ----------------
def eval_verts(name):
    ob = bpy.data.objects[name]; dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
    me = ev.to_mesh(); out = [ev.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear(); return out

def slab(verts, z0, z1, cond=lambda v: True):
    return [v for v in verts if z0 <= v.z <= z1 and cond(v)]

def ellipse_fit(verts, z0, z1):
    s = slab(verts, z0, z1)
    xs = [abs(v.x) for v in s]; ys = [v.y for v in s]
    cy = (max(ys) + min(ys)) / 2
    return max(xs), (max(ys) - min(ys)) / 2, cy

# ---------------- mesh builders ----------------
def ring_mesh(name, rings, m, seg=96, solid=0.006, sub=2, fold=None):
    """rings: list of (z, rx, ry, cy). fold(t_ring, theta) -> radial multiplier. Open tube, solidified."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rows = []
    for i, (z, rx, ry, cy) in enumerate(rings):
        t = i / max(1, len(rings) - 1); row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg; f = fold(t, a) if fold else 1.0
            row.append(bm.verts.new((rx * f * math.cos(a), cy + ry * f * math.sin(a), z)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(seg):
            bm.faces.new((r0[j], r0[(j + 1) % seg], r1[(j + 1) % seg], r1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link_new(ob)
    if solid:
        so = ob.modifiers.new('solid', 'SOLIDIFY'); so.thickness = solid; so.offset = 1.0
    fin(ob, m, sub)
    return ob

# ---------------- face: ears, a small upturned nose, braids ----------------
def holly_face():
    head = bpy.data.objects['GEO-snow-head']
    for sx in (1, -1):
        tip = (0.131 * sx, 0.008, 1.656)
        pull(head, tip, 0.08, (0.13 * sx, 0.045, 0.085), cond=lambda c, sx=sx: c.x * sx > 0.104)      # slimmer, a little more upswept than Aeris
    pull(head, (0.0, -0.19, 1.565), 0.04, (0, 0.002, 0.006), cond=lambda c: c.y < -0.15)             # tiny button-nose tip lift
    hair = bpy.data.objects['GEO-snow-hair_base']                                                     # tuck the bun so the cap sits snugly
    mw = hair.matrix_world; inv = mw.inverted()
    keys = hair.data.shape_keys.key_blocks if hair.data.shape_keys else []
    for i, v in enumerate(hair.data.vertices):
        c = mw @ v.co
        if c.z > 1.74:
            nc = Vector((c.x * 0.85, c.y * 0.85 - 0.01, 1.74 + (c.z - 1.74) * 0.15))
            dl = inv.to_3x3() @ (nc - c); v.co += dl
            for kb in keys: kb.data[i].co += dl
    hair.data.update()

def hair_mat():
    m = new_mat('holly_braid', AUBURN, rough=0.42, sheen=0.6)
    nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; set_in(wv, 'Scale', 260.0); set_in(wv, 'Distortion', 4.0)
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    add_bump(m, wv.outputs['Fac'], 0.35, 0.0015)
    return m

def braids():
    """Two plaited auburn braids from behind the ears, resting forward over the shoulders, tied with gold ribbon bows."""
    hm = hair_mat(); ribbon = new_mat('holly_ribbon', (0.55, 0.03, 0.04), rough=0.4, sheen=0.4)
    gold = bpy.data.materials.get('cond_gold') or new_mat('cond_gold', GOLDC, rough=0.22, metal=1.0)
    out = []
    for sx in (1, -1):
        path = [Vector((0.118 * sx, 0.035, 1.635)), Vector((0.142 * sx, 0.02, 1.53)), Vector((0.16 * sx, -0.03, 1.43)),
                Vector((0.165 * sx, -0.085, 1.33)), Vector((0.158 * sx, -0.105, 1.24))]
        # sample the polyline evenly
        pts = []; N = 12
        L = [0.0]
        for a, b in zip(path, path[1:]): L.append(L[-1] + (b - a).length)
        for k in range(N):
            s = L[-1] * k / (N - 1)
            for i in range(len(path) - 1):
                if L[i] <= s <= L[i + 1] + 1e-9:
                    u = (s - L[i]) / max(1e-6, L[i + 1] - L[i]); pts.append(path[i].lerp(path[i + 1], u)); break
        for k, p in enumerate(pts[:-1]):
            d = (pts[k + 1] - p).normalized(); r = 0.031 - 0.009 * k / N
            side = d.cross(Vector((0, 1, 0))).normalized()
            for lobe in (1, -1):                                         # two interlocking lobes per plait step
                c = p + side * (0.36 * r * lobe * (1 if k % 2 else -1)) + d * 0.25 * r * (lobe + 1)
                o = sphere(c, 1.0, hm, scale=(r * 0.95, r * 0.8, r * 1.35), name='holly_head_braid', seg=24)
                q = d.to_track_quat('Z', 'Y'); o.rotation_euler = (q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(28 * lobe * (1 if k % 2 else -1)), 4, 'Y')).to_euler()
                out.append(o)
        end = pts[-1]; d = (pts[-1] - pts[-2]).normalized()
        tie = torus(end - d * 0.006, 0.017, 0.006, gold, name='holly_head_tie'); tie.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        for lobe in (1, -1):                                             # little red ribbon bow on the tie
            b = sphere(end - d * 0.004 + Vector((0.022 * lobe * sx, -0.016, 0.004)), 1.0, ribbon, scale=(0.022, 0.008, 0.013), name='holly_head_bow')
            b.rotation_euler = (0, math.radians(25 * lobe), 0)
        sphere(end + Vector((0, -0.016, 0)), 0.008, ribbon, name='holly_head_bow')
        tuft = tube([end, end + d * 0.03 + Vector((0.006 * sx, 0, 0)), end + d * 0.055 + Vector((0.004 * sx, -0.004, 0))], [1.0, 0.85, 0.2], 0.02, hm, 'holly_head_tuft')
    return out

# ---------------- outfit ----------------
def holly_outfit():
    navy = new_mat('holly_navy', NAVY, rough=0.62, sheen=0.7); knit(navy, 1100, 0.35, 0.18)
    assign('GEO-snow-shirt', navy)
    sleeve = new_mat('holly_sleeve', NAVY, rough=0.62, sheen=0.7); knit(sleeve, 1100, 0.35, 0.18)
    body = bpy.data.objects['GEO-snow-body']
    body.data.materials.append(sleeve); idx = len(body.material_slots) - 1
    body.material_slots[idx].link = 'OBJECT'; body.material_slots[idx].material = sleeve
    wx = abs((rig.matrix_world @ rig.data.bones['DEF-Wrist.L'].head_local).x)
    for p in body.data.polygons:
        c = body.matrix_world @ p.center
        if 0.17 < abs(c.x) < wx - 0.012 and c.z > 1.2: p.material_index = idx
    # striped stockings: rest-pose (Generated) coords so the stripes never swim when the legs move
    st = new_mat('holly_stocking', STRIPE_RED, rough=0.75, sheen=0.9)
    def stripes(nt, co):
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(sep.outputs['Z'], mul.inputs[0]); mul.inputs[1].default_value = 17.0
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'PINGPONG'; nt.links.new(mul.outputs[0], fr.inputs[0]); fr.inputs[1].default_value = 0.5
        sm = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(fr.outputs[0], sm.inputs['Value'])
        sm.inputs['From Min'].default_value = 0.22; sm.inputs['From Max'].default_value = 0.28
        return mix_rgb(nt, sm.outputs[0], STRIPE_RED, STRIPE_CREAM)
    color_by(st, stripes); knit(st, 900, 0.3, 0.35)
    assign('GEO-snow-pants', st)
    leather = new_mat('pip_boot', (0.20, 0.05, 0.035), rough=0.36)
    nz = leather.node_tree.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 400.0); add_bump(leather, nz.outputs['Fac'], 0.12)
    for o in ('GEO-snow-shoes_base', 'GEO-snow-shoes_parts'): assign(o, leather)
    assign('GEO-snow-shoes_bottom', new_mat('pip_sole', (0.03, 0.02, 0.015), rough=0.6))
    return navy, leather

def coat_pieces():
    """Rigid coat parts built in the rest pose and parented to bones: skirted hem, belt, collar, bow, buttons, boots."""
    gold = bpy.data.materials.get('cond_gold') or new_mat('cond_gold', GOLDC, rough=0.22, metal=1.0)
    brass = new_mat('pip_brass', (0.82, 0.58, 0.26), rough=0.25, metal=1.0)
    red = new_mat('holly_red', (0.55, 0.025, 0.035), rough=0.4, sheen=0.4)
    cream = new_mat('holly_fur', (0.93, 0.9, 0.84), rough=0.9, sheen=1.0)
    shirt = eval_verts('GEO-snow-shirt'); pants = eval_verts('GEO-snow-pants')
    # --- skirted coat hem: flares from the waist to mid-thigh, soft folds, gold band at the hem ---
    zt = 0.985
    rx0, ry0, cy0 = ellipse_fit(shirt + pants, zt - 0.02, zt + 0.02)
    print('HOLLY waist fit', round(rx0, 3), round(ry0, 3), round(cy0, 3))
    skirt_m = new_mat('holly_skirt', NAVY, rough=0.62, sheen=0.7)
    def skirt_col(nt, co):
        g, _ = band(nt, co, 0.705, 0.735, 0.0015)
        g2, _ = band(nt, co, 0.745, 0.751, 0.001)
        out = mix_rgb(nt, g, NAVY, GOLDC)
        return mix_rgb(nt, g2, out, GOLDC)
    color_by(skirt_m, skirt_col); knit(skirt_m, 1100, 0.35, 0.18)
    nt = skirt_m.node_tree; b = nt.nodes['Principled BSDF']                # gold band reads as metallic thread
    rings = []
    for i in range(9):
        t = i / 8.0; z = zt - (zt - 0.70) * t
        rings.append((z, rx0 + 0.008 + 0.085 * t ** 1.3, ry0 + 0.010 + 0.07 * t ** 1.3, cy0 + 0.006 * t))
    fold = lambda t, a: 1.0 + 0.045 * t ** 1.5 * math.sin(11 * a + 0.6) + 0.015 * t * math.sin(5 * a)
    sk = ring_mesh('holly_hip_skirt', rings, skirt_m, solid=0.008, fold=fold)
    # --- belt with a gold buckle ---
    rxb, ryb, cyb = ellipse_fit(shirt, 1.0, 1.04)
    ring_mesh('holly_hip_belt', [(1.0, rxb + 0.012, ryb + 0.012, cyb), (1.035, rxb + 0.012, ryb + 0.012, cyb)],
              new_mat('holly_belt', (0.02, 0.015, 0.012), rough=0.3), solid=0.005)
    yb = cyb - ryb - 0.02
    bk = torus((0, yb, 1.0175), 0.022, 0.0055, gold, rot=(D(90), 0, 0), name='holly_hip_buckle'); bk.scale = (1.25, 1, 0.85)
    # --- double row of gold buttons down the coat front ---
    for z in (1.08, 1.16, 1.24):
        for sx in (1, -1):
            x = 0.05 * sx
            fr = slab(shirt, z - 0.015, z + 0.015, lambda v, x=x: abs(v.x - x) < 0.015)
            y = min(v.y for v in fr) - 0.004 if fr else -0.13
            bt = sphere((x, y, z), 1.0, gold, scale=(0.013, 0.006, 0.013), name='holly_chest_btn' if z > 1.154 else 'holly_rib_btn')
    # --- red bow at the neckline ---
    for lobe in (1, -1):
        o = sphere((0.026 * lobe, -0.088, 1.37), 1.0, red, scale=(0.028, 0.012, 0.018), name='holly_chest_bow'); o.rotation_euler = (0, D(-18 * lobe), 0)
        o = sphere((0.012 * lobe, -0.085, 1.345), 1.0, red, scale=(0.009, 0.007, 0.024), name='holly_chest_bow'); o.rotation_euler = (0, D(25 * lobe), 0)
    sphere((0, -0.092, 1.37), 0.011, red, name='holly_chest_bow')
    # --- little boots: a snug leather shaft over the stocking with a cream fur cuff ---
    for sx, s_ in ((1, 'L'), (-1, 'R')):
        lx = 0.082 * sx
        rs = []
        for z in (0.085, 0.13, 0.18, 0.225):
            s = slab(pants, z - 0.015, z + 0.015, lambda v, sx=sx: v.x * sx > 0)
            r = max(math.hypot(v.x - lx, v.y - 0.012) for v in s) if s else 0.05
            rs.append((z, r + 0.006, r + 0.006, 0.012))
        print('HOLLY boot fit', s_, [round(r[1], 3) for r in rs])
        sh = ring_mesh(f'holly_shin{s_}_boot', rs, leather_mat(), solid=0.006)
        sh.location.x = lx
        top = rs[-1]
        fur = torus((lx, 0.012, top[0] + 0.004), top[1] + 0.006, 0.014, cream, name=f'holly_shin{s_}_fur'); fur.scale = (1, 1, 1.3)
        fuzz(fur, 2500, 0.006)

def leather_mat():
    return bpy.data.materials['pip_boot']

def holly_wrist_props():
    """Navy cuffs with gold rings at both wrists, and a brass ticket punch in the left hand."""
    gold = bpy.data.materials['cond_gold']; navy = bpy.data.materials['holly_sleeve']
    for side in ('L', 'R'):
        h = bone_world('DEF-Wrist.' + side); t = bone_world('DEF-Wrist.' + side, False); d = (t - h).normalized()
        q = d.to_track_quat('Z', 'Y').to_euler()
        c = torus(h - d * 0.014, 0.043, 0.017, navy, name='cuff_' + side); c.rotation_euler = q
        g = torus(h - d * 0.002, 0.046, 0.005, gold, name='cuff_' + side + '_gold'); g.rotation_euler = q
    brass = bpy.data.materials['pip_brass']; grip = new_mat('holly_grip', (0.35, 0.03, 0.03), rough=0.4)
    h = bone_world('DEF-Wrist.L'); t = bone_world('DEF-Wrist.L', False); d = (t - h).normalized()
    fwd = Vector((0, -1, 0)); side = d.cross(fwd).normalized()
    c = t + d * 0.035 + fwd * 0.012
    for s in (1, -1):                                           # two handles held in the fist, opening into the jaw below
        tube([c - d * 0.03 + side * 0.008 * s, c + side * 0.012 * s, c + d * 0.05 + side * 0.006 * s], [1, 1, 0.8], 0.0065,
             grip if s > 0 else brass, 'cuff_L_punch')
    j = c + d * 0.065
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.022, location=j, vertices=24)
    o = bpy.context.object; o.name = 'cuff_L_punchjaw'; o.rotation_euler = side.to_track_quat('Z', 'Y').to_euler(); fin(o, brass, 0)
    sphere(j + d * 0.012, 0.009, brass, name='cuff_L_punchhead')


def tilt_cap():
    """Sit the cap a touch higher and tipped back so her brows and fringe show (a jaunty, friendlier read)."""
    piv = Vector((0, 0.12, 1.675)); M = Matrix.Translation(piv) @ Matrix.Rotation(D(-9), 4, 'X') @ Matrix.Translation(-piv) @ Matrix.Translation((0, 0, 0.012))
    for ob in scene.objects:
        if ob.name.startswith('cap'): ob.matrix_world = M @ ob.matrix_world
    bpy.context.view_layer.update()

def fringe():
    """Sculpted side-swept fringe: one smooth hair shell shrink-fitted over the forehead, scalloped into three soft locks."""
    from mathutils.bvhtree import BVHTree
    hm = bpy.data.materials['holly_fringe'] if 'holly_fringe' in bpy.data.materials else new_mat('holly_fringe', AUBURN, rough=0.4, sheen=0.6)
    nt = hm.node_tree; uv = nt.nodes.new('ShaderNodeUVMap')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; set_in(wv, 'Scale', 38.0); set_in(wv, 'Distortion', 2.5); set_in(wv, 'Detail Scale', 2.0)
    nt.links.new(uv.outputs['UV'], wv.inputs['Vector']); add_bump(hm, wv.outputs['Fac'], 0.25, 0.001)
    head = bpy.data.objects['GEO-snow-head']; dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(head, dg)
    NU, NV = 48, 14; PH = D(64); ZT = 1.742
    def edge(u):                                                    # lower edge: high at her right part, sweeping low to her left, 3 scallops
        return 1.684 - 0.036 * u - 0.016 * abs(math.sin(u * 3 * math.pi)) + 0.006
    me = bpy.data.meshes.new('holly_fringe'); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); grid = []
    for i in range(NU + 1):
        u = i / NU; col = []
        for j in range(NV + 1):
            v = j / NV; z = ZT + (edge(u) - ZT) * v
            ph = PH * (1 - 2 * u) - D(10) * v * v                       # locks curve toward her left as they fall
            d = Vector((math.sin(ph), -math.cos(ph), 0.0)); C = Vector((0, -0.01, z))
            hit, nrm, _, _ = bvh.ray_cast(C + d * 0.6, -d)
            if hit is None: hit, nrm = C + d * 0.15, d
            t = (0.004 + 0.015 * (1 - v ** 1.6)) * (1 - 0.6 * abs(1 - 2 * u) ** 3) + 0.005 * (1 - v)
            col.append((bm.verts.new(hit + nrm * t), (u, v)))
        grid.append(col)
    for i in range(NU):
        for j in range(NV):
            f = bm.faces.new((grid[i][j][0], grid[i + 1][j][0], grid[i + 1][j + 1][0], grid[i][j + 1][0]))
            for lp, (uu, vv) in zip(f.loops, (grid[i][j][1], grid[i + 1][j][1], grid[i + 1][j + 1][1], grid[i][j + 1][1])):
                lp[uvl].uv = (uu, vv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('holly_head_fringe', me); link_new(ob)
    so = ob.modifiers.new('solid', 'SOLIDIFY'); so.thickness = 0.005; so.offset = 0.0; so.use_rim = True
    fin(ob, hm, 2)
    for sx in (1, -1):                                         # soft locks in front of the ears
        x = 0.116 * sx
        hit, nrm, _, _ = bvh.ray_cast(Vector((x * 4, -0.05, 1.66)), Vector((-sx, 0, 0)))
        p0 = (hit + nrm * 0.01) if hit else Vector((x, -0.02, 1.66))
        tube([p0 + Vector((0, 0, 0.04)), p0 + Vector((0.004 * sx, -0.006, -0.02)), p0 + Vector((0.0, -0.01, -0.07))], [1.0, 0.75, 0.3], 0.012,
             bpy.data.materials['holly_braid'], 'holly_head_lock')

def soften_face():
    """Rounder, younger 'feature animation' face: smaller nose, shorter chin, fuller cheeks."""
    head = bpy.data.objects['GEO-snow-head']
    pull(head, (0.0, -0.19, 1.56), 0.055, (0, 0.006, 0.004), cond=lambda c: c.y < -0.14, scale_from=(0.0, -0.17, 1.56), scale=-0.3)
    pull(head, (0.0, -0.13, 1.455), 0.075, (0, 0.004, 0.014), cond=lambda c: c.z < 1.50)
    for sx in (1, -1):
        pull(head, (0.072 * sx, -0.125, 1.515), 0.05, (0.006 * sx, -0.007, 0.002))

def lashes():
    """Tiny dark lash flicks at the outer corner of each upper lid."""
    ev = eval_verts('GEO-snow-eyes'); lm = new_mat('holly_lash', (0.03, 0.012, 0.008), rough=0.5)
    for sx in (1, -1):
        e = [v for v in ev if v.x * sx > 0]; c = sum(e, Vector()) / len(e)
        r = max((v - c).length for v in e)
        for k, (a, ln) in enumerate(((35, 0.012), (55, 0.015), (75, 0.013))):
            ang = D(a); base = c + Vector((sx * r * math.cos(ang) * 0.95, -r * 0.55, r * math.sin(ang) * 0.95))
            tip = base + Vector((sx * ln * 0.9, -0.004, ln * 0.55))
            tube([base, (base + tip) / 2 + Vector((0, -0.002, 0.002)), tip], [1.0, 0.7, 0.1], 0.0022, lm, 'holly_head_lash')

def big_eyes():
    """Larger irises read friendlier and more 'animated feature' (rig's own iris shape keys)."""
    for on in ('GEO-snow-eyes', 'GEO-snow-eye_anim'):
        ob = bpy.data.objects[on]
        for kb in ob.data.shape_keys.key_blocks:
            if kb.name.startswith('GrowIris'): kb.value = 0.7

def holly_lips():
    """Snow's lip materials are node groups (brown under the pale skin re-tone); give them a soft rosy Principled shader."""
    for name, col in (('snow.skin_upper_lip', (0.70, 0.22, 0.25)), ('snow.skin_lower_lip', (0.80, 0.29, 0.31))):
        m = bpy.data.materials.get(name)
        if not m: continue
        nt = m.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); set_in(b, 'Base Color', (*col, 1)); set_in(b, 'Roughness', 0.38)
        set_in(b, 'Subsurface Weight', 0.25); set_in(b, 'Subsurface Radius', (0.5, 0.2, 0.1))
        nt.links.new(b.outputs[0], out.inputs['Surface'])

# ---------------- parenting built-in-rest pieces ----------------
PARENT = (('holly_head_', 'Head'), ('cap', 'Head'), ('holly_chest_', 'DEF-Chest'), ('holly_rib_', 'DEF-RibCage'),
          ('holly_hip_', 'DEF-Hips'), ('holly_shinL_', 'DEF-Knee_2.L'), ('holly_shinR_', 'DEF-Knee_2.R'))

def parent_rest():
    bpy.context.view_layer.update()
    n = 0
    for ob in list(scene.objects):
        if ob.parent is not None: continue
        for pre, bone in PARENT:
            if ob.name.startswith(pre):
                mw = ob.matrix_world.copy(); ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = bone
                bpy.context.view_layer.update(); ob.matrix_world = mw; n += 1; break
    bpy.context.view_layer.update(); print('HOLLY parented', n)

def holly_neck():
    P['Neck'].scale = (0.9, 1.22, 0.9)                          # softer, shorter neck than Aeris

# ---------------- stills for approval ----------------
def holly_views():
    cd = bpy.data.cameras.new('pip_cam'); cam = bpy.data.objects.new('pip_cam', cd); link_new(cam); scene.camera = cam
    k = rig.scale.x; foot = rig.location.z; top = bone_world('Head', False).z
    mid = (foot + top) / 2 + 0.03; hz = bone_world('Head').z + 0.11 * k * HEAD_SCALE
    cfg = {
        'front': ((0.0, -3.6, mid + 0.05), (0, 0, mid), 62, (900, 1350)),
        'side':  ((3.6, -0.15, mid + 0.05), (0, 0, mid), 62, (900, 1350)),
        'threeq': ((1.6, -3.1, mid + 0.15), (0, 0, mid), 62, (900, 1350)),
        'face':  ((0.25, -1.25, hz + 0.03), (0, 0, hz), 85, (900, 1350)),
    }
    for v in HVIEWS:
        if v not in cfg: continue
        loc, look, lens, res = cfg[v]
        cam.location = loc; cd.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = int(res[0] * RES_SCALE), int(res[1] * RES_SCALE)
        scene.render.filepath = os.path.join(OUT, f'holly_{v}.png')
        bpy.ops.render.render(write_still=True); print('RENDERED', scene.render.filepath)

def ground_disc():
    snow = new_mat('holly_snow', (0.5, 0.56, 0.7), rough=0.55, sss=0.2)
    sole = min(v.z for v in eval_verts('GEO-snow-shoes_bottom'))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.9, depth=0.02, location=(0, 0, sole - 0.01), vertices=64); fin(bpy.context.object, snow, 0)

# ---------------- Holly's own motion: idle loop, and a ticket move that starts and ends in that idle ----------------
_pip_frame_pose, _pip_face_curve = frame_pose, face_curve

def holly_idle(f, n, R, L, add):
    """Standing idle (no STRAIGHT_ARMS: same arms as the ticket pose). Every term is periodic in n, so 48 -> 1 loops."""
    t = (f - 1) / float(n); w = 2 * math.pi * t
    add('FK-Chest', 1.4 * math.sin(w)); add('Head', 1.6 * math.sin(w + 0.7), 0, 1.2 * math.sin(w))     # breathing
    add('FK-UpperArm.L', 0, 0, 1.0 * math.sin(w + 1)); add('FK-UpperArm.R', 0, 0, -1.0 * math.sin(w + 2))
    add('Head', 0, 4 * math.sin(w), 4 * math.sin(w))                                                    # small curious head tilt

def frame_pose(kind, f, n, sit_drop):
    if kind not in ('idle', 'ticket'):
        return _pip_frame_pose(kind, f, n, sit_drop)
    R = {k: list(v) for k, v in POSE.items()}
    for k in ('FK-Thigh.L', 'FK-Thigh.R', 'FK-Knee.L', 'FK-Knee.R'): R[k] = [0.0, 0.0, 0.0]
    L = {'TORSO-Spine': [0.0, 0.0, 0.0]}
    def add(bone, x=0, y=0, z=0):
        r = R.setdefault(bone, [0.0, 0.0, 0.0]); r[0] += x; r[1] += y; r[2] += z
    holly_idle(f, n, R, L, add)
    if kind == 'ticket':                                   # approved present/ticket beats, plus a return to idle by frame 47
        b = POSE; home = 1 - seg(f, 38, 47)
        L['TORSO-Spine'][1] = 0.05 * math.sin(math.pi * (f - 1) / 9.0) if f <= 10 else 0.0             # hop of joy (0 at frame 1)
        back = seg(f, 1, 12) * (1 - seg(f, 12, 24)); fwd = seg(f, 14, 26) * home
        add('FK-UpperArm.R', -45 * back + 80 * fwd, 0, -12 * fwd)
        add('FK-Forearm.R', -55 * back + (-25 - b['FK-Forearm.R'][0]) * fwd)
        add('FK-Chest', 0, 0, 12 * back - 4 * fwd)
        add('Head', -3 * fwd, 0, 4 * fwd)
        if f > 26: add('FK-UpperArm.R', 3 * math.sin(2 * math.pi * (f - 26) / 22.0) * home)
    return R, L

def face_curve(kind, f, n):
    if kind not in ('idle', 'ticket'):
        return _pip_face_curve(kind, f, n)
    t = (f - 1) / float(n); w = 2 * math.pi * t
    smile, brow, lid, jaw = 0.007 + 0.002 * math.sin(w), 0.0, 0.0, 0.0
    if kind == 'idle':                                      # one soft blink per loop (frames 30-35)
        lid = -0.011 * math.sin(math.pi * min(1.0, max(0.0, (f - 30) / 5.0)))
    else:
        ex = seg(f, 8, 18) * (1 - seg(f, 36, 46))
        smile += 0.017 * ex; brow = 0.013 * ex; lid = 0.005 * ex; jaw = 15 * ex * (0.7 + 0.3 * math.sin(f * 0.9))
    d = {
        'ACT-Lips_Corner.L': (smile * 0.5, -smile * 0.3, smile), 'ACT-Lips_Corner.R': (-smile * 0.5, -smile * 0.3, smile),
        'MSTR-Eyebrow.L': (0, 0, brow), 'MSTR-Eyebrow.R': (0, 0, brow),
        'MSTR-Eyelid_Upper.L': (0, 0, lid), 'MSTR-Eyelid_Upper.R': (0, 0, lid),
    }
    return d, jaw

def hide_ticket_after(f):
    objs = [o for o in scene.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith(('tk_gold', 'tk_ink'))]
    vis(objs, f, False); print('HOLLY ticket hidden from frame', f, len(objs))

# ======================= HOLLY MAIN =======================
setup_render()
basic_lights()
holly_face()
soften_face()
skin(); tone_other_skin(); holly_lips(); big_eyes()
navy, leather = holly_outfit()
conductor_cap(0.0, -0.025)
tilt_cap()
braids()
fringe()

coat_pieces()
parent_rest()
pose()
smile()
holly_wrist_props()
curled_toes()

parent_and_scale()
report_arms()
ANIM = os.environ.get('PIP_ANIM', '')
if ANIM:
    animate(ANIM)
    if ANIM == 'ticket': hide_ticket_after(46)
    render_anim(ANIM)
else:
    ground_disc()
    holly_views()
