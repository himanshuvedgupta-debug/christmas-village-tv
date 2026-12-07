"""Extra gingerbread shops for the other big US / UK TV apps (shown only on TVs that have the app installed).
Same kit, materials and tile lighting as ginger_tiles.py. Importing this module adds the builders to ginger_tiles.BUILD,
so village_bg.py can place them on a street exactly like the original shops.
Run: Blender -b --factory-startup --python tools/blender/ginger_shops_more.py -- <out_dir> <samples> <key[,key...]|all>
"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__':
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
import ginger_lib as G
import ginger_tiles as T
from ginger_lib import D

FONTS = '/System/Library/Fonts/Supplemental/'
FACE = (D(90), 0, 0)


def glow(name, col, s=3.0):
    return G.M(name, col, emit=col, strength=s, rough=0.35)


def txt(s, p, size, m, font='Arial Black.ttf', depth=0.006, rot=FACE):
    """Extruded lettering facing -Y, centred on p."""
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = size; cu.extrude = depth
    try: cu.font = bpy.data.fonts.load(FONTS + font, check_existing=True)
    except Exception as e: print('font', font, e)
    o = bpy.data.objects.new('txt', cu); G.sc.collection.objects.link(o); o.location = (p.x, p.y - depth - 0.004, p.z); o.rotation_euler = rot
    o.data.materials.append(m); G.PARTS.append(o); return o


def badge(p, r, col, rim=True):
    """Round gold-rimmed shop badge facing -Y; returns the point just in front of its face."""
    G.cyl((p.x, p.y, p.z), r, 0.03, G.M('bdg_%.2f%.2f%.2f' % col, col, rough=0.25, coat=0.8), 40, rot=FACE)
    if rim: G.torus((p.x, p.y - 0.012, p.z), r, r * 0.12, G.gold(), rot=FACE)
    return Vector((p.x, p.y - 0.018, p.z))


def board(p, w, h, col, frame=True):
    """Flat sign board with a gold frame; returns the point in front of its face."""
    G.box((p.x, p.y, p.z), (w, 0.03, h), G.M('brd_%.2f%.2f%.2f' % col, col, rough=0.3, coat=0.6), sub=1)
    if frame:
        for z in (p.z - h / 2, p.z + h / 2): G.box((p.x, p.y - 0.012, z), (w + 0.03, 0.02, 0.022), G.gold())
        for x in (p.x - w / 2, p.x + w / 2): G.box((x, p.y - 0.012, p.z), (0.022, 0.02, h + 0.03), G.gold())
    return Vector((p.x, p.y - 0.017, p.z))


def star5(p, R, m, depth=0.006):
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5; rr = R if k % 2 == 0 else R * 0.42
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return G._flat('star', pts, p, m, depth)


class Face:
    """A flat front plane (no geometry) so door/window helpers can be placed on round towers."""
    def __init__(self, x, y, w): self.x, self.y, self.w = x, y, w
    def front(self, u, z, out=0.012): return Vector((self.x + u * self.w, self.y - out, z))


def bulbs_row(x0, x1, y, z, n, col=(1.0, 0.85, 0.5)):
    for k in range(n): G.ball((x0 + (x1 - x0) * k / max(1, n - 1), y, z), 0.016, G.bulb(col), seg=8)


SIGN_FILL = 0.9, 0.72                    # lettering fills 84 % of the board's width (or 60 % of its height): big enough to read from the sofa
def shop_sign(p, w, h, words, col=(0.012, 0.012, 0.018), snow=True, bulbs=True, gap=0.035):
    """The street's standard shop sign: a dark gold-framed board with big, bold, lit lettering (high contrast, moderate glow so the
    film bloom doesn't smear thin strokes). words = [(text, colour, font, strength)], set on one line and scaled to fill the board."""
    G.box((p.x, p.y, p.z), (w, 0.03, h), G.M('signbrd_%.2f%.2f%.2f' % col, col, rough=0.75), sub=0)   # matte: no reflections behind the letters
    for z in (p.z - h / 2, p.z + h / 2): G.box((p.x, p.y - 0.012, z), (w + 0.03, 0.02, 0.025), G.gold())
    for x in (p.x - w / 2, p.x + w / 2): G.box((x, p.y - 0.012, p.z), (0.025, 0.02, h + 0.03), G.gold())
    q = Vector((p.x, p.y - 0.017, p.z))
    objs = [txt(t, Vector((q.x, q.y, q.z)), 0.1, glow('sign_%s_%.2f%.2f%.2f' % (t, c[0], c[1], c[2]), c, st), f, depth=0.008) for t, c, f, st in words]
    bpy.context.view_layer.update()
    ws = [o.dimensions.x for o in objs]; hs_ = max(o.dimensions.y for o in objs)
    tot = sum(ws) + gap * (len(objs) - 1)
    k = min(SIGN_FILL[0] * w / max(1e-4, tot), SIGN_FILL[1] * h / max(1e-4, hs_))
    x = q.x - (sum(ws) * k + gap * (len(objs) - 1)) / 2
    for o, w_ in zip(objs, ws):
        o.data.size = 0.1 * k; o.location.x = x + w_ * k / 2; x += w_ * k + gap
    if bulbs: bulbs_row(p.x - w / 2 + 0.03, p.x + w / 2 - 0.03, q.y - 0.006, p.z + h / 2 + 0.03, max(7, int(w / 0.075)))
    if snow: G.ball((p.x, p.y, p.z + h / 2 + 0.035), 1.0, G.snow_mat(), scale=(w / 2 + 0.02, 0.05, 0.03), seg=20)
    return q


