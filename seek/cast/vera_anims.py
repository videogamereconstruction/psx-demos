import numpy as np
from rig import *
from meshkit import *
import vera_mesh as VM
from lamp import FLAME
RIG = Rig(VM.BONES); H = RIG.head; TAU = 2 * np.pi
MESH = VM.build(); MV = np.array(MESH.v); MB = np.array(MESH.b)
SK = np.array(sorted({i for t, p in zip(MESH.t, MESH.part) if p in ('skirt',) for i in t}))
# lamp grip: in the closed right hand
_w, _d, _y, _lat = VM.hand_frame(1); GRIP = _w + _d * .068 - _lat * .020 + _y * .004
_wl, _dl, _yl, _latl = VM.hand_frame(-1); PALM_L = _wl + _dl * .085 - _latl * .016
FL = np.array(FLAME); LAMP = np.array([.18, .38, 1.15]) - FL            # where the grip has to be in idle and walk
DOWN_R, DOWN_L = _d, _dl
FT = {s: Foot(H('foot_' + s), x=H('foot_' + s)[0]) for s in 'RL'}

def hand_rot(side, fingers, thumb):
    w, d, y, lat = VM.hand_frame(1 if side == 'R' else -1); return align(d, y, fingers, thumb)
R_LAMP = hand_rot('R', (-.12, .93, -.20), (-.80, .12, .62))              # fist pointing ahead, thumb up and inward

def grip_arm(p, grip, R=R_LAMP, pole=(.55, -.25, -1)):
    """right arm so that the closed hand holds the ring at 'grip'"""
    w = np.array(grip) - R @ (GRIP - H('hand_R')); p.ik('uarm_R', 'farm_R', 'hand_R', w, pole, (0, -1, 0)); p.world('hand_R', R); return p
def arm_dir(p, S, swing, out, flex, hand=None, twist=0., curl=8.):
    """hanging arm: swing forward, away from the body, elbow bend, all in degrees, relative to the chest's heading"""
    s = 1 if S == 'R' else -1; C = p.rot('chest'); yaw = np.degrees(np.arctan2(-C[0, 1], C[1, 1])); Q = Rz(yaw)
    l1, l2 = np.linalg.norm(H('farm_' + S) - H('uarm_' + S)), np.linalg.norm(H('hand_' + S) - H('farm_' + S))
    U = Q @ Rx(swing) @ Ry(-s * out); up = U @ np.array([0, 0, -1.]); lo = U @ Rz(-s * twist) @ Rx(flex) @ np.array([0, 0, -1.])
    t = p.pos('uarm_' + S) + up * l1 + lo * l2; p.ik('uarm_' + S, 'farm_' + S, 'hand_' + S, t, U @ np.array([s * .15, -1, 0]), (0, -1, 0))
    if hand is not None: p.world('hand_' + S, hand)
    if S == 'L': p.local('fingers_L', Ry(curl * -1))
    return p
def legs(p, R, L):
    """R, L = (ankle target, foot pitch, foot yaw)"""
    for S, (a, pitch, yaw) in (('R', R), ('L', L)):
        Q = Rz(yaw); s = 1 if S == 'R' else -1; p.ik('thigh_' + S, 'shin_' + S, 'foot_' + S, a, Q @ np.array([.06 * s, 1, .1]), (0, 1, 0)); p.world('foot_' + S, Q @ Rx(pitch))
    return p
STAND = lambda S, y=0., x=None: (np.array([H('foot_' + S)[0] if x is None else x, H('foot_' + S)[1] + y, H('foot_' + S)[2]]), 0., 0.)

