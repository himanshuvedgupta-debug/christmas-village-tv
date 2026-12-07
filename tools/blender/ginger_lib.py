import math
"""Gingerbread-village toolkit: wonky houses, frosting snow, icing trims, candy details. Procedural, shared by tiles and backgrounds."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

D = math.radians
sc = bpy.context.scene
PARTS = []
MATS = {}

def set_in(n, k, v):
    if k in n.inputs: n.inputs[k].default_value = v

# ---------------- materials ----------------
def M(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, sheen=0.0, coat=0.0, sss=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    set_in(b, 'Base Color', (*color, 1)); set_in(b, 'Roughness', rough); set_in(b, 'Metallic', metal)
    set_in(b, 'Sheen Weight', sheen); set_in(b, 'Coat Weight', coat); set_in(b, 'Subsurface Weight', sss)
    if emit: set_in(b, 'Emission Color', (*emit, 1)); set_in(b, 'Emission Strength', strength)
    MATS[name] = m; return m

def bumpify(m, scale, strength, detail=6.0):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', scale); set_in(nz, 'Detail', detail)
    bn = nt.nodes.new('ShaderNodeBump'); set_in(bn, 'Strength', strength)
    nt.links.new(nz.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m

def painted(name, color, rough=0.45):
    """Candy-paint walls with slight colour variation and soft bump."""
    if name in MATS: return MATS[name]
    import colorsys; h_, l_, s_ = colorsys.rgb_to_hls(*color)            # Whoville candy: push saturation, keep lightness
    color = colorsys.hls_to_rgb(h_, l_, min(1.0, s_ * 1.45 + 0.08))
    m = M(name, color, rough=rough, coat=0.25)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 3.0)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(nz.outputs['Fac'], mx.inputs[0])
    mx.inputs[6].default_value = (*[c * 0.82 for c in color], 1); mx.inputs[7].default_value = (*[min(1, c * 1.12) for c in color], 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return bumpify(m, 38, 0.22, 9)          # 7 hand-plastered walls

def gingerbread(name='gingerbread', color=(0.32, 0.14, 0.05)):
    """Baked cookie: warm brown with darker baked patches and a crumbly bump."""
    if name in MATS: return MATS[name]
    m = M(name, color, rough=0.75, sheen=0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 5.0); set_in(nz, 'Detail', 8)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(nz.outputs['Fac'], mx.inputs[0])
    mx.inputs[6].default_value = (color[0] * 0.6, color[1] * 0.55, color[2] * 0.5, 1); mx.inputs[7].default_value = (*[min(1, c * 1.25) for c in color], 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return bumpify(m, 140, 0.35, 10)

def stripes(name, c1, c2, turns=6.0, along=40.0):
    """Spiral candy-cane stripes around the object's Z axis."""
    if name in MATS: return MATS[name]
    m = M(name, c1, rough=0.25, coat=0.6); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'RADIAL'
    nt.links.new(tc.outputs['Object'], gr.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; nt.links.new(gr.outputs['Fac'], a.inputs[0]); a.inputs[1].default_value = turns
    z = nt.nodes.new('ShaderNodeMath'); z.operation = 'MULTIPLY'; nt.links.new(sep.outputs['Z'], z.inputs[0]); z.inputs[1].default_value = along
    nt.links.new(z.outputs[0], a.inputs[2])
    f = nt.nodes.new('ShaderNodeMath'); f.operation = 'FRACT'; nt.links.new(a.outputs[0], f.inputs[0])
    g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; nt.links.new(f.outputs[0], g.inputs[0]); g.inputs[1].default_value = 0.5
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(g.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (*c1, 1); mx.inputs[7].default_value = (*c2, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    MATS[name] = m; return m

def snow_mat():
    if 'snow' in MATS: return MATS['snow']
    m = M('snow', (0.95, 0.97, 1.0), rough=0.6, sss=0.5, sheen=0.4)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; set_in(b, 'Subsurface Radius', (0.6, 0.7, 1.0))
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); set_in(vo, 'Scale', 260.0)        # tiny ice-crystal glints
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = 0.035
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = 0.16   # cool self-glow: snow stays white under the warm lamps
    nt.links.new(vo.outputs['Distance'], gt.inputs[0]); nt.links.new(gt.outputs[0], add.inputs[0]); nt.links.new(add.outputs[0], b.inputs['Emission Strength'])
    set_in(b, 'Emission Color', (0.85, 0.92, 1.0, 1))
    return bumpify(m, 25, 0.18)


def fluffy_snow_mat():
    """Street snow: bright neutral white, soft powder shading, pillowy bump at three scales, fine ice sparkle."""
    if 'fluffy_snow' in MATS: return MATS['fluffy_snow']
    m = M('fluffy_snow', (0.97, 0.98, 1.0), rough=0.82, sss=0.6, sheen=0.8); MATS['fluffy_snow'] = m
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; set_in(b, 'Subsurface Radius', (0.7, 0.8, 1.0))
    tc = nt.nodes.new('ShaderNodeTexCoord'); prev = None
    for scale, strength, dist in ((2.2, 0.55, 0.12), (11.0, 0.3, 0.04), (70.0, 0.16, 0.012)):
        nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', scale); set_in(nz, 'Detail', 6.0); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        bn = nt.nodes.new('ShaderNodeBump'); set_in(bn, 'Strength', strength); set_in(bn, 'Distance', dist); nt.links.new(nz.outputs['Fac'], bn.inputs['Height'])
        if prev: nt.links.new(prev.outputs['Normal'], bn.inputs['Normal'])
        prev = bn
    nt.links.new(prev.outputs['Normal'], b.inputs['Normal'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); set_in(vo, 'Scale', 170.0); nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'LESS_THAN'; gt.inputs[1].default_value = 0.03; nt.links.new(vo.outputs['Distance'], gt.inputs[0])
    sp = nt.nodes.new('ShaderNodeMath'); sp.operation = 'MULTIPLY'; sp.inputs[1].default_value = 1.6; nt.links.new(gt.outputs[0], sp.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = 0.42; nt.links.new(sp.outputs[0], add.inputs[0])
    nt.links.new(add.outputs[0], b.inputs['Emission Strength']); set_in(b, 'Emission Color', (0.86, 0.92, 1.0, 1))
    return m

ICING = None
def icing_mat():
    return M('icing', (0.95, 0.94, 0.9), rough=0.3, coat=0.5, sss=0.2)
def warm_glass(strength=7.0):
    return M('warm_glass_%d' % int(strength * 10), (0.6, 0.25, 0.06), emit=(1.0, 0.38, 0.08), strength=strength)
def gold():
    return M('gold', (0.85, 0.6, 0.2), rough=0.25, metal=1.0)
def pine():
    return bumpify(M('pine', (0.02, 0.12, 0.05), rough=0.8, sheen=0.5), 90, 0.6)
def bulb(c):
    return M('bulb_%.1f_%.1f_%.1f' % c, c, emit=c, strength=9)     # coloured glass so AgX keeps the hue
BULB_COLS = [(1.0, 0.25, 0.2), (1.0, 0.8, 0.3), (0.35, 0.65, 1.0), (0.45, 1.0, 0.5), (1.0, 0.45, 0.8)]

# ---------------- object helpers ----------------
def keep(o, m=None, smooth=True, sub=0):
    if m is not None:
        o.data.materials.append(m)
    if smooth and hasattr(o.data, 'polygons'):
        for p in o.data.polygons: p.use_smooth = True
    if sub:
        md = o.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    PARTS.append(o); return o

def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

import bmesh as _bmx
def _prim(name, build, loc, rot=(0, 0, 0)):
    """Create a primitive with bmesh (no bpy.ops: ops rebuild the whole depsgraph and crawl in big scenes)."""
    bm = _bmx.new(); build(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    return o

def box(loc, size, m, rot=(0, 0, 0), sub=0, smooth=False):
    o = _prim('Cube', lambda bm: _bmx.ops.create_cube(bm, size=1.0, calc_uvs=True), loc, rot); o.scale = size
    return keep(o, m, smooth, sub)

def cyl(loc, r, h, m, verts=32, rot=(0, 0, 0)):
    o = _prim('Cylinder', lambda bm: _bmx.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r, depth=h, calc_uvs=True), loc, rot)
    return keep(o, m)

def cone(loc, r1, r2, h, m, verts=32, rot=(0, 0, 0), sub=0):
    o = _prim('Cone', lambda bm: _bmx.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r1, radius2=r2, depth=h, calc_uvs=True), loc, rot)
    return keep(o, m, verts > 6, sub)

def ball(loc, r, m, scale=(1, 1, 1), seg=20):
    o = _prim('Sphere', lambda bm: _bmx.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r, calc_uvs=True), loc)
    o.scale = scale; return keep(o, m)

def torus(loc, R, r, m, rot=(0, 0, 0)):
    def build(bm, M=48, N=14):
        vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
               for b in [2 * math.pi * j / N for j in range(N)]] for a in [2 * math.pi * i / M for i in range(M)]]
        for i in range(M):
            for j in range(N):
                bm.faces.new((vs[i][j], vs[(i + 1) % M][j], vs[(i + 1) % M][(j + 1) % N], vs[i][(j + 1) % N]))
    return keep(_prim('Torus', build, loc, rot), m)