# ---------------- Disney+: storybook castle-cottage ----------------
def b_disneyplus():
    G.snow_base(2.0, 1.4)
    WALL = G.painted('castle_white', (0.78, 0.82, 0.95)); NAVY = G.painted('castle_navy', (0.04, 0.07, 0.32))
    hs = G.House(0, 0.1, 1.0, 0.72, 0.95, WALL, bulge=0.05, lean=0.03, flare=0.03)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.55, NAVY, seed=21)
    for sx in (-1, 1):                                                        # two round turrets with pointed roofs and gold finials
        x = sx * 0.62
        G.cyl((x, 0.02, 0.62), 0.19, 1.24, WALL, 24)
        G.torus((x, 0.02, 1.24), 0.2, 0.035, G.icing_mat())
        G.cone((x, 0.02, 1.52), 0.25, 0.01, 0.58, NAVY, 24)
        G.cone((x, 0.02, 1.33), 0.26, 0.17, 0.12, G.snow_mat(), 24)          # snow skirt on the cone
        G.ball((x, 0.02, 1.83), 0.035, G.gold(), seg=12)
        G.box((x + 0.07, 0.02, 1.92), (0.12, 0.005, 0.06), G.M('pennant', (0.85, 0.08, 0.1)))
        G.cyl((x, 0.02, 1.9), 0.006, 0.16, G.gold(), 8)
        G.arched_window(Face(x, 0.02 - 0.19, 0.38), 0, 0.85, 0.1, 0.14, glow=2.6)
    G.round_door(hs, 0, 0.32, 0.5, color=(0.05, 0.1, 0.4))
    for u in (-0.3, 0.3): G.arched_window(hs, u, 0.55, 0.16, 0.24, frame=G.gold(), glow=2.6)
    tp = hs.top_center()
    for sx in (-1, 1): G.box((sx * 0.4, tp.y - hd - 0.1, tp.z + 0.08), (0.03, 0.4, 0.03), G.gold())   # brackets out to the sign
    q = shop_sign(Vector((tp.x, tp.y - hd - 0.3, tp.z + 0.24)), 1.3, 0.44, [('Disney+', (1, 1, 1), 'Georgia Bold Italic.ttf', 2.6)], col=(0.008, 0.02, 0.1), bulbs=False)
    arc = [Vector((q.x + 0.5 * math.cos(a), q.y - 0.006, q.z - 0.22 + 0.4 * math.sin(a))) for a in [D(170 - 160 * k / 20) for k in range(21)]]
    G.tube(arc, 0.008, glow('dp_arc', (0.6, 0.85, 1.0), 3.5), name='arc')    # the glowing arc over the name
    G.garland(hs.front(-0.48, 0.86, out=0.03), hs.front(0.48, 0.86, out=0.03), sag=0.08, n=10)
    for sx in (-1, 1): G.candy_cane(Vector((sx * 0.3, -0.58, 0.04)), 0.4, 0.022, flip=-sx)


