"""music box and doors: meshes, textures (props.png), animations"""
import numpy as np
from scipy import ndimage as nd
from meshkit import *
from bakekit import *
from rig import *
TAU = 2 * np.pi
C = dict(leaf1=Chart(0, 0, 76, 200), leaf2=Chart(76, 0, 84, 168), front=Chart(160, 0, 96, 44), lid=Chart(160, 44, 96, 44), mirror=Chart(160, 88, 96, 50), cyl=Chart(160, 138, 96, 32),
         comb=Chart(160, 170, 60, 30), velvet=Chart(220, 170, 36, 30), frame2=Chart(76, 168, 84, 32), frame1=Chart(0, 200, 76, 56), brass=Chart(76, 200, 28, 28), side=Chart(104, 200, 60, 28),
         edge=Chart(76, 228, 88, 12), ice=Chart(164, 200, 44, 44), sk=Chart(208, 200, 48, 44), key=Chart(76, 240, 28, 16), wood=Chart(104, 240, 60, 16))

class Prop(Mesh):
    hard = True
    def patch(s, o, u, v, nu, nv, ch, bone, st=(0, 0, 1, 1), double=False):
        """flat piece: corner o, edges u and v; u x v points outward. st = part of the chart (left, top, right, bottom), v runs from bottom to top"""
        o, u, v = [np.array(x, float) for x in (o, u, v)]; I = [[s.vert(o + u * i / nu + v * j / nv, bone) for i in range(nu + 1)] for j in range(nv + 1)]
        t = lambda i, j: ch(st[0] + (st[2] - st[0]) * i / nu, st[3] + (st[1] - st[3]) * j / nv)
        for j in range(nv):
            for i in range(nu): s.quad(I[j][i], I[j][i + 1], I[j + 1][i + 1], I[j + 1][i], t(i, j), t(i + 1, j), t(i + 1, j + 1), t(i, j + 1), double=double, diag=(i + j) % 2)
    def turned(s, rows, c, ax, bone, ch, n=6, up=(0, 0, 1), cap=(1, 1), start=0., st=(0, 0, 1, 1)):
        """lathe: rows = (along the axis, radius)"""
        ax = unit(ax); a = unit(np.array(up, float) - ax * np.dot(up, ax)); b = np.cross(ax, a); c = np.array(c, float); L = rows[-1][0] - rows[0][0]
        P = [[c + ax * l + r * (a * np.cos(start + TAU * i / n) + b * np.sin(start + TAU * i / n)) for i in range(n)] for l, r in rows]
        uv = [[ch(st[0] + (st[2] - st[0]) * i / n, st[1] + (st[3] - st[1]) * (l - rows[0][0]) / L) for i in range(n + 1)] for l, r in rows]; I = s.grid(P, bone, uv)
        for k, o in ((0, -ax), (-1, ax)):
            if cap[k]:
                J = [s.vert(p, bone) for p in P[k]]; s.cap(J, [ch(.5 + .3 * np.cos(TAU * i / n), .5 + .3 * np.sin(TAU * i / n)) for i in range(n)], o)
        return I

