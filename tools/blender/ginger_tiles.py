"""Gingerbread village tiles, one per app (transparent PNG + soft shadow), dusk lighting. Cycles.
Run: Blender -b --factory-startup --python tools/blender/ginger_tiles.py -- <out_dir> <samples> <key[,key...]|all>
"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__':
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
import ginger_lib as G
from ginger_lib import D
import math

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if __name__ == '__main__':
    OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True)
    SAMPLES = int(argv[1]); KEYS = argv[2]
sc = bpy.context.scene

# ---------------- Netflix: red candy cinema ----------------
def b_netflix():
    G.snow_base(2.0, 1.4)
    red = G.painted('cinema_red', (0.5, 0.025, 0.03))
    deep = G.painted('cinema_deep', (0.3, 0.015, 0.02))
    hs = G.House(0, 0.08, 1.25, 0.78, 1.12, red, bulge=0.07, lean=0.05, flare=0.06)
    top = G.House(0.04, 0.1, 0.72, 0.6, 0.34, deep, bulge=0.05, lean=-0.08, z0=1.12)
    for h in (hs, top):
        hw, hd = h.top_half(); G.icing_scallops(h.top_center(), hw, hd, h.top_center().z - 0.02)
    hw, hd = top.top_half(); G.frosting_cap(top.top_center(), hw, hd, 0.16, seed=2)
    hw, hd = hs.top_half()
    for sx in (-1, 1):   # snow on the shoulders either side of the top block
        G.ball(hs.top_center() + Vector((sx * hw * 0.72, -0.05, 0.02)), 1.0, G.snow_mat(), scale=(hw * 0.32, hd * 1.1, 0.07), seg=24)
    # marquee: rounded black-and-gold canopy, cream sign with CINEMA lettering, chasing bulbs
    mq = hs.front(0, 0.88, out=0.0)
    blk = G.M('marquee_black', (0.03, 0.02, 0.02), rough=0.3, coat=0.5)
    G.box((mq.x, mq.y - 0.1, mq.z), (1.36, 0.2, 0.3), blk, sub=2)
    G.box((mq.x, mq.y - 0.205, mq.z), (1.08, 0.02, 0.17), G.M('marquee_sign', (1, 0.9, 0.7), emit=(1.0, 0.78, 0.5), strength=2.2))
    for z in (mq.z + 0.125, mq.z - 0.125):
        G.box((mq.x, mq.y - 0.2, z), (1.3, 0.025, 0.025), G.gold())
        for k in range(15):
            G.ball((mq.x - 0.6 + 1.2 * k / 14, mq.y - 0.215, z), 0.02, G.bulb((1.0, 0.8, 0.45)), seg=8)
    bpy.ops.object.text_add(location=(mq.x, mq.y - 0.218, mq.z - 0.045), rotation=(D(90), 0, 0))
    tx = bpy.context.object; tx.data.body = 'CINEMA'; tx.data.align_x = 'CENTER'; tx.data.size = 0.12; tx.data.extrude = 0.006
    tx.data.materials.append(G.M('letters', (0.45, 0.02, 0.02), rough=0.4)); G.PARTS.append(tx)
    G.ball((mq.x, mq.y - 0.08, mq.z + 0.16), 1.0, G.snow_mat(), scale=(0.7, 0.13, 0.05), seg=24)
    # glowing arched entrance, gold-framed poster windows, wreath, carpet
    G.arched_window(hs, 0.0, 0.33, 0.34, 0.42, frame=G.gold(), glow=3.2)
    for u in (-0.32, 0.32):
        G.arched_window(hs, u, 0.42, 0.2, 0.3, frame=G.gold(), glow=2.4)
    G.arched_window(hs, -0.3, 1.18, 0.14, 0.12, shape='round', wreath=False)
    # glowing N emblem on the top tower (the only brand mark on the building)
    ep = top.front(0, 1.29, out=0.015)
    G.cyl((ep.x, ep.y, ep.z), 0.115, 0.03, G.M('badge_black', (0.015, 0.012, 0.012), rough=0.25, coat=0.8), 40, rot=(D(90), 0, 0))
    G.torus((ep.x, ep.y - 0.012, ep.z), 0.115, 0.014, G.gold(), rot=(D(90), 0, 0))
    NRED = G.M('n_red', (0.9, 0.03, 0.05), emit=(1.0, 0.04, 0.06), strength=4.5)
    NDARK = G.M('n_dark', (0.45, 0.01, 0.02), emit=(0.6, 0.02, 0.03), strength=2.0)
    for sx in (-1, 1):
        G.box((ep.x + sx * 0.042, ep.y - 0.022, ep.z), (0.026, 0.008, 0.15), NDARK)
    G.box((ep.x, ep.y - 0.026, ep.z), (0.028, 0.008, 0.162), NRED, rot=(0, D(-29), 0))
    G.box((0, -0.62, 0.06), (0.42, 0.52, 0.015), G.bumpify(G.M('carpet', (0.5, 0.02, 0.03), rough=0.8, sheen=1.0), 200, 0.2))
    for sx in (-1, 1):
        G.candy_cane(Vector((sx * 0.3, -0.62, 0.04)), 0.42, 0.024, flip=-sx)
        G.ball((sx * 0.3, -0.62, 0.52), 0.035, G.snow_mat())
    G.gumdrops(Vector((-0.65, -0.5, 0.03)), 4, 0.15, 3); G.gumdrops(Vector((0.65, -0.5, 0.03)), 4, 0.15, 5)
    G.garland(hs.front(-0.5, 1.05, out=0.03), hs.front(0.5, 1.05, out=0.03), sag=0.1, n=12)


def roof_frost(hs, h=0.16, seed=0):
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02); G.frosting_cap(hs.top_center(), hw, hd, h, seed=seed)

# ---------------- YouTube: leaning village playhouse ----------------
def b_youtube():
    """The village picture-house: cream facade, red roof, marquee canopy and a lit play-button sign."""
    G.snow_base(2.0, 1.4)
    hs = G.House(0, 0.08, 1.2, 0.8, 0.95, G.painted('yt_cream', (0.86, 0.76, 0.6)), bulge=0.05, lean=0.05, flare=0.04)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.62, G.painted('roof_red', (0.5, 0.03, 0.02)), seed=4)
    RED = G.M('yt_red_paint', (0.62, 0.03, 0.03), rough=0.35, coat=0.6)
    G.round_door(hs, 0, 0.34, 0.5, color=(0.5, 0.03, 0.03), wreath=False)
    for u in (-0.33, 0.33): G.arched_window(hs, u, 0.42, 0.2, 0.32, wreath=True)
    c = hs.front(0, 0.6, out=0.0)                                                     # marquee canopy over the doors
    G.box((c.x, c.y - 0.1, 0.62), (0.62, 0.2, 0.06), RED, sub=1)
    for k in range(11): G.ball((c.x - 0.28 + 0.056 * k, c.y - 0.205, 0.6), 0.016, G.bulb((1.0, 0.85, 0.5)), seg=8)
    tp = hs.top_center(); q = Vector((tp.x, tp.y - hd - 0.14, tp.z + 0.3))            # the sign: rounded red screen + white play triangle + bulb frame
    G.box((q.x, q.y + 0.03, q.z), (0.6, 0.04, 0.42), G.M('sign_back', (0.95, 0.9, 0.8), rough=0.4), sub=2)
    G.box((q.x, q.y, q.z), (0.5, 0.04, 0.34), G.M('yt_red', (0.9, 0.02, 0.02), emit=(1.0, 0.04, 0.03), strength=3.0), sub=2)
    G._flat('play', [(-0.06, -0.075), (-0.06, 0.075), (0.085, 0)], Vector((q.x + 0.01, q.y - 0.025, q.z)), G.M('white_glow', (1, 1, 1), emit=(1, 1, 1), strength=3), depth=0.01)
    for k in range(14):
        a = 2 * math.pi * k / 14
        G.ball((q.x + 0.31 * math.cos(a), q.y - 0.02, q.z + 0.225 * math.sin(a)), 0.016, G.bulb((1.0, 0.85, 0.5)), seg=8)
    G.cyl((q.x, q.y + 0.05, q.z - 0.3), 0.025, 0.25, G.gold(), 12)
    G.garland(hs.front(-0.5, 0.86, out=0.03), hs.front(0.5, 0.86, out=0.03), sag=0.07, n=12)
    for sx in (-1, 1): G.candy_cane(Vector((sx * 0.72, -0.55, 0.04)), 0.4, 0.022, flip=-sx)
    G.gumdrops(Vector((0.0, -0.62, 0.03)), 6, 0.45, 7)

# ---------------- Prime Video: teal parcel post office ----------------
def b_prime():
    G.snow_base(2.0, 1.4)
    hs = G.House(0, 0.08, 1.2, 0.78, 1.1, G.painted('post_teal', (0.04, 0.32, 0.36)), bulge=0.08, lean=-0.05, flare=0.05)
    roof_frost(hs, 0.17, 5)
    G.round_door(hs, 0.0, 0.32, 0.6, color=(0.45, 0.04, 0.03))
    for u in (-0.33, 0.33): G.arched_window(hs, u, 0.48, 0.2, 0.26, wreath=True, glow=2.6)
    G.emblem('prime', hs.front(0, 0.9, out=0.02), 0.14)
    sp = Vector((0.62, -0.62, 0.05))
    G.box((sp.x, sp.y, sp.z + 0.05), (0.5, 0.28, 0.05), G.gingerbread(), sub=1)
    for sx in (-1, 1): G.tube([Vector((sp.x - 0.27, sp.y + sx * 0.12, sp.z)), Vector((sp.x + 0.25, sp.y + sx * 0.12, sp.z)), Vector((sp.x + 0.3, sp.y + sx * 0.12, sp.z + 0.08))], 0.012, G.gold(), name='runner')
    for k, (dx, dz, sz, col) in enumerate(((-0.1, 0.16, 0.15, (0.6, 0.45, 0.25)), (0.1, 0.15, 0.13, (0.05, 0.2, 0.5)), (-0.02, 0.29, 0.12, (0.6, 0.05, 0.05)))):
        G.box((sp.x + dx, sp.y, sp.z + dz), (sz, sz, sz), G.painted('parcel%d' % k, col), sub=1)
        G.box((sp.x + dx, sp.y - sz / 2 - 0.003, sp.z + dz), (0.025, 0.004, sz), G.gold())

# ---------------- JioHotstar: navy & gold stadium gate ----------------
def b_hotstar():
    G.snow_base(2.0, 1.4)
    NAVY = G.painted('gate_navy', (0.03, 0.05, 0.25))
    for sx in (-1, 1):
        t = G.House(sx * 0.48, 0.05, 0.38, 0.42, 1.2, NAVY, bulge=0.05, lean=-0.06 * sx, flare=0.08)
        roof_frost(t, 0.12, 6 + sx)
        G.arched_window(t, 0, 0.75, 0.13, 0.18, glow=2.6)
        tp = t.top_center()
        G.cyl((tp.x, tp.y + 0.1, tp.z + 0.32), 0.018, 0.5, G.M('pole', (0.04, 0.04, 0.05), metal=0.7), 12)
        G.box((tp.x, tp.y + 0.06, tp.z + 0.58), (0.24, 0.05, 0.14), G.M('flood', (1, 1, 1), emit=(0.9, 0.95, 1.0), strength=10))
    G.torus((0, -0.05, 0.95), 0.32, 0.06, G.gold(), rot=(D(90), 0, 0))
    G.box((0, -0.05, 0.55), (0.56, 0.08, 0.5), G.M('gate_glow', (0.9, 0.5, 0.2), emit=(1.0, 0.55, 0.2), strength=2.2))
    G.emblem('star', Vector((0, -0.12, 0.62)), 0.13)
    G.garland(Vector((-0.48, -0.28, 1.12)), Vector((0.48, -0.28, 1.12)), sag=0.14, n=12)
    for sx in (-1, 1): G.ball((sx * 0.85, -0.5, 0.12), 0.09, G.snow_mat())

# ---------------- Apple TV: dark-chocolate cabin with a big glowing window ----------------
def b_appletv():
    G.snow_base(2.0, 1.4)
    choc = G.bumpify(G.M('chocolate', (0.07, 0.03, 0.015), rough=0.35, coat=0.6), 40, 0.15)
    hs = G.House(0, 0.08, 1.25, 0.8, 1.0, choc, bulge=0.05, lean=0.03, flare=0.03)
    hw, hd = hs.top_half()
    G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.45, choc, seed=8)
    G.arched_window(hs, -0.1, 0.48, 0.62, 0.5, frame=G.gold(), glow=2.6)
    G.round_door(hs, 0.42, 0.22, 0.5, color=(0.25, 0.12, 0.04), wreath=False)
    tp = hs.top_center(); G.emblem('apple', Vector((tp.x, tp.y - hd - 0.1, tp.z + 0.2)), 0.12)
    G.gumdrops(Vector((-0.3, -0.6, 0.03)), 5, 0.35, 9)

# ---------------- Spotify: mint bandstand with a gramophone ----------------
def b_spotify():
    G.snow_base(2.0, 1.4)
    MINT = G.painted('mint', (0.35, 0.75, 0.55))
    G.cyl((0, 0, 0.13), 0.78, 0.18, G.gingerbread(), 12); G.cyl((0, 0, 0.23), 0.8, 0.03, G.snow_mat(), 12)
    POST = G.stripes('mint_cane', (0.3, 0.75, 0.5), (0.95, 0.95, 0.9), 2.0, 30)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        G.cyl((0.66 * math.cos(a), 0.66 * math.sin(a), 0.65), 0.03, 0.85, POST, 12)
    G.ball((0, 0, 1.08), 1.0, MINT, scale=(0.86, 0.86, 0.34), seg=32)
    G.ball((0, 0, 1.3), 1.0, G.snow_mat(), scale=(0.66, 0.66, 0.2), seg=32)
    for k in range(22):
        a = 2 * math.pi * k / 22
        G.ball((0.84 * math.cos(a), 0.84 * math.sin(a), 1.1), 0.06, G.snow_mat(), scale=(1.2, 1.2, 0.8), seg=12)
        G.ball((0.86 * math.cos(a), 0.86 * math.sin(a), 1.03), 0.025, G.icing_mat(), seg=8)
    G.emblem('spotify', Vector((0, -0.9, 0.98)), 0.1)
    G.box((0.05, -0.1, 0.42), (0.2, 0.2, 0.36), G.gingerbread(), sub=1); G.box((0.05, -0.1, 0.62), (0.24, 0.24, 0.05), G.gold())
    G.cone((0.15, -0.2, 0.83), 0.17, 0.02, 0.36, G.gold(), 24, rot=(D(-55), 0, D(25)))
    for k in range(3):
        G.ball((-0.25 + k * 0.12, -0.3, 0.8 + k * 0.1), 0.03, G.M('note_gold', (1, .8, .3), emit=(1, .75, .3), strength=3), seg=10)
    G.garland(Vector((-0.7, -0.32, 0.98)), Vector((0.7, -0.32, 0.98)), sag=0.1, n=12)

# ---------------- Apple Music: pink music-box shop ----------------
def b_applemusic():
    G.snow_base(2.0, 1.4)
    hs = G.House(0, 0.08, 1.15, 0.78, 1.1, G.painted('shop_pink', (0.85, 0.32, 0.5)), bulge=0.09, lean=0.06, flare=0.05)
    roof_frost(hs, 0.17, 12)
    aw = hs.front(0, 0.82, out=0.0)
    G.cyl((aw.x, aw.y - 0.12, aw.z), 0.16, 1.1, G.stripes('awning', (0.95, 0.4, 0.6), (0.97, 0.95, 0.92), 0.0, 0.0), 32, rot=(0, D(90), 0)).scale = (0.6, 1.0, 1)
    AW = G.M('awning_pink', (0.95, 0.4, 0.6), rough=0.4, coat=0.4)
    for k in range(9):
        G.ball((aw.x - 0.5 + k * 0.125, aw.y - 0.27, aw.z - 0.12), 0.06, AW, scale=(1, 0.5, 0.7), seg=14)
    G.ball((aw.x, aw.y - 0.12, aw.z + 0.16), 1.0, G.snow_mat(), scale=(0.6, 0.15, 0.05), seg=24)
    G.arched_window(hs, -0.18, 0.4, 0.44, 0.34, frame=G.icing_mat(), glow=2.4)
    wp = hs.front(-0.18, 0.4, out=0.06)
    G.ball((wp.x, wp.y, wp.z + 0.08), 0.03, G.M('dancer', (0.95, 0.75, 0.65)), seg=12)
    G.cone((wp.x, wp.y, wp.z - 0.0), 0.08, 0.01, 0.14, G.M('tutu', (1, 0.9, 0.95), sheen=1.0), 16)
    G.cyl((wp.x, wp.y, wp.z - 0.1), 0.09, 0.05, G.gold())
    G.round_door(hs, 0.38, 0.22, 0.46, color=(0.95, 0.85, 0.9))
    G.emblem('note', hs.front(0.0, 0.84, out=0.33), 0.095)

# ---------------- Ride the Express: gingerbread station with clock tower ----------------
def b_ride():
    G.snow_base(2.0, 1.4)
    hs = G.House(-0.12, 0.1, 1.05, 0.75, 0.85, G.gingerbread(), bulge=0.05, lean=0.03, flare=0.03)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.4, G.painted('slate_red', (0.32, 0.04, 0.03)), seed=13)
    tw = G.House(0.55, 0.0, 0.32, 0.34, 1.45, G.gingerbread('tower_ginger', (0.28, 0.12, 0.05)), bulge=0.04, lean=-0.05)
    roof_frost(tw, 0.12, 14)
    cp = tw.front(0, 1.22, out=0.02)
    G.cyl((cp.x, cp.y, cp.z), 0.12, 0.03, G.M('clock_face', (1, 0.95, 0.85), emit=(1, 0.9, 0.7), strength=2.5), 32, rot=(D(90), 0, 0))
    G.torus((cp.x, cp.y - 0.015, cp.z), 0.12, 0.016, G.gold(), rot=(D(90), 0, 0))
    G.box((cp.x, cp.y - 0.03, cp.z + 0.035), (0.012, 0.006, 0.07), G.M('hands', (0.05, 0.03, 0.02)))
    G.box((cp.x + 0.03, cp.y - 0.03, cp.z), (0.06, 0.006, 0.012), G.M('hands', (0.05, 0.03, 0.02)))
    G.arched_window(hs, 0, 0.45, 0.36, 0.28, glow=2.6, wreath=True)
    G.box((hs.front(0, 0.27).x, hs.front(0, 0.27).y - 0.06, 0.27), (0.5, 0.12, 0.04), G.gingerbread('counter', (0.22, 0.09, 0.03)))
    G.emblem('train', tw.front(0, 0.75, out=0.02), 0.11)
    G.cyl((-0.8, -0.45, 0.6), 0.022, 1.1, G.M('pole', (0.04, 0.04, 0.05), metal=0.7), 12)
    G.box((-0.8, -0.45, 1.2), (0.12, 0.12, 0.16), G.warm_glass(5.0)); G.frosting_cap(Vector((-0.8, -0.45, 1.29)), 0.07, 0.07, 0.04, drips=0)

# ---------------- Carols: cream chapel with bell tower ----------------
def b_carols():
    G.snow_base(2.0, 1.4)
    CREAM = G.painted('chapel_cream', (0.85, 0.78, 0.62))
    hs = G.House(0.12, 0.2, 0.95, 0.8, 0.85, CREAM, bulge=0.05, lean=0.04)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.55, G.painted('roof_green', (0.04, 0.2, 0.1)), seed=15)
    tw = G.House(-0.42, -0.05, 0.36, 0.36, 1.25, CREAM, bulge=0.04, lean=0.06)
    tp = tw.top_center(); G.icing_scallops(tp, 0.2, 0.2, tp.z - 0.02)
    G.cone((tp.x, tp.y, tp.z + 0.3), 0.27, 0.01, 0.6, G.painted('roof_green', (0.04, 0.2, 0.1)), 4, rot=(0, 0, D(45)))
    G.cone((tp.x, tp.y, tp.z + 0.28), 0.25, 0.01, 0.5, G.snow_mat(), 4, rot=(0, 0, D(45))).scale = (1.02, 1.02, 0.85)
    bp = tw.front(0, 1.0, out=0.06)
    G.box((bp.x, bp.y + 0.05, bp.z), (0.22, 0.04, 0.26), G.M('belfry', (0.05, 0.03, 0.02)))
    G.cone((bp.x, bp.y - 0.02, bp.z - 0.01), 0.08, 0.035, 0.12, G.gold(), 24)
    cols = [(0.9, 0.2, 0.2), (0.2, 0.5, 1.0), (1.0, 0.8, 0.2), (0.3, 0.9, 0.4)]
    for k, u in enumerate((-0.25, 0.25)):
        G.arched_window(hs, u, 0.45, 0.16, 0.24, frame=G.gold(), glow=0.1)
        p = hs.front(u, 0.45, out=0.02); G.box((p.x, p.y, p.z), (0.15, 0.01, 0.26), G.M('stained%d' % k, (1, 1, 1), emit=cols[k * 2], strength=9))
    G.round_door(tw, 0, 0.22, 0.48, color=(0.3, 0.05, 0.03))
    G.emblem('bell', tw.front(0, 0.72, out=0.02), 0.09)
    rp = hs.front(0, 0.98, out=0.03)                                                     # glowing rose window in the gable
    G.cyl((rp.x, rp.y, rp.z), 0.13, 0.03, G.gold(), 24, rot=(D(90), 0, 0))
    for k in range(8):
        a = 2 * math.pi * k / 8
        G.ball((rp.x + 0.065 * math.cos(a), rp.y - 0.02, rp.z + 0.065 * math.sin(a)), 0.035, G.M('rose%d' % (k % 4), (1, 1, 1), emit=cols[k % 4], strength=9), seg=8)
    G.ball((rp.x, rp.y - 0.025, rp.z), 0.04, G.M('rose_c', (1, 1, 1), emit=(1.0, 0.85, 0.5), strength=10), seg=8)
    G.wreath_at(tw.front(0, 0.6, out=0.03), 0.07) if hasattr(G, 'wreath_at') else None
    # the clear "Carols" read: a pianist at a lamplit upright piano on the chapel's snowy porch
    gp = hs.front(0.3, 0.0, out=0.34); px, py = gp.x, gp.y
    wood = G.M('piano_wood', (0.16, 0.05, 0.03), rough=0.25, coat=1.0); ivory = G.M('ivory', (0.97, 0.95, 0.88), rough=0.35)
    G.box((px, py, 0.27), (0.44, 0.17, 0.42), wood)                                   # upright case
    G.box((px, py - 0.02, 0.5), (0.48, 0.2, 0.04), wood)                              # lid
    G.box((px, py - 0.13, 0.2), (0.42, 0.1, 0.035), wood)                             # key bed
    G.box((px, py - 0.14, 0.225), (0.4, 0.08, 0.016), ivory)                          # white keys
    for k in range(9): G.box((px - 0.17 + k * 0.042, py - 0.12, 0.236), (0.014, 0.05, 0.012), G.M('ebony', (0.02, 0.02, 0.02), rough=0.3))
    G.box((px, py - 0.08, 0.36), (0.22, 0.01, 0.12), ivory)                           # sheet music
    for sx in (-1, 1): G.box((px + 0.19 * sx, py - 0.12, 0.09), (0.03, 0.03, 0.18), wood)   # legs
    G.cyl((px + 0.17, py - 0.02, 0.6), 0.025, 0.14, G.gold(), 12)                      # candle lamp on the lid
    G.ball((px + 0.17, py - 0.02, 0.7), 0.035, G.M('lamp_flame', (1, 0.85, 0.5), emit=(1.0, 0.7, 0.3), strength=25), seg=10)
    G.box((px, py - 0.34, 0.14), (0.28, 0.12, 0.04), wood)                            # bench
    coat = G.M('pianist_coat', (0.62, 0.05, 0.06), rough=0.6, sheen=0.4); skin = G.M('pianist_skin', (0.95, 0.72, 0.58), rough=0.5)
    G.ball((px, py - 0.33, 0.29), 1.0, coat, scale=(0.11, 0.09, 0.15), seg=18)        # pianist, back to us, playing
    G.ball((px, py - 0.33, 0.47), 1.0, skin, scale=(0.065, 0.065, 0.07), seg=16)
    G.cone((px, py - 0.33, 0.56), 0.07, 0.0, 0.14, G.M('pianist_hat', (0.08, 0.35, 0.15), rough=0.6), 16)
    G.ball((px, py - 0.33, 0.63), 0.022, G.snow_mat(), seg=8)
    for sx in (-1, 1): G.cyl((px + 0.08 * sx, py - 0.24, 0.3), 0.022, 0.16, coat, 8, rot=(D(70), 0, D(-12 * sx)))
    for k, (dx, dz) in enumerate(((-0.12, 0.72), (0.02, 0.82), (0.16, 0.9))):          # golden music notes rising
        G.ball((px + dx, py - 0.1, dz), 1.0, G.gold(), scale=(0.028, 0.012, 0.022), seg=10)
        G.cyl((px + dx + 0.022, py - 0.1, dz + 0.05), 0.006, 0.1, G.gold(), 6)
    G.garland(hs.front(-0.5, 0.84, out=0.03), hs.front(0.5, 0.84, out=0.03), sag=0.06, n=12)

# ---------------- About: Pip's crooked cottage ----------------
def b_about():
    G.snow_base(2.0, 1.4)
    hs = G.House(0, 0.08, 1.0, 0.8, 0.8, G.gingerbread(), bulge=0.12, lean=-0.1, flare=0.0)
    hw, hd = hs.top_half(); G.icing_scallops(hs.top_center(), hw, hd, hs.top_center().z - 0.02)
    G.gable(hs.top_center(), hw, hd, 0.6, G.painted('thatch_brown', (0.32, 0.2, 0.07)), seed=17)
    G.chimney(hs.top_center() + Vector((0.3, 0.16, 0.38)), 0.42, 0.13, tilt=14)
    G.round_door(hs, -0.05, 0.3, 0.52, color=(0.05, 0.25, 0.1))
    G.arched_window(hs, 0.33, 0.45, 0.16, 0.0, shape='round')
    G.arched_window(hs, -0.38, 0.5, 0.15, 0.0, shape='round')
    lp = hs.front(0.32, 0.12, out=0.25)
    G.cyl((lp.x, lp.y, 0.18), 0.015, 0.26, G.M('pole', (0.04, 0.04, 0.05), metal=0.7), 10)
    G.box((lp.x, lp.y, 0.36), (0.09, 0.09, 0.12), G.warm_glass(6.0)); G.box((lp.x, lp.y, 0.44), (0.11, 0.11, 0.03), G.gold())
    G.emblem('lantern', hs.front(0.02, 0.68, out=0.02), 0.075)
    G.gumdrops(Vector((-0.5, -0.6, 0.03)), 4, 0.2, 19)

def b_tree():
    G.snow_base(2.0, 1.4)
    G.fir_tree(Vector((0, 0, 0.05)), 1.9, seed=3)


# ---------------- Nativity: a hand-carved wooden stable, the quiet heart of Main Street ----------------
def b_nativity():
    import nativity
    nativity.build()

BUILD = {'nativity': b_nativity, 'tree': b_tree, 'ride': b_ride, 'netflix': b_netflix, 'primevideo': b_prime, 'youtube': b_youtube, 'jiohotstar': b_hotstar,
         'appletv': b_appletv, 'spotify': b_spotify, 'applemusic': b_applemusic, 'carols': b_carols, 'about': b_about}


if __name__ == '__main__':
    # ---------------- dusk lighting, camera, render ----------------
    def area(loc, e, c, size, tgt=(0, 0, 0.7)):
        ld = bpy.data.lights.new('a', 'AREA'); ld.energy = e; ld.color = c; ld.size = size
        o = bpy.data.objects.new('a', ld); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-2.6, -3.0, 3.2), 160, (1.0, 0.74, 0.5), 2.5)        # warm low key (street lamps)
    area((2.8, 2.6, 3.4), 420, (0.55, 0.68, 1.0), 2.0)         # cool blue-hour rim
    area((0.5, -4.5, 1.2), 30, (0.8, 0.86, 1.0), 4.0)          # soft sky fill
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
    try:
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    except Exception: pass
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    sc.render.resolution_x, sc.render.resolution_y = 600, 640

    for key, fn in BUILD.items():
        if KEYS != 'all' and key not in KEYS.split(','): continue
        G.clear(); fn(); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, f'ginger-{key}.png'); bpy.ops.render.render(write_still=True)
        print('GINGER', key)