FE = np.array(sorted({i for t, p in zip(MESH.t, MESH.part) if p in ('foot', 'boot') for i in t}))
def coat_need(p, feet=False):
    """how far each coat panel has to swing out (degrees) so the skirt and legs stay inside"""
    ix = np.concatenate([SK, FE]) if feet else SK; V = p.verts(MV[ix], MB[ix]); L = (V - p.P[0]) @ p.R[0] + H('hips'); out = {}
    zr = [.365, .66, .955]; a_ = [.268, .216, .166]; f_ = [.236, .182, .130]; b_ = [.250, .196, .138]
    for n, sx, sy in (('FR', 1, 1), ('FL', -1, 1), ('BR', 1, -1), ('BL', -1, -1)):
        pv = H('coat_' + n); best = -20.
        for x, y, z in L:
            if x * sx < -.02 or z > .85 or z < .33: continue
            zz = z; dz = pv[2] - z
            a, f = np.interp(zz, zr, a_), np.interp(zz, zr, f_ if sy > 0 else b_); q = min(.93, abs(x) / a); yc = f * np.sqrt(1 - q * q)
            best = max(best, np.degrees(np.arctan2(sy * y + .026 - abs(pv[1]), dz) - np.arctan2(yc - abs(pv[1]), dz)))
        out[n] = best
    return out
def side_need(p):
    """the same sideways: a wide step opens the coat on that side"""
    V = p.verts(MV[SK], MB[SK]); L = (V - p.P[0]) @ p.R[0] + H('hips'); o = {}
    for S, sx in (('R', 1), ('L', -1)):
        best = 0.
        for x, y, z in L:
            if z > .85 or z < .33 or x * sx < 0: continue
            a = np.interp(z, [.365, .66, .955], [.268, .216, .166]) * np.sqrt(max(.05, 1 - (y / .24) ** 2)); dz = .98 - z; best = max(best, np.degrees(np.arctan2(x * sx + .012 - .075, dz) - np.arctan2(a - .075, dz)))
        o[S] = best
    return o
def dress(poses, loop, stiff=60, damp=9, rest=(1.5, 1.5), scarf=None, wind=0., extra=None, floor=False, cap=None, sides=False):
    """coat panels and scarf end for a list of poses"""
    n = len(poses); need = [coat_need(p, floor) for p in poses]; cyc = 4 if loop else 1; A = {}
    if floor:
        for i, p in enumerate(poses):
            for k in need[i]:
                pv = p.pos('coat_' + k)[2] - .012; f0 = k[0] == 'F'; r, th0 = np.hypot(.615, .181 if f0 else .190), np.degrees(np.arctan2(.181 if f0 else .190, .615))
                if pv < r * np.cos(th0 * D): need[i][k] = max(need[i][k], np.degrees(np.arccos(np.clip(pv / r, -1, 1))) - th0)
    for k in ('FR', 'FL', 'BR', 'BL'):
        nd_ = np.array([x[k] for x in need]);
        if cap: nd_ = np.minimum(nd_, cap[k] if isinstance(cap, dict) else cap)
        nd_ = np.maximum(nd_, -7.); t = np.maximum(nd_ * .5, rest[0] if k[0] == 'F' else rest[1])
        if extra is not None: t = t + np.array([extra(i, k) for i in range(n)])
        A[k] = spring(t, nd_, stiff, damp, cycles=cyc)
    sw = np.array([scarf(i) for i in range(n)]) if scarf else np.zeros(n); sw = spring(sw, np.full(n, -1.5), 45, 5, cycles=cyc)
    for i, p in enumerate(poses):
        sn = side_need(p) if sides else dict(R=-99, L=-99)
        for k in A:
            s = 1 if k[1] == 'R' else -1; o = max(wind(i, k) if callable(wind) else wind, sn[k[1]])
            p.local('coat_' + k, Ry(-s * o) @ Rx(A[k][i] if k[0] == 'F' else -A[k][i]))
        if p.R[RIG.i['scarf']] is None: p.local('scarf', Rx(sw[i]))
    return poses

def posture(p, spine=4., chest=6., head=8., turn=0., hturn=0., side=0., hside=0.):
    p.local('spine', body(spine, turn * .4, side * .5)); p.local('chest', body(chest, turn * .6, side * .5)); p.world('head', body(head, hturn, hside)); return p

# ---------------------------------------------------------------- standing
def standing(t=0., lamp=True, breath=0., sway=0., look=(8, 0, 0), droop=0.):
    """breath -1..1; weight a little on her left leg"""
    p = Pose(RIG, (-.012 + sway * .004, -.008, .925 + breath * .0008), body(0, 2, -1.2)); posture(p, 3 + droop, 6 - breath * 1.1 + droop, look[0], -4, look[1], 1.0, look[2])
    if lamp: grip_arm(p, LAMP + (sway * .004, breath * .003, breath * .004))
    else: arm_dir(p, 'R', 3 + sway, 13, 14, curl=0)
    arm_dir(p, 'L', 2 - sway * .7, 13, 16 + breath)
    legs(p, (STAND('R', .035)[0], 0, -7), (STAND('L', -.02)[0], 0, 6)); return p
