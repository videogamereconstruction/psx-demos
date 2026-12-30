# SEEK outside: the big timber house on a winter night, the path to its door, one small lamp. Shot EXT
# the ground of the path is flat at z=0; the house front is the plane y=HY; camera near the origin looks along +y
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import hallkit; from hallkit import *
s = reset(); AP, NP = 'PAST', 'PRESENT'; pi2 = 2 * math.pi; HY = 24.5; DX = 2.3
FEET = [(-3.9, 9.6), (-3.1, 11.4), (-1.8, 13.4), (-.3, 15.2), (1.0, 17.2), (1.9, 19.4), (2.25, 21.4), (2.3, 22.5)]
WANT = ARGV[1:]; MODE = ARGV[0] if ARGV else 'draft'

def curve(P, n=14):
    'a smooth line through the points'
    P = [Vector((*p, 0)) for p in P]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n): t = i / n; out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]
LINE = curve(FEET); BEFORE = [Vector((-6.6, 4.0, 0)), Vector((-5.0, 7.2, 0))]; ROAD = BEFORE + LINE + [Vector((DX, HY, 0))]
def off(x, y):
    'distance from the middle of the path'
    p = Vector((x, y)); best = 99
    for a, b in zip(ROAD, ROAD[1:]):
        a, b = a.to_2d(), b.to_2d(); d = b - a; t = max(0, min(1, (p - a).dot(d) / max(d.length_squared, 1e-9))); best = min(best, (a + d * t - p).length)
    return best