# ------------------------------------------------------------------ music box
MB = [("box", -1, (0, 0, 0)), ("lid", 0, (0, -.062, .086)), ("cylinder", 0, (-.040, -.012, .070)), ("skaters", 0, (.048, .004, .068)), ("key", 0, (.106, .0, .045))]
def musicbox():
    m = Prop(); W, D_, H_ = .100, .065, .086; w = .009; F = .056
    m.part_now = 'box'
    m.patch((W, D_, 0), (-2 * W, 0, 0), (0, 0, H_), 4, 2, C['front'], 0); m.patch((-W, -D_, 0), (2 * W, 0, 0), (0, 0, H_), 2, 1, C['side'], 0)
    m.patch((W, -D_, 0), (0, 2 * D_, 0), (0, 0, H_), 2, 2, C['side'], 0); m.patch((-W, D_, 0), (0, -2 * D_, 0), (0, 0, H_), 2, 2, C['side'], 0)
    m.patch((-W, D_, 0), (2 * W, 0, 0), (0, -2 * D_, 0), 1, 1, C['wood'], 0)
    e = C['edge']                                                                                                      # rim and inner walls
    m.patch((-W, D_ - w, H_), (2 * W, 0, 0), (0, w, 0), 2, 1, e, 0); m.patch((-W, -D_, H_), (2 * W, 0, 0), (0, w, 0), 2, 1, e, 0)
    m.patch((-W + w, -D_ + w, H_), (0, 2 * D_ - 2 * w, 0), (-w, 0, 0), 1, 1, e, 0); m.patch((W - w, D_ - w, H_), (0, -2 * D_ + 2 * w, 0), (w, 0, 0), 1, 1, e, 0)
    vel = C['velvet']; h = H_ - F; m.part_now = 'well'; m.bias = dict(well=.05, comb=.005, lid=.004)
    m.patch((-W + w, D_ - w, F), (2 * W - 2 * w, 0, 0), (0, 0, h), 2, 1, vel, 0, (0, 0, 1, .5)); m.patch((W - w, -D_ + w, F), (-2 * W + 2 * w, 0, 0), (0, 0, h), 2, 1, vel, 0, (0, 0, 1, .5))
    m.patch((-W + w, -D_ + w, F), (0, 2 * D_ - 2 * w, 0), (0, 0, h), 1, 1, vel, 0, (0, 0, .8, .5)); m.patch((W - w, D_ - w, F), (0, -2 * D_ + 2 * w, 0), (0, 0, h), 1, 1, vel, 0, (0, 0, .8, .5))
    m.patch((-W + w, -D_ + w, F), (2 * W - 2 * w, 0, 0), (0, 2 * D_ - 2 * w, 0), 3, 2, vel, 0)
    # lid, closed in rest: hinge at the back upper edge
    m.part_now = 'lid'; t = .011; z0 = H_ + .0005; m.patch((-W, -D_, z0 + t), (2 * W, 0, 0), (0, 2 * D_, 0), 3, 2, C['lid'], 1, (1, 1, 0, 0)); m.patch((W - .004, -D_ + .004, z0), (-2 * W + .008, 0, 0), (0, 2 * D_ - .008, 0), 3, 2, C['mirror'], 1, (1, 1, 0, 0))
    for o, u in (((W, D_, z0), (-2 * W, 0, 0)), ((-W, -D_, z0), (2 * W, 0, 0)), ((W, -D_, z0), (0, 2 * D_, 0)), ((-W, D_, z0), (0, -2 * D_, 0))): m.patch(o, u, (0, 0, t), 1, 1, e, 1)
    # cylinder with pins, bearings, comb
    m.part_now = 'cylinder'; cx, cy, cz = MB[2][2]; m.turned([(-.036, .0165), (0, .0165), (.036, .0165)], (cx, cy, cz), (1, 0, 0), 2, CylChart(C['cyl']), n=7, cap=(1, 1))
    m.part_now = 'comb'; m.patch((cx - .036, cy + .019, .0735), (.072, 0, 0), (0, .034, -.004), 2, 2, CombChart(C['comb']), 0)
    # ice, skaters
    m.part_now = 'ice'; sx, sy, sz = MB[3][2]; n = 8; P = [(sx + .040 * np.sin(TAU * i / n), sy + .040 * np.cos(TAU * i / n), sz) for i in range(n)]
    I = [m.vert(p, 3) for p in P]; mid = m.vert((sx, sy, sz), 3); u = [C['ice'](.5 + .48 * np.sin(TAU * i / n), .5 - .48 * np.cos(TAU * i / n)) for i in range(n)]
    for i in range(n): j = (i + 1) % n; m.tri(I[j], I[i], mid, u[j], u[i], C['ice'](.5, .5))
    Q = [[(x * 1., y, F + .001) for x, y, _ in P], [(x, y, z) for x, y, z in P]]; m.grid(Q, 3, [[C['brass'](i / n, t) for i in range(n + 1)] for t in (1, 0)])
    m.part_now = 'skater'
    for s, col in ((1, 0), (-1, 1)): skater(m, np.array([sx, sy, sz]), s, col)
    m.part_now = 'key'; kx, ky, kz = MB[4][2]; m.turned([(-.007, .0022), (.010, .0022)], (kx, ky, kz), (1, 0, 0), 4, C['brass'], n=3, cap=(0, 0))
    for (o, u) in (((kx + .008, ky - .015, kz - .009), (0, .030, 0)), ((kx + .008, ky + .015, kz - .009), (0, -.030, 0))): m.patch(o, u, (0, 0, .018), 1, 1, C['key'], 4)
    return m
