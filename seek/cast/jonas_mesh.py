import numpy as np
from meshkit import *
from layout import J as C
from vera_mesh import Auto

BONES = [("hips", -1, (0, 0, .555)), ("spine", 0, (0, -.005, .645)), ("chest", 1, (0, -.010, .765)), ("head", 2, (0, -.008, .918)),
         ("uarm_R", 2, (.094, -.006, .862)), ("farm_R", 4, (.172, -.006, .694)), ("hand_R", 5, (.237, -.006, .553)),
         ("uarm_L", 2, (-.094, -.006, .862)), ("farm_L", 7, (-.172, -.006, .694)), ("hand_L", 8, (-.237, -.006, .553)),
         ("thigh_R", 0, (.058, 0, .530)), ("shin_R", 10, (.066, .004, .305)), ("foot_R", 11, (.070, -.008, .070)),
         ("thigh_L", 0, (-.058, 0, .530)), ("shin_L", 13, (-.066, .004, .305)), ("foot_L", 14, (-.070, -.008, .070))]
BI = {b[0]: i for i, b in enumerate(BONES)}; HEADS = np.array([b[2] for b in BONES])
HEAD_SCALE = 1.03; HEAD_PIVOT = np.array([0, -.008, .922]); YC = -.004
def head_uv(p, side, z0=1.118, z1=.918):
    phi = np.degrees(np.arctan2(p[0], p[1] - YC))
    if abs(p[0]) < 1e-6 and p[1] < YC: phi = 180 * side
    return C['head'](.5 - np.sign(phi) * np.interp(abs(phi), [0, 75, 180], [0, .31, .5]), np.clip((z0 - p[2]) / (z0 - z1), 0, 1))
def vest_t(z): return np.interp(-z, [-.898, -.605], [0, 1])
def vest_uv(z, c, k, n=8):
    q = n // 4
    if c < q: return C['vestf'](.5 - k / n * 2, vest_t(z))
    if c >= 3 * q: return C['vestf'](.5 + (n - k) / n * 2, vest_t(z))
    return C['vestb'](1 - (k - q) / (n / 2), vest_t(z))