def sm(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def ground(x, y, past):
    d = off(x, y); n = noise.fractal(Vector((x * .22, y * .22, 3)), 1.0, 2.0, 4); f = noise.fractal(Vector((x * 1.3, y * 1.3, 9)), 1.0, 2.0, 3)
    w = 1.35; bank = sm(w, w + .6, d) * (.46 + .12 * n) - .22 * sm(w + .8, w + 3.2, d) + sm(3, 9, d) * n * .55; away = -1.9 * sm(8, 22, abs(x - 3)) - 1.2 * sm(34, 60, y); flat = 1 - sm(HY - 3.0, HY - 1.6, y) * sm(9.5, 7.5, abs(x - 3))
    return (bank * flat + away) + .02 * f * sm(w, w + .5, d) + .010 * f * (1 - sm(w, w + .5, d)) * (.4 if past else 1)
SN = tex('snow_02', 3.0, rough=.75, val=1.0, sat=.25, bump=.6); SNP = tex('snow_02', 3.0, rough=.8, val=.62, sat=.25, bump=.7, rot=1, tint=(1.0, .74, .46))
def terrain(coll, mat):
    v, f = [], []; xs = [-40 + 80 * i / 160 for i in range(161)]; xs = sorted({round(3 * math.sinh((x - 1) / 14) * 2.2, 3) for x in xs}); ys = [1.0 * 1.0 + 70 * (j / 170) ** 1.45 for j in range(171)]; n = len(xs)
    for y in ys:
        for x in xs: v.append((x, y, ground(x, y, coll == AP)))
    for j in range(len(ys) - 1):
        for i in range(n - 1): a = j * n + i; f.append((a, a + 1, a + n + 1, a + n))
    return mesh('floor', v, f, mat, coll, smooth=True)
terrain(AP, SNP); terrain(NP, SN)

# ---------- the house ----------
RIMN = plain('ruin trim', (.20, .20, .22), .8); TRIMP = plain('white trim', (.80, .74, .62), .55); GLASS = plain('window glass', (.006, .008, .014), .10); IRON = plain('iron', (.03, .03, .035), .5, .6)
def snowy(name, a, b, c, d, thick, coll, seed=0, n=22):
    'a snow blanket on a roof: a, b along the eave, c, d along the ridge above them'
    a, b, c, d = map(Vector, (a, b, c, d)); nm = (b - a).cross(d - a).normalized(); nm = nm if nm.z > 0 else -nm; v, f = [], []; m = max(4, int(n * (d - a).length / max((b - a).length, .1)) + 3)
    for j in range(m + 1):
        for i in range(n + 1):
            u, w = i / n, j / m; p = a.lerp(b, u).lerp(d.lerp(c, u), w); k = noise.fractal(Vector((p.x * .9 + seed, p.y * .9, p.z * .9)), 1.0, 2.0, 3); e = min(1, min(j, m - j + 3) / 1.5) * min(1, min(i, n - i) / 1.0) if True else 1; h = thick * (.75 + .55 * k) * (.35 + .65 * e); q = p + nm * h
            if j == 0: q += Vector((0, 0, -.06 - .10 * max(0, k))) + (a - d).normalized() * .07
            v.append(tuple(q))
    for j in range(m):
        for i in range(n): t = j * (n + 1) + i; f.append((t, t + 1, t + n + 2, t + n + 1))
    k = len(v); rim = [i for i in range(n + 1)] + [j * (n + 1) + n for j in range(1, m + 1)] + [m * (n + 1) + i for i in range(n - 1, -1, -1)] + [j * (n + 1) for j in range(m - 1, 0, -1)]; v += [tuple(Vector(v[i]) - nm * thick * 1.2) for i in rim]; r = len(rim); f += [(rim[i], k + i, k + (i + 1) % r, rim[(i + 1) % r]) for i in range(r)]
    return mesh('roof snow', v, f, SN, coll, smooth=True)
def icicles(a, b, n, long, coll, seed):
    a, b = Vector(a), Vector(b); R = random.Random(seed); ice = cloth('ice', (.60, .74, .88), .25, .5)
    for i in range(n):
        if R.random() < .25: continue
        p = a.lerp(b, (i + R.random()) / n); l = long * R.uniform(.25, 1) ** 1.6; lathe('icicle', [(.030, .04), (.024, -l * .3), (.012, -l * .7), (.0, -l)], tuple(p), ice, coll, 6)
def roof(a, b, c, d, coll, mat, seed=0, ice=True, thick=.20):
    'a, b the eave, c, d the ridge above b, a'
    A, B_, C, D = map(Vector, (a, b, c, d)); nm = (B_ - A).cross(D - A).normalized(); nm = nm if nm.z > 0 else -nm; q = nm * .12; mesh('roof', [tuple(p) for p in (A, B_, C, D, A + q, B_ + q, C + q, D + q)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, coll)
    snowy('s', A + q, B_ + q, C + q, D + q, thick, coll, seed)
    if ice: icicles(A, B_, int((B_ - A).length * 4.5), .75, coll, seed)
def gable(name, pts, y0, y1, mat, coll):
    n = len(pts); mesh(name, [(x, y, z) for y in (y0, y1) for x, z in pts], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], mat, coll)
def house(coll):
    past = coll == AP; w = tex('wood_plank_wall', 3.2, tint=(.52, .055, .035), val=1.5, sat=.7, rough=.8, rot=90) if past else tex('wood_plank_wall', 3.2, tint=(.42, .44, .50), val=.62, sat=.3, rough=.9); t = TRIMP if past else RIMN; dark = plain('roof boards', (.035, .032, .035), .9); g = lambda *k: gable(*k, w, coll)
    y = HY; x0, x1 = -3.6, 8.6; ez, rz = 5.9, 10.2; yb = y + 7.6; ym = (y + yb) / 2; o = .55
    g('house front', [(x0, -1.5), (x1, -1.5), (x1, ez), (x0, ez)], y, y + .3);
    for x in (x0, x1 - .3): mesh('house side', [(x + d, a, z) for d in (0, .3) for a, z in ((y, -1.5), (yb, -1.5), (yb, ez), (ym, rz), (y, ez))], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)], w, coll)
    sl = (rz - ez) / (ym - y); roof((x0 - o, y - o, ez - o * sl), (x1 + o, y - o, ez - o * sl), (x1 + o, ym, rz), (x0 - o, ym, rz), coll, dark, 1); roof((x1 + o, yb + o, ez - o * sl), (x0 - o, yb + o, ez - o * sl), (x0 - o, ym, rz), (x1 + o, ym, rz), coll, dark, 2, False)
    # front gable on the left
    a, b, yg = -3.9, .55, y - 1.5; m = (a + b) / 2; pk = 10.0; g('house gable', [(a, -1.5), (b, -1.5), (b, ez), (m, pk - .25), (a, ez)], yg, y + 3); k = (pk - ez) / (m - a)
    roof((a - .5, y + 3.4, ez - .5 * k), (a - .5, yg - .5, ez - .5 * k), (m, yg - .5, pk), (m, y + 3.4, pk), coll, dark, 3, False); roof((b + .5, yg - .5, ez - .5 * k), (b + .5, y + 3.4, ez - .5 * k), (m, y + 3.4, pk), (m, yg - .5, pk), coll, dark, 4, False)
    for sg, e in ((-1, a - .5), (1, b + .5)):   # carved boards along the gable
        p, q = Vector((e, yg - .52, ez - .5 * k - .05)), Vector((m, yg - .52, pk - .05)); d = Vector((0, 0, -.26)); mesh('gable board', [tuple(p), tuple(q), tuple(q + d), tuple(p + d)] + [tuple(c + Vector((0, .06, 0))) for c in (p, q, q + d, p + d)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3)], t, coll); icicles(p + d, q + d, 13, .55, coll, 7 + sg)
    box('gable cross', (m - .05, yg - .5, 8.4), (m + .05, yg - .42, pk - .1), t, coll); box('gable cross', (m - .9, yg - .5, 8.45), (m + .9, yg - .42, 8.57), t, coll)
    # tower on the right
    tx, ty, tr, tz = 9.3, y + 1.6, 1.75, 9.0; n = 8; ring = lambda r, z: [(tx + r * math.cos(pi2 * (i + .5) / n), ty + r * math.sin(pi2 * (i + .5) / n), z) for i in range(n)]
    mesh('tower', ring(tr, -2) + ring(tr, tz), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], w, coll);
    for z in (3.4, 6.4, tz - .15): mesh('tower band', ring(tr + .08, z) + ring(tr + .08, z + .16), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], t, coll)
    def cone(name, r0, z0, prof, mat): rr = [ring(r, z) for r, z in prof]; mesh(name, sum(rr, []), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)] + [tuple(range(n))[::-1]], mat, coll)
    cone('tower roof', 0, 0, [(tr + .5, tz - .1), (tr + .5, tz), (tr * .55, tz + 1.8), (.05, tz + 4.7)], dark); cone('roof snow', 0, 0, [(tr + .56, tz - .02), (tr + .52, tz + .16), (tr * .60, tz + 1.95), (.12, tz + 4.6), (.01, tz + 4.85)], SN); lathe('tower tip', [(.05, 0), (.03, .5), (.09, .6), (.02, .72), (.01, 1.2)], (tx, ty, tz + 4.7), IRON, coll, 8)
    p = ring(tr + .5, tz - .1)
    for i in range(n): icicles(p[i], p[(i + 1) % n], 6, .6, coll, 30 + i)
    # chimneys
    for cx, cy, cz in ((2.9, ym + .2, 11.9), (6.6, ym - .3, 11.6)): box('chimney', (cx - .42, cy - .35, 8), (cx + .42, cy + .35, cz), plain('old brick', (.10, .06, .055), .9), coll, .02); box('chimney', (cx - .5, cy - .43, cz - .3), (cx + .5, cy + .43, cz - .12), plain('old brick', (.10, .06, .055), .9), coll, .02); box('roof snow', (cx - .46, cy - .39, cz), (cx + .46, cy + .39, cz + .2), SN, coll, .08)
    # windows
    R = random.Random(5); W_ = [(-2.75, yg, 1.0, 1.0, 1.9), (-.62, yg, 1.0, 1.0, 1.9), (-2.75, yg, 4.0, 1.0, 1.7), (-.62, yg, 4.0, 1.0, 1.7), (m, yg, 6.75, .8, 1.25), (4.6, y, 1.0, 1.05, 1.95), (6.5, y, 1.0, 1.05, 1.95), (4.6, y, 3.75, 1.05, 1.6), (6.5, y, 3.75, 1.05, 1.6), (DX, y, 3.95, 1.05, 1.45)]
    for i, (cx, cy, cz, ww, hh) in enumerate(W_):
        with at('window', (cx, cy - .02, cz), 0, 1.0, coll):
            window('window', ww, hh, 2, 4, t, False, [(i % 2, 1 + i % 3)] if not past else (), coll=coll); casing('window', ww, hh, t, coll, .16, .12, .06); B('window glass', (-ww / 2, .03, 0), (ww / 2, .05, hh), GLASS, coll); B('roof snow', (-ww / 2 - .12, -.18, 0), (ww / 2 + .12, 0, .10 + .05 * (i % 3)), SN, coll, .03); B('roof snow', (-ww / 2 - .16, -.12, hh + .15), (ww / 2 + .16, 0, hh + .26), SN, coll, .03)
        for sg in (-1, 1):   # shutters
            if not past and R.random() < .28: continue
            with at('shutter', (cx + sg * (ww / 2 + .36), cy - .05, cz), (0, 0 if past or R.random() < .6 else sg * R.uniform(4, 13), 0), 1.0, coll):
                m2 = plain('shutter green', (.05, .13, .09), .6) if past else plain('shutter old', (.07, .075, .085), .9); B('shutter', (-.23, -.05, 0), (.23, 0, hh), m2, coll, .01)
                for j in range(int(hh / .16)): B('shutter', (-.17, -.065, .08 + j * .16), (.17, -.04, .16 + j * .16), m2, coll)
    for cx, z, hh in ((tx, 1.2, 1.7), (tx, 4.4, 1.6), (tx, 7.1, 1.3)):
        yy = ty - tr * math.cos(math.pi / n) - .02
        with at('window', (cx, yy, z), 0, 1.0, coll): window('window', .8, hh, 2, 3, t, False, (), coll=coll); casing('window', .8, hh, t, coll, .14, .10, .05); B('window glass', (-.4, .03, 0), (.4, .05, hh), GLASS, coll); B('roof snow', (-.5, -.16, 0), (.5, 0, .12), SN, coll, .03)
    # dormer over the door side
    for cx in (5.5,):
        zz = 6.9; yy = y + 1.0; g('dormer', [(cx - .75, 6), (cx + .75, 6), (cx + .75, zz + .9), (cx, zz + 1.7), (cx - .75, zz + .9)], yy, y + 3.2); roof((cx - 1.0, y + 3.4, zz + .62), (cx - 1.0, yy - .25, zz + .62), (cx, yy - .25, zz + 1.75), (cx, y + 3.4, zz + 1.75), coll, dark, 5, False, .16); roof((cx + 1.0, yy - .25, zz + .62), (cx + 1.0, y + 3.4, zz + .62), (cx, y + 3.4, zz + 1.75), (cx, yy - .25, zz + 1.75), coll, dark, 6, False, .16)
        with at('window', (cx, yy - .02, zz - .3), 0, 1.0, coll): window('window', .8, 1.15, 2, 3, t, False, (), coll=coll); casing('window', .8, 1.15, t, coll, .12, .09, .05); B('window glass', (-.4, .03, 0), (.4, .05, 1.15), GLASS, coll)
    for x in (x0 + .06, x1 - .12): box('house corner', (x - .08, y - .05, -.5), (x + .14, y + .02, ez), t, coll)
    for x in (a, b - .16): box('house corner', (x - .02, yg - .05, -.5), (x + .18, yg + .02, ez), t, coll)
    box('house band', (b, y - .05, 3.32), (x1, y, 3.5), t, coll); box('house band', (a, yg - .05, 3.32), (b, yg, 3.5), t, coll)
    # porch and front door
    px0, px1, py, pz = .75, 3.95, y - 1.75, 3.05
    for x in (px0 + .1, px1 - .1):
        box('porch post', (x - .09, py - .09, -.05), (x + .09, py + .09, pz), t, coll, .015); box('porch post', (x - .14, py - .14, -.05), (x + .14, py + .14, .5), t, coll, .015); box('porch post', (x - .13, py - .13, pz - .2), (x + .13, py + .13, pz), t, coll, .015)
        for sg in (-1, 1):
            q = Vector((x + sg * .09, py, pz - .75)); r = Vector((x + sg * .55, py, pz - .1)); tube_('porch post', q, r, .045, t, coll)
    box('porch beam', (px0 - .1, py - .1, pz - .05), (px1 + .1, py + .1, pz + .18), t, coll, .01); cx = (px0 + px1) / 2; hw = (px1 - px0) / 2; gable('porch gable', [(px0 - .05, pz + .15), (px1 + .05, pz + .15), (cx, pz + 1.35)], py - .02, y, w, coll)
    roof((px0 - .35, y, pz - .02), (px0 - .35, py - .35, pz - .02), (cx, py - .35, pz + 1.5), (cx, y, pz + 1.5), coll, dark, 8, False, .2); roof((px1 + .35, py - .35, pz - .02), (px1 + .35, y, pz - .02), (cx, y, pz + 1.5), (cx, py - .35, pz + 1.5), coll, dark, 9, False, .2)
    for sg in (-1, 1): p, q = Vector((cx + sg * (hw + .35), py - .37, pz - .06)), Vector((cx, py - .37, pz + 1.46)); d = Vector((0, 0, -.18)); mesh('porch gable board', [tuple(p), tuple(q), tuple(q + d), tuple(p + d)], [(0, 1, 2, 3)], t, coll); icicles(p + d, q + d, 9, .5, coll, 40 + sg)
    box('porch floor', (px0, py + .1, -.05), (px1, y, .025), tex('weathered_planks', 1.5) if not past else tex('weathered_planks', 1.5, val=1.2), coll); door = plain('front door green', (.045, .16, .10), .45) if past else plain('front door grey', (.10, .11, .125), .85)
    with at('front door', (DX, y - .03, .02), 0, 1.0, coll):
        for sg in (-1, 1):
            with at('front door', (sg * .92, 0, 0), 0 if sg < 0 else 180, 1.0, coll): leaf('front door', .91, 2.45, door, shiny('brass', (.92, .62, .24), .28, .9) if past else IRON, coll)
        casing('front door', 1.84, 2.45, t, coll, .20, .16, .06)
    if past:
        red = plain('ribbon', (.62, .02, .025), .45); gr = plain('fir', (.035, .13, .05), .65)
        for sg in (-1, 1): garland('wreath', [(DX + sg * .46 + .25 * math.cos(pi2 * k / 20), y - .11, 1.62 + .25 * math.sin(pi2 * k / 20)) for k in range(21)], .085, AP, 60 + sg, mat=gr, dens=900); bow('bow', (DX + sg * .46, y - .18, 1.38), .28, red)
        garland('garland porch', swag((px0 + .1, py - .15, pz - .1), (cx, py - .15, pz - .1), .30) + swag((cx, py - .15, pz - .1), (px1 - .1, py - .15, pz - .1), .30), .11, AP, 63, mat=gr, dens=900)
        for x in (px0 + .1, cx, px1 - .1): bow('bow', (x, py - .28, pz - .1), .38, red)
        for x in (px0 + .1, px1 - .1): garland('garland post', [(x + .13 * math.cos(k * .8), py + .13 * math.sin(k * .8), .5 + k * .085) for k in range(28)], .07, AP, 64, mat=gr, dens=600)