def idle(n=45, lamp=True):
    P = [standing(0, lamp, np.sin(TAU * i / n), np.sin(TAU * i / n + .8), (9 + .8 * np.sin(TAU * i / n - .5), 1.5 * np.sin(TAU * i / n + 2.), 0)) for i in range(n)]
    return dress(P, True)

# ---------------------------------------------------------------- walking
def walker(n, cycles, v=.95, left=None, name=''):
    T = n / 15 / cycles; st = .62; P = []
    front = .262
    for i in range(n):
        ph = i / n * cycles; f = {'R': ph, 'L': ph + .5}; F = {S: FT[S].cycle(f[S], v, T, st, front, strike=15, off=-40, lift=.015) for S in 'RL'}
        c1, s1 = np.cos(TAU * ph), np.sin(TAU * ph); bob = np.cos(2 * TAU * (ph - .06))
        # highest over the standing leg; lowest just after a heel lands
        x = .016 * np.sin(TAU * (ph + .02)); z = .897 - .011 * bob; yaw = 5 * np.cos(TAU * (ph - .02)); roll = 2.4 * np.sin(TAU * ph)
        p = Pose(RIG, (x, .004 * np.sin(2 * TAU * ph) + .01, z), body(1.5, yaw, -roll))
        for S in 'RL':                                          # never pull a leg longer than it is
            pass
        posture(p, 4, 7 + .8 * bob, 9 + .8 * np.cos(2 * TAU * (ph - .15)), -yaw * 1.9, -yaw * .10, roll * 1.3, 0)
        legs(p, (F['R'][0], F['R'][1], -4), (F['L'][0], F['L'][1], 4))
        grip_arm(p, LAMP + (x * .35, .004 * np.sin(2 * TAU * ph), -.005 * bob))
        if left is None: arm_dir(p, 'L', 3 + 13 * np.cos(TAU * (ph - .03)), 14, 14 + 7 * np.cos(TAU * (ph - .1)))
        else: left(p, i / n)
        P.append(p)
    return dress(P, True, 90, 9, scarf=lambda i: 5 + 5 * np.cos(2 * TAU * (i / n * cycles - .1)))
# the point where her left hand and his right hand meet, in her frame; t = 0..1 over the whole walk_hold loop
def meet(t): return np.array([-.335 + .008 * np.sin(TAU * t * 2), .055 + .030 * np.cos(TAU * t * 2 - .3), .782 + .007 * np.cos(TAU * t * 3)])
R_HOLDL = hand_rot('L', (-.42, .10, -.88), (-.10, 1, .12))
def hold_left(p, t):
    w = meet(t) - R_HOLDL @ (PALM_L - H('hand_L')) + (.010, 0, .012); p.ik('uarm_L', 'farm_L', 'hand_L', w, (-.5, -1, .1), (0, -1, 0)); p.world('hand_L', R_HOLDL); p.local('fingers_L', Ry(-38)); return p

# ---------------------------------------------------------------- acting
def look_hand(n=45):
    """lifts the bare hand, looks at it, slowly closes it"""
    P = []
    for i in range(n):
        t = i / 15; a = ease(t, .1, 1.25); c = ease(t, 1.6, 2.7); b = np.sin(TAU * i / 45)
        p = standing(0, True, b, 0, (9 + 19 * ease(t, .25, 1.2) + 3 * c, 13 * ease(t, .25, 1.2), -3 * a), droop=3 * a)
        w0 = p.pos('hand_L').copy(); R0 = p.rot('hand_L').copy(); q1 = np.array([-.140, .300, 1.120 - .012 * c])
        w = keys(t, (.1, w0), (.7, (-.27, .17, .95)), (1.3, q1)) if t < 1.3 else q1
        R1 = hand_rot('L', (.40, .52, .72), (-.72, .10, .50)); R = slerp(R0, R1, ease(t, .2, 1.2))
        p.ik('uarm_L', 'farm_L', 'hand_L', w, (-.6, -.3, -1), (0, -1, 0)); p.world('hand_L', R); p.local('fingers_L', Ry(-8 - 14 * a - 72 * c)); P.append(p)
    return dress(P, False)
