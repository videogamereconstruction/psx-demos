"""Mesh building helpers for the SEEK cast. Meters, z up, characters face +y, +x is their right."""
import json, numpy as np

def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v * 0

class Mesh:
    def __init__(self):
        self.v, self.b, self.t, self.uv, self.dbl, self.part = [], [], [], [], [], []
        self.part_now = ''
    def vert(self, p, bone):
        self.v.append([float(p[0]), float(p[1]), float(p[2])]); self.b.append(int(bone)); return len(self.v) - 1
    def tri(self, a, b, c, uva, uvb, uvc, double=False):
        if a == b or b == c or a == c: return
        P = np.array([self.v[a], self.v[b], self.v[c]])
        if np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) < 1e-8: return
        self.t.append((a, b, c)); self.uv.append((tuple(uva), tuple(uvb), tuple(uvc)))
        self.dbl.append(double); self.part.append(self.part_now)
    def quad(self, a, b, c, d, ua, ub, uc, ud, flip=False, double=False, diag=None):
        """corners in order around the quad; shorter diagonal unless told"""
        V = self.v
        if diag is None:
            dac = np.linalg.norm(np.subtract(V[a], V[c])); dbd = np.linalg.norm(np.subtract(V[b], V[d]))
            diag = 0 if dac <= dbd else 1
        T = [((a, ua), (b, ub), (c, uc)), ((a, ua), (c, uc), (d, ud))] if diag == 0 else \
            [((a, ua), (b, ub), (d, ud)), ((b, ub), (c, uc), (d, ud))]
        for x, y, z in T:
            if flip: x, y, z = x, z, y
            self.tri(x[0], y[0], z[0], x[1], y[1], z[1], double)
    def grid(self, P, bones, uv, wrap=True, double=False, center=None, ids=None, skip=None, flip=None):
        """P[r][c] points, bones[r][c] or [r] or int, uv[r][c] with one more column when wrapped,
        or a function uv(row, quad column, corner column) where charts change inside a ring.
        Orientation is found by comparing with the direction away from each row's middle."""
        P = [np.asarray(row, float) for row in P]; R, C = len(P), len(P[0])
        def bone(r, c):
            b = bones
            if isinstance(b, (list, tuple)):
                b = b[r]
                if isinstance(b, (list, tuple)): b = b[c]
            return b
        I = ids or [[self.vert(P[r][c], bone(r, c)) for c in range(C)] for r in range(R)]
        n = C if wrap else C - 1
        if flip is None:
            s = 0
            for r in range(R - 1):
                m = (P[r].mean(0) + P[r + 1].mean(0)) / 2 if center is None else np.asarray(center, float)
                for c in range(n):
                    a, b, d = P[r][c], P[r][(c + 1) % C], P[r + 1][c]; e = P[r + 1][(c + 1) % C]
                    s += np.dot(np.cross(b - a, e - a) + np.cross(e - a, d - a), (a + b + d + e) / 4 - m)
            flip = s < 0
        for r in range(R - 1):
            for c in range(n):
                if skip and skip(r, c): continue
                c2 = (c + 1) % C; k2 = c + 1 if wrap else c2
                dd = double(r, c) if callable(double) else double
                U = (uv(r, c, c), uv(r, c, c + 1), uv(r + 1, c, c + 1), uv(r + 1, c, c)) if callable(uv) else (uv[r][c], uv[r][k2], uv[r + 1][k2], uv[r + 1][c])
                self.quad(I[r][c], I[r][c2], I[r + 1][c2], I[r + 1][c], *U, flip, dd)
        return I
    def cap(self, ids, uvs, outward, double=False):
        """fan over a ring"""
        P = [np.array(self.v[i]) for i in ids]; o = np.asarray(outward, float); n = len(ids)
        nn = sum(np.cross(P[i] - P[0], P[(i + 1) % n] - P[0]) for i in range(1, n - 1))
        f = np.dot(nn, o) < 0
        # strip triangulation (better shaped than a fan)
        lo, hi = 0, n - 1; tris = []
        while hi - lo >= 2:
            tris.append((lo, lo + 1, hi)); lo += 1
            if hi - lo >= 2: tris.append((lo, hi - 1, hi)); hi -= 1
        for a, b, c in tris:
            if f: b, c = c, b
            self.tri(ids[a], ids[b], ids[c], uvs[a], uvs[b], uvs[c], double)
    def normals(self, weld=1e-5):
        V = np.array(self.v); N = np.zeros_like(V)
        key = {}; rep = np.arange(len(V))
        for i, p in enumerate(V):
            if getattr(self, 'hard', False): break                       # props: corners shared only inside one face or tube
            k = tuple(np.round(p / weld).astype(int)); rep[i] = key.setdefault(k, i)
        for (a, b, c) in self.t:
            for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
                e, f = V[j] - V[i], V[k] - V[i]
                n = np.cross(e, f); l = np.linalg.norm(n)
                if l < 1e-12: continue
                ang = np.arccos(np.clip(np.dot(e, f) / (np.linalg.norm(e) * np.linalg.norm(f)), -1, 1))
                N[rep[i]] += n / l * ang
        N = N[rep]; l = np.linalg.norm(N, axis=1, keepdims=True); l[l < 1e-9] = 1
        N = N / l; N[np.linalg.norm(N, axis=1) < .5] = (0, 0, 1)
        return N