def build():
    m = Mesh(); b = BI
    m.part_now = 'vest'
    tz = [(.606, .099, .080, .078, 0, 2.4, 'hips'),  (.812, .093, .072, .070, -.004, 2.3, 'chest'), (.868, .088, .050, .060, -.008, 2.2, 'chest'), (.898, .046, .034, .042, -.010, 2, 'chest')]
    m.grid([ring(z, a, f, k, 8, 0, cy, e) for z, a, f, k, cy, e, _ in tz], [b[x[-1]] for x in tz], lambda r, c, k: vest_uv(tz[r][0], c, k))
    # collar and neck
    m.part_now = 'collar'
    P = [ring(.916, .037, .032, .038, 6, 0, -.008), ring(.884, .060, .056, .050, 6, 0, -.008)]
    m.grid(P, b['chest'], [[C['collar'](i / 6, t) for i in range(7)] for t in (0, 1)])
    m.part_now = 'neck'
    P = [ring(.900, .033, .028, .034, 5, 0, -.008), ring(.950, .036, .030, .050, 5, 0, -.006)]
    m.grid(P, [b['chest'], b['head']], [[head_uv((0.012, .04, .925), 1)] * 6] * 2)
    # shorts, two tubes
    for s in (1, -1):
        S = 'R' if s > 0 else 'L'; m.part_now = 'shorts'
        rz = [(.625, .044, .044, .066, .066, 'hips'), (.500, .053, .058, .074, .078, 'thigh_' + S), (.362, .065, .061, .072, .074, 'thigh_' + S)]
        P = [ring(z, a, f, k, 6, cx, 0, 2.4) * (s, 1, 1) for z, cx, a, f, k, _ in rz]
        def uv(r, c, k):
            t = (.625 - rz[r][0]) / .263; a = k * 60; q = .25 * s
            if c < 2: return C['shortf'](.5 - q - q * a / 120, t)
            if c > 3: return C['shortf'](.5 - q - q * (a - 360) / 120, t)
            return C['shortb'](.5 + q + q * (180 - a) / 60, t)
        m.grid(P, [b[x[-1]] for x in rz], uv)
        # legs with knee socks
        m.part_now = 'leg'
        lz = [(.385, .062, .038, .040, .040, 0, 'thigh_'), (.282, .066, .034, .036, .038, .002, 'shin_'), (.060, .070, .025, .028, .028, -.008, 'foot_')]
        P = [ring(z, a, f, k, 5, cx, cy, 2) * (s, 1, 1) for z, cx, a, f, k, cy, _ in lz]
        m.grid(P, [b[x[-1] + S] for x in lz], [[C['leg'](i / 5, (.385 - x[0]) / .325) for i in range(6)] for x in lz])
        m.part_now = 'foot'
        sec = [(-.052, .024, .027, .070, .092), (.030, .031, .031, .052, .070), (.100, .029, .028, .026, .036)]
        P, UV = [], []
        for k, (y, wi, wo, zs, zt) in enumerate(sec):
            up = [0, 0, .006][k]; x = s * .070
            P.append([(x - s * wi, y, up), (x + s * wo, y, up), (x + s * wo, y, zs), (x, y, zt), (x - s * wi, y, zs)])
            u = (y + .052) / .152; zz = lambda z: 1 - z / .092
            UV.append([C['shoe'](u, 1), C['shoe'](u, 1), C['shoe'](u, zz(zs)), C['shoe'](u, zz(zt)), C['shoe'](u, zz(zs)), C['shoe'](u, 1)])
        I = m.grid(P, b['foot_' + S], UV, skip=lambda r, c: c == 0)
        for (r, o) in ((0, (0, -1, 0)), (2, (0, 1, 0))): m.cap(I[r], UV[r][:5] if r else [C['shoe'](min(.12, .03 * i), t) for i, t in enumerate((1, 1, .4, 0, .4))], o)
    # sleeves and hands
    for s in (1, -1):
        S = 'R' if s > 0 else 'L'; m.part_now = 'sleeve'
        p0, pe, p1 = [HEADS[b[k + S]] for k in ('uarm_', 'farm_', 'hand_')]
        up = limb(p0, pe, [(0, .036, .036, .040, 0), (.28, .040, .040, .042, 0)], 5)
        lo = limb(pe, p1, [(0, .042, .042, .044, 0), (.74, .047, .046, .047, 0), (1.03, .027, .028, .028, 0)], 5)
        c0 = np.array([s * .074, -.008, .848]); d0 = unit((s * .92, 0, -.40)); sd0 = np.cross(np.array([0, 1., 0]), -d0)
        up[0] = np.array([c0 + sd0 * .035 * np.sin(a) + np.array([0, 1., 0]) * .036 * np.cos(a) for a in np.arange(5) * np.pi * .4])
        P = up + lo
        if s < 0: P = [np.array([r[(-i) % 5] for i in range(5)]) for r in P]
        I = m.grid(P, [b['uarm_' + S]] * 2 + [b['farm_' + S]] * 3, [[C['sleeve'](i / 5, t) for i in range(6)] for t in (0, .22, .54, .82, 1)])
        m.cap(I[-1], [C['sleeve'](.7, 1)] * 5, unit(p1 - pe))
        w = HEADS[b['hand_' + S]]; d = unit(w - HEADS[b['farm_' + S]]); y = np.array([0, 1., 0]); lat = unit(np.cross(y, d)); lat = lat if lat[0] * s > 0 else -lat
        m.part_now = 'hand'; ch = C['hand']; P, UV = [], []
        sec = [(0, .016, .012, 0), (.055, .027, .012, .002), (.118, .015, .007, .012)]
        for (l, wd, tk, inn) in sec:
            o = w + d * l - lat * inn; t = l / .118
            P.append([o + y * wd, o + lat * tk + y * wd * .2, o - y * wd, o - lat * tk]); UV.append([ch(q, t) for q in (0, .25, .5, .75, 1)])
        I = m.grid(P, b['hand_' + S], UV); m.cap(I[-1], [ch(.2, 1), ch(.25, 1), ch(.4, 1), ch(.3, 1)], d)
        v = [m.vert(q, b['hand_' + S]) for q in (w + d * .010 + y * .014 + lat * .008, w + d * .012 + y * .014 - lat * .010, w + d * .044 + y * .024, w + d * .064 + y * .046 - lat * .012)]
        cc = np.mean([m.v[i] for i in v], 0)
        for tr in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
            q = [v[i] for i in tr]; A, B_, D_ = [np.array(m.v[i]) for i in q]; u = [ch(.05, .2), ch(.15, .2), ch(.1, .6)]
            if np.dot(np.cross(B_ - A, D_ - A), (A + B_ + D_) / 3 - cc) < 0: q[0], q[1] = q[1], q[0]
            m.tri(*q, *u)
    # head
    m.part_now = 'head'; h = Auto(m, b['head'], head_uv, (0, .005, 1.005))
    h.pts(dict(U0=(0, .036, .927), U1=(.034, .004, .936), K0=(0, .066, .922), K1=(.015, .063, .924), J2=(.034, .046, .936), J3=(.049, .006, .955),
               H0=(0, .0775, .933), H1=(.015, .0730, .935), M0=(0, .0855, .9530), M1=(.0180, .0750, .9540), M2=(.0410, .0530, .9580), M3=(.0555, .006, .969),
               N0=(0, .0825, .9700), N1=(.0125, .0765, .9730), T0=(0, .0950, .9780), Q2=(.0440, .0610, .9830), Q3=(.0600, .010, .986),
               B0=(0, .0805, 1.0010), E1=(.0135, .0725, 1.0040), E2=(.0420, .0585, 1.0045), E3=(.0590, .018, 1.006),
               W0=(0, .0845, 1.0160), W1=(.0190, .0820, 1.0180), W2=(.0440, .0640, 1.0180), W3=(.0595, .022, 1.021), X1=(.057, -.034, .965), X2=(.060, -.030, 1.012), X0=(.036, -.040, .938),
               F0=(0, .0800, 1.052), F1=(.028, .0730, 1.052), F2=(.052, .0480, 1.048)))
    for f in ('U0 K0 K1', 'U0 K1 J2 U1', 'U1 J2 J3', 'K0 H0 H1 K1', 'K1 H1 J2', 'H1 M1 M2 J2', 'J2 M2 M3 J3', 'H0 M0 M1 H1', 'M0 N0 N1 M1', 'M1 N1 Q2 M2', 'M2 Q2 Q3 M3',
              'N0 T0 N1', 'T0 B0 E1 N1', 'N1 E1 E2 Q2', 'Q2 E2 E3 Q3', 'B0 W0 W1 E1', 'E1 W1 W2 E2', 'E2 W2 W3 E3', 'W0 F0 F1 W1', 'W1 F1 F2 W2', 'W2 F2 W3', 'J3 M3 X1', 'M3 Q3 X2 X1', 'Q3 E3 X2', 'U1 J3 X1 X0'): h.face(*f.split())
    m.part_now = 'hair'; g = Auto(m, b['head'], head_uv, (0, -.005, 1.01)); k0 = len(m.v)
    g.pts(dict(A0=(0, .0930, 1.036), A1=(.031, .0880, 1.031), A2=(.0560, .0650, 1.021), A3=(.0665, .0400, 1.000), A4=(.0665, .0140, 1.000), A5=(.069, -.014, 1.006), A6=(.062, -.036, .972), A7=(.040, -.052, .942), A8=(0, -.064, .934),
               B0=(0, .078, 1.084), B1=(.042, .068, 1.079), B2=(.076, .043, 1.056), B3=(.090, .012, 1.028), B4=(.089, -.022, 1.008), B5=(.074, -.052, .976), B8=(0, -.088, .966),
               C0=(0, .024, 1.111), C1=(.047, .012, 1.102), C2=(.080, -.014, 1.069), C3=(.085, -.048, 1.031), C4=(.058, -.080, 1.000), C5=(0, -.099, 1.000),
               D0=(0, -.050, 1.106), D3=(0, -.101, 1.045)))
    for f in ('A0 A1 B1 B0', 'A1 A2 B2 B1', 'A2 A3 B3 B2', 'A3 A4 B3', 'A4 A5 B4 B3', 'A5 A6 B5 B4', 'A6 A7 B5', 'A7 A8 B8 B5', 'B0 B1 C1 C0', 'B1 B2 C2 C1', 'B2 B3 C3 C2', 'B3 B4 C3', 'B4 B5 C4 C3', 'B5 B8 C5 C4',
              'C0 C1 D0', 'C1 C2 D3 D0', 'C2 C3 D3', 'C3 C4 D3', 'C4 C5 D3'): g.face(*f.split())
    rng = np.random.default_rng(4)
    for i in range(k0, len(m.v)):                                     # tousled: no two sides alike
        p = np.array(m.v[i]); o = unit(p - (0, -.005, 1.01)); m.v[i] = list(p + o * rng.normal() * .0035 * (p[2] > 1.0) + (0, 0, 0))
    m.part_now = 'tuft'
    for (p, q, tip) in (((.028, -.022, 1.094), (-.022, -.044, 1.094), (.032, -.092, 1.107)), ((-.018, .030, 1.105), (-.050, -.006, 1.094), (-.074, .030, 1.105)),
                        ((.052, .050, 1.076), (.074, .014, 1.066), (.092, .050, 1.066)), ((.088, .016, 1.038), (.086, -.036, 1.026), (.106, -.010, 1.000)), ((-.088, .018, 1.040), (-.086, -.034, 1.026), (-.107, -.020, 1.006)),
                        ((.058, -.066, .990), (.014, -.090, .985), (.042, -.094, .942)), ((-.012, -.090, .985), (-.058, -.066, .990), (-.036, -.096, .936)), ((-.024, .088, 1.056), (.014, .094, 1.058), (.006, .100, 1.018))):
        v = [m.vert(x, b['head']) for x in (p, q, tip)]; u = [head_uv(np.array(x), 1 if x[0] >= 0 else -1) for x in (p, q)]; mid = ((u[0][0] + u[1][0]) / 2, min(max(u[0][1], u[1][1]) + 6, C['head'].y + 43))
        P_ = np.array([p, q, tip]); o = P_.mean(0) - (0, -.005, 1.0)
        if np.dot(np.cross(P_[1] - P_[0], P_[2] - P_[0]), o) < 0: v = [v[1], v[0], v[2]]; u = u[::-1]
        m.tri(*v, *u, mid, True)
    m.part_now = 'ear'
    for s in (1, -1):
        E = [(.0585, .006, 1.002), (.0785, -.020, 1.006), (.0690, -.018, .968), (.0545, .004, .960)]; ch = C['ear']
        m.quad(*[m.vert((s * x, y_, z), b['head']) for x, y_, z in E], ch(0, 0), ch(1, 0), ch(1, 1), ch(0, 1), double=True)
    for i, (p, bn, ) in enumerate(zip(m.v, m.b)):
        if bn == b['head']: m.v[i] = list((np.array(p) - HEAD_PIVOT) * HEAD_SCALE + HEAD_PIVOT)
    m.bias = dict(neck=.03, leg=.02, collar=-.01)
    return m
if __name__ == '__main__':
    m = build(); from collections import Counter; print(len(m.t), len(m.v), Counter(m.part))