# ---------------- HBO Max: black-and-gold art-deco picture palace ----------------
def b_hbomax():
    G.snow_base(2.0, 1.4)
    BLK = G.bumpify(G.M('deco_black', (0.03, 0.03, 0.045), rough=0.3, coat=0.7), 60, 0.1)
    hs = G.House(0, 0.08, 1.2, 0.78, 1.0, BLK, bulge=0.04, lean=0.02, flare=0.02)
    mid = G.House(0, 0.1, 0.8, 0.62, 0.28, BLK, bulge=0.03, lean=-0.02, z0=1.0)
    top = G.House(0, 0.12, 0.46, 0.46, 0.26, BLK, bulge=0.03, lean=0.02, z0=1.28)
    for h in (hs, mid): hw, hd = h.top_half(); G.icing_scallops(h.top_center(), hw, hd, h.top_center().z - 0.02)
    T.roof_frost(top, 0.12, 22)
    for u in (-0.46, -0.16, 0.16, 0.46):                                      # gold pilasters with stepped capitals
        p = hs.front(u, 0.5, out=0.01); G.box((p.x, p.y, 0.5), (0.04, 0.03, 0.98), G.gold())
        G.box((p.x, p.y - 0.01, 0.99), (0.07, 0.04, 0.04), G.gold())
    for u in (-0.31, 0.31): G.arched_window(hs, u, 0.5, 0.16, 0.42, frame=G.gold(), glow=2.6)
    G.round_door(hs, 0, 0.24, 0.5, color=(0.08, 0.08, 0.1), wreath=True)
    for k in range(7):                                                        # sunburst fan over the door
        a = D(25 + 130 * k / 6); c = hs.front(0, 0.72, out=0.02)
        G.box((c.x + 0.1 * math.cos(a), c.y, c.z + 0.1 * math.sin(a)), (0.012, 0.008, 0.13), G.gold(), rot=(0, D(90) - a, 0))
    shop_sign(mid.front(0, 1.22, out=0.08), 1.35, 0.46, [('HBO', (1, 1, 1), 'Arial Black.ttf', 2.6), ('max', (0.25, 0.5, 1.0), 'Arial Rounded Bold.ttf', 3.2)], gap=0.05)
    bulbs_row(-0.55, 0.55, hs.front(0, 0.95, out=0.05).y, 0.95, 15)
    G.box((0, -0.62, 0.06), (0.36, 0.5, 0.015), G.bumpify(G.M('carpet_blue', (0.02, 0.06, 0.35), rough=0.8, sheen=1.0), 200, 0.2))
    G.gumdrops(Vector((0.65, -0.5, 0.03)), 4, 0.15, 23)


# ---------------- Hulu: green chrome diner car ----------------
def b_hulu():
    G.snow_base(2.0, 1.4)
    GRN = G.M('diner_green', (0.06, 0.62, 0.3), rough=0.3, coat=0.8); CHROME = G.M('chrome', (0.9, 0.9, 0.92), metal=1.0, rough=0.15)
    G.box((0, 0.05, 0.12), (1.6, 0.8, 0.2), G.gingerbread(), sub=1)          # gingerbread plinth
    body = G.cyl((0, 0.05, 0.62), 0.42, 1.55, GRN, 40, rot=(0, D(90), 0)); body.scale = (1, 1.0, 0.95)
    G.box((0, 0.05, 0.44), (1.56, 0.86, 0.36), GRN, sub=1)                    # flat lower half, curved roof
    for z in (0.64, 0.28): G.box((0, -0.37, z), (1.58, 0.02, 0.035), CHROME)  # chrome bands
    for k in range(6):                                                        # row of glowing booth windows
        x = -0.62 + k * 0.248
        if abs(x) < 0.15: continue
        G.box((x, -0.37, 0.48), (0.17, 0.02, 0.2), G.warm_glass(2.8))
        G.box((x, -0.38, 0.48), (0.19, 0.01, 0.02), CHROME)
    G.box((0, -0.42, 0.42), (0.3, 0.12, 0.56), G.M('vestibule', (0.95, 0.92, 0.85), rough=0.4), sub=1)   # entrance vestibule
    G.box((0, -0.485, 0.38), (0.16, 0.01, 0.4), G.warm_glass(3.0))
    G.ball((0, -0.42, 0.72), 1.0, G.snow_mat(), scale=(0.2, 0.09, 0.04), seg=16)
    G.ball((0, 0.05, 1.03), 1.0, G.snow_mat(), scale=(0.78, 0.3, 0.08), seg=28)
    for sx in (-1, 1): G.cyl((sx * 0.45, -0.05, 1.2), 0.018, 0.36, CHROME, 10)
    shop_sign(Vector((0, -0.08, 1.55)), 1.4, 0.48, [('hulu', (0.11, 0.95, 0.51), 'Arial Rounded Bold.ttf', 3.0)])
    for sx in (-1, 1): G.candy_cane(Vector((sx * 0.28, -0.62, 0.04)), 0.36, 0.02, flip=-sx)
    G.gumdrops(Vector((0.62, -0.55, 0.03)), 4, 0.16, 31)