def tube_(name, p, q, r, mat, coll, n=7):
    d = (q - p).normalized(); a = d.cross(Vector((.21, .33, .92))).normalized(); b = d.cross(a); v = [tuple(c + (a * math.cos(pi2 * j / n) + b * math.sin(pi2 * j / n)) * r) for c in (p, q) for j in range(n)]; return mesh(name, v, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], mat, coll, smooth=True)
house(AP); house(NP)

# ---------- trees ----------
BARK = dusted(plain('tree bark', (.050, .042, .040), .95), .55, 1, 1); BLACK = plain('far trees', (.018, .024, .038), 1)
def oak(name, loc, h, seed, mat, coll='BOTH', lean=(0, 0), levels=6, wide=1.0):
    'a gnarled bare tree'
    R = random.Random(seed); V, F = [], []
    def seg(p, q, r0, r1, m):
        d = (q - p).normalized(); a = d.cross(Vector((.21, .33, .92))).normalized(); b = d.cross(a); n = len(V); V.extend(tuple(c + (a * math.cos(pi2 * j / m) + b * math.sin(pi2 * j / m)) * r) for c, r in ((p, r0), (q, r1)) for j in range(m)); F.extend((n + j, n + (j + 1) % m, n + m + (j + 1) % m, n + m + j) for j in range(m))
    def limb(p, d, l, r, k):
        m = 8 if k > 4 else 5 if k > 2 else 3; S = 4; at_ = []
        for i in range(S):
            d = (d + Vector((R.gauss(0, .16), R.gauss(0, .16), R.gauss(.05, .10))) * (1.2 if k < levels else .35)).normalized(); q = p + d * l / S; r1 = r * (.90 if i < S - 1 else .80); seg(p, q, r, r1, m); p, r = q, r1; at_.append((p.copy(), r, d.copy()))
        if k == 0: return
        for j in range(3 if k > 1 else 4):
            c, rr, dd = at_[-1] if j < 2 else at_[R.randint(1, 2)]; e = (dd * .75 + Vector((R.uniform(-1, 1) * wide, R.uniform(-1, 1) * wide, R.uniform(-.25, .55)))).normalized(); limb(c, e, l * R.uniform(.62, .86), rr * R.uniform(.55, .78), k - 1)
    limb(Vector(loc), Vector((*lean, 1)).normalized(), h * .26, h * .030, levels); return mesh(name, V, F, mat, coll, smooth=True)
