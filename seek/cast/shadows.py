"""simplified bodies whose outlines are the big shadows on the walls (at most 110 triangles each)"""
import numpy as np
from meshkit import *
import vera_mesh as VM, jonas_mesh as JM

class S:
    def __init__(s, BI): s.V, s.T, s.b = [], [], BI
    def v(s, p, bone): s.V.append([round(float(x), 4) for x in p] + [s.b[bone]]); return len(s.V) - 1
    def tri(s, a, b, c, inside):
        A, B, C = [np.array(s.V[i][:3]) for i in (a, b, c)]
        if np.dot(np.cross(B - A, C - A), (A + B + C) / 3 - np.asarray(inside, float)) < 0: b, c = c, b
        s.T.append([a, b, c])
    def tube(s, rings, tip=None, base=None):
        """rings: list of (points, bones)"""
        I = [[s.v(p, b if isinstance(b, str) else b[k]) for k, p in enumerate(P)] for P, b in rings]
        for r in range(len(I) - 1):
            n = len(I[r]); c = np.mean([s.V[i][:3] for i in I[r] + I[r + 1]], 0)
            for k in range(n): j = (k + 1) % n; s.tri(I[r][k], I[r][j], I[r + 1][k], c); s.tri(I[r][j], I[r + 1][j], I[r + 1][k], c)
        for end, row in ((tip, I[-1]), (base, I[0])):
            if end: t = s.v(*end); c = (np.mean([s.V[i][:3] for i in row], 0) + np.array(end[0])) / 2; [s.tri(row[k], row[(k + 1) % len(row)], t, c) for k in range(len(row))]
        return I
    def blunt(s, row, A, B, bone):
        """closes a ring with an edge instead of a point: number of sides + 2 triangles"""
        A, B = np.asarray(A, float), np.asarray(B, float); P = np.array([s.V[i][:3] for i in row]); e = [s.v(A, bone), s.v(B, bone)]; c = (P.mean(0) + (A + B) / 2) / 2
        d = (P - P.mean(0)) @ (B - A); o = np.argsort(d); n = len(row); g = np.zeros(n, int); g[o[n // 2 + n % 2 * (d[o[n // 2]] < 0):]] = 1
        for k in range(n):
            j = (k + 1) % n; s.tri(row[k], row[j], e[g[k]], c)
            if g[k] != g[j]: s.tri(row[j], e[0], e[1], c)
    def profile(s, loop, top, up, lo, bone, cut):
        """head: outline seen from the side, three points on each side (crown, temple, cheek).
        cut = loop indices where the fan changes cheek -> temple -> crown -> temple -> cheek"""
        L = [s.v((q[2] if len(q) > 2 else 0, q[0], q[1]), bone) for q in loop]; n = len(L); c = (0, 0, up[2] * .6 + lo[2] * .4); a, b, d, e = cut
        for sd in (1, -1):
            T, U, W = [s.v((sd * q[0], q[1], q[2]), bone) for q in (top, up, lo)]
            for i in range(n): s.tri(L[i], L[(i + 1) % n], W if i < a or i >= e else U if i < b or i >= d else T, c)
            for i, p, q in ((a, W, U), (b, U, T), (d, T, U), (e % n, U, W)): s.tri(L[i], p, q, c)
    def get(s): return dict(verts=s.V, tris=s.T)
def boot(s, x, sd, S_, w, heel, toe, top, ank):
    """tapering shin and a wedge for the foot, 6 triangles"""
    s.tube([(w, 'shin_' + S_)], tip=((x, ank, .035), 'foot_' + S_))
    i = [s.v(q, 'foot_' + S_) for q in ((x - toe[1], heel, 0), (x + toe[1], heel, 0), (x + sd * .004, toe[0], .004), (x, ank - .012, top))]; m = np.mean([s.V[k][:3] for k in i], 0)
    for a, b, c in ((0, 1, 3), (1, 2, 3), (0, 2, 3)): s.tri(i[a], i[b], i[c], m)          # no sole: it never faces the lamp
def square(cx, cy, z, a, f): return [(cx + a * p, cy + f * q, z) for p, q in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
def fine_hand(p1, d, y, lat, scale, grip=False):
    """cuff, wrist, knuckles, finger tips"""
    R = []
    for l, w, t, inn in (((0, .020, .014, 0), (.075, .036, .016, .004), (.150, .026, .010, .014)) if not grip else ((0, .020, .014, 0), (.055, .036, .024, .010), (.105, .028, .020, .018))):
        o = p1 + d * l * scale - lat * inn * scale; R.append([o + (y * w * p + lat * t * q) * scale for p, q in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    return R
def tri_limb(p0, p1, secs, start=0.): return limb(p0, p1, secs, 3, start=start)

def vera():
    b = VM.BI; H = VM.HEADS; s = S(b); K = VM.HEAD_SCALE; pv = VM.HEAD_PIVOT; h = lambda y, z: ((y - pv[1]) * K + pv[1], (z - pv[2]) * K + pv[2])
    # chin, lips, nose tip, brow, hair above the forehead, crown front, crown back, back of the head, nape
    s.profile([h(.096, 1.436), h(.092, 1.460), h(.103, 1.480), h(.124, 1.503), h(.097, 1.550), h(.102, 1.606), h(.052, 1.655), h(-.060, 1.650), h(-.107, 1.585), h(-.072, 1.440)],
              (.056 * K, *h(-.010, 1.642)), (.095 * K, *h(-.005, 1.565)), (.060 * K, *h(.014, 1.468)), 'head', (3, 5, 8, 9))
    c = np.array([0, *h(-.082, 1.486)]); I = s.tube([([c + (.050 * p, .0, .044 * q) for p, q in ((1, 1), (1, -1), (-1, -1), (-1, 1))], 'head')]); s.blunt(I[0], c + (0, -.058, -.030), c + (0, -.062, .024), 'head')
    # scarf roll, shoulders, waist, hem
    r = lambda z, a, f, k, cy=0.: [(1.05 * a * np.sin(t), cy + (f / .81 * np.cos(t) if np.cos(t) > 0 else k * np.cos(t)), z) for t in np.arange(5) * 2 * np.pi / 5 + np.pi / 5]
    s.tube([(r(1.440, .104, .100, .104), 'chest'), (r(1.345, .176, .092, .112), 'chest'), (r(1.100, .118, .086, .090), 'spine'), (r(.365, .272, .236, .256), ['coat_FR', 'coat_BR', 'coat_BR', 'coat_BL', 'coat_FL'])])
    for sd, S_ in ((1, 'R'), (-1, 'L')):
        p0, pe, p1 = [H[b[k + S_]] for k in ('uarm_', 'farm_', 'hand_')]; d = unit(p1 - pe); w, _, y, lat = VM.hand_frame(sd)
        up = tri_limb(p0, pe, [(-.05, .070, .066, .066, 0)], .5); lo = tri_limb(pe, p1, [(0, .066, .062, .062, 0), (1.0, .052, .050, .050, 0)], .5)
        I = s.tube([(up[0], 'uarm_' + S_), (lo[0], 'farm_' + S_), (lo[1], 'farm_' + S_)]); s.blunt(I[2], *((p1 + d * .172 - y * .010, p1 + d * .118 + y * .032) if sd < 0 else (p1 + d * .104 - y * .024, p1 + d * .086 + y * .030)), 'hand_' + S_)
        x = sd * .090; boot(s, x, sd, S_, [(x - .062, -.052, .36), (x + .062, -.052, .36), (x, .082, .36)], -.070, (.152, .050), .150, -.006)
    return s.get()

def jonas():
    b = JM.BI; H = JM.HEADS; s = S(b); K = JM.HEAD_SCALE; pv = JM.HEAD_PIVOT; h = lambda y, z: ((y - pv[1]) * K + pv[1], (z - pv[2]) * K + pv[2])
    # chin, nose, brow, tip of the fringe, front of the hair, crown, cowlick, behind it, back, tuft at the nape, neck
    s.profile([h(.078, .920), h(.086, .955), h(.100, .978), h(.083, 1.010), h(.107, 1.030), h(.070, 1.092), (*h(.004, 1.114), -.022), (*h(-.048, 1.134), .040), h(-.066, 1.096), h(-.104, 1.045), (*h(-.106, .956), .02), h(-.046, .936)],
              (.066 * K, *h(-.010, 1.088)), (.104 * K, *h(-.010, 1.024)), (.062 * K, *h(.006, .962)), 'head', (2, 5, 9, 11))
    for sd in (1, -1):                                          # ears
        i = [s.v((sd * x * K, *h(y, z)), 'head') for x, y, z in ((.054, .004, 1.004), (.054, .000, .958), (.086, -.020, .992))]; s.T += [[i[0], i[1], i[2]], [i[0], i[2], i[1]]]
    r = lambda z, a, f, k, cy=0.: [(sx * a, cy + (f if sy > 0 else -k), z) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    s.tube([(r(.925, .034, .030, .036, -.008), 'chest'), (r(.868, .090, .038, .050), 'chest'), (r(.500, .108, .066, .070), 'hips')])
    for sd, S_ in ((1, 'R'), (-1, 'L')):
        p0, pe, p1 = [H[b[k + S_]] for k in ('uarm_', 'farm_', 'hand_')]; d = unit(p1 - pe)
        up = tri_limb(p0, pe, [(-.05, .046, .044, .046, 0)], .5); lo = tri_limb(pe, p1, [(0, .052, .050, .050, 0), (.96, .042, .040, .040, 0)], .5)
        I = s.tube([(up[0], 'uarm_' + S_), (lo[0], 'farm_' + S_), (lo[1], 'farm_' + S_)]); y = _jf(S_)[2]; s.blunt(I[2], p1 + d * .116 - y * .008, p1 + d * .082 + y * .022, 'hand_' + S_)
        x = sd * .064; s.tube([([(x - .050, -.060, .60), (x + .050, -.060, .60), (x, .090, .60)], 'hips'), ([(x - .066, -.062, .360), (x + .066, -.062, .360), (x, .088, .360)], 'thigh_' + S_)])
        x = sd * .069; boot(s, x, sd, S_, [(x - .046, -.036, .385), (x + .046, -.036, .385), (x, .062, .385)], -.054, (.108, .036), .112, -.004)
    return s.get()

def body_rings(z, a, f, k, n, cy=0.): return [(a * np.sin(t), cy + (f if np.cos(t) > 0 else k) * np.cos(t), z) for t in np.arange(n) * 2 * np.pi / n + np.pi / n]
def vera_fine():
    """about twice the triangles, for the shots where the shadow is the star"""
    b = VM.BI; H = VM.HEADS; s = S(b); K = VM.HEAD_SCALE; pv = VM.HEAD_PIVOT; h = lambda y, z: ((y - pv[1]) * K + pv[1], (z - pv[2]) * K + pv[2])
    s.profile([h(.070, 1.434), h(.096, 1.440), h(.090, 1.461), h(.104, 1.474), h(.098, 1.491), h(.124, 1.503), h(.099, 1.533), h(.101, 1.562), h(.094, 1.590), h(.104, 1.610), h(.070, 1.650), h(.010, 1.667), h(-.060, 1.650), h(-.100, 1.608), h(-.108, 1.560), h(-.085, 1.500), h(-.066, 1.440)],
              (.060 * K, *h(-.006, 1.640)), (.093 * K, *h(-.004, 1.565)), (.062 * K, *h(.014, 1.470)), 'head', (4, 8, 13, 15))
    c = np.array([0, *h(-.092, 1.486)]); o = lambda r, dy, n=6: [c + (r * np.sin(a), dy, r * np.cos(a)) for a in np.arange(n) * 2 * np.pi / n + .2]
    s.tube([(o(.038, .010), 'head'), (o(.050, -.022), 'head')], tip=(c + (0, -.056, -.006), 'head'))
    R = body_rings; n = 8; pan = ['coat_FR', 'coat_FR', 'coat_BR', 'coat_BR', 'coat_BL', 'coat_BL', 'coat_FL', 'coat_FL']
    s.tube([(R(1.462, .070, .066, .076, n), 'chest'), (R(1.400, .118, .116, .112, n), 'chest'), (R(1.352, .170, .098, .114, n), 'chest'), (R(1.250, .158, .128, .110, n), 'chest'), (R(1.100, .122, .092, .092, n), 'spine'), (R(.955, .172, .134, .142, n), 'hips'), (R(.365, .278, .244, .258, n), pan)])
    q = [[(-.034, .110, 1.33), (-.100, .100, 1.33), (-.070, .128, 1.33)], [(-.030, .172, .845), (-.132, .166, .845), (-.082, .186, .840)]]; s.tube([(q[0], 'scarf'), (q[1], 'scarf')])
    for sd, S_ in ((1, 'R'), (-1, 'L')):
        p0, pe, p1 = [H[b[k + S_]] for k in ('uarm_', 'farm_', 'hand_')]; w, d, y, lat = VM.hand_frame(sd)
        up = limb(p0, pe, [(-.10, .052, .054, .054, 0), (.16, .066, .062, .066, 0)], 4, start=.78); lo = limb(pe, p1, [(0, .060, .058, .062, 0), (.74, .066, .064, .064, 0), (1.03, .062, .062, .062, 0)], 4, start=.78)
        hd = fine_hand(p1, d, y, lat, 1., sd > 0); B = 'hand_' + S_
        s.tube([(up[0], 'uarm_' + S_), (up[1], 'uarm_' + S_), (lo[0], 'farm_' + S_), (lo[1], 'farm_' + S_), (lo[2], 'farm_' + S_)]); s.tube([(hd[0], B), (hd[1], B), (hd[2], 'fingers_L' if sd < 0 else B)], tip=(np.mean(hd[2], 0) + d * .022, 'fingers_L' if sd < 0 else B))
        x = sd * .090; s.tube([(square(x, 0, .36, .056, .056), 'shin_' + S_), (square(x, -.012, .095, .040, .050), 'foot_' + S_)])
        s.tube([([(x - .034, -.068, 0), (x + .034, -.068, 0), (x + .030, -.066, .105), (x - .030, -.066, .105)], 'foot_' + S_), ([(x - .043, .070, 0), (x + .043, .070, 0), (x + .030, .070, .068), (x - .030, .070, .068)], 'foot_' + S_)], tip=((x, .152, .006), 'foot_' + S_))
    return s.get()
def jonas_fine():
    b = JM.BI; H = JM.HEADS; s = S(b); K = JM.HEAD_SCALE; pv = JM.HEAD_PIVOT; h = lambda y, z, x=0.: ((y - pv[1]) * K + pv[1], (z - pv[2]) * K + pv[2], x)
    s.profile([h(.060, .917), h(.079, .924), h(.074, .940), h(.0875, .953), h(.082, .968), h(.099, .979), h(.082, 1.002), h(.086, 1.018), h(.108, 1.026), h(.096, 1.052), h(.086, 1.088), h(.040, 1.110), h(-.010, 1.114, -.020), h(-.052, 1.132, .036), h(-.060, 1.104), h(-.096, 1.075), h(-.105, 1.030), h(-.096, .990), h(-.108, .950), h(-.060, .952), h(-.044, .925)],
              (.066 * K, *h(-.010, 1.088)[:2]), (.098 * K, *h(-.010, 1.026)[:2]), (.056 * K, *h(.006, .958)[:2]), 'head', (4, 9, 16, 19))
    for sd in (1, -1):
        for P in (((.054, .006, 1.006), (.054, .000, .958), (.084, -.022, 1.002)), ((.054, .000, .958), (.074, -.018, .966), (.084, -.022, 1.002)), ((.080, .012, 1.050), (.084, -.032, 1.036), (.112, -.012, 1.006))):       # ears and a tuft over them
            i = [s.v((sd * x * K, *h(y, z)[:2]), 'head') for x, y, z in P]; s.T += [[i[0], i[1], i[2]], [i[0], i[2], i[1]]]
    R = body_rings; n = 6; s.tube([(R(.945, .036, .034, .046, n, -.008), 'chest'), (R(.918, .042, .040, .046, n, -.008), 'chest'), (R(.868, .096, .056, .062, n, -.008), 'chest'), (R(.800, .100, .076, .074, n), 'chest'), (R(.600, .112, .088, .084, n), 'hips')])
    for sd, S_ in ((1, 'R'), (-1, 'L')):
        p0, pe, p1 = [H[b[k + S_]] for k in ('uarm_', 'farm_', 'hand_')]; w, d, y, lat = _jf(S_)
        up = limb(p0, pe, [(-.10, .034, .036, .036, 0), (.25, .044, .044, .046, 0)], 4, start=.78); lo = limb(pe, p1, [(0, .048, .046, .048, 0), (.76, .054, .052, .054, 0), (1.03, .031, .032, .032, 0)], 4, start=.78)
        s.tube([(up[0], 'uarm_' + S_), (up[1], 'uarm_' + S_), (lo[0], 'farm_' + S_), (lo[1], 'farm_' + S_), (lo[2], 'farm_' + S_)]); hd = fine_hand(p1, d, y, lat, .72); s.tube([(q, 'hand_' + S_) for q in hd], tip=(np.mean(hd[2], 0) + d * .012, 'hand_' + S_))
        x = sd * .062; s.tube([(square(sd * .054, 0, .610, .054, .072), 'hips'), (square(sd * .067, 0, .362, .062, .074), 'thigh_' + S_)])
        s.tube([(square(sd * .064, 0, .385, .034, .036), 'thigh_' + S_), (square(sd * .066, 0, .285, .031, .037), 'shin_' + S_), (square(sd * .070, -.008, .060, .025, .028), 'foot_' + S_)])
        x = sd * .070; s.tube([([(x - .026, -.054, 0), (x + .026, -.054, 0), (x + .022, -.050, .086), (x - .022, -.050, .086)], 'foot_' + S_), ([(x - .031, .042, 0), (x + .031, .042, 0), (x + .022, .040, .062), (x - .022, .040, .062)], 'foot_' + S_)], tip=((x, .108, .004), 'foot_' + S_))
    return s.get()
def _jf(S_):
    s = 1 if S_ == 'R' else -1; H = JM.HEADS; w = H[JM.BI['hand_' + S_]]; d = unit(w - H[JM.BI['farm_' + S_]]); y = np.array([0, 1., 0]); lat = unit(np.cross(y, d)); return w, d, y, lat if lat[0] * s > 0 else -lat
if __name__ == '__main__': print('vera', len(vera()['tris']), len(vera_fine()['tris']), 'jonas', len(jonas()['tris']), len(jonas_fine()['tris']))