# ---------------- Peacock: teal townhouse shop with a six-colour feather fan in the gable ----------------
PEACOCK = ((1.0, 0.72, 0.0), (1.0, 0.42, 0.0), (0.92, 0.08, 0.22), (0.5, 0.2, 0.72), (0.1, 0.48, 0.95), (0.1, 0.72, 0.35))
def b_peacock():
    G.snow_base(2.0, 1.4)
    TEAL = G.painted('pk_teal_wall', (0.02, 0.3, 0.34)); ROOF = G.painted('pk_roof', (0.24, 0.07, 0.42))
    hs = G.House(0, 0.08, 1.2, 0.8, 1.1, TEAL, bulge=0.05, lean=-0.03, flare=0.03)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.62, ROOF, seed=43)
    tp = hs.top_center(); fc = Vector((tp.x, tp.y - hd - 0.02, tp.z + 0.06))          # the feather fan: six glowing panes in the gable
    for k, c in enumerate(PEACOCK):
        a = D(165 - 150 * k / 5)
        G.ball((fc.x + 0.17 * math.cos(a), fc.y, fc.z + 0.17 * math.sin(a)), 1.0, glow('pk_fan%d' % k, c, 2.2), scale=(0.055, 0.02, 0.1), seg=14).rotation_euler = (0, D(90) - a, 0)
    G.ball((fc.x, fc.y - 0.01, fc.z), 0.05, G.gold(), scale=(1, 0.4, 1), seg=12)
    G.chimney(tp + Vector((0.36, 0.15, 0.25)), 0.4, 0.12, tilt=6)
    sf = hs.front(0, 0.3, out=0.02)                                                  # cream shopfront: big lit window + red door
    G.box((sf.x, sf.y, 0.32), (1.12, 0.04, 0.6), G.icing_mat(), sub=1)
    G.box((sf.x - 0.2, sf.y - 0.025, 0.32), (0.58, 0.02, 0.42), G.warm_glass(2.8))
    for dx in (-0.39, -0.2, -0.01): G.box((sf.x + dx, sf.y - 0.04, 0.32), (0.015, 0.01, 0.42), G.gold())
    G.round_door(hs, 0.33, 0.24, 0.48, color=(0.85, 0.08, 0.2), wreath=True)
    shop_sign(Vector((sf.x, sf.y - 0.05, 0.86)), 1.25, 0.42, [('Peacock', (1, 1, 1), 'Arial Black.ttf', 2.6)])
    G.garland(hs.front(-0.5, 1.04, out=0.03), hs.front(0.5, 1.04, out=0.03), sag=0.06, n=12)
    for sx in (-1, 1): G.candy_cane(Vector((sx * 0.66, -0.55, 0.04)), 0.38, 0.022, flip=-sx)
    G.gumdrops(Vector((-0.6, -0.55, 0.03)), 5, 0.2, 41)


# ---------------- plain village cottages (gaps where a shop was taken off the street) ----------------
def cottage(wall, roof, seed, lean):
    G.snow_base(2.0, 1.4)
    hs = G.House(0, 0.08, 1.1, 0.78, 1.15, G.painted('cot_wall%d' % seed, wall), bulge=0.07, lean=lean, flare=0.04)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.6, G.painted('cot_roof%d' % seed, roof), seed=seed)
    G.chimney(hs.top_center() + Vector((-0.3, 0.15, 0.28)), 0.45, 0.12, tilt=-7)
    for u in (-0.27, 0.27): G.arched_window(hs, u, 0.82, 0.18, 0.2, glow=2.4, wreath=(u < 0))
    G.arched_window(hs, -0.27, 0.3, 0.2, 0.22, glow=2.6)
    G.round_door(hs, 0.27, 0.24, 0.46, color=(0.45, 0.06, 0.05), wreath=True)
    G.garland(hs.front(-0.48, 1.08, out=0.03), hs.front(0.48, 1.08, out=0.03), sag=0.07, n=11)
    for sx in (-1, 1): G.fir_tree(Vector((sx * 0.72, -0.3, 0.04)), 0.5, seed=seed + sx, lights=sx > 0)
def b_cottage_a(): cottage((1.0, 0.82, 0.35), (0.7, 0.08, 0.08), 101, 0.04)     # butter-yellow, red roof
def b_cottage_b(): cottage((0.15, 0.62, 0.62), (0.92, 0.9, 0.92), 102, -0.04)   # turquoise, white roof