class Sym:
    """half a mesh by named points (x >= 0), mirrored to the other side"""
    def __init__(self, mesh, bone, uvfn):
        self.m, self.bone, self.uvfn, self.p, self.id = mesh, bone, uvfn, {}, {}
    def pts(self, d): self.p.update({k: np.array(v, float) for k, v in d.items()})
    def _vid(self, name, side):
        p = self.p[name]; s = 0 if abs(p[0]) < 1e-6 else side
        if (name, s) not in self.id:
            self.id[(name, s)] = self.m.vert(p * (s if s else 1, 1, 1), self.bone)
        return self.id[(name, s)]
    def face(self, *names, double=False, sides=(1, -1)):
        """names counterclockwise seen from outside on the +x half"""
        for s in sides:
            ids = [self._vid(n, s) for n in names]
            uvs = [self.uvfn(self.p[n] * (s, 1, 1), s) for n in names]
            if s < 0: ids, uvs = ids[::-1], uvs[::-1]
            if len(ids) == 3: self.m.tri(*ids, *uvs, double)
            else: self.m.quad(*ids, *uvs, double=double)

class Chart:
    """a rectangle of the texture page; s,t in 0..1 -> whole texels"""
    def __init__(self, x, y, w, h): self.x, self.y, self.w, self.h = x, y, w, h
    def __call__(self, s, t): return (self.x + s * (self.w - 1), self.y + t * (self.h - 1))

def ring(z, a, f, b, n=12, cx=0., cy=0., e=2.0, start=0., tilt=0.):
    """horizontal cross section; a = half width, f/b = depth to front/back, e = roundness (2 ellipse, more = boxier);
    first point at the front (+y), going to +x first"""
    out = []
    for i in range(n):
        th = start + 2 * np.pi * i / n; s, c = np.sin(th), np.cos(th)
        k = (abs(s) ** e + abs(c) ** e) ** (-1 / e)
        x, y = a * s * k, (f if c > 0 else b) * c * k
        out.append((cx + x, cy + y, z + tilt * y))
    return np.array(out)

def limb(p0, p1, sections, n=6, front=(0, 1, 0), start=0.):
    """rings around the line p0->p1; sections = (t along, half width, depth front, depth back, offset front)
    first point on the 'front' side, going toward the x+ side"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = unit(p1 - p0)
    f = unit(np.asarray(front, float) - d * np.dot(front, d)); s = np.cross(f, -d)  # for d down, front +y -> s = +x
    out = []
    for (t, a, fr, bk, off) in sections:
        o = p0 + (p1 - p0) * t + f * off; row = []
        for i in range(n):
            th = start + 2 * np.pi * i / n; x, y = np.sin(th), np.cos(th)
            row.append(o + s * a * x + f * (fr if y > 0 else bk) * y)
        out.append(np.array(row))
    return out

def closed_shadow(parts):
    V, T = [], []
    for v, t in parts:
        k = len(V); V += v; T += [[a + k, b + k, c + k] for a, b, c in t]
    return V, T

def export(path, mesh, bones, anims, shadow=None, extra=None, normals=None, uvclip=(127, 255)):
    N = mesh.normals() if normals is None else normals
    tris = []
    for (a, b, c), uv in zip(mesh.t, mesh.uv):
        q = []
        for (u, v) in uv: q += [int(np.clip(round(u), 0, uvclip[0])), int(np.clip(round(v), 0, uvclip[1]))]
        tris.append([a, b, c] + q)
    d = {"bones": [{"name": n, "parent": p, "head": [round(float(x), 5) for x in h]} for n, p, h in bones],
         "verts": [[round(x, 5) for x in p] + [b] for p, b in zip(mesh.v, mesh.b)],
         "normals": [[round(float(x), 4) for x in n] for n in N], "tris": tris,
         "double": [i for i, d in enumerate(mesh.dbl) if d],
         "root_is": "absolute position of the head of bone 0 in character space",
         "shadow": shadow or {"verts": [], "tris": []}, "anims": anims or {}}
    if extra: d.update(extra)
    B = getattr(mesh, 'bias', None)
    if B: d['bias'] = [B.get(p, 0) for p in mesh.part]
    with open(path, 'w') as f: json.dump(d, f, separators=(',', ':'))
    return d
