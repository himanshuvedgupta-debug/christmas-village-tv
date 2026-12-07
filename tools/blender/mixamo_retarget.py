"""Mixamo motion -> Snow rig FK bones (used by pip_snow.py when MIXAMO=1). Clips come from mixamo_bake.py.
Both rigs rest in a T-pose, so each source bone's rotation relative to its parent maps straight onto our FK bone.
Arms and legs drop all twist (never twisted); the lowest foot is pinned to the ground every frame."""
import json, math, os
from mathutils import Quaternion, Vector, Euler, Matrix

D = math.radians
CLIPS = {'run': ('Running', 'loco'), 'walk': ('Walking', 'loco'), 'skid': ('Run To Stop', 'once'),
         'idle': ('weight shift', 'sway'), 'sing': ('Singing', 'sway'),
         'wave': ('Waving', 'gesture'), 'ask': ('Talking (1)', 'gesture')}
SPINE = [('FK-Spine', 'Spine', 'Hips'), ('FK-RibCage', 'Spine1', 'Spine'), ('FK-Chest', 'Spine2', 'Spine1'), ('Head', 'Head', 'Spine2')]
ARMS = [('FK-UpperArm.%s', '%sArm', 'Spine2'), ('FK-Forearm.%s', '%sForeArm', '%sArm')]
LEGS = [('FK-Thigh.%s', '%sUpLeg', 'Hips'), ('FK-Knee.%s', '%sLeg', '%sUpLeg'), ('FK-Foot.%s', '%sFoot', '%sLeg')]
SIDES = (('L', 'Left', 1.0), ('R', 'Right', -1.0))
SWAY = {'FK-Spine': (.7, 6), 'FK-RibCage': (.7, 6), 'FK-Chest': (.7, 6), 'Head': (1, 10), 'FK-UpperArm': (.5, 8), 'FK-Forearm': (.5, 10)}
LEG_GAIN = json.loads(os.environ.get('MIXAMO_LEG_GAIN', '{}'))

def load(kind):
    J = json.load(open(os.path.join('design/mixamo/baked', CLIPS[kind][0] + '.json')))
    J['q'] = [{b: Quaternion(v) for b, v in fr.items()} for fr in J['frames']]
    return J

def sample(J, t, wrap=None):
    F = J['q']
    if wrap: t = t % wrap
    t = max(0.0, min(len(F) - 1.0, t)); i = min(int(t), len(F) - 2); k = t - i
    return {b: F[i][b].slerp(F[i + 1][b], k) for b in F[i]}

def to_q(r): return Euler([D(a) for a in r], 'XYZ').to_quaternion()
def to_deg(q, prev=None):
    e = q.to_euler('XYZ', Euler([D(a) for a in prev], 'XYZ')) if prev else q.to_euler('XYZ')
    return [math.degrees(a) for a in e]
def soft(x, c): return c * math.tanh(x / c)