# ---------------- Paramount+: blue alpine chalet under the peak ----------------
def b_paramountplus():
    G.snow_base(2.0, 1.4)
    BLUE = G.painted('chalet_blue', (0.03, 0.18, 0.55)); TIMB = G.frame_wood()
    hs = G.House(0, 0.08, 1.15, 0.8, 0.9, BLUE, bulge=0.05, lean=-0.03, flare=0.03)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.75, G.painted('chalet_roof', (0.25, 0.12, 0.05)), seed=33)
    for u in (-0.5, 0.5):
        p = hs.front(u, 0.45, out=0.01); G.box((p.x, p.y, 0.45), (0.05, 0.03, 0.9), TIMB)
    p = hs.front(0, 0.62, out=0.01); G.box((p.x, p.y, 0.62), (1.18, 0.03, 0.05), TIMB)
    G.box((p.x, p.y - 0.12, 0.6), (0.9, 0.22, 0.04), TIMB)                    # balcony with carved rail
    for k in range(10): G.box((p.x - 0.42 + 0.093 * k, p.y - 0.22, 0.69), (0.03, 0.02, 0.15), TIMB)
    G.box((p.x, p.y - 0.22, 0.77), (0.9, 0.03, 0.025), TIMB)
    G.ball((p.x, p.y - 0.12, 0.8), 1.0, G.snow_mat(), scale=(0.45, 0.1, 0.025), seg=16)
    G.round_door(hs, -0.2, 0.26, 0.46, color=(0.4, 0.05, 0.04))
    G.arched_window(hs, 0.3, 0.33, 0.2, 0.22, glow=2.6, wreath=False)
    G.chimney(hs.top_center() + Vector((-0.32, 0.15, 0.3)), 0.4, 0.12, tilt=-8)
    tp = hs.top_center()
    shop_sign(Vector((tp.x, tp.y - hd - 0.3, tp.z + 0.2)), 1.4, 0.42, [('Paramount+', (1, 1, 1), 'Arial Black.ttf', 2.6)], col=(0.0, 0.03, 0.18))
    q = badge(Vector((tp.x, tp.y - hd - 0.3, tp.z + 0.66)), 0.17, (0.0, 0.22, 0.85))
    W = glow('pp_white', (1, 1, 1), 3.5)
    G._flat('peak', [(-0.09, -0.06), (-0.03, 0.01), (-0.005, -0.01), (0.03, 0.045), (0.09, -0.06)], Vector((q.x, q.y, q.z - 0.02)), W)
    for k in range(7):                                                        # arc of stars over the mountain
        a = D(165 - 150 * k / 6); star5(Vector((q.x + 0.115 * math.cos(a), q.y, q.z - 0.02 + 0.1 * math.sin(a))), 0.014, W)
    G.box((q.x + 0.105, q.y - 0.008, q.z - 0.075), (0.035, 0.008, 0.009), W); G.box((q.x + 0.105, q.y - 0.008, q.z - 0.075), (0.009, 0.008, 0.035), W)
    for sx in (-1, 1): G.fir_tree(Vector((sx * 0.8, -0.35, 0.04)), 0.55, seed=5 + sx, lights=False)


# ---------------- Tubi: purple-and-yellow toy shop ----------------
def b_tubi():
    G.snow_base(2.0, 1.4)
    PUR = G.painted('tubi_purple', (0.32, 0.04, 0.78)); YEL = G.M('tubi_yellow', (1.0, 0.92, 0.05), rough=0.4, coat=0.4)
    hs = G.House(0, 0.08, 1.15, 0.78, 1.05, PUR, bulge=0.09, lean=0.06, flare=0.05)
    T.roof_frost(hs, 0.18, 52)
    aw = hs.front(0, 0.74, out=0.0)                                           # striped yellow awning, scalloped edge
    G.cyl((aw.x, aw.y - 0.12, aw.z), 0.15, 1.1, G.stripes('tubi_awning', (1.0, 0.9, 0.05), (0.32, 0.04, 0.78), 0.0, 0.0), 32, rot=(0, D(90), 0)).scale = (0.6, 1.0, 1)
    for k in range(9): G.ball((aw.x - 0.5 + k * 0.125, aw.y - 0.26, aw.z - 0.11), 0.055, YEL, scale=(1, 0.5, 0.7), seg=14)
    G.ball((aw.x, aw.y - 0.12, aw.z + 0.15), 1.0, G.snow_mat(), scale=(0.6, 0.15, 0.05), seg=24)
    G.box(hs.front(-0.15, 0.38, out=0.0), (0.5, 0.03, 0.4), G.warm_glass(2.6))   # shop window full of toys
    wp = hs.front(-0.15, 0.25, out=0.04)
    for k, c in enumerate(((0.9, 0.1, 0.1), (0.1, 0.5, 0.9), (1.0, 0.8, 0.1))):
        G.box((wp.x - 0.14 + 0.14 * k, wp.y, wp.z + 0.04), (0.08, 0.08, 0.08), G.M('toy%d' % k, c, rough=0.4), sub=1)
    G.ball((wp.x + 0.07, wp.y, wp.z + 0.14), 0.04, G.M('toyball', (0.1, 0.7, 0.3), rough=0.3), seg=14)
    G.box(hs.front(-0.15, 0.38, out=0.02), (0.54, 0.02, 0.03), YEL)
    G.round_door(hs, 0.36, 0.22, 0.46, color=(1.0, 0.85, 0.05), wreath=True)
    for sx in (-1, 1): G.cyl((sx * 0.4, hs.front(0, 1.2).y + 0.12, 1.32), 0.018, 0.4, G.gold(), 10)
    shop_sign(Vector((0, hs.front(0, 1.2).y + 0.06, 1.64)), 1.3, 0.46, [('tubi', (1.0, 0.92, 0.1), 'Arial Rounded Bold.ttf', 3.0)], col=(0.1, 0.008, 0.25))
    G.gumdrops(Vector((-0.55, -0.6, 0.03)), 5, 0.2, 53)


