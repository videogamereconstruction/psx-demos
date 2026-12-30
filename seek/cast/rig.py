"""poses for the SEEK cast: forward chains, two bone inverse kinematics, cloth panels on springs"""
import numpy as np
from meshkit import unit
D = np.pi / 180
def Rx(a): c, s = np.cos(a * D), np.sin(a * D); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = np.cos(a * D), np.sin(a * D); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = np.cos(a * D), np.sin(a * D); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def body(fwd=0, turn=0, side=0):
    """bend forward, turn to the left, lean to the right (degrees)"""
    return Rz(turn) @ Rx(-fwd) @ Ry(side)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def ease(t, a, b): return smooth((t - a) / (b - a))
def keys(t, *k):
    """soft interpolation through (time, value) pairs"""
    T = [x[0] for x in k]; V = [np.asarray(x[1], float) for x in k]
    if t <= T[0]: return V[0]
    for i in range(len(T) - 1):
        if t <= T[i + 1]: return V[i] + (V[i + 1] - V[i]) * smooth((t - T[i]) / (T[i + 1] - T[i]))
    return V[-1]
def frame3(d, p):
    d = unit(d); p = unit(p - d * np.dot(p, d)); return np.stack([d, p, np.cross(d, p)], 1)
def align(d0, p0, d1, p1): return frame3(np.array(d1, float), np.array(p1, float)) @ frame3(np.array(d0, float), np.array(p0, float)).T
def mat_quat(m):
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; q = [s / 4, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(max(1e-12, m[i, i] - m[j, j] - m[k, k] + 1)) * 2
        q = [0] * 4; q[0] = (m[k, j] - m[j, k]) / s; q[1 + i] = s / 4; q[1 + j] = (m[j, i] + m[i, j]) / s; q[1 + k] = (m[k, i] + m[i, k]) / s
    q = np.array(q); return q / np.linalg.norm(q)

class Rig:
    def __init__(s, bones): s.names = [b[0] for b in bones]; s.i = {n: k for k, n in enumerate(s.names)}; s.par = [b[1] for b in bones]; s.h = np.array([b[2] for b in bones], float)
    def head(s, n): return s.h[s.i[n]]
class Pose:
    def __init__(s, rig, root, hips=np.eye(3)):
        s.r = rig; n = len(rig.names); s.R = [None] * n; s.P = [None] * n; s.R[0] = hips; s.P[0] = np.array(root, float); s.stretch = 0
    def pos(s, name):
        i = s.r.i[name]
        if s.P[i] is None: p = s.r.par[i]; s.pos(s.r.names[p]); s.need(p); s.P[i] = s.P[p] + s.R[p] @ (s.r.h[i] - s.r.h[p])
        return s.P[i]
    def need(s, i):
        if s.R[i] is None: p = s.r.par[i]; s.need(p); s.R[i] = s.R[p]
    def local(s, name, R): i = s.r.i[name]; p = s.r.par[i]; s.need(p); s.pos(name); s.R[i] = s.R[p] @ R; return s
    def world(s, name, R): s.pos(name); s.R[s.r.i[name]] = R; return s
    def rot(s, name): i = s.r.i[name]; s.need(i); return s.R[i]
    def ik(s, a, b, c, target, pole, pole0):
        """bones a -> b so that the head of c reaches target; the middle joint points to pole (pole0 in rest)"""
        S = s.pos(a); T = np.array(target, float); ha, hb, hc = [s.r.head(x) for x in (a, b, c)]; l1, l2 = np.linalg.norm(hb - ha), np.linalg.norm(hc - hb)
        v = T - S; d = np.linalg.norm(v); m = (l1 + l2) * .998
        if d > m: s.who = a if d - m > s.stretch else getattr(s, 'who', ''); s.stretch = max(s.stretch, d - m); v *= m / d; d = m; T = S + v
        d = max(d, abs(l1 - l2) + .01); u = unit(v); x = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h = np.sqrt(max(0, l1 * l1 - x * x)); p = np.array(pole, float); p = unit(p - u * np.dot(p, u))
        E = S + u * x + p * h; n = np.cross(u, p)                                 # n: axis of the hinge
        f = lambda dr, nn: np.stack([unit(dr), nn, np.cross(unit(dr), nn)], 1)
        u0 = unit(hc - ha); p0 = unit(np.array(pole0, float) - u0 * np.dot(pole0, u0)); n0 = np.cross(u0, p0)
        for bone, d1, d0 in ((a, E - S, hb - ha), (b, T - E, hc - hb)):
            n0b = unit(n0 - unit(d0) * np.dot(n0, unit(d0))); s.R[s.r.i[bone]] = f(d1, n) @ f(d0, n0b).T
        s.P[s.r.i[b]] = E; s.P[s.r.i[c]] = T; return s
    def done(s):
        for i, n in enumerate(s.r.names): s.pos(n); s.need(i)
        return s
    def verts(s, V, B): s.done(); R = np.array(s.R); P = np.array(s.P); return np.einsum('nij,nj->ni', R[B], V - s.r.h[B]) + P[B]
    def quats(s):
        s.done(); return [mat_quat(s.R[i] if p < 0 else s.R[p].T @ s.R[i]) for i, p in enumerate(s.r.par)]

def to_anim(poses, loop, fps=15, extra=None):
    m = max(p.stretch for p in poses)
    if m > .002: print('   limb target out of reach by %.1f mm' % (m * 1000), 'at frames', [i for i, p in enumerate(poses) if p.stretch > .002], 'of', len(poses), {p.who for p in poses if p.stretch > .002})
    fr, last = [], None
    for p in poses:
        q = p.quats()
        if last is not None: q = [a if np.dot(a, b) >= 0 else -a for a, b in zip(q, last)]
        else: q = [a if a[0] >= 0 else -a for a in q]
        last = q; fr.append({"root": [round(float(x), 5) for x in p.P[0]], "rot": [[round(float(x), 5) for x in a] for a in q]})
    d = {"fps": fps, "loop": loop, "frames": fr}
    if extra: d.update(extra)
    return d

class Foot:
    """a walking foot in the frame that moves with the body. Contact points stay still on the ground."""
    def __init__(s, ankle, heel=-.064, ball=.130, x=.0): s.a = np.array(ankle, float); s.heel, s.ball, s.x = heel, ball, x
    def ankle(s, y, pitch, z=0.):
        """foot with its origin at y, tilted (toe up +) round heel or ball"""
        c = np.array([s.a[0], s.heel if pitch >= 0 else s.ball, 0]); p = c + Rx(pitch) @ (s.a - c); return np.array([s.x, p[1] + y, p[2] + z])
    def cycle(s, p, v, T, stance, front, strike=16., off=-40., lift=.05, flat=.14, rise=.52, mid=-22.):
        """p = phase 0..1 with 0 = heel touches; v speed, T cycle time. Returns ankle position, pitch, planted?"""
        p = p % 1.0
        def ground(q):
            w = q / stance; pit = strike * (1 - smooth(w / flat)) if w < flat else (0. if w < rise else off * ((w - rise) / (1 - rise)) ** 1.6); return front - v * T * q, pit
        if p < stance: y, pit = ground(p); return s.ankle(y, pit), pit, True
        q = (p - stance) / (1 - stance); d = (1 - stance); e = 1e-3
        (y0, p0), (y1, p1) = ground(stance), ground(0.); A, B = s.ankle(y0, p0), s.ankle(y1, p1)
        va = (s.ankle(*ground(stance)) - s.ankle(*ground(stance - e))) / e * d; vb = np.array([0, -v * T * d, -.10 * d])
        h = lambda q: ((1 + 2 * q) * (1 - q) ** 2, q * (1 - q) ** 2, q * q * (3 - 2 * q), q * q * (q - 1)); a, b, c, g = h(q)
        P = a * A + b * va * .8 + c * B + g * vb; P[2] += lift * np.sin(np.pi * q) ** 2 * (1 - .35 * q); P[0] = s.x
        pit = keys(q, (0, p0), (.45, mid * .3), (.85, p1 * 1.05), (1, p1)); return P, pit, False

def spring(target, need, k, c, dt=1 / 60., x0=None, cycles=1):
    """damped spring following target(frame arrays), never below need (cloth pushed by a leg)"""
    n = len(target); sub = 4; x = target[0] if x0 is None else x0; v = 0.; out = np.zeros(n)
    for cyc in range(cycles):
        for i in range(n):
            j = (i + 1) % n if cycles > 1 else min(i + 1, n - 1)
            for q in range(sub):
                f = (q + 1) / sub; t = target[i] * (1 - f) + target[j] * f; m = need[i] * (1 - f) + need[j] * f; v += (k * (t - x) - c * v) * dt; x += v * dt
                if x < m: x = m; v = max(v, 0.)
            out[j] = x
        if cyc == 0 and cycles == 1: out[0] = target[0] if x0 is None else x0
    return np.maximum(out, need)