class Retarget:
    def __init__(s, rig, P, V, POSE):
        s.P, s.V, s.POSE = P, V, POSE; s.B = {}
        for b in P: s.B[b.name] = b.bone.matrix_local.to_quaternion()
        s.floor = 0.34 if V else 0.26
        s.C = P['TORSO-Spine'].head.copy(); s.pts = {}
        for side, _, _ in SIDES:
            H, K, A, T = P['FK-Thigh.' + side].head, P['FK-Knee.' + side].head, P['FK-Foot.' + side].head, P['FK-Foot.' + side].tail
            s.pts[side] = [v.copy() for v in (H, K, A, T)]
        s.h0 = min(p[3].z for p in s.pts.values())
        s.height = P['Head'].tail.z - s.h0
    def basis(s, bone, rel, twist=True):
        B = s.B[bone]; q = B.inverted() @ rel @ B
        if not twist: q = q @ Quaternion((q.w, 0, q.y, 0)).normalized().inverted()
        return q.normalized()
    def rel_of(s, bone, q):
        B = s.B[bone]; return B @ q @ B.inverted()
    def clamp_arm(s, Q, bone, sign):
        y = s.B[bone] @ Vector((0, 1, 0)); d = Q @ y
        if d.z < -0.2 and sign * d.x < s.floor:
            n = d.copy(); n.x = sign * s.floor
            k = math.sqrt(max(1e-6, 1 - s.floor ** 2) / max(1e-6, n.y ** 2 + n.z ** 2)); n.y *= k; n.z *= k
            return d.rotation_difference(n) @ Q
        return Q
    def yaxis(s, bone): return s.B[bone] @ Vector((0, 1, 0))
    def chain(s, root, links, put, gain=1.0):
        """Point each bone along its source direction using pure swings (no twist), parent first."""
        G = Quaternion()
        for bone, q, g in links:
            y = s.yaxis(bone); v = G.inverted() @ (root.inverted() @ q @ y)
            r = y.rotation_difference(v)
            if g != 1.0: ax, an = r.to_axis_angle(); r = Quaternion(ax, an * g)
            put(bone, s.basis(bone, r)); G = G @ r
    def body(s, Q, prev, want=('spine', 'arms', 'legs'), gain=1.0, spine_gain=1.0):
        """Local rotations (degrees) of the mapped FK bones for one source frame."""
        out = {}
        def put(bone, q): out[bone] = to_deg(q, prev.get(bone) if prev else None)
        if 'spine' in want:
            for b, c, p in SPINE:
                r = Q[p].inverted() @ Q[c]
                put(b, s.basis(b, Quaternion().slerp(r, spine_gain) if spine_gain != 1.0 else r))
        for side, nm, sign in SIDES:
            if 'arms' in want:
                bu, bf = 'FK-UpperArm.' + side, 'FK-Forearm.' + side
                s.chain(Q['Spine2'], [(bu, s.clamp_arm(Q[nm + 'Arm'], bu, sign), 1.0), (bf, Q[nm + 'ForeArm'], 1.0)], put)
            if 'legs' in want:
                s.chain(Q['Hips'], [('FK-Thigh.' + side, Q[nm + 'UpLeg'], gain), ('FK-Knee.' + side, Q[nm + 'Leg'], gain), ('FK-Foot.' + side, Q[nm + 'Foot'], 1.0)], put)
        return out
    def walk_arms(s, Q, out, prev, held):
        """Villager walk: arms hang close with a soft forward elbow, wrist in line; only the free arm swings."""
        wide = 0.17 + 0.25 * max(0.0, s.V.get('belly', 1.0) - 1.0)
        for side, nm, sign in SIDES:
            bu, bf = 'FK-UpperArm.' + side, 'FK-Forearm.' + side
            sw = 0.0 if side == held else max(-0.28, min(0.28, 0.7 * (Q[nm + 'Arm'] @ s.yaxis(bu)).y))
            du = Vector((sign * wide, sw, -1)).normalized(); df = Vector((sign * (wide - 0.02), sw - 0.24, -1)).normalized()
            root = Q['Spine2'].inverted(); G = Quaternion()
            for b, d in ((bu, du), (bf, df)):
                y = s.yaxis(b); r = y.rotation_difference(G.inverted() @ (root @ d)); G = G @ r
                out[b] = to_deg(s.basis(b, r), prev.get(b) if prev else None)
    def feet(s, R, hips, bob=0.0):
        """Armature-space sole points of both feet for a pose: {side: (lowest z, x-y point)}."""
        out = {}
        for side, _, _ in SIDES:
            H, K, A, T = s.pts[side]
            def rel(n): return s.rel_of(n % side, to_q(R.get(n % side, (0, 0, 0))))
            Gt = hips @ rel('FK-Thigh.%s'); Gk = Gt @ rel('FK-Knee.%s'); Gf = Gk @ rel('FK-Foot.%s')
            h = s.C + hips @ (H - s.C); k = h + Gt @ (K - H); a = k + Gk @ (A - K)
            toe = a + Gf @ (T - A); heel = a + Gf @ Vector((0, 0.05, -(A.z - T.z)))
            low = toe if toe.z < heel.z else heel
            out[side] = (low.z + bob, low.copy())
        return out
    def stance_speed(s, seq):
        """Median backward speed of whichever foot is lowest (armature units per frame)."""
        v = []
        for a, b in zip(seq, seq[1:] + seq[:1]):
            fa, fb = s.feet(*a), s.feet(*b); side = min(fa, key=lambda k: fa[k][0])
            if min(fb, key=lambda k: fb[k][0]) == side: v.append(fb[side][1].y - fa[side][1].y)
        v.sort(); return v[len(v) // 2] if v else 0.0

def seg(f, a, b):
    x = max(0.0, min(1.0, (f - a) / float(max(1, b - a)))); return x * x * (3 - 2 * x)

def blend(a, b, k): return to_deg(to_q(a).slerp(to_q(b), k), a)

def activity(J, a, W, sign=1):
    return sum(abs(J['q'][i]['RightForeArm'].angle - J['q'][i + 1]['RightForeArm'].angle) + abs(J['q'][i]['LeftForeArm'].angle - J['q'][i + 1]['LeftForeArm'].angle) for i in range(a, a + W - 1))

def calm_window(J, W):
    """Start of the W-frame stretch that stays put and closes best into a loop."""
    H, best, at = J['hips'], 1e9, 0
    for a in range(0, max(1, len(J['q']) - W - 1), 3):
        c = sum(abs(H[a + W][i] - H[a][i]) for i in range(3)) * 3 + max(abs(H[j][0] - H[a][0]) + abs(H[j][1] - H[a][1]) for j in range(a, a + W, 4))
        c += sum(J['q'][a][b].rotation_difference(J['q'][a + W][b]).angle for b in ('Spine2', 'Head', 'LeftArm', 'RightArm'))
        if c < best: best, at = c, a
    return at

def frames(kind, n, rig, P, V, POSE, frame_pose, sit_drop, _gain=None):
    J = load(kind); clip, mode = CLIPS[kind]; N = len(J['q']); rt = Retarget(rig, P, V, POSE)
    REF.setdefault('sole', sole(P))
    if kind == 'walk' and V and 'wrist' not in REF:          # remember how the prop hangs before the carrying arm is re-posed
        REF['wrist'] = rig.matrix_world @ P['DEF-Wrist.R'].head
        REF['props'] = [(o, o.matrix_world.copy()) for o in rig.children if o.parent_type == 'BONE' and o.parent_bone == 'DEF-Wrist.R' and o.name.split('.')[0] not in ('cuff_R_mitten', 'cuff_R_cuff')]
    old = {f: frame_pose(kind, f, n, sit_drop) for f in range(1, n + 1)}
    base = {b: [sum(old[f][0][b][i] for f in old) / n for i in range(3)] for b in old[1][0]}
    held = 'R' if V.get('prop') else 'L'; out = {}
    is_held = lambda bone: bone.endswith('.' + held) and ('Arm' in bone or 'Forearm' in bone)
    hold_base = {b: base[b] for b in ('FK-UpperArm.' + held, 'FK-Forearm.' + held) if b in base}; prev = {}; gain = _gain or float(LEG_GAIN.get(kind, 1.0)); seq = []
    W = int(round(n * J['fps'] / 24.0))
    walk_v = kind == 'walk' and bool(V)
    if mode in ('loco', 'once'):
        if not V:                                           # Aeris carries the lantern steady, held where her running arm naturally averages
            A = [rt.body(sample(J, i / 11.0 * (N - 1)), {}, want=('arms',)) for i in range(12)]
            for b in hold_base: hold_base[b] = [sum(a[b][x] for a in A) / len(A) for x in range(3)]
        for f in range(1, n + 1):
            t = (f - 1) / float(n) * (N - 1) if mode == 'loco' else (f - 1) / float(n - 1) * (N - 1)
            sg = 0.5 if mode == 'once' else 1.0
            Q = sample(J, t); M = rt.body(Q, prev, gain=gain, spine_gain=sg)
            if walk_v: rt.walk_arms(Q, M, prev, held)
            prev = M
            R = {k: list(v) for k, v in old[f][0].items()}; hips = rt.basis('TORSO-Spine', Quaternion().slerp(Q['Hips'], sg))
            R.update({b: list(v) for b, v in hold_base.items()})
            for b, v in M.items():
                if is_held(b) and not walk_v: continue
                R[b] = [v[i] + (POSE.get(b, (0, 0, 0))[i] if b in ('Head', 'FK-Chest') else 0) for i in range(3)]
            R['TORSO-Spine'] = to_deg(hips, prev.get('TORSO-Spine')); prev['TORSO-Spine'] = R['TORSO-Spine']
            G = rt.rel_of('TORSO-Spine', hips)
            if mode == 'once':
                e = 1 - seg(f, n - 8, n)
                for b in R: R[b] = blend(old[f][0].get(b, [0, 0, 0]), R[b], e)
                G = rt.rel_of('TORSO-Spine', to_q(R['TORSO-Spine']))
            low = min(v[0] for v in rt.feet(R, G).values()); seq.append((R, G))
            out[f] = (R, {'TORSO-Spine': [0.0, rt.h0 - low, 0.0]})
        o = [(old[f][0], Quaternion()) for f in range(1, n + 1)]
        if kind == 'walk' and V and _gain is None:          # villagers glide at STRIDE 0.45 body-heights/s on screen, walking 45 deg to camera: fit the legs so feet stay planted
            want = 0.45 * rt.height / (24 * math.cos(D(45))); g = max(0.6, min(1.3, want / max(1e-4, rt.stance_speed(seq))))
            print('MIXAMO walk leg gain %.2f' % g); return frames(kind, n, rig, P, V, POSE, frame_pose, sit_drop, g)
        print('MIXAMO', kind, 'stance speed new %.5f old %.5f height %.3f' % (rt.stance_speed(seq), rt.stance_speed(o), rt.height))
    elif mode == 'sway':
        a = calm_window(J, W); E = []
        for i in range(n + 1):
            M = rt.body(sample(J, a + W * i / float(n)), prev, want=('spine', 'arms')); prev = M; E.append(M)
        for f in range(1, n + 1):
            R = {k: list(v) for k, v in base.items()}; i = f - 1
            for b in E[0]:
                if is_held(b): continue
                g, c = SWAY[b.split('.')[0]]; r = R.setdefault(b, [0.0, 0.0, 0.0])
                for x in range(3):
                    ramp = (E[n][b][x] - E[0][b][x]) * i / float(n)
                    mean = sum(E[j][b][x] - (E[n][b][x] - E[0][b][x]) * j / float(n) for j in range(n)) / n
                    r[x] += soft(g * (E[i][b][x] - ramp - mean), c)
            out[f] = (R, {'TORSO-Spine': [0.0, 0.0, 0.0]})
        print('MIXAMO', kind, 'window', a, a + W)
    else:
        if kind == 'wave': a, per = 0, N - 1
        else:
            a = max(range(0, max(1, N - W - 1), 3), key=lambda x: activity(J, x, W)); per = None
        mean = {}; S = [rt.body(sample(J, a + W * i / float(n)) if per is None else sample(J, i * J['fps'] / 24.0, per), {}, want=('spine',)) for i in range(n)]
        for b in S[0]: mean[b] = [sum(s[b][x] for s in S) / n for x in range(3)]
        arms = ('R',)
        for f in range(1, n + 1):
            lo, hi = (1, 10); e = seg(f, 1, 10) * (1 - seg(f, 38 if kind == 'wave' else 40, n))
            t = (f - 10) * J['fps'] / 24.0 if per else a + W * (f - 1) / float(n)
            Q = sample(J, t, per) if per else sample(J, t); M = rt.body(Q, prev, want=('spine', 'arms')); prev = M
            R = {k: list(v) for k, v in old[f][0].items()}
            for b, m in mean.items():
                r = R.setdefault(b, [0.0, 0.0, 0.0])
                for x in range(3): r[x] += e * soft(.6 * (M[b][x] - m[x]), 8)
            for sd in arms:
                for b in ('FK-UpperArm.' + sd, 'FK-Forearm.' + sd): R[b] = blend(R.get(b, [0, 0, 0]), M[b], e)
            out[f] = (R, {'TORSO-Spine': [0.0, 0.0, 0.0]})
        print('MIXAMO', kind, 'window', a)
    return out

def sole(P):
    lo = []
    for s_ in 'LR':
        pb = P['FK-Foot.' + s_]; q = pb.matrix.to_quaternion() @ pb.bone.matrix_local.to_quaternion().inverted()
        d = pb.bone.tail_local - pb.bone.head_local
        lo += [pb.tail.z, (pb.head + q @ Vector((0, 0.05, d.z))).z]
    return min(lo)

REF = {}
def ground_fix(kind, n, P, scene, bpy):
    """Pin the measured lowest sole to the standing height on every frame (feet always on the ground)."""
    if CLIPS[kind][1] not in ('loco', 'once'): return
    t = P['TORSO-Spine']
    for f in range(1, n + 1):
        scene.frame_set(f); bpy.context.view_layer.update()
        t.location = (t.location[0], t.location[1] + REF['sole'] - sole(P), t.location[2]); t.keyframe_insert('location', frame=f)

def keep_props(rig, P, scene, bpy):
    """The prop moves with the hand but keeps hanging exactly as it was built (cane upright, tray level)."""
    if 'props' not in REF: return
    scene.frame_set(1); bpy.context.view_layer.update()
    T = Matrix.Translation((rig.matrix_world @ P['DEF-Wrist.R'].head) - REF['wrist'])
    for o, m in REF['props']: o.matrix_world = T @ m
    bpy.context.view_layer.update(); print('MIXAMO props kept', [o.name for o, _ in REF['props']][:5])

def check(kind, n, rig, P, scene, bpy):
    z = []
    for f in range(1, n + 1):
        scene.frame_set(f); bpy.context.view_layer.update(); z.append(sole(P))
    print('MIXAMO check', kind, 'sole z min %.3f max %.3f range %.3f ref %.3f' % (min(z), max(z), max(z) - min(z), REF.get('sole', 0)))