# ---------------- Pluto TV: little observatory with a ringed planet ----------------
def b_plutotv():
    G.snow_base(2.0, 1.4)
    DARK = G.painted('obs_dark', (0.06, 0.06, 0.08)); YEL = G.M('pluto_yellow', (1.0, 0.85, 0.0), rough=0.35, coat=0.5)
    G.cyl((0, 0.05, 0.45), 0.56, 0.86, DARK, 40)
    for z in (0.1, 0.86): G.torus((0, 0.05, z), 0.57, 0.025, YEL)
    DOME = G.M('dome_silver', (0.8, 0.82, 0.86), metal=0.8, rough=0.25)
    G.ball((0, 0.05, 0.88), 0.55, DOME, scale=(1, 1, 0.85), seg=40)
    G.box((0.12, -0.25, 1.12), (0.1, 0.4, 0.5), G.M('slit', (0.01, 0.01, 0.02)), rot=(D(-35), 0, D(15)))
    G.cyl((0.14, -0.35, 1.25), 0.06, 0.6, G.gold(), 20, rot=(D(-55), 0, D(15)))   # brass telescope
    G.ball((-0.15, 0.05, 1.33), 1.0, G.snow_mat(), scale=(0.3, 0.3, 0.08), seg=24)
    G.round_door(Face(0, 0.05 - 0.56, 1.1), 0, 0.26, 0.48, color=(1.0, 0.8, 0.0), wreath=True)
    for a in (D(-140), D(-40)):                                              # portholes round the tower
        G.arched_window(Face(0.57 * math.cos(a), 0.05 + 0.57 * math.sin(a) + 0.012, 0.3), 0, 0.6, 0.13, 0.0, shape='round', glow=2.6)
    px, pz = 0.72, 1.25                                                       # ringed planet on a pole
    G.cyl((px, 0.0, 0.7), 0.015, 1.1, G.M('pole', (0.04, 0.04, 0.05), metal=0.7), 10)
    G.ball((px, 0.0, pz), 0.12, glow('planet', (1.0, 0.8, 0.1), 2.0), seg=24)
    G.torus((px, 0.0, pz), 0.2, 0.012, G.gold(), rot=(D(70), D(15), 0))
    for sx in (-1, 1): G.cyl((sx * 0.5, -0.62, 0.45), 0.016, 0.9, G.M('pole', (0.04, 0.04, 0.05), metal=0.7), 10)
    shop_sign(Vector((0, -0.66, 1.04)), 1.25, 0.44, [('pluto', (1.0, 0.85, 0.0), 'Arial Rounded Bold.ttf', 3.0), ('tv', (1, 1, 1), 'Arial Rounded Bold.ttf', 2.6)], gap=0.06)
    G.gumdrops(Vector((-0.6, -0.55, 0.03)), 4, 0.18, 61)


# ---------------- BBC iPlayer: red-brick British shopfront ----------------
def b_bbciplayer():
    G.snow_base(2.0, 1.4)
    BRICK = G.gingerbread('brick_bbc'); SLATE = G.painted('slate', (0.13, 0.14, 0.17)); BLK = G.M('shop_black', (0.02, 0.02, 0.025), rough=0.25, coat=0.9)
    hs = G.House(0, 0.08, 1.2, 0.8, 1.15, BRICK, bulge=0.04, lean=0.03, flare=0.02)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.5, SLATE, seed=71)
    for sx in (-1, 1):                                                        # chimney stacks with clay pots
        c = hs.top_center() + Vector((sx * 0.38, 0.18, 0.2))
        G.box((c.x, c.y, c.z + 0.15), (0.16, 0.14, 0.36), BRICK)
        for dx in (-0.035, 0.035): G.cyl((c.x + dx, c.y, c.z + 0.38), 0.025, 0.1, G.M('pot', (0.6, 0.25, 0.1), rough=0.6), 12)
    sf = hs.front(0, 0.33, out=0.03)                                          # black shopfront: pilasters, big window, fascia
    G.box((sf.x, sf.y, 0.35), (1.1, 0.05, 0.66), BLK, sub=1)
    G.box((sf.x - 0.15, sf.y - 0.03, 0.33), (0.6, 0.02, 0.44), G.warm_glass(2.8))
    for dx in (-0.35, -0.15, 0.05): G.box((sf.x + dx, sf.y - 0.045, 0.33), (0.015, 0.01, 0.44), G.gold())
    G.box((sf.x + 0.34, sf.y - 0.03, 0.29), (0.22, 0.02, 0.5), G.M('bbc_door', (0.06, 0.06, 0.07), rough=0.3, coat=0.8))
    G.cyl((sf.x + 0.34, sf.y - 0.04, 0.56), 0.11, 0.02, G.warm_glass(3.0), 24, rot=FACE)   # fanlight
    G.ball((sf.x + 0.28, sf.y - 0.05, 0.3), 0.012, G.gold(), seg=8)
    q = Vector((sf.x, sf.y - 0.035, 0.75)); G.box((q.x, q.y + 0.01, q.z), (1.14, 0.04, 0.18), BLK)
    for u in (-0.3, 0.3): G.arched_window(hs, u, 0.75, 0.12, 0.1, glow=2.4, wreath=False)
    s = shop_sign(Vector((sf.x, sf.y - 0.06, 1.07)), 1.3, 0.44, [('BBC', (1, 1, 1), 'Arial Black.ttf', 2.6), ('iPlayer', (1.0, 0.25, 0.62), 'Arial Bold.ttf', 3.0)], gap=0.06)
    G.ball((sf.x, sf.y - 0.06, 0.86), 1.0, G.snow_mat(), scale=(0.55, 0.06, 0.025), seg=20)
    lp = hs.front(-0.62, 0.1, out=0.25)                                       # red pillar box on the pavement
    G.cyl((lp.x, lp.y, 0.22), 0.08, 0.36, G.M('pillar_red', (0.75, 0.02, 0.02), rough=0.3, coat=0.8), 24)
    G.ball((lp.x, lp.y, 0.41), 0.085, G.M('pillar_red', (0.75, 0.02, 0.02)), scale=(1, 1, 0.5), seg=16)
    G.ball((lp.x, lp.y, 0.45), 0.07, G.snow_mat(), scale=(1, 1, 0.4), seg=12)