class CylChart:
    """pins run round the drum"""
    def __init__(s, c): s.c = c
    def __call__(s, a, l): return s.c(l, a)
class CombChart(CylChart):
    def __call__(s, a, b): return s.c(a, b)
def skater(m, c, s, k):
    """a child of 48 mm on one leg, the other leg stretched back, hands to the partner. s: which side of the turntable; faces the middle"""
    sk = C['sk']; f = np.array([-s, 0, 0.]); l = np.array([0, s * 1.0, 0]); z = np.array([0, 0, 1.]); o = c + np.array([s * .0165, 0, 0]); at = lambda a, b, h: o + f * a + l * b + z * h
    col = lambda i, j: (lambda a, b: sk((8 * i + 1 + a * 6) / 47, (j + b) / 43))
    coat, face, hat, leg = col(k, 0), col(2 + k, 0), col(4, 0), col(5, 0); n = 5
    ringp = lambda a, b, h, r, r2, w=0.: [at(a + r * np.cos(TAU * i / n + w), b + r2 * np.sin(TAU * i / n + w), h) for i in range(n)]
    R = [ringp(-.0010, 0, .0150, .0100, .0092), ringp(.0012, 0, .0275, .0052, .0062), ringp(.0030, 0, .0330, .0024, .0026)]                 # coat, leaning in
    uv = [[coat(i / n, t) for i in range(n + 1)] for t in (15, 5, 0)]; m.grid(R, 3, uv)
    R = [ringp(.0040, 0, .0328, .0060, .0056, np.pi), ringp(.0040, 0, .0390, .0066, .0064, np.pi)]; m.grid(R, 3, [[face(i / n, t) for i in range(n + 1)] for t in (12, 4)])       # head
    top = m.vert(at(.0030, 0, .0480 if k else .0505), 3); I = [m.vert(p, 3) for p in ringp(.0038, 0, .0388, .0076, .0074)]; cc = np.mean([m.v[i] for i in I], 0)                                            # hat
    for i in range(n):
        j = (i + 1) % n; a, b, d = [np.array(m.v[q]) for q in (I[i], I[j], top)]; t = [I[i], I[j], top]; u = [hat(i / n, 9), hat((i + 1) / n, 9), hat((i + .5) / n, 0)]
        if np.dot(np.cross(b - a, d - a), (a + b + d) / 3 - cc) < 0: t[0], t[1] = t[1], t[0]; u[0], u[1] = u[1], u[0]
        m.tri(*t, *u)
    def stick(p, q, r, ch, t0, t1):
        d = unit(q - p); a = unit(np.cross(d, z if abs(d[2]) < .9 else l)); b = np.cross(d, a); P = [[x + r_ * (a * np.cos(TAU * i / 3) + b * np.sin(TAU * i / 3)) for i in range(3)] for x, r_ in ((p, r), (q, r * .8))]
        m.grid(P, 3, [[ch(i / 3, t) for i in range(4)] for t in (t0, t1)])
    stick(at(0, .002, .0160), at(.0012, .002, .0005), .0021, leg, 0, 14); stick(at(-.002, -.003, .0165), at(-.0175, -.004, .0125), .0021, leg, 0, 14)
    stick(at(.0018, .0058, .0285), at(.0300, -.0052, .0268), .0021, coat, 2, 6)