oak('tree big', (6.0, 8.6, -.1), 11.5, 11, BARK, lean=(-.13, .05), levels=7); oak('tree left', (-8.2, 17.5, -.6), 9.0, 4, BARK, lean=(.10, 0)); oak('tree behind', (-7.4, 29, -.8), 11, 8, BARK, lean=(.08, 0)); oak('tree right', (14.6, 27, -1), 11.5, 15, BARK, lean=(-.06, 0)); oak('tree far', (-12.5, 36, -1.4), 10, 21, BARK, levels=5)
def firs(name, y, x0, x1, n, h, seed, mat, z=-2.0):
    'a row of far fir trees: flat dark shapes'
    R = random.Random(seed); v, f = [], []
    for i in range(n):
        x = x0 + (x1 - x0) * (i + R.random()) / n; k = h * R.uniform(.55, 1.1); w = k * R.uniform(.15, .21); yy = y + R.uniform(-2, 2); lv = 9
        for sg in (-1, 1):
            pts = [(0, 1.0)]
            for j in range(1, lv + 1): t = j / lv; pts += [(w * t * R.uniform(.85, 1.1), 1 - t * .94), (w * t * .62, 1 - t * .94 + .012)]
            b = len(v); v += [(x + sg * a, yy, z + k * c) for a, c in pts] + [(x, yy, z)]; f += [(b, b + 1, b + len(pts))] + [(b + j, b + j + 1, b + len(pts)) for j in range(1, len(pts) - 1)]
    return mesh(name, v, f, mat, 'PRESENT')