def slerp(A, B, t):
    q = mat_quat(A), mat_quat(B); d = np.dot(*q); b = q[1] if d >= 0 else -q[1]; d = min(abs(d), 1); th = np.arccos(d)
    q = q[0] + (b - q[0]) * t if th < 1e-3 else (q[0] * np.sin((1 - t) * th) + b * np.sin(t * th)) / np.sin(th); w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])
def look_down(n=30):
    P = []
    for i in range(n):
        t = i / 15; a = ease(t, .15, 1.35); b = np.sin(TAU * i / 45)
        p = Pose(RIG, (-.012, -.008 - .022 * a, .925), body(2 * a, 2, -1.2)); posture(p, 3 + 7 * a, 6 + 13 * a, 9 + 43 * a, -4 + 5 * a, 0, 1, -2 * a)
        grip_arm(p, LAMP + np.array([.03, -.02, .015]) * a + (0, b * .002, b * .003)); arm_dir(p, 'L', 2 + 4 * a, 13 + 4 * a, 16 + 6 * a); legs(p, (STAND('R', .035)[0], 0, -7), (STAND('L', -.02)[0], 0, 6)); P.append(p)
    return dress(P, False)
def step_aside(n=23):
    """one careful step of 0.6 m to her left; the root moves"""
    P = []
    for i in range(n):
        t = i / 15; T1 = 1.45; w = ease(t, .10, 1.30)
        L0, R0 = STAND('L', -.02)[0], STAND('R', .035)[0]; l, r = ease(t, .12, .68), ease(t, .74, 1.34); lift = lambda q: np.array([0, 0, .055 * np.sin(np.pi * np.clip(q, 0, 1)) ** 1.0])
        L = L0 + (-.6 * l, .02 * np.sin(np.pi * l), 0) + lift((t - .12) / .56); R = R0 + (-.6 * r, -.015 * np.sin(np.pi * r), 0) + lift((t - .74) / .60)
        bx = -.6 * w; dip = .076 * np.sin(np.pi * ease(t, .12, 1.34)) ** .8 + .006 * np.sin(np.pi * l)
        p = Pose(RIG, (-.012 + bx, -.008, .925 - dip), body(0, 2, -1.2 - 4 * np.sin(np.pi * ease(t, .1, .9))))
        d = np.sin(np.pi * ease(t, 0, 1.45)); posture(p, 3 + 2 * d, 6 + 3 * d, 9 + 24 * d, -4, 6 * d, 1 + 3 * d, 0)
        grip_arm(p, LAMP + (bx + .02 * d, 0, -.01 * d)); arm_dir(p, 'L', 2, 13 + 12 * d, 16 + 8 * d); legs(p, (R, 6 * np.sin(np.pi * r), -7), (L, -6 * np.sin(np.pi * l), 6)); P.append(p)
    return dress(P, False, sides=True)
BREATH = 32
def blow(n=53):
    P = []; G0 = LAMP; G1 = np.array([.030, .34, 1.45]) - FL
    for i in range(n):
        t = i / 15; up = ease(t, .1, 1.3) * (1 - ease(t, 2.55, 3.45)); inh = keys(t, (1.35, 0), (1.95, 1), (2.13, .2), (2.5, 0)); lean = keys(t, (1.75, 0), (2.10, 1), (2.45, 1), (3.1, 0)); b = np.sin(TAU * i / 53)
        p = Pose(RIG, (-.012, -.008 - .015 * inh + .012 * lean, .925), body(3 * lean, 2, -1.2)); posture(p, 3 - 2 * inh + 6 * lean, 6 - 6 * inh + 11 * lean, 9 - 2 * up - 5 * inh + 13 * lean, -4 - 3 * up, -4 * up, 1, 0)
        g = G0 + (G1 - G0) * up + np.array([.02, .05, 0]) * np.sin(np.pi * up); R = slerp(R_LAMP, hand_rot('R', (-.35, .75, .50), (-.75, -.10, .60)), up); grip_arm(p, g, R, (.40, -.15, -1))
        arm_dir(p, 'L', 2 + 5 * up, 13, 16 + 10 * up); legs(p, (STAND('R', .035)[0], 0, -7), (STAND('L', -.02)[0], 0, 6)); P.append(p)
    return dress(P, False)