RM = Rig(MB)
def box_pose(lid, cyl=0., sk=0., key=0.):
    p = Pose(RM, (0, 0, 0)); p.local('lid', Rx(lid)); p.local('cylinder', Rx(-cyl)); p.local('skaters', Rz(sk)); p.local('key', Rx(key)); return p
def box_anims():
    # two turns a loop, so that the first and last frame join without a sign change
    n = 120; play = [box_pose(108, 720 * i / n, 720 * i / n, 720 * i / n) for i in range(n)]
    op = [box_pose(108 * (ease(i / 15, .15, 1.75) + .035 * np.sin(np.pi * np.clip((i / 15 - 1.75) / .5, 0, 1)))) for i in range(35)]
    return dict(open=to_anim(op, False), play=to_anim(play, True))

# ------------------------------------------------------------------ doors, face toward +y, floor at z = 0
D1 = [("frame", -1, (0, 0, 0)), ("leaf_R", 0, (.80, -.030, 0)), ("leaf_L", 0, (-.80, -.030, 0)), ("handle_R", 1, (.072, .034, 1.19)), ("handle_L", 2, (-.072, .034, 1.19))]
def handle(m, x, y, z, s, bone):
    """curved brass lever, diamond section, pointing away from the gap between the leaves"""
    m.part_now = 'handle'; R = []
    for a, h, d, r in ((-.014, .004, .040, .021), (.075, .012, .050, .015), (.165, -.012, .046, .017)): R.append([(x + s * a, y + d + r * .9, z + h), (x + s * a, y + d, z + h - r), (x + s * a, y + d - r * .9, z + h), (x + s * a, y + d, z + h + r)])
    I = m.grid(R, bone, [[C['brass'](i / 4, t) for i in range(5)] for t in (0, .5, 1)]); m.cap(I[2], [C['brass'](.5, .5)] * 4, (s, 0, 0))
def door1():
    m = Prop(); W, H_ = .80, 2.40; T = .055; g = .002
    for s, b in ((1, 1), (-1, 2)):
        m.part_now = 'leaf'; ch = C['leaf1']                                                      # chart: left edge = where the leaves meet
        if s > 0: m.patch((W, 0, 0), (-W + g, 0, 0), (0, 0, H_), 2, 6, ch, b, (0, 0, 1, 1)); m.patch((g, -T, 0), (W - g, 0, 0), (0, 0, H_), 1, 3, ch, b, (1, 0, 0, 1)); m.patch((g, 0, 0), (0, -T, 0), (0, 0, H_), 1, 2, C['frame1'], b, (0, 0, .12, 1))
        else: m.patch((-g, 0, 0), (-W + g, 0, 0), (0, 0, H_), 2, 6, ch, b, (1, 0, 0, 1)); m.patch((-W, -T, 0), (W - g, 0, 0), (0, 0, H_), 1, 3, ch, b, (0, 0, 1, 1)); m.patch((-g, -T, 0), (0, T, 0), (0, 0, H_), 1, 2, C['frame1'], b, (0, 0, .12, 1))
        handle(m, s * .072, .0, 1.19, s, 3 if s > 0 else 4)
    m.part_now = 'frame'; f = C['frame1']; P = .20; Y = .070                                       # posts, jambs, lintel
    for x in (W - .012, -W - P + .012): m.patch((x + P, Y, 0), (-P, 0, 0), (0, 0, H_ + .24), 1, 4, f, 0, (0, 0, .42, 1))
    m.patch((W, Y, 0), (0, -Y - .06, 0), (0, 0, H_), 1, 4, f, 0, (.44, 0, .56, 1)); m.patch((-W, -.06, 0), (0, Y + .06, 0), (0, 0, H_), 1, 4, f, 0, (.44, 0, .56, 1))
    m.patch((W, Y, H_), (-2 * W, 0, 0), (0, 0, .24), 4, 1, f, 0, (.58, 0, 1, 1)); m.patch((-W, Y, H_), (2 * W, 0, 0), (0, -Y - .06, 0), 2, 1, f, 0, (.44, 0, .56, 1))
    m.patch((W + P + .05, Y + .03, H_ + .24), (-2 * W - 2 * P - .10, 0, 0), (0, 0, .07), 4, 1, f, 0, (.60, .02, .98, .22)); m.patch((-W - P - .05, Y + .03, H_ + .24), (2 * W + 2 * P + .10, 0, 0), (0, -.03, 0), 2, 1, f, 0, (.6, .2, .98, .3))
    return m
