import numpy as np
from meshkit import *
from layout import V as C

BONES = [("hips", -1, (0, 0, .93)), ("spine", 0, (0, -.01, 1.08)), ("chest", 1, (0, -.02, 1.22)), ("head", 2, (0, -.005, 1.43)),
         ("uarm_R", 2, (.150, -.01, 1.345)), ("farm_R", 4, (.270, -.01, 1.109)), ("hand_R", 5, (.381, -.01, .891)),
         ("uarm_L", 2, (-.150, -.01, 1.345)), ("farm_L", 7, (-.270, -.01, 1.109)), ("hand_L", 8, (-.381, -.01, .891)), ("fingers_L", 9, (-.4185, -.01, .8155)),
         ("thigh_R", 0, (.085, 0, .88)), ("shin_R", 11, (.088, .005, .475)), ("foot_R", 12, (.090, -.01, .085)),
         ("thigh_L", 0, (-.085, 0, .88)), ("shin_L", 14, (-.088, .005, .475)), ("foot_L", 15, (-.090, -.01, .085)),
         ("coat_FR", 0, (.075, .055, .98)), ("coat_FL", 0, (-.075, .055, .98)), ("coat_BR", 0, (.075, -.06, .98)), ("coat_BL", 0, (-.075, -.06, .98)),
         ("scarf", 2, (-.070, .105, 1.365))]
BI = {b[0]: i for i, b in enumerate(BONES)}
HEADS = np.array([b[2] for b in BONES])

# coat: z -> row of the chart, 0..1
def coat_t(z): return np.interp(-z, [-1.40, -1.10, -.365], [0, 36 / 93, 1])
def coat_uv(z, c, k):
    """column k (0..12, 30 degrees each, going to +x first) seen from quad column c. The charts lie like the pictures:
    front view has +x on the left, back view has +x on the right"""
    if c < 3: return C['coatf'](.5 - k / 6, coat_t(z))
    if c >= 9: return C['coatf'](.5 + (12 - k) / 6, coat_t(z))
    return C['coatb'](1 - (k - 3) / 6, coat_t(z))

HC = np.array([0, .005, 1.55])
def head_uv(p, side, ch=None, z0=1.664, z1=1.434):
    ch = ch or C['head']
    phi = np.degrees(np.arctan2(p[0], p[1] - HC[1]))
    if abs(p[0]) < 1e-6 and p[1] < HC[1]: phi = 180 * side
    a = abs(phi); w = np.interp(a, [0, 75, 180], [0, .31, .5])
    return ch(.5 - np.sign(phi) * w, (z0 - p[2]) / (z0 - z1))

class Auto(Sym):
    def __init__(s, m, bone, uvfn, center): super().__init__(m, bone, uvfn); s.c = np.array(center, float)
    def face(s, *n, double=False, sides=(1, -1)):
        P = [s.p[k] for k in n]; nn = np.cross(P[1] - P[0], P[2] - P[0])
        if len(P) == 4: nn = nn + np.cross(P[2] - P[0], P[3] - P[0])
        if np.dot(nn, sum(P) / len(P) - s.c) < 0: n = n[::-1]
        super().face(*n, double=double, sides=sides)

def hand_frame(sd):
    w = HEADS[BI['hand_R']] * (sd, 1, 1); e = HEADS[BI['farm_R']] * (sd, 1, 1); d = unit(w - e)
    y = np.array([0, 1., 0]); lat = unit(np.cross(y, d)) ; lat = lat if lat[0] * sd > 0 else -lat
    return w, d, y, lat   # along the fingers, to the thumb side, away from the body (back of the hand)