# hands of the child, in her frame: he stands 0.55 m in front of her, turned toward her
def child_hands(t=0.): d = .004 * np.sin(TAU * t); return {'R': np.array([.115, .315, .735 + d]), 'L': np.array([-.115, .315, .735 + d])}
def kneel_pose(a, br=0., t=0., from_pose=None):
    """a: 0 standing .. 1 on the right knee"""
    dn = smooth(a); hz = .925 + (.560 - .925) * dn + br * .0015; hy = -.008 + (-.075 + .008) * dn - .05 * np.sin(np.pi * dn)
    p = Pose(RIG, (-.012 + .012 * dn, hy, hz), body(6 * np.sin(np.pi * dn) + 3 * dn, 2 - 6 * dn, -1.2)); posture(p, 3 + 4 * dn + 8 * np.sin(np.pi * dn), 6 + 7 * dn - br, 9 + 3 * dn + 8 * np.sin(np.pi * dn), -4 + 8 * dn, 0, 1, 3 * dn)
    # left foot steps a little ahead, right foot goes back onto its toes, right knee to the floor
    lf = ease(a, 0, .5); rf = ease(a, .28, .92); L = STAND('L', -.02)[0] + (-.055 * lf, .155 * lf, .03 * np.sin(np.pi * lf))
    foot = FT['R'].ankle(0, -62 * rf); R = np.array([.095, .035 * (1 - rf) - .400 * rf + (foot[1] - 0.), foot[2] + .05 * np.sin(np.pi * rf)])
    legs(p, (R, -62 * rf, -7 * (1 - rf)), (L, 0, 8))
    return p
def kneel(n, loop):
    P = []; RR = hand_rot('R', (-.10, .92, -.10), (-.95, .05, .35)); RL = hand_rot('L', (.10, .92, -.10), (.95, .05, .35))
    for i in range(n):
        if loop: a, b, t = 1., np.sin(TAU * i / n), i / n
        else: a, b, t = i / (n - 1), 0., 0.
        p = kneel_pose(a, b, t); h = child_hands(t) if loop else child_hands(0); e = 1. if loop else ease(a, .25, .95); q = standing(0, False)
        for S, R1 in (('R', RR), ('L', RL)):
            c = GRIP if S == 'R' else PALM_L; w1 = h[S] - R1 @ (c - H('hand_' + S)); off = q.pos('hand_' + S) - q.pos('uarm_' + S); w0 = p.pos('uarm_' + S) + off * (1 - .12 * e); w = w0 + (w1 - w0) * e; s = 1 if S == 'R' else -1
            p.ik('uarm_' + S, 'farm_' + S, 'hand_' + S, w, (s * .55, -.8 * (1 - e) - .2, -1.0 * e), (0, -1, 0)); p.world('hand_' + S, slerp(p.rot('farm_' + S), R1, e))
        p.local('fingers_L', Ry(-8 - 26 * e)); P.append(p)
    return dress(P, loop, floor=True, cap=dict(FR=30, FL=24, BR=60, BL=60), wind=lambda i, k: ({'FL': 24, 'FR': 13}.get(k, 0) * (1 if loop else ease(i / (n - 1), .2, .9))))