RD1 = Rig(D1)
def door1_anims():
    P = []
    for i in range(48):                                                                            # 3.2 s: handles, a crack, a pause, then both leaves swing away from us
        t = i / 15; h = ease(t, .15, .45) * (1 - ease(t, 1.0, 1.4)); a = 5 * ease(t, .5, .9) + 91 * ease(t, 1.0, 3.15) ** 1.15; b = 2 * ease(t, .7, 1.1) + 92 * ease(t, 1.25, 3.2) ** 1.15
        p = Pose(RD1, (0, 0, 0)); p.local('leaf_R', Rz(a)); p.local('leaf_L', Rz(-b)); p.local('handle_R', Ry(26 * h)); p.local('handle_L', Ry(-26 * h)); P.append(p)
    return dict(open=to_anim(P, False))
Y2 = .10                                                       # the green door's frame stands this far out of the wall; the leaf lies flush with it and is pulled toward us, so one sees how thick it is
D2 = [("frame", -1, (0, 0, 0)), ("leaf", 0, (.46, Y2, 0)), ("knob", 1, (-.399, Y2 + .02, 1.005))]
class Turned:
    """chart used lying down: moldings run up the posts"""
    def __init__(s, c): s.c = c
    def __call__(s, a, b): return s.c(b, a * .62)
class TurnedJ(Turned):
    def __call__(s, a, b): return s.c(b, .68 + .30 * a)
def door2():
    m = Prop(); W, H_ = .46, 1.98; T = .065; Y = Y2; f = C['frame2']; e = Turned(f); g = .003
    m.part_now = 'leaf'; ch = C['leaf2']; m.patch((W, Y, 0), (-2 * W + g, 0, 0), (0, 0, H_), 2, 6, ch, 1); m.patch((-W + g, Y - T, 0), (2 * W - g, 0, 0), (0, 0, H_), 2, 6, ch, 1, (.88, 0, .1, 1))
    p = (.015, .02, .06, .98); m.patch((-W + g, Y, 0), (0, -T, 0), (0, 0, H_), 1, 4, ch, 1, p); m.patch((-W + g, Y, H_), (0, -T, 0), (2 * W - g, 0, 0), 1, 1, ch, 1, p); m.patch((W, Y - T, 0), (0, T, 0), (0, 0, H_), 1, 2, ch, 1, p)      # its edges: plain painted wood
    m.part_now = 'knob'; m.turned([(0, .012), (.040, .031), (.066, .024)], (-.399, Y, 1.005), (0, 1, 0), 2, C['brass'], n=5, cap=(0, 1))
    m.part_now = 'frame'; P = .13; B = -.10; F = Y + .025; H2 = .15
    for s in (1, -1):
        x = W * s; o = (W + P) * s                                                                # face of the post, its outer side, its inner side
        m.patch((max(x, o), F, 0), (-P, 0, 0), (0, 0, H_), 1, 4, e, 0, (0, 0, 1, 1) if s > 0 else (1, 0, 0, 1))
        m.patch((o, B if s > 0 else F, 0), (0, (F - B) * s, 0), (0, 0, H_ + H2), 1, 4, e, 0); m.patch((x, F if s > 0 else B, 0), (0, (B - F) * s, 0), (0, 0, H_), 1, 4, TurnedJ(f), 0)
    m.patch((W + P + .03, F + .015, H_), (-2 * W - 2 * P - .06, 0, 0), (0, 0, H2), 4, 1, f, 0, (0, 0, 1, .62)); m.patch((-W, F, H_), (2 * W, 0, 0), (0, B - F, 0), 2, 1, f, 0, (0, .66, 1, .98))
    return m