# ---------------- ITVX: Victorian music hall with a bright letter sign ----------------
ITVX_COLS = ((1.0, 0.25, 0.55), (1.0, 0.55, 0.1), (0.1, 0.8, 0.75), (0.55, 0.35, 1.0))
def b_itvx():
    G.snow_base(2.0, 1.4)
    NAV = G.painted('hall_navy', (0.06, 0.07, 0.2)); CRM = G.icing_mat()
    hs = G.House(0, 0.08, 1.2, 0.78, 1.05, NAV, bulge=0.06, lean=-0.04, flare=0.04)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.frosting_cap(hs.top_center(), hw, hd, 0.16, seed=81)
    for u in (-0.32, 0, 0.32): G.arched_window(hs, u, 0.72, 0.16, 0.18, frame=CRM, glow=2.6)
    c = hs.front(0, 0.48, out=0.0)                                            # curved glass-and-iron canopy
    G.cyl((c.x, c.y - 0.15, 0.5), 0.18, 1.0, G.M('canopy', (0.85, 0.9, 1.0), metal=0.3, rough=0.1, coat=1.0), 32, rot=(0, D(90), 0)).scale = (0.4, 1.0, 1)
    bulbs_row(-0.48, 0.48, c.y - 0.3, 0.46, 13)
    G.ball((c.x, c.y - 0.15, 0.58), 1.0, G.snow_mat(), scale=(0.5, 0.15, 0.04), seg=20)
    G.round_door(hs, 0, 0.3, 0.4, color=(0.5, 0.05, 0.25), wreath=False)
    for u in (-0.34, 0.34): G.box(hs.front(u, 0.22, out=0.01), (0.2, 0.02, 0.28), G.warm_glass(2.4))
    q = board(Vector((hs.top_center().x, hs.top_center().y - hd + 0.05, hs.top_center().z + 0.42)), 0.72, 0.28, (0.015, 0.015, 0.03))
    for k, ch in enumerate('ITVX'):
        txt(ch, Vector((q.x - 0.21 + 0.14 * k, q.y, q.z)), 0.2, glow('itvx%d' % k, ITVX_COLS[k], 4.0))
    for sx in (-1, 1): G.cyl((sx * 0.25, hs.top_center().y - hd + 0.08, hs.top_center().z + 0.15), 0.015, 0.36, G.gold(), 8)
    G.garland(hs.front(-0.5, 0.95, out=0.03), hs.front(0.5, 0.95, out=0.03), sag=0.07, n=12)
    for sx in (-1, 1): G.candy_cane(Vector((sx * 0.68, -0.55, 0.04)), 0.38, 0.022, flip=-sx)