def startle(n=18):
    """looks up, half a step back, 1.2 s, holds; no lamp"""
    P = []
    for i in range(n):
        t = i / 15; j = ease(t, .10, .34); st = ease(t, .22, .62); sett = ease(t, .55, 1.1); k = j * (1 - .35 * sett)
        p = Pose(RIG, (-.012 + .01 * st, -.008 - .13 * st, .925 - .020 * st - .012 * np.sin(np.pi * j)), body(-3 * k + 2 * st, 2 + 5 * st, -1.2)); posture(p, 3 - 6 * k, 6 - 8 * k, 9 - 30 * j + 10 * sett, -4 - 6 * st, 14 * j - 6 * sett, 1, -3 * j)
        for S, a, b, c in (('R', 26, 22, 62), ('L', 38, 24, 82)): arm_dir(p, S, 3 + a * k, 13 + (b - 13) * k, 14 + c * k, curl=18 * k)
        R0 = STAND('R', .035)[0]; R = R0 + (.015 * st, -.30 * st, .045 * np.sin(np.pi * st)); pitch = -14 * np.sin(np.pi * st) - 0 * st; legs(p, (R, pitch, -7 - 10 * st), (STAND('L', -.02)[0], 0, 6)); P.append(p)
    return dress(P, False, scarf=lambda i: 12 * ease(i / 15, .1, .4) * (1 - ease(i / 15, .5, 1.1)))
def run(n=10, v=3.0):
    T = n / 15; st = .36; P = []
    for i in range(n):
        ph = i / n; F = {S: FT[S].cycle(ph + (0 if S == 'R' else .5), v, T, st, .230, strike=8, off=-62, lift=.20, flat=.10, rise=.35, mid=-70) for S in 'RL'}
        b2 = np.cos(2 * TAU * (ph - st / 2)); z = .868 - .030 * b2; yaw = 9 * np.cos(TAU * (ph - .02)); roll = 3 * np.sin(TAU * ph)
        p = Pose(RIG, (.012 * np.sin(TAU * (ph + .02)), .02, z), body(9, yaw, -roll)); posture(p, 7, 10, 15 + 2 * b2, -yaw * 2.4, 3 * np.sin(TAU * ph), roll * 1.4, 0)
        legs(p, (F['R'][0], F['R'][1], -2), (F['L'][0], F['L'][1], 2)); sw = np.cos(TAU * (ph - .03))
        arm_dir(p, 'R', 0 - 38 * sw, 14, 66 - 14 * sw, twist=16, curl=0); arm_dir(p, 'L', 0 + 38 * sw, 14, 66 + 14 * sw, twist=16, curl=46)
        w = 5 * np.sin(TAU * (2 * ph)); q = align((0, 0, -1), (0, 1, 0), (-.34, -.93, .04 + .16 * np.sin(TAU * (2 * ph + .3))), (-.2, .3, 1)); p.pos('scarf'); p.R[RIG.i['scarf']] = q; P.append(p)
    return dress(P, True, 120, 9, rest=(4, 26), extra=lambda i, k: (5 if k[0] == 'F' else 9) * np.sin(TAU * (2 * i / n + (.1 if k[1] == 'R' else .45))), wind=lambda i, k: 7 if k[0] == 'F' else 10, cap=58)

PUSH = {'R': hand_rot('R', (.05, .22, .97), (-1, 0, .1)), 'L': hand_rot('L', (-.05, .22, .97), (1, 0, .1))}
def slam(n=33):
    """she throws herself against the door (it is shut at 0.27 s), hangs there out of breath, then holds it: something has creaked"""
    P = []
    for i in range(n):
        t = i / 15; a = ease(t, 0, .24); hit = np.exp(-max(0, t - .27) * 7) * np.sin(max(0, t - .27) * 26) if t > .27 else 0.; still = ease(t, 1.5, 1.8); b = np.sin(TAU * t * 1.25) * ease(t, .4, .7) * (1 - .85 * still); sag = ease(t, .45, 1.0) * (1 - .6 * still)
        p = Pose(RIG, (-.01, .10 * a - .03 * sag - .02 * hit, .925 - .085 * a - .012 * sag + .004 * b), body(13 * a - 3 * sag, 3, -1.5)); posture(p, 5 + 3 * a + 4 * sag - 1.5 * b, 7 + 5 * a + 5 * sag - 3 * b, 9 - 4 * a + 30 * sag - 2 * b + 5 * hit, -5, 0, 1, 2 * sag)
        for S, sx, z in (('R', .17, 1.36), ('L', -.19, 1.30)):
            c = GRIP if S == 'R' else PALM_L; w1 = np.array([sx, .60, z - .05 * sag]) - PUSH[S] @ (c - H('hand_' + S)); w0 = p.pos('uarm_' + S) + np.array([.10 if S == 'R' else -.10, .20, -.34]); k = ease(t, .02, .20); s = 1 if S == 'R' else -1
            p.ik('uarm_' + S, 'farm_' + S, 'hand_' + S, w0 + (w1 - w0) * k, (s * .8, -.4, -1), (0, -1, 0)); p.world('hand_' + S, slerp(p.rot('farm_' + S), PUSH[S], k))
        p.local('fingers_L', Ry(-4 - 8 * sag)); q = ease(t, 0, .22)
        L = STAND('L', -.02)[0] + (-.02, .24 * q, .05 * np.sin(np.pi * q)); foot = FT['R'].ankle(0, -38 * q); R = np.array([.10, foot[1] - .36 * q, foot[2] + .03 * np.sin(np.pi * q)]); legs(p, (R, -38 * q, -8), (L, 0, 8)); P.append(p)
    return dress(P, False, 120, 9, rest=(4, 8), scarf=lambda i: 30 * np.exp(-i / 5))