def tube(points, r, m, radii=None, name='tube'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.resolution_u = 12
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, points)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = radii[i] if radii else 1.0
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.data.materials.append(m); PARTS.append(o); return o

# ---------------- the wonky house body ----------------
class House:
    """A leaning, bulging box. Front face is -Y. Provides surface positions for windows/doors."""
    def __init__(self, x, y, w, d, h, mat, bulge=0.1, lean=0.06, flare=0.0, segs=6, z0=0.0):
        self.x, self.y, self.w, self.d, self.h, self.bulge, self.lean, self.flare, self.z0 = x, y, w, d, h, bulge, lean, flare, z0
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=segs, use_grid_fill=True)
        for v in bm.verts:
            t = v.co.z + 0.5
            sx, sy = self.scale_at(t)
            v.co = Vector((v.co.x * w * sx + self.lean_at(t), v.co.y * d * sy, t * h))
        o = mesh_obj('house', bm); o.location = (x, y, z0)
        keep(o, mat, True, 1)
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.03; bv.segments = 2
        o.modifiers.move(1, 0)
        self.obj = o
    def scale_at(self, t):
        s = 1 + self.bulge * math.sin(math.pi * t) + self.flare * t
        return s, 1 + self.bulge * 0.6 * math.sin(math.pi * t) + self.flare * t * 0.6
    def lean_at(self, t):
        return self.lean * self.w * t * t
    def front(self, u, z, out=0.012):
        """World point on the front face: u in -0.5..0.5 across, z height."""
        t = max(0.0, min(1.0, (z - self.z0) / self.h)); sx, sy = self.scale_at(t)
        return Vector((self.x + u * self.w * sx + self.lean_at(t), self.y - self.d * sy / 2 - out, z))
    def top_center(self):
        return Vector((self.x + self.lean_at(1.0), self.y, self.z0 + self.h))
    def top_half(self):
        sx, sy = self.scale_at(1.0); return self.w * sx / 2, self.d * sy / 2