RD2 = Rig(D2)
def door2_anims():
    P = []
    for i in range(36):                                                                            # 2.4 s
        t = i / 15; h = ease(t, .05, .40) * (1 - ease(t, .9, 1.3)); a = 4 * ease(t, .40, .70) + 92 * ease(t, .75, 2.38) ** 1.1; p = Pose(RD2, (0, 0, 0)); p.local('leaf', Rz(-a)); p.local('knob', Ry(-70 * h)); P.append(p)
    return dict(open=to_anim(P, False))

# ------------------------------------------------------------------ textures
def crop(pic, ch, x0, y0, x1, y1, pg, k=1.0, gain=1.15, gamma=1.18, sat=1.1, tint=(1, 1, 1)):
    s, t = pg.st(ch); b = max((x1 - x0) / ch.w, (y1 - y0) / ch.h) * .40; c = pic.at(x0 + (s if not callable(k) else k(s)) * (x1 - x0), y0 + t * (y1 - y0), b); return sharpen(grade(c, gain, gamma, sat, tint), .8, .9)
def paint(pg):
    F, I, M = Pic('art/frontdoor.png'), Pic('art/innerdoor.png'), Pic('art/musicbox.png')
    F.a[708:796, 588:722] = F.a[796:884, 588:722]; F.a[708:796, 304:436] = F.a[796:884, 304:436]                    # the painted levers go, the real ones are solid
    c = crop(F, C['leaf1'], 514, 4, 1018, 1532, pg); c = c[:, ::-1]; pg.put(C['leaf1'], c)          # right hand leaf of the drawing; left edge of the chart = the outer (hinge) side
    pg.put(C['leaf2'], crop(I, C['leaf2'], 3, 2, 884, 1770, pg, gain=1.12, gamma=1.25, sat=.95))
    # frame of the front door: fluted post | plain jamb | lintel, cut from the drawing's stiles and moldings
    ch = C['frame1']; s, t = pg.st(ch); x = np.interp(s, [0, .06, .21, .36, .42], [560, 600, 590, 600, 560]); post = grade(F.at(np.interp(s, [0, .42], [992, 1016]), 40 + t * 1400, 4), 1.05, 1.15, 1.05)
    fl = 1 + .30 * np.sin(np.clip((s - .05) / .32, 0, 1) * TAU * 3) * (s > .05) * (s < .37); post *= fl[..., None]; bl = (t < .10) | (t > .88); post[bl & (s < .43)] *= 1.12; post[((np.abs(t - .10) < .012) | (np.abs(t - .88) < .012)) & (s < .43)] *= .55
    jamb = grade(F.at(np.interp(s, [.43, .57], [4, 34]), 40 + t * 1400, 6), .85, 1.1, 1.0); lin = grade(F.at(np.interp(t, [0, 1], [60, 470]), np.interp(s, [.58, 1], [598, 640]), 6), 1.1, 1.15, 1.05)
    lin = grade(F.at(560 + (s - .58) / .42 * 400, 586 + t * 55, 4), 1.1, 1.15, 1.05); c = np.where((s < .43)[..., None], post, np.where((s < .57)[..., None], jamb, lin)); pg.put(ch, np.clip(c, 0, 255))
    ch = C['frame2']; s, t = pg.st(ch); c = grade(I.at(np.interp(t, [0, .62], [4, 76]), 200 + s * 1200, 5), 1.12, 1.25, .95); c = np.where((t < .63)[..., None], grade(I.at(np.interp(t, [0, .62], [398, 478]) * 0 + 12 + 56 * np.abs(np.sin(t * 9)), 200 + s * 1200, 5), 1.12, 1.25, .95), c); c *= (1 + .26 * np.sin(np.clip(t / .62, 0, 1) * TAU * 2 + 1))[..., None]; c[(t > .63)] *= .72; c[np.abs(t - .635) < .02] *= .5; pg.put(ch, np.clip(c, 0, 255))
    pg.put(C['front'], crop(M, C['front'], 31, 31, 811, 384, pg, gain=1.12, gamma=1.22, sat=1.0))
    ch = C['lid']; pg.put(ch, crop(M, ch, 0, 31, 1, 384, pg)); s, t = pg.st(ch); x = np.interp(s, [0, .07, .0701, .9299, .93, 1], [861, 896, 1251 - 240, 1251 + 240, 1606, 1641]); pg.put(ch, sharpen(grade(M.at(x, 31 + t * 353, 3), 1.12, 1.22, 1.0), .8, .9))
    c = crop(M, C['mirror'], 28, 425, 507, 668, pg, gain=1.05, gamma=1.05, sat=1.0, tint=(.96, 1, 1.06)); s, t = pg.st(C['mirror']); c += 26 * np.exp(-((s - t * .5 - .30) / .06) ** 2)[..., None] + 14 * np.exp(-((s - t * .5 - .48) / .03) ** 2)[..., None]; pg.put(C['mirror'], np.clip(c, 0, 255))
    ch = C['cyl']; c = crop(M, ch, 540, 425, 1130, 666, pg, gain=1.15, gamma=1.15); rng = np.random.default_rng(3); s, t = pg.st(ch); c *= .86
    for _ in range(105): i, j = rng.integers(3, ch.w - 3), rng.integers(0, ch.h); c[j, i] = (246, 236, 206); c[(j + 1) % ch.h, i] = (70, 50, 28)
    for e in (0, 1, ch.w - 2, ch.w - 1): c[:, e] = np.array([150, 104, 44]) * (1.2 if e in (1, ch.w - 2) else .7)
    pg.put(ch, np.clip(c, 0, 255))
    ch = C['comb']; s, t = pg.st(ch); j, i = np.mgrid[0:ch.h, 0:ch.w]; c = np.zeros((ch.h, ch.w, 3)); tooth = (i % 3) != 2; steel = np.array([186, 192, 200.]); lt = 1 - .35 * (i % 3)
    # chart top (t = 0) is the plate side away from the drum
    c[:] = steel * lt[..., None] * (.80 + .35 * t)[..., None]; plate = t < .40; c[plate] = (196, 146, 64); c[plate & (t < .06)] = (232, 190, 104); c[plate & (t > .34)] = (120, 84, 36)
    for q in (6, ch.w // 2, ch.w - 7): c[4:8, q - 2:q + 2] = (240, 210, 140); c[5:7, q - 2:q + 2] = (110, 78, 34)
    pg.put(ch, np.clip(c, 0, 255), ~plate & ~tooth)
    c = crop(M, C['velvet'], 724, 704, 943, 917, pg, gain=1.05, gamma=1.2, sat=1.0); s, t = pg.st(C['velvet']); c *= (.75 + .35 * t)[..., None]; pg.put(C['velvet'], np.clip(c, 0, 255))
    c = crop(M, C['side'], 865, 60, 1060, 350, pg, gain=1.12, gamma=1.22, sat=1.0); s, t = pg.st(C['side']); b = np.minimum(np.minimum(s * 60, (1 - s) * 60), np.minimum(t * 28, (1 - t) * 28)); c = np.where(((b > 2.2) & (b < 3.6))[..., None], np.array([214, 166, 82.]), c); pg.put(C['side'], np.clip(c, 0, 255))
    c = crop(M, C['edge'], 870, 60, 1080, 100, pg, gain=1.2, gamma=1.25, sat=1.0); c[0] = (226, 180, 96); c[1] = (150, 104, 46); pg.put(C['edge'], np.clip(c, 0, 255)); pg.put(C['wood'], np.clip(crop(M, C['wood'], 870, 60, 1080, 120, pg, gain=.8, gamma=1.1), 0, 255))
    ch = C['brass']; s, t = pg.st(ch); c = np.array([198, 148, 64.]) * (.62 + .50 * np.cos((s - .3) * TAU) ** 2 + .35 * np.exp(-((s - .28) / .08) ** 2) + .05 * noise(ch.h, ch.w, 8, 1))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = C['key']; s, t = pg.st(ch); dx = np.abs(s - .5) * 2; r1 = np.hypot((dx - .60) / .40, (t - .5) / .50); solid = ((r1 < 1) & (r1 > .42)) | ((dx < .30) & (np.abs(t - .5) < .20)); c = np.array([214, 164, 76.]) * (1.15 - .5 * t)[..., None]; pg.put(ch, np.clip(c, 0, 255), ~solid)
    ch = C['ice']; s, t = pg.st(ch); r = np.hypot(s - .5, t - .5) * 2; c = np.array([176, 206, 226.]) * (.86 + .10 * noise(44, 44, 5, 3) + .14 * (1 - r))[..., None]
    for a, b, w in ((.55, .30, .02), (.80, -.2, .015), (.35, .1, .015)): c += 46 * np.exp(-((np.hypot(s - .5 + b * .2, t - .5 - b * .1) * 2 - a) / w) ** 2)[..., None]
    c[r > .92] = (222, 178, 92); c[(r > .87) & (r <= .92)] = (110, 90, 70); pg.put(ch, np.clip(c, 0, 255))
    # skaters: columns of 8 dots: red coat, blue coat, two faces, hat, legs
    ch = C['sk']; c = np.zeros((44, 48, 3)) + (60, 50, 46); j = np.arange(44)[:, None]
    for q, col in ((0, (176, 40, 44)), (1, (58, 92, 150))):
        b = c[:, 8 * q:8 * q + 8]; b[:] = np.array(col) * (1.12 - .35 * np.arange(44) / 44)[:, None, None]; b[13:16] = (236, 230, 220); b[:, 3:5][6:13] = np.array(col) * .72; b[4] = (236, 230, 220)
    for q, h in ((2, (224, 186, 108)), (3, (104, 70, 44))):
        b = c[:, 8 * q:8 * q + 8]; b[:] = (242, 202, 176); b[0:5] = h; b[:, 0] = h; b[:, 7] = h; b[7, 2] = b[7, 5] = (54, 40, 40); b[9, 1:3] = b[9, 5:7] = (232, 160, 142); b[10, 3:5] = (186, 90, 84)
    b = c[:, 32:40]; b[:] = (188, 44, 48); b[7:10] = (240, 236, 228); b[0:2] = (240, 236, 228); b = c[:, 40:48]; b[:] = (128, 104, 98); b[9:13] = (138, 88, 52); b[14:] = (206, 212, 220); pg.put(ch, np.clip(c, 0, 255))

if __name__ == '__main__':
    pg = Page(256, 256); paint(pg); pg.clear |= ~pg.m; idx, pal = quantize(np.clip(pg.c, 8, 255), pg.clear, it=18); save_indexed('out/props.png', idx, pal)
    Image.open('out/props.png').convert('RGB').resize((1024, 1024), 0).save('work/props_big.png'); clip = (255, 255)
    for nm, f, b, a in (('musicbox', musicbox, MB, box_anims), ('door1', door1, D1, door1_anims), ('door2', door2, D2, door2_anims)):
        m = f(); export(f'out/{nm}.json', m, b, a(), uvclip=clip); from collections import Counter; print(nm, len(m.t), 'triangles', len(m.v), 'corners', len(b), 'bones', dict(Counter(m.part)))