# ---------------- Channel 4: brick warehouse loft with the block "4" ----------------
C4_COLS = ((0.95, 0.75, 0.1), (0.2, 0.65, 0.9), (0.9, 0.2, 0.25), (0.35, 0.75, 0.3), (0.6, 0.3, 0.75), (1.0, 0.5, 0.1))
def b_channel4():
    G.snow_base(2.0, 1.4)
    GREY = G.painted('loft_grey', (0.22, 0.22, 0.25)); IRON = G.M('iron', (0.05, 0.05, 0.06), metal=0.6, rough=0.4)
    hs = G.House(0, 0.08, 1.25, 0.8, 1.05, GREY, bulge=0.03, lean=0.02, flare=0.02)
    T.roof_frost(hs, 0.14, 91)
    for u in (-0.33, 0.33):                                                   # big gridded factory windows
        p = hs.front(u, 0.62, out=0.0); G.box((p.x, p.y, p.z), (0.3, 0.02, 0.36), G.warm_glass(2.4))
        for d in (-0.075, 0.075): G.box((p.x + d, p.y - 0.012, p.z), (0.012, 0.01, 0.36), IRON)
        G.box((p.x, p.y - 0.012, p.z), (0.3, 0.01, 0.012), IRON)
        G.box((p.x, p.y - 0.03, p.z - 0.19), (0.34, 0.05, 0.025), IRON)
    d = hs.front(0, 0.22, out=0.0); G.box((d.x, d.y, 0.22), (0.4, 0.03, 0.42), G.M('roller', (0.75, 0.2, 0.15), rough=0.5))   # roller door
    for k in range(7): G.box((d.x, d.y - 0.018, 0.04 + 0.06 * k), (0.4, 0.008, 0.008), IRON)
    G.wreath_at(Vector((d.x, d.y - 0.03, 0.34)), 0.07)
    q = Vector((0, hs.front(0, 0.6, out=0.035).y, 0.6))                    # the block "4": stem, crossbar and diagonal, in colours
    s = 0.62
    parts = [((0.06, 0.04), (0.07, 0.2), 0), ((-0.02, -0.07), (0.3, 0.07), 0), ((-0.045, 0.06), (0.06, 0.3), 30),   # stem, crossbar, diagonal
             ((0.06, -0.16), (0.07, 0.11), 0), ((0.06, 0.17), (0.07, 0.07), 0), ((-0.14, -0.07), (0.07, 0.07), 0)]
    for k, ((x, z), (w, h), rz) in enumerate(parts):
        G.box((q.x + x * s, q.y - 0.01 * k, q.z + z * s), (w * s, 0.03, h * s), glow('c4_%d' % k, C4_COLS[k], 2.5), rot=(0, D(rz), 0), sub=0)
    G.box((q.x, q.y + 0.02, q.z), (0.36, 0.02, 0.44), G.M('c4_back', (0.03, 0.03, 0.035), rough=0.3, coat=0.7))
    bulbs_row(-0.55, 0.55, hs.front(0, 0.86, out=0.05).y, 0.86, 13)
    G.gumdrops(Vector((-0.6, -0.55, 0.03)), 4, 0.18, 93)


MORE = {'disneyplus': b_disneyplus, 'hbomax': b_hbomax, 'hulu': b_hulu, 'peacock': b_peacock, 'paramountplus': b_paramountplus,
        'tubi': b_tubi, 'plutotv': b_plutotv, 'bbciplayer': b_bbciplayer, 'itvx': b_itvx, 'channel4': b_channel4,
        'cottage_a': b_cottage_a, 'cottage_b': b_cottage_b}
T.BUILD.update(MORE)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True); SAMPLES = int(argv[1]); KEYS = argv[2]
    sc = bpy.context.scene
    def area(loc, e, c, size, tgt=(0, 0, 0.7)):                              # identical dusk rig to ginger_tiles.py
        ld = bpy.data.lights.new('a', 'AREA'); ld.energy = e; ld.color = c; ld.size = size
        o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-2.6, -3.0, 3.2), 160, (1.0, 0.74, 0.5), 2.5); area((2.8, 2.6, 3.4), 420, (0.55, 0.68, 1.0), 2.0); area((0.5, -4.5, 1.2), 30, (0.8, 0.86, 1.0), 4.0)
    w = bpy.data.worlds.new('dusk'); sc.world = w; w.use_nodes = True
    G.set_in(w.node_tree.nodes['Background'], 'Color', (0.12, 0.17, 0.36, 1)); G.set_in(w.node_tree.nodes['Background'], 'Strength', 0.9)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.type = 'ORTHO'; cd.ortho_scale = 2.45
    cam.location = (1.4, -3.8, 2.0); cam.rotation_euler = (Vector((0.02, 0, 0.82)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
        for dv in pr.devices: dv.use = True
        sc.cycles.device = 'GPU'
    except Exception as e: print('gpu', e)
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.resolution_x, sc.render.resolution_y = 600, 640
    for key, fn in MORE.items():
        if KEYS != 'all' and key not in KEYS.split(','): continue
        G.clear(); fn(); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, f'ginger-{key}.png'); bpy.ops.render.render(write_still=True)
        print('GINGER', key)