# ---------------- roofs and frosting snow ----------------
def frosting_cap(c, hw, hd, height, seed=0, drips=6):
    """Fluffy marshmallow snow cap: tall soft dome + two rings of big overlapping pillows overhanging the edges + drips."""
    rnd = random.Random(seed); S = snow_mat(); k_ = 1 + (hw + hd) * 0.25
    ball((c.x, c.y, c.z + height * 0.6), 1.0, S, scale=(hw * 1.18, hd * 1.2, height * 1.6), seg=32)
    for ring, (f, zoff, rs) in enumerate(((1.2, -0.02, 1.35), (0.85, height * 0.6, 1.1))):
        n = int((14 + (hw + hd) * 18) * (1 if ring == 0 else 0.7))
        for k in range(n):
            a = 2 * math.pi * (k + rnd.random() * 0.4) / n
            px, py = math.cos(a), math.sin(a); m = max(abs(px), abs(py)); px, py = px / m, py / m
            r = rnd.uniform(0.07, 0.13) * k_ * rs
            ball((c.x + px * hw * f, c.y + py * hd * (f + 0.02), c.z + zoff + rnd.uniform(-0.01, 0.04)), r, S, scale=(1.3, 1.3, 0.9), seg=16)
    for k in range(drips):
        u = rnd.uniform(-0.85, 0.85)
        ball((c.x + u * hw, c.y - hd * 1.22, c.z - rnd.uniform(0.05, 0.14)), rnd.uniform(0.035, 0.06), S, scale=(0.85, 0.85, 2.0), seg=12)

def gable(c, hw, hd, rise, mat, seed=0):
    """Steep gable roof (ridge along X) with frosting along the ridge and eaves."""
    bm = bmesh.new(); ox, oy = hw + 0.06, hd + 0.08
    v = [bm.verts.new(p) for p in ((-ox, -oy, 0), (ox, -oy, 0), (ox * 0.9, 0, rise), (-ox * 0.9, 0, rise), (-ox, oy, 0), (ox, oy, 0))]
    for f in ((0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2), (0, 4, 5, 1)): bm.faces.new([v[i] for i in f])
    o = mesh_obj('roof', bm); o.location = c; keep(o, mat, False)
    sl = o.modifiers.new('sol', 'SOLIDIFY'); sl.thickness = 0.04
    S = snow_mat(); rnd = random.Random(seed)
    # snow blanket that follows both slopes: slightly larger prism, thickened and heavily bevelled for soft rounded edges
    bm = bmesh.new(); sx_, sy_ = ox + 0.035, oy + 0.05
    v = [bm.verts.new(p) for p in ((-sx_, -sy_, 0), (sx_, -sy_, 0), (sx_ * 0.92, 0, rise + 0.02), (-sx_ * 0.92, 0, rise + 0.02), (-sx_, sy_, 0), (sx_, sy_, 0))]
    for f in ((0, 1, 2, 3), (3, 2, 5, 4)): bm.faces.new([v[i] for i in f])
    sn = mesh_obj('roof_snow', bm); sn.location = (c.x, c.y, c.z + 0.035); keep(sn, S, True)
    so = sn.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.11; so.offset = 1.0
    bv = sn.modifiers.new('bv', 'BEVEL'); bv.width = 0.055; bv.segments = 6; bv.limit_method = 'NONE'
    for k in range(int(ox * 18)):
        u = -ox + 2 * ox * k / max(1, int(ox * 18) - 1)
        ball((c.x + u, c.y - oy - 0.035, c.z + 0.05), rnd.uniform(0.065, 0.1), S, scale=(1.3, 1.15, 0.9), seg=14)
        ball((c.x + u * 0.92, c.y, c.z + rise + 0.11), rnd.uniform(0.065, 0.1), S, scale=(1.2, 1.4, 0.9), seg=14)
        ball((c.x + u * 0.95, c.y - oy * 0.5, c.z + rise * 0.55 + 0.12), rnd.uniform(0.05, 0.08), S, scale=(1.4, 1.2, 0.6), seg=12)
    for k in range(5):
        u = rnd.uniform(-ox * 0.8, ox * 0.8)
        ball((c.x + u, c.y - oy - 0.045, c.z - rnd.uniform(0.02, 0.06)), rnd.uniform(0.02, 0.032), S, scale=(0.8, 0.8, 1.8), seg=10)