def yank(n=13):
    """something takes her by the waist, backwards. She still looks at the door; arms and legs stay behind"""
    P = []
    for i in range(n):
        t = i / 15; a = ease(t, 0, .16); f = np.sin(TAU * t * 5.5); g = np.sin(TAU * t * 4.1 + 1)
        p = Pose(RIG, (-.01, -.10 * a, .925 - .20 * a + .01 * f), body(24 * a, 3 + 5 * a * g, -1.5 + 6 * a)); posture(p, 5 + 26 * a, 7 + 26 * a + 2 * f, 9 - 30 * a, -5, 4 * a, 1, -6 * a)
        for S, sx in (('R', 1), ('L', -1)):
            d = unit(np.array([sx * (.20 + .06 * g * sx), 1, .16 + .12 * sx * f])); q = p.pos('uarm_' + S); w = q + d * (.30 + .19 * a); p.ik('uarm_' + S, 'farm_' + S, 'hand_' + S, w, (sx * .6, -.2, -1), (0, -1, 0)); p.world('hand_' + S, slerp(PUSH[S], hand_rot(S, (sx * .15, .95, .25), (-sx, 0, .2)), a))
        p.local('fingers_L', Ry(-3))
        for S, sx in (('R', 1), ('L', -1)):
            h0 = p.pos('thigh_' + S); r = np.array([.115 * sx, .20 if S == 'L' else -.30, .10]); w = h0 + np.array([.05 * sx + .02 * g, .52 + .05 * sx * f, -.60 + .06 * sx * g]); w[2] = max(w[2], .115); w = r + (w - r) * a; p.ik('thigh_' + S, 'shin_' + S, 'foot_' + S, w, (.1 * sx, .6, 1), (0, 1, 0)); p.world('foot_' + S, body(-30 * a, -6 * sx))
        P.append(p)
    return dress(P, False, 200, 9, rest=(30, -4), scarf=lambda i: 60, floor=True, cap=70)

def report(P, name): print('   ', name, 'stretch %.1f mm' % (1000 * max(p.stretch for p in P)), end='')
def build_all():
    W, WH = 17, 34
    A = {}
    A['idle'] = to_anim(idle(45), True); A['walk'] = to_anim(walker(W, 1), True, extra=dict(speed=.95, travel=round(.95 * W / 15, 4)))
    A['walk_hold'] = to_anim(walker(WH, 2, left=hold_left), True, extra=dict(speed=.95, travel=round(.95 * WH / 15, 4)))
    A['look_hand'] = to_anim(look_hand(), False); A['look_down'] = to_anim(look_down(), False); A['step_aside'] = to_anim(step_aside(), False)
    A['blow'] = to_anim(blow(), False, extra=dict(breath=BREATH)); A['kneel_down'] = to_anim(kneel(23, False), False); A['kneel_hold'] = to_anim(kneel(30, True), True)
    A['nolamp_idle'] = to_anim(idle(45, False), True); A['startle'] = to_anim(startle(), False); A['run'] = to_anim(run(), True, extra=dict(speed=3.0, travel=2.0)); A['slam'] = to_anim(slam(), False); A['yank'] = to_anim(yank(), False)
    return A