HEAD_SCALE = 1.07; HEAD_PIVOT = np.array([0, -.005, 1.436])
def build():
    m = Mesh(); b = BI
    # ---- coat, upper part
    m.part_now = 'coat'; n = 12; th = [2 * np.pi * i / n for i in range(n + 1)]
    tz = [(1.100, .119, .090, .088, 0, 2.2, 'spine'), (1.255, .155, .124, .112, -.004, 2.4, 'chest'),
          (1.345, .166, .098, .112, -.010, 2.3, 'chest'), (1.392, .098, .062, .085, -.012, 2.1, 'chest')]
    P = [ring(z, a, f, bb, n, 0, cy, e) for z, a, f, bb, cy, e, _ in tz]
    m.grid(P, [b[x[-1]] for x in tz], lambda r, c, k: coat_uv(tz[r][0], c, k))
    # ---- coat skirt: open in front, the left side laps over the right
    sz = [(1.104, .121, .092, .090, 2.2), (.955, .166, .130, .138, 2.1), (.660, .216, .182, .196, 2.0), (.365, .268, .236, .250, 2.0)]
    P, B, UV = [], [], []
    wob = [0, .06, -.05, .04, -.05, .05, -.02, .05, -.05, .04, -.05, .06, 0]
    pan = ['coat_FR'] * 4 + ['coat_BR'] * 3 + ['coat_BL'] * 2 + ['coat_FL'] * 4
    for r, (z, a, f, bb, e) in enumerate(sz):
        k = [0, .25, .7, 1][r]; row = []
        base = ring(z, a, f, bb, 12, 0, 0, e); base = np.vstack([base, base[:1]])
        for c in range(13):
            p = base[c].copy(); p[:2] *= 1 + wob[c] * k; row.append(p)
        lap = [.004, .014, .022, .030][r]
        row[0][0] -= lap; row[0][1] -= .004; row[12][0] += lap; row[12][1] += .004
        row[12][2] -= .004 * k; P.append(row)
        B.append([b['hips']] * 13 if r < 2 else [b[x] for x in pan])
    m.grid(P, B, lambda r, c, k: coat_uv(sz[r][0], c, k), wrap=False, double=lambda r, c: r == 2 or (r == 1 and c in (0, 1, 10, 11)))
    # ---- dark skirt under it
    m.part_now = 'skirt'; q = 8; st = np.pi / 8
    kz = [(.72, .13, .085, .10, 'thigh'), (.47, .165, .100, .125, 'thigh'), (.262, .205, .130, .160, 'shin')]
    P = [ring(z, a, f, bb, q, start=st) * 1 for z, a, f, bb, _ in kz]
    sd = lambda c: 'R' if P[0][c][0] > 0 else 'L'
    uv = [[C['skirt']([0, 1][i % 2] if False else (i / 4 if i <= 4 else 2 - i / 4), t) for i in range(q + 1)] for t in (0, .45, 1)]
    m.grid(P, [[b[k + '_' + sd(c)] for c in range(q)] for *_, k in kz], uv)
    # ---- legs and boots
    for s in (1, -1):
        S = 'R' if s > 0 else 'L'; x = .090 * s
        m.part_now = 'boot'
        rz = [(.31, .050, .050, .056, -.006), (.074, .036, .048, .040, -.010)]
        P = [ring(z, a, f, bb, 6, x, cy, 2.2) for z, a, f, bb, cy in rz]
        if s < 0: P = [p * (-1, 1, 1) for p in [ring(z, a, f, bb, 6, -x, cy, 2.2) for z, a, f, bb, cy in rz]]
        uf = [(.5 - i / 6 if i <= 3 else .5 + (6 - i) / 6) for i in range(7)]
        ch = C['stock']; uv = [[ch(i / 6, t) for i in range(7)] for t in (0, 1)]
        m.grid(P, [b['shin_' + S], b['foot_' + S]], uv)
        # foot: sections from heel to toe, five points: sole in, sole out, side out, top, side in
        m.part_now = 'foot'
        sec = [(-.066, .030, .034, .086, .100), (-.006, .037, .041, .080, .122), (.075, .042, .040, .046, .066), (.142, .032, .032, .030, .040)]
        P, UV = [], []
        for k, (y, wi, wo, zs, zt) in enumerate(sec):
            up = [0, 0, 0, .008][k]; xc = x + s * [0, 0, .004, .002][k]
            P.append([(xc - s * wi, y, up), (xc + s * wo, y, up), (xc + s * wo * .98, y, zs), (xc, y, zt), (xc - s * wi * .98, y, zs)])
            u = (y + .062) / .215
            zz = lambda z: 1 - z / .122
            UV.append([C['boot'](u, 1), C['boot'](u, 1), C['boot'](u, zz(zs)), C['boot'](u, zz(zt)), C['boot'](u, zz(zs)), C['boot'](u, 1)])
        I = m.grid(P, b['foot_' + S], UV, skip=lambda r, c: c == 0)
        for (r, o) in ((0, (0, -1, 0)), (3, (0, 1, 0))): m.cap(I[r], UV[r][:5] if r else [C['boot'](min(.12, .03 * i), t) for i, t in enumerate((1, 1, .4, 0, .4))], o)
    # ---- arms
    for s in (1, -1):
        S = 'R' if s > 0 else 'L'; m.part_now = 'sleeve'
        p0, pe, p1 = [HEADS[b[k + S]] for k in ('uarm_', 'farm_', 'hand_')]
        up = limb(p0, pe, [(-.08, .048, .050, .052, 0), (.17, .057, .058, .062, 0)], 6)
        c0 = np.array([s * .120, -.012, 1.326]); d0 = unit((s * .92, 0, -.40)); sd0 = np.cross(np.array([0, 1., 0]), -d0)
        up[0] = np.array([c0 + sd0 * .049 * np.sin(a) + np.array([0, 1., 0]) * .054 * np.cos(a) for a in np.arange(6) * np.pi / 3])
        lo = limb(pe, p1, [(0, .052, .050, .056, 0), (.70, .046, .046, .046, 0), (.74, .057, .057, .057, 0), (1.03, .054, .056, .056, 0)], 6)
        P = up + lo
        if s < 0: P = [np.array([r[(-i) % 6] for i in range(6)]) for r in P]
        ts = [0, .12, .50, .80, .82, 1]
        uv = [[C['sleeve'](i / 6 if s > 0 else i / 6, t) for i in range(7)] for t in ts]
        I = m.grid(P, [b['uarm_' + S]] * 2 + [b['farm_' + S]] * 4, uv)
        w, d, y, lat = hand_frame(s)
        m.part_now = 'cuff'; m.cap(I[-1], [C['cuff'](.5, .5)] * 6, d)
        # hands
        if s < 0:
            m.part_now = 'handl'; ch = C['handl']
            sec = [(-.012, .021, .015, 0, 0), (.078, .039, .0140, .002, 0), (.128, .034, .0115, .006, .002), (.172, .019, .008, .020, .001)]
            bn = [b['hand_L']] * 2 + [b['fingers_L']] * 2
        else:
            m.part_now = 'handr'; ch = C['handr']
            sec = [(-.012, .022, .016, 0, 0), (.068, .039, .025, .008, 0), (.108, .030, .018, .018, 0)]
            bn = b['hand_R']
        P, UV = [], []
        for (l, wd, tk, inn, fw) in sec:
            o = w + d * l - lat * inn + y * fw
            # front edge, back of the hand, rear edge, palm
            P.append([o + y * wd, o + y * wd * .55 + lat * tk, o - y * wd * .6 + lat * tk, o - y * wd, o - y * wd * .5 - lat * tk, o + y * wd * .5 - lat * tk])
            t = (l + .012) / (sec[-1][0] + .012) * .92
            UV.append([ch(0, t), ch(.12, t), ch(.40, t), ch(.5, t), ch(.62, t), ch(.88, t), ch(1, t)])
        I = m.grid(P, bn, UV); m.cap(I[-1], [ch(u, 1) for u in (.05, .15, .4, .45, .4, .15)], d)
        # thumb
        if s < 0: tb = [(.014, .026, 0, .013), (.055, .054, .012, .010), (.092, .062, .020, .0)]
        else: tb = [(.014, .028, .002, .013), (.052, .044, .022, .011), (.086, .030, .036, .0)]
        rr = []
        for (l, f, inn, r) in tb:
            o = w + d * l + y * f - lat * inn
            rr.append([o + y * r - d * r * .3, o + lat * r - y * r * .6, o - lat * r - y * r * .6])
        B0 = b['hand_' + S]; tip = m.vert(rr[2][0], B0)
        I = m.grid(rr[:2], B0, [[ch(.02 + .1 * i, t) for i in range(4)] for t in (.12, .4)])
        cc = np.mean(rr[1], 0)
        for i in range(3):
            j = (i + 1) % 3; a, bb_, c = np.array(m.v[I[1][i]]), np.array(m.v[I[1][j]]), np.array(rr[2][0])
            fl = np.dot(np.cross(bb_ - a, c - a), (a + bb_ + c) / 3 - (cc + c) / 2) < 0
            q = (I[1][i], I[1][j], tip); u_ = [ch(.02 + .1 * i, .4), ch(.12 + .1 * i, .4), ch(.1, .62)]
            if fl: q = (q[1], q[0], q[2]); u_ = [u_[1], u_[0], u_[2]]
            m.tri(*q, *u_)
    # ---- neck
    m.part_now = 'neck'
    P = [ring(1.375, .054, .040, .056, 6, 0, -.008), ring(1.474, .054, .042, .062, 6, 0, -.002)]
    m.grid(P, [b['chest'], b['head']], [[C['neck'](i / 6, t) for i in range(7)] for t in (1, 0)])
    # ---- head
    m.part_now = 'head'; h = Auto(m, b['head'], head_uv, (0, .015, 1.54))
    h.pts(dict(U0=(0, .043, 1.443), U1=(.042, .010, 1.456), K0=(0, .083, 1.438), K1=(.019, .079, 1.440), J2=(.042, .058, 1.453), J3=(.057, .016, 1.474),
               H0=(0, .0950, 1.452), H1=(.018, .0895, 1.454), M0=(0, .1010, 1.474), M1=(.021, .0890, 1.475), M2=(.046, .0650, 1.479), M3=(.063, .016, 1.497),
               N0=(0, .1010, 1.494), N1=(.0145, .0945, 1.497), T0=(0, .1185, 1.5045), Q2=(.050, .0730, 1.511), Q3=(.068, .022, 1.517),
               B0=(0, .0985, 1.538), E1=(.0155, .0855, 1.541), E2=(.047, .0700, 1.542), E3=(.066, .030, 1.546),
               W0=(0, .1005, 1.558), W1=(.022, .0985, 1.561), W2=(.048, .0770, 1.562), W3=(.066, .034, 1.571), X1=(.060, -.030, 1.488), X2=(.066, -.026, 1.540), X0=(.044, -.038, 1.452),
               F0=(0, .0850, 1.618), F1=(.030, .0795, 1.611), F2=(.056, .0570, 1.592)))
    for f in ('U0 K0 K1', 'U0 K1 J2 U1', 'U1 J2 J3', 'K0 H0 H1 K1', 'K1 H1 J2', 'H1 M1 M2 J2', 'J2 M2 M3 J3', 'H0 M0 M1 H1', 'M0 N0 N1 M1', 'M1 N1 Q2 M2', 'M2 Q2 Q3 M3',
              'N0 T0 N1', 'T0 B0 E1 N1', 'N1 E1 E2 Q2', 'Q2 E2 E3 Q3', 'B0 W0 W1 E1', 'E1 W1 W2 E2', 'E2 W2 W3 E3', 'W0 F0 F1 W1', 'W1 F1 F2 W2', 'W2 F2 W3', 'J3 M3 X1', 'M3 Q3 X1', 'U1 J3 X1 X0'): h.face(*f.split())
    m.part_now = 'hair'; g = Auto(m, b['head'], head_uv, (0, 0, 1.55))
    g.pts(dict(A0=(0, .0990, 1.608), A1=(.032, .0930, 1.598), A2=(.0585, .0705, 1.569), A3=(.0700, .0500, 1.532), A4=(.0755, .0300, 1.497), A5=(.070, -.002, 1.462), A6=(.046, -.044, 1.444), A7=(0, -.064, 1.438),
               B0=(0, .064, 1.649), B1=(.042, .056, 1.640), B2=(.075, .036, 1.605), B3=(.0905, .010, 1.560), B4=(.0885, -.018, 1.517), B5=(.068, -.052, 1.486), B7=(0, -.084, 1.472),
               C0=(0, 0, 1.6625), C1=(.050, -.014, 1.647), C2=(.081, -.033, 1.601), C3=(.083, -.058, 1.552), C4=(.060, -.084, 1.512), C5=(0, -.099, 1.505),
               D0=(0, -.066, 1.642), D1=(.046, -.076, 1.614), D2=(.050, -.096, 1.560), D3=(0, -.1085, 1.578)))
    for f in ('A0 A1 B1 B0', 'A1 A2 B2 B1', 'A2 A3 B3 B2', 'A3 A4 B4 B3', 'A4 A5 B5 B4', 'A5 A6 B5', 'A6 A7 B7 B5', 'B0 B1 C1 C0', 'B1 B2 C2 C1', 'B2 B3 C3 C2', 'B3 B4 C4 C3', 'B4 B5 C4', 'B5 B7 C5 C4',
              'C0 C1 D1 D0', 'C1 C2 D1', 'C2 C3 D2 D1', 'C3 C4 D2', 'C4 C5 D3 D2', 'D0 D1 D3', 'D1 D2 D3'): g.face(*f.split())
    # loose strands beside the face
    m.part_now = 'wisp'; W = C['wisp']
    for s in (1, -1):
        a = m.vert((s * .0725, .046, 1.530), b['head']); c = m.vert((s * .0790, .018, 1.520), b['head']); e = m.vert((s * .0700, .038, 1.437), b['head']); f = m.vert((s * .0760, .012, 1.448), b['head'])
        q = [a, c, f, e]; u = [W(0, 0), W(1, 0), W(1, 1), W(0, 1)]
        if s > 0: q, u = q[::-1], u[::-1]
        m.quad(*q, *u, double=True)
    # bun
    m.part_now = 'bun'; bc = np.array([0, -.093, 1.484]); ax = unit((0, -1, -.15)); ex = np.array([1., 0, 0]); ez = np.cross(ex, ax); ez = ez if ez[2] > 0 else -ez; nb = 7; rows, UV = [], []
    for ang, k in ((122, 1), (56, 1)):
        a = np.radians(ang); rows.append([bc + .0465 * (ex * np.sin(2 * np.pi * i / nb) + ez * np.cos(2 * np.pi * i / nb)) * np.sin(a) + ax * .043 * np.cos(a) for i in range(nb)])
        UV.append([C['bun'](.5 + .5 * ang / 122 * np.sin(2 * np.pi * i / nb), .5 - .5 * ang / 122 * np.cos(2 * np.pi * i / nb)) for i in range(nb + 1)])
    I = m.grid(rows, b['head'], UV, center=bc); pole = m.vert(bc + ax * .043, b['head'])
    for i in range(nb):
        j = (i + 1) % nb; A, B_, P_ = [np.array(m.v[k]) for k in (I[1][i], I[1][j], pole)]
        u = [UV[1][i], UV[1][i + 1], C['bun'](.5, .5)]; t = [I[1][i], I[1][j], pole]
        if np.dot(np.cross(B_ - A, P_ - A), ax) < 0: t = [t[1], t[0], t[2]]; u = [u[1], u[0], u[2]]
        m.tri(*t, *u)
    for i, (p, bn) in enumerate(zip(m.v, m.b)):
        if bn == b['head']: m.v[i] = list((np.array(p) - HEAD_PIVOT) * HEAD_SCALE + HEAD_PIVOT)
    # ---- scarf: a thick roll round the neck and one long end
    m.part_now = 'scarf'; ns = 8
    pr = [(1.348, .092, .090, .088), (1.388, .121, .115, .113), (1.432, .115, .106, .108), (1.458, .074, .066, .072)]
    P = []
    for k, (z, a, f, bb) in enumerate(pr):
        r = ring(z, a, f, bb, ns, 0, -.004, 2.0, start=.2); r[:, 2] += -.10 * r[:, 1] + .006 * np.sin(np.arange(ns) * 2.3 + k); P.append(r)
    m.grid(P, b['chest'], [[C['scarf'](i / ns, t) for i in range(ns + 1)] for t in (1, .66, .3, 0)], center=None)
    m.part_now = 'scend'
    P = []
    for k, (z, y, w_, x) in enumerate(((1.400, .106, .036, -.052), (1.300, .128, .044, -.066), (1.110, .106, .046, -.074), (.975, .134, .049, -.078), (.845, .160, .050, -.081))):
        P.append([(x + w_, y - .012, z), (x, y + .008, z), (x - w_, y - .014, z)])
    zz = [1.405, 1.300, 1.110, .975, .845]
    m.grid(P, [b['chest']] + [b['scarf']] * 4, [[C['scend'](s, (1.405 - z) / .56) for s in (0, .5, 1)] for z in zz], wrap=False, double=True, center=(0, -.2, 1.1))
    m.bias = dict(skirt=.07, neck=.05, scend=-.04, scarf=-.01, wisp=-.01)      # meters added to the sorting depth
    return m

if __name__ == '__main__':
    m = build(); from collections import Counter
    print(len(m.t), 'triangles', len(m.v), 'corners', len(BONES), 'bones'); print(Counter(m.part))