firs('far firs', 48, -46, 52, 60, 9.0, 1, plain('firs near', (.010, .016, .030), 1), -2.6); firs('far firs', 66, -66, 74, 80, 14.0, 2, plain('firs far', (.03, .05, .10), 1), -3)

# ---------- sky, moon, mist (ruin only) ----------
EYE = Vector((0, 0, 2.6)); DIRM = Vector((.215, -.90, -.405)).normalized()
def emis(name, build, coll=NP):
    m = bpy.data.materials.new(name); N, K = nodes(m); N.remove(N['Principled BSDF']); e = N.new('ShaderNodeEmission'); build(N, K, e); return m, N, K, e
def skymat():
    m, N, K, e = emis('sky', lambda *a: None); g = N.new('ShaderNodeNewGeometry'); v = N.new('ShaderNodeVectorMath'); v.operation = 'SUBTRACT'; K.new(g.outputs['Position'], v.inputs[0]); v.inputs[1].default_value = EYE; nm = N.new('ShaderNodeVectorMath'); nm.operation = 'NORMALIZE'; K.new(v.outputs[0], nm.inputs[0]); x = N.new('ShaderNodeSeparateXYZ'); K.new(nm.outputs[0], x.inputs[0])
    dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; K.new(nm.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = -DIRM; base = mixc(N, K, ramp(N, K, x.outputs[2], 0, .55), (.013, .028, .072), (.0018, .0036, .012)); D = dt.outputs['Value']
    halo = mixc(N, K, ramp(N, K, D, .80, 1.0), (0, 0, 0), (.012, .020, .040)); cl = ramp(N, K, noisy(N, K, .028, 5, 2, (1, 1, 2.6)), .42, .66)
    c = mixc(N, K, 1.0, base, halo, 'ADD'); c = mixc(N, K, 1.0, c, mixc(N, K, cl, (0, 0, 0), (.0045, .008, .018)), 'ADD'); 
    st = N.new('ShaderNodeTexVoronoi'); st.inputs['Scale'].default_value = 34; K.new(nm.outputs[0], st.inputs['Vector']); s1 = ramp(N, K, st.outputs['Distance'], .035, .010); s1 = mixc(N, K, s1, (0, 0, 0), (.16, .19, .25)); s2 = mixc(N, K, ramp(N, K, x.outputs[2], .12, .35), (0, 0, 0), s1); c = mixc(N, K, 1.0, c, s2, 'ADD');
    K.new(c, e.inputs[0]); e.inputs[1].default_value = 1; K.new(e.outputs[0], N['Material Output'].inputs[0]); return m
R_ = 150; v, f = [], []
for j in range(13):
    for i in range(41): a = math.radians(-70 + 140 * i / 40); b = math.radians(-6 + 80 * j / 12); v.append((R_ * math.sin(a) * math.cos(b), R_ * math.cos(a) * math.cos(b), 2.6 + R_ * math.sin(b)))
for j in range(12):
    for i in range(40): a = j * 41 + i; f.append((a, a + 1, a + 42, a + 41))
sky = mesh('sky', v, f, skymat(), NP); sky.visible_shadow = sky.visible_diffuse = sky.visible_glossy = False
def mist(name, y, z0, z1, gain, seed, x0=-70, x1=70):
    'a veil that only adds light, thick at the ground'
    m, N, K, e = emis('mist ' + name, lambda *a: None); g = N.new('ShaderNodeNewGeometry'); x = N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Position'], x.inputs[0]); p = N.new('ShaderNodeMath'); p.operation = 'MULTIPLY'; K.new(ramp(N, K, x.outputs[2], z0 + .3, z1, 1, 0), p.inputs[0]); K.new(ramp(N, K, noisy(N, K, .10, 4, seed, (1, 1, 2.2)), .30, .70, .35, 1), p.inputs[1]); q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; K.new(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = gain; e.inputs[0].default_value = (.30, .48, 1, 1); K.new(q.outputs[0], e.inputs[1]); t = N.new('ShaderNodeBsdfTransparent'); a = N.new('ShaderNodeAddShader'); K.new(e.outputs[0], a.inputs[0]); K.new(t.outputs[0], a.inputs[1]); K.new(a.outputs[0], N['Material Output'].inputs[0])
    o = mesh('mist', [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], m, NP); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; o['see_through'] = True
mist('a', 60, -4, 7, .075, 1); mist('b', 42, -4, 4.6, .055, 2); mist('c', 33.5, -3, 2.6, .030, 3); mist('d', 20.5, -1, 1.5, .012, 4)

# ---------- along the path ----------
wood = tex('weathered_planks', 1.2, val=1.1); oldwood = dusted(tex('weathered_planks', 1.2, val=.8), .6, .5, .8); red = plain('ribbon', (.62, .02, .025), .45); gr = plain('fir', (.035, .13, .05), .65); brass = shiny('brass', (.92, .62, .24), .28, .9)
def side(i, sg, d=1.55): a, b = LINE[max(i - 1, 0)], LINE[min(i + 1, len(LINE) - 1)]; t = (b - a).normalized(); return LINE[i] + Vector((t.y, -t.x, 0)) * sg * d
posts = {sg: [side(i, sg) for i in range(4, len(LINE) - 28, 19)] for sg in (-1, 1)}
for sg, L_ in posts.items():
    for i, p in enumerate(L_):
        z = max(ground(p.x, p.y, True), 0) - .05
        box('lantern post', (p.x - .045, p.y - .045, z), (p.x + .045, p.y + .045, 1.35), wood, AP, .008); q = p + Vector((0, 0, 1.38))
        lathe('lantern', [(.12, 0), (.13, .03), (.02, .03), (.02, .05)], tuple(q), IRON, AP, 6); lathe('lantern glass', [(.085, .04), (.095, .27)], tuple(q), cloth('lantern glass', (.9, .75, .45), .3, .6), AP, 6); lathe('lantern', [(.13, .27), (.14, .30), (.05, .40), (.02, .42), (.03, .46), (0, .47)], tuple(q), IRON, AP, 6); lathe('lantern snow', [(.14, .31), (.10, .37), (.04, .42), (0, .43)], tuple(q), SN, AP, 8)
        if i + 1 < len(L_): garland('garland path', swag((p.x, p.y, 1.22), (L_[i + 1].x, L_[i + 1].y, 1.22), .40, 16), .095, AP, 70 + i, mat=gr, dens=700)
        R = random.Random(i * 7 + sg); keep = R.random()
        if keep > .25: o = box('old post', (-.045, -.045, -.3), (.045, .045, .55 + .6 * R.random()), oldwood, NP, .008); o.location = (p.x, p.y, max(ground(p.x, p.y, False), 0)); o.rotation_euler = (R.uniform(-.35, .35), R.uniform(-.4, .4), R.random()); box('old post snow', (p.x - .10, p.y - .10, 0), (p.x + .10, p.y + .10, .2), SN, NP, .06)
# a snowman the children built beside the path; what is left of him
def snowman(p, sg):
    x, y = p; z = ground(x, y, True) - .05
    for r, h in ((.42, .32), (.30, .92), (.21, 1.36)): ball('snowman', (x, y, z + h), r, SNP, AP)
    ball('snowman', (x - .06 * sg, y - .20, z + 1.42), .028, plain('coal', (.01, .01, .01), .6), AP); ball('snowman', (x + .10 * sg, y - .19, z + 1.42), .028, plain('coal', (.01, .01, .01), .6), AP); e = lathe('snowman', [(.03, 0), (.0, .22)], (0, 0, 0), plain('carrot', (.75, .22, .03), .6), AP, 8); e.location = (x + .02, y - .19, z + 1.35); e.rotation_euler = (math.radians(100), 0, 0)
    lathe('snowman hat', [(.26, 0), (.26, .02), (.16, .02), (.17, .26), (0, .27)], (x, y, z + 1.53), plain('hat', (.03, .03, .035), .7), AP, 16); garland('snowman scarf', [(x + .20 * math.cos(k / 10 * pi2), y + .20 * math.sin(k / 10 * pi2), z + 1.18) for k in range(11)], .05, AP, 5, False, 700, red)
    for a, b in ((-1, .35), (1, .5)): tube_('snowman', Vector((x + a * .26, y, z + 1.0)), Vector((x + a * .75, y - .05, z + 1.0 + b)), .014, BARK, AP)
    lathe('snowman old', [(0, .34), (.18, .33), (.36, .22), (.5, .05), (.55, -.1)], (x, y, ground(x, y, False)), SN, NP, 18); tube_('snowman old', Vector((x + .1, y, z + .3)), Vector((x + .42, y - .05, z + .75)), .014, BARK, NP)
SMALL = True; snowman((-4.5, 14.2), 1)
for o in list(bpy.data.objects):
    if o.name.startswith('snowman') and 'old' not in o.name: c = Vector((-4.5, 14.2, ground(-4.5, 14.2, True))); o.matrix_world = Matrix.Translation(c) @ Matrix.Scale(.72, 4) @ Matrix.Translation(-c) @ o.matrix_basis

# ---------- camera, light, bake ----------
cam = camera('EXT', EYE, (1.6, 24, 5.0), lens=28)
moon = moon_light(DIRM, .85, sky=.045)
def disc(name, r, mat, d):
    'a round thing in the sky, flat to the picture so that it stays round'
    bpy.context.view_layer.update(); o = mesh(name, [(0, 0, 0)] + [(r * math.cos(pi2 * i / 48), r * math.sin(pi2 * i / 48), 0) for i in range(48)], [(0, 1 + i, 1 + (i + 1) % 48) for i in range(48)], mat, NP, uvs=[c for i in range(48) for c in ((.5, .5), (.5 + .5 * math.cos(pi2 * i / 48), .5 + .5 * math.sin(pi2 * i / 48)), (.5 + .5 * math.cos(pi2 * (i + 1) / 48), .5 + .5 * math.sin(pi2 * (i + 1) / 48)))])
    o.matrix_world = Matrix.Translation(EYE - DIRM * d) @ cam.matrix_world.to_3x3().to_4x4(); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; o['see_through'] = True; return o
mm, N, K, e = emis('moon', lambda *a: None); K.new(mixc(N, K, ramp(N, K, noisy(N, K, .16, 4, 7), .42, .62), (.42, .46, .52), (.24, .28, .36)), e.inputs[0]); e.inputs[1].default_value = 1; K.new(e.outputs[0], N['Material Output'].inputs[0]); disc('moon', 6.2, mm, 140)
def halo(name, color, gain, power):
    m, N, K, e = emis(name, lambda *a: None); u = N.new('ShaderNodeUVMap'); l = N.new('ShaderNodeVectorMath'); l.operation = 'DISTANCE'; l.inputs[1].default_value = (.5, .5, 0); K.new(u.outputs[0], l.inputs[0]); r = ramp(N, K, l.outputs['Value'], 0, .5, 1, 0); p = N.new('ShaderNodeMath'); p.operation = 'POWER'; K.new(r, p.inputs[0]); p.inputs[1].default_value = power; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; K.new(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = gain; e.inputs[0].default_value = (*color, 1); K.new(q.outputs[0], e.inputs[1]); t = N.new('ShaderNodeBsdfTransparent'); a = N.new('ShaderNodeAddShader'); K.new(e.outputs[0], a.inputs[0]); K.new(t.outputs[0], a.inputs[1]); K.new(a.outputs[0], N['Material Output'].inputs[0]); return m
disc('moon halo', 34, halo('halo wide', (.42, .60, 1), .085, 2.6), 139); disc('moon halo', 13, halo('halo near', (.60, .75, 1), .10, 2.0), 138)
shots = {'EXT': dict(cam=cam, lamps=walk([tuple(p[:2]) for p in LINE], .50), door=[DX, HY], receivers=[rect('floor', (-7, 5, 0), (14, 0, 0), (0, HY - 5, 0)), rect('house front', (.6, HY - .04, 0), (3.4, 0, 0), (0, 0, 3.0))])}
stand_ = standin() if os.environ.get('STAND') and MODE == 'draft' else None
def on_lamp(shot, i, pos):
    bpy.context.scene.cycles.samples = 48 if MODE != 'all' else 192; bpy.context.scene.cycles.transparent_max_bounces = 32
    if stand_: pose_standin(stand_, shots[shot]['lamps']['feet'], pos)
def on_moon(shot): bpy.context.scene.cycles.samples = 96 if MODE != 'all' else 1024; bpy.context.scene.cycles.transparent_max_bounces = 32
if __name__ == '__main__': bake(shots, moon, on_lamp, on_moon)