def icing_scallops(c, hw, hd, z, depth=0.035, per=0.11, r=0.016):
    """Piped royal-icing scallops around the top of a house (front and sides)."""
    pts = []
    corners = [(-hw, -hd), (hw, -hd), (hw, hd)]
    for (x0, y0), (x1, y1) in zip(corners[:-1], corners[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(2, int(L / per))
        for k in range(n * 2 + 1):
            t = k / (n * 2.0)
            pts.append(Vector((c.x + x0 + (x1 - x0) * t, c.y + y0 + (y1 - y0) * t - (0.012 if y0 == y1 == -hd else 0), z - (depth if k % 2 else 0))))
    tube(pts, r, icing_mat(), name='icing')

def chimney(p, h=0.35, w=0.12, mat=None, tilt=8):
    o = box((p.x, p.y, p.z + h / 2), (w, w, h), mat or gingerbread('brick_ginger', (0.36, 0.12, 0.07)), rot=(0, D(tilt), 0), sub=1)
    frosting_cap(Vector((p.x + math.sin(D(tilt)) * h / 2, p.y, p.z + h)), w * 0.6, w * 0.6, 0.05, drips=0)
    return o

# ---------------- facade details ----------------
def arched_window(hs, u, z, w, h, frame=None, wreath=False, glow=7.0, shape='arch'):
    p = hs.front(u, z)
    G = warm_glass(glow); F = frame or icing_mat()
    if shape == 'round':
        cyl((p.x, p.y, p.z), w / 2, 0.02, G, 32, rot=(D(90), 0, 0)); torus((p.x, p.y - 0.008, p.z), w / 2, 0.018, F, rot=(D(90), 0, 0))
        box((p.x, p.y - 0.01, p.z), (0.016, 0.01, w * 0.95), F); box((p.x, p.y - 0.01, p.z), (w * 0.95, 0.01, 0.016), F)
    else:
        box((p.x, p.y, p.z), (w, 0.02, h), G)
        cyl((p.x, p.y, p.z + h / 2), w / 2, 0.02, G, 32, rot=(D(90), 0, 0))
        pts = [Vector((p.x - w / 2 - 0.01, p.y - 0.01, p.z - h / 2))]
        for k in range(9):
            a = math.pi - math.pi * k / 8
            pts.append(Vector((p.x + (w / 2 + 0.01) * math.cos(a), p.y - 0.01, p.z + h / 2 + (w / 2 + 0.01) * math.sin(a))))
        pts.append(Vector((p.x + w / 2 + 0.01, p.y - 0.01, p.z - h / 2)))
        tube(pts, 0.017, F, name='frame')
        box((p.x, p.y - 0.01, p.z - h / 2 - 0.02), (w + 0.07, 0.05, 0.03), F)             # sill
        box((p.x, p.y - 0.012, p.z + 0.02), (0.014, 0.01, h + w / 2), F)                 # mullion
        ball((p.x, p.y - 0.03, p.z - h / 2 + 0.005), 0.03, snow_mat(), scale=(w * 10, 1.0, 0.5), seg=12)   # snow on sill
    if wreath:
        wreath_at(Vector((p.x, p.y - 0.03, p.z + (h / 2 + w / 2 + 0.07 if shape != 'round' else w / 2 + 0.08))), 0.07)

def wreath_at(p, R=0.08):
    torus(p, R, R * 0.38, pine(), rot=(D(90), 0, 0))
    for k in range(8):
        a = 2 * math.pi * k / 8
        ball((p.x + R * math.cos(a), p.y - R * 0.3, p.z + R * math.sin(a)), R * 0.14, bulb(BULB_COLS[k % 5]), seg=8)
    red = M('ribbon_red', (0.6, 0.02, 0.02), rough=0.35, sheen=0.6)
    for sx in (-1, 1):
        ball((p.x + sx * R * 0.25, p.y - R * 0.35, p.z - R * 0.85), R * 0.22, red, scale=(1.4, 0.6, 1.0), seg=10)

def round_door(hs, u, w, h, color=(0.05, 0.22, 0.1), wreath=True):
    p = hs.front(u, h / 2)
    dm = wood('door_%.2f' % color[0], color)
    box((p.x, p.y, h / 2 - w / 4), (w, 0.04, h - w / 2), dm)
    cyl((p.x, p.y, h - w / 2), w / 2, 0.04, dm, 32, rot=(D(90), 0, 0))
    ball((p.x + w * 0.3, p.y - 0.03, h * 0.45), 0.018, gold())
    if wreath: wreath_at(Vector((p.x, p.y - 0.04, h * 0.72)), w * 0.24)
    box((p.x, p.y - 0.06, 0.04), (w + 0.12, 0.14, 0.05), snow_mat(), sub=1)
    awning(Vector((p.x, hs.front(u, h + 0.07, out=0.0).y - 0.015, h + 0.07)), w * 2.3, w * 0.9)   # anchored to the wall at awning height (walls bulge)

def wood(name, color):
    """Painted planks: vertical grain bands + bump."""
    if name in MATS: return MATS[name]
    m = M(name, color, rough=0.5, coat=0.2); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    wv = nt.nodes.new('ShaderNodeTexWave'); set_in(wv, 'Scale', 9.0); set_in(wv, 'Distortion', 3.0); set_in(wv, 'Detail', 4.0)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(wv.outputs['Fac'], mx.inputs[0])
    mx.inputs[6].default_value = (*[c * 0.7 for c in color], 1); mx.inputs[7].default_value = (*[min(1, c * 1.15) for c in color], 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    bn = nt.nodes.new('ShaderNodeBump'); set_in(bn, 'Strength', 0.25); nt.links.new(wv.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return m

def awning_mat():
    """Red/cream canvas stripes running down the awning (object X bands)."""
    if 'awning' in MATS: return MATS['awning']
    m = M('awning', (0.85, 0.08, 0.06), rough=0.65, sheen=0.4); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 14.0; nt.links.new(sep.outputs['X'], mu.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(mu.outputs[0], fr.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; nt.links.new(fr.outputs[0], gt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(gt.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (0.85, 0.08, 0.06, 1); mx.inputs[7].default_value = (0.98, 0.92, 0.8, 1); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    MATS['awning'] = m; return m

def awning(c, w, depth):
    """Scalloped, striped canvas awning sloping out from the wall, snow on top."""
    am = awning_mat()
    o = box((c.x, c.y - depth / 2, c.z), (w, depth, 0.02), am, rot=(D(-22), 0, 0))
    n = max(5, int(w / 0.09))
    for k in range(n):
        x = c.x - w / 2 + (k + 0.5) * w / n
        ball((x, c.y - depth * 0.95, c.z - depth * 0.42), w / n * 0.55, am, scale=(1, 0.35, 0.8), seg=10)
    ball((c.x, c.y - depth * 0.45, c.z + 0.04), 1.0, snow_mat(), scale=(w * 0.5, depth * 0.45, 0.035), seg=16)
    return o

def candy_cane(p, h=0.5, r=0.025, flip=1):
    S = stripes('cane', (0.85, 0.05, 0.05), (0.95, 0.94, 0.9), 2.0, 40)
    cyl((p.x, p.y, p.z + h / 2), r, h, S, 16)
    pts = [Vector((p.x + flip * 0.06 * (1 - math.cos(a)), p.y, p.z + h + 0.06 * math.sin(a))) for a in [k * math.pi / 6 for k in range(7)]]
    tube(pts, r, S, name='cane_hook')

def gumdrops(p, n=5, spread=0.4, seed=1):
    rnd = random.Random(seed)
    for k in range(n):
        c = rnd.choice(((0.9, 0.1, 0.1), (0.1, 0.7, 0.2), (1.0, 0.75, 0.1), (0.6, 0.2, 0.9), (1.0, 0.4, 0.7)))
        m = bumpify(M('gum_%.1f%.1f%.1f' % c, c, rough=0.35, coat=0.6, sss=0.5), 400, 0.2)
        ball((p.x + rnd.uniform(-spread, spread), p.y + rnd.uniform(-0.05, 0.05), p.z + 0.03), 0.045, m, scale=(1, 1, 0.8), seg=12)

def garland(p0, p1, sag=0.08, n=10, r=0.02):
    pts = [Vector(p0).lerp(Vector(p1), k / 8.0) - Vector((0, 0, sag * math.sin(math.pi * k / 8.0))) for k in range(9)]
    tube(pts, r, pine(), name='garland')
    for k in range(n):
        t = (k + 0.5) / n; q = Vector(p0).lerp(Vector(p1), t) - Vector((0, 0, sag * math.sin(math.pi * t) + r * 1.2))
        ball(q, r * 0.75, bulb(BULB_COLS[k % 5]), seg=8)

STREET = False
def snow_base(w, d, seed=3):
    if STREET: return
    S = snow_mat(); rnd = random.Random(seed)
    ball((0, 0, 0.0), 1.0, S, scale=(w / 2, d / 2, 0.09), seg=40)
    for k in range(7):
        ball((rnd.uniform(-w / 2, w / 2) * 0.85, rnd.uniform(-d / 2, d / 2) * 0.6, 0.04), rnd.uniform(0.08, 0.16), S, scale=(1.6, 1.2, 0.5), seg=14)

def clear():
    for o in PARTS:
        o.hide_render = True; o.hide_viewport = True
    PARTS.clear()

# ---------------- app emblems (front-facing badges on the -Y side) ----------------
import bmesh as _bm
def _flat(name, pts2d, p, m, depth=0.006):
    """Extruded flat polygon from 2D (x, z) points, placed at p facing -Y."""
    bm = _bm.new(); vs = [bm.verts.new((x, 0, z)) for x, z in pts2d]; f = bm.faces.new(vs)
    r = _bm.ops.extrude_face_region(bm, geom=[f]); ev = [e for e in r['geom'] if isinstance(e, _bm.types.BMVert)]
    _bm.ops.translate(bm, vec=(0, depth, 0), verts=ev)
    o = mesh_obj(name, bm); o.location = (p.x, p.y - depth - 0.004, p.z); keep(o, m, False); return o

def _text(s, p, size, m, depth=0.004):
    bpy.ops.object.text_add(location=(p.x, p.y - 0.01, p.z), rotation=(D(90), 0, 0))
    t = bpy.context.object; t.data.body = s; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = size; t.data.extrude = depth
    t.data.materials.append(m); PARTS.append(t); return t

def emblem(kind, p, r=0.11, rim=True):
    r = r * 1.45
    WHITE = M('emb_white', (1, 1, 1), emit=(1, 0.98, 0.95), strength=3.5)
    GOLDE = M('emb_gold', (1, 0.75, 0.3), emit=(1.0, 0.72, 0.28), strength=4)
    bgcol = {'n': (0.015, 0.012, 0.012), 'play': (0.95, 0.94, 0.9), 'prime': (0.0, 0.12, 0.32), 'star': (0.03, 0.04, 0.22),
             'apple': (0.02, 0.02, 0.025), 'spotify': (0.07, 0.62, 0.27), 'note': (0.85, 0.12, 0.3), 'train': (0.12, 0.05, 0.02),
             'bell': (0.05, 0.15, 0.08), 'lantern': (0.12, 0.05, 0.02)}[kind]
    bg = M('emb_bg_' + kind, bgcol, rough=0.25, coat=0.8)
    cyl((p.x, p.y, p.z), r, 0.03, bg, 40, rot=(D(90), 0, 0))
    if rim: torus((p.x, p.y - 0.012, p.z), r, r * 0.12, gold(), rot=(D(90), 0, 0))
    q = Vector((p.x, p.y - 0.018, p.z)); s = r / 0.11
    if kind == 'n':
        NR = M('n_red', (0.9, 0.03, 0.05), emit=(1.0, 0.04, 0.06), strength=4.5); ND = M('n_dark', (0.45, 0.01, 0.02), emit=(0.6, 0.02, 0.03), strength=2)
        for sx in (-1, 1): box((q.x + sx * 0.042 * s, q.y, q.z), (0.026 * s, 0.008, 0.15 * s), ND)
        box((q.x, q.y - 0.004, q.z), (0.028 * s, 0.008, 0.162 * s), NR, rot=(0, D(-29), 0))
    elif kind == 'play':
        box((q.x, q.y, q.z), (0.15 * s, 0.01, 0.105 * s), M('yt_red', (0.9, 0.02, 0.02), emit=(1.0, 0.05, 0.04), strength=3.5), sub=2)
        _flat('play', [(-0.025 * s, -0.03 * s), (-0.025 * s, 0.03 * s), (0.035 * s, 0)], Vector((q.x, q.y - 0.01, q.z)), WHITE)
    elif kind == 'prime':
        _text('prime', Vector((q.x, q.y, q.z + 0.015 * s)), 0.055 * s, WHITE)
        pts = [Vector((q.x - 0.045 * s + 0.09 * s * k / 8, q.y - 0.012, q.z - 0.02 * s - 0.018 * s * math.sin(math.pi * k / 8))) for k in range(9)]
        tube(pts, 0.006 * s, M('prime_blue', (0.1, 0.65, 1.0), emit=(0.15, 0.65, 1.0), strength=4), name='smile')
        _flat('arrow', [(0, 0), (-0.016 * s, 0.006 * s), (-0.008 * s, -0.012 * s)], Vector((q.x + 0.047 * s, q.y - 0.012, q.z - 0.02 * s)), M('prime_blue', (0.1, 0.65, 1.0)))
    elif kind == 'star':
        pts = []
        for k in range(8):
            a = math.pi / 2 + k * math.pi / 4; rr = (0.075 if k % 2 == 0 else 0.022) * s
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        _flat('star', pts, q, GOLDE)
    elif kind == 'apple':
        for sx in (-1, 1): ball((q.x + sx * 0.022 * s, q.y, q.z - 0.008 * s), 0.038 * s, WHITE, scale=(1, 0.2, 1.05), seg=20)
        ball((q.x + 0.008 * s, q.y - 0.003, q.z + 0.052 * s), 0.016 * s, WHITE, scale=(1.4, 0.2, 0.7), seg=12).rotation_euler = (0, D(40), 0)
        ball((q.x + 0.055 * s, q.y - 0.006, q.z + 0.005 * s), 0.02 * s, bg, scale=(1, 0.3, 1), seg=16)       # the bite
    elif kind == 'spotify':
        BLK = M('spot_black', (0.01, 0.01, 0.01), rough=0.3)
        for k, (w, z) in enumerate(((0.12, 0.028), (0.095, 0.0), (0.072, -0.026))):
            pts = [Vector((q.x - w / 2 * s + w * s * t / 6, q.y - 0.008, q.z + z * s + 0.012 * s * math.sin(math.pi * t / 6))) for t in range(7)]
            tube(pts, (0.009 - k * 0.0015) * s, BLK, name='arc')
    elif kind == 'note':
        for dx in (-0.032, 0.03):
            ball((q.x + dx * s, q.y - 0.004, q.z - 0.035 * s), 0.019 * s, WHITE, scale=(1.25, 0.3, 0.9), seg=12)
            box((q.x + dx * s + 0.016 * s, q.y - 0.004, q.z + 0.005 * s), (0.008 * s, 0.006, 0.08 * s), WHITE)
        box((q.x, q.y - 0.004, q.z + 0.045 * s), (0.08 * s, 0.006, 0.018 * s), WHITE, rot=(0, D(-8), 0))
    elif kind == 'train':
        box((q.x - 0.01 * s, q.y, q.z), (0.07 * s, 0.006, 0.04 * s), GOLDE, sub=1)
        box((q.x + 0.035 * s, q.y, q.z + 0.012 * s), (0.03 * s, 0.006, 0.065 * s), GOLDE)
        box((q.x - 0.03 * s, q.y, q.z + 0.035 * s), (0.014 * s, 0.006, 0.03 * s), GOLDE)
        for dx in (-0.03, 0.0, 0.03): cyl((q.x + dx * s, q.y - 0.002, q.z - 0.03 * s), 0.013 * s, 0.006, GOLDE, 20, rot=(D(90), 0, 0))
    elif kind == 'bell':
        cone((q.x, q.y - 0.004, q.z), 0.045 * s, 0.018 * s, 0.07 * s, GOLDE, 24, rot=(D(90), 0, 0)).rotation_euler = (D(90), 0, 0)
        ball((q.x, q.y - 0.006, q.z - 0.04 * s), 0.012 * s, GOLDE, seg=10)
    elif kind == 'lantern':
        box((q.x, q.y, q.z), (0.04 * s, 0.006, 0.06 * s), M('emb_lamp', (1, 0.7, 0.3), emit=(1.0, 0.6, 0.2), strength=6))
        box((q.x, q.y - 0.003, q.z + 0.04 * s), (0.055 * s, 0.006, 0.012 * s), GOLDE); box((q.x, q.y - 0.003, q.z - 0.036 * s), (0.05 * s, 0.006, 0.012 * s), GOLDE)

# ---------------- real CC0 textures (Poly Haven), box-projected so no UVs are needed ----------------
import os as _os
TEX = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'assets-src', 'textures')
def tex_mat(name, folder, tint=None, scale=2.0, rough_mul=1.0, bump=1.0):
    """Textured material: diffuse (optionally tinted, keeping the grain), GL normal map and roughness, box projection."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(kind, non_color=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(_os.path.join(TEX, folder, kind + '.jpg'), check_existing=True)
        n.projection = 'BOX'; n.projection_blend = 0.25
        if non_color: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    d = img('diff')
    if tint:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(d.outputs['Color'], bw.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; nt.links.new(bw.outputs['Val'], g.inputs[0]); g.inputs[1].default_value = 2.2
        cm = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(g.outputs[0], cm.inputs[i]) for i in range(3)]
        nt.links.new(cm.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('rough', True); rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul
    nt.links.new(r.outputs['Color'], rm.inputs[0]); nt.links.new(rm.outputs[0], b.inputs['Roughness'])
    n = img('nor', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    set_in(b, 'Coat Weight', 0.15)
    MATS[name] = m; return m

def painted(name, color, rough=0.45):
    """Painted wooden siding with real plank grain, tinted to the building colour."""
    return tex_mat(name, 'blue_painted_planks', tint=color, scale=1.6)
def gingerbread(name='gingerbread', color=(0.32, 0.14, 0.05)):
    if name in MATS: return MATS[name]
    if 'brick' in name:
        return tex_mat(name, 'castle_brick_02_red', tint=None, scale=2.2)
    m = M(name, color, rough=0.75, sheen=0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise'); set_in(nz, 'Scale', 5.0); set_in(nz, 'Detail', 8)
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(nz.outputs['Fac'], mx.inputs[0])
    mx.inputs[6].default_value = (color[0] * 0.6, color[1] * 0.55, color[2] * 0.5, 1); mx.inputs[7].default_value = (*[min(1, c * 1.25) for c in color], 1)
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return bumpify(m, 140, 0.35, 10)
def door_wood(color):
    return tex_mat('door_%.2f%.2f' % color[:2], 'distressed_painted_planks', tint=color, scale=2.5, bump=1.5)
def frame_wood():
    return tex_mat('frame_wood', 'brown_planks_05', tint=(0.35, 0.22, 0.13), scale=3.0, bump=1.2)
def roof_tiles(color):
    return tex_mat('tiles_%.2f%.2f' % color[:2], 'clay_roof_tiles_02', tint=color, scale=1.8)

_icing_orig = icing_scallops
def icing_scallops(c, hw, hd, z, depth=0.035, per=0.11, r=0.016):
    """Icing scallops plus a dense string of coloured bulbs hanging at each dip."""
    _icing_orig(c, hw, hd, z, depth, per, r)
    corners = [(-hw, -hd), (hw, -hd), (hw, hd)]; k = 0
    for (x0, y0), (x1, y1) in zip(corners[:-1], corners[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(2, int(L / per))
        for j in range(n):
            t = (j + 0.5) / n
            ball((c.x + x0 + (x1 - x0) * t, c.y + y0 + (y1 - y0) * t - (0.02 if y0 == y1 == -hd else 0), z - depth - r * 2.6), r * 1.7, bulb(BULB_COLS[k % 5]), seg=8); k += 1

def round_door(hs, u, w, h, color=(0.4, 0.04, 0.03), wreath=True):
    """Arched wooden door: distressed painted planks, chunky wooden frame with iron studs, porthole window."""
    p = hs.front(u, h / 2)
    dm = door_wood(color); fr = frame_wood(); iron = M('iron_stud', (0.05, 0.05, 0.055), rough=0.35, metal=0.9)
    box((p.x, p.y, h / 2 - w / 4), (w, 0.04, h - w / 2), dm)
    cyl((p.x, p.y, h - w / 2), w / 2, 0.04, dm, 32, rot=(D(90), 0, 0))
    pts = [Vector((p.x - w / 2 - 0.02, p.y - 0.02, 0.0))]
    for k in range(13):
        a = math.pi - math.pi * k / 12
        pts.append(Vector((p.x + (w / 2 + 0.02) * math.cos(a), p.y - 0.02, h - w / 2 + (w / 2 + 0.02) * math.sin(a))))
    pts.append(Vector((p.x + w / 2 + 0.02, p.y - 0.02, 0.0)))
    tube(pts, w * 0.09, fr, name='door_frame')
    for k in range(10):
        a = math.pi - math.pi * k / 9
        ball((p.x + (w / 2 + 0.02) * math.cos(a), p.y - 0.02 - w * 0.08, h - w / 2 + (w / 2 + 0.02) * math.sin(a)), w * 0.022, iron, seg=8)
    pw = Vector((p.x, p.y - 0.03, h * 0.66))
    cyl(pw, w * 0.17, 0.02, warm_glass(3.0), 24, rot=(D(90), 0, 0))
    torus(pw + Vector((0, -0.01, 0)), w * 0.18, w * 0.035, frame_wood(), rot=(D(90), 0, 0))
    box(pw + Vector((0, -0.012, 0)), (w * 0.03, 0.01, w * 0.34), fr); box(pw + Vector((0, -0.012, 0)), (w * 0.34, 0.01, w * 0.03), fr)
    ball(pw + Vector((0, -0.01, w * 0.2)), 1.0, snow_mat(), scale=(w * 0.16, 0.03, w * 0.05), seg=12)
    ball((p.x + w * 0.32, p.y - 0.04, h * 0.42), 0.02, iron, seg=10)
    if wreath: wreath_at(Vector((p.x, p.y - 0.05, h * 0.36)), w * 0.2)
    box((p.x, p.y - 0.08, 0.04), (w + 0.16, 0.18, 0.06), tex_mat('step_stone', 'castle_wall_slates', scale=3.0), sub=0)
    ball((p.x, p.y - 0.1, 0.08), 1.0, snow_mat(), scale=(w * 0.6, 0.1, 0.03), seg=16)

# ---------------- a proper fir tree: layered drooping branches, snow clumps, glass baubles, lights, star ----------------
    awning(Vector((p.x, hs.front(u, h + 0.07, out=0.0).y - 0.015, h + 0.07)), w * 2.3, w * 0.9)   # striped scalloped awning over the door

def fir_tree(base, height=2.0, seed=7, lights=True):
    rnd = random.Random(seed); P = pine(); S = snow_mat()
    cyl((base.x, base.y, base.z + height * 0.06), height * 0.035, height * 0.12, frame_wood(), 12)
    tiers = 13
    for t in range(tiers):
        f = t / (tiers - 1); z = base.z + height * (0.1 + 0.82 * f); R = height * 0.36 * (1 - f) + height * 0.04
        nb = int(8 + 10 * (1 - f))
        for k in range(nb):
            a = 2 * math.pi * (k + rnd.random() * 0.5) / nb
            tip = Vector((base.x + R * math.cos(a), base.y + R * math.sin(a), z - R * 0.35))
            root = Vector((base.x, base.y, z + height * 0.02))
            mid = root.lerp(tip, 0.55) + Vector((0, 0, R * 0.08))
            tube([root, mid, tip], height * 0.03 * (1 - f * 0.5), P, radii=[1.4, 1.0, 0.35], name='branch')
            if rnd.random() < 0.7:
                ball(mid.lerp(tip, 0.4) + Vector((0, 0, height * 0.022)), height * 0.035 * (1 - f * 0.4), S, scale=(1.6, 1.2, 0.55), seg=10)
            if rnd.random() < 0.4:
                c = rnd.choice(((0.7, 0.03, 0.03), (0.85, 0.6, 0.15), (0.1, 0.3, 0.75), (0.75, 0.75, 0.8)))
                ball(tip - Vector((0, 0, height * 0.035)), height * 0.022, M('bauble_%.1f%.1f' % c[:2], c, rough=0.08, metal=0.85, coat=1.0), seg=12)
            if lights and rnd.random() < 0.6:
                ball(mid + Vector((0, 0, height * 0.012)), height * 0.009, bulb(rnd.choice(BULB_COLS)), seg=6)
    pts = []
    for k in range(5):
        a = math.pi / 2 + k * 2 * math.pi / 5
        pts += [(math.cos(a) * height * 0.07, math.sin(a) * height * 0.07), (math.cos(a + math.pi / 5) * height * 0.03, math.sin(a + math.pi / 5) * height * 0.03)]
    _flat('tree_star', pts, Vector((base.x, base.y, base.z + height * 0.98)), M('star_glow', (1, 0.8, 0.3), emit=(1.0, 0.78, 0.3), strength=10), depth=height * 0.02)
