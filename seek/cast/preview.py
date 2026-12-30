#!/usr/bin/env python
"""Draws the SEEK cast the way the console does: 320x240, corners snapped to whole dots, no perspective
correction, no smoothing, per corner light, triangles sorted by their middle depth (no depth buffer), 15 bit color.

  preview.py turn  vera [anim frame]      turntable at 60, 110, 170 dots, plus enlarged
  preview.py strip vera walk [step]       film strip of an animation from the side and front
  preview.py shadow vera [anim frame]     black outlines of the shadow mesh from 8 sides
  preview.py big   musicbox play 0        prop, full screen
Pictures go to cast/work/."""
import sys, os, json, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); WORK = os.path.join(HERE, 'work')

def quat_mat(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])

class Model:
    def __init__(self, name, tex=None):
        self.name = name; d = self.d = json.load(open(os.path.join(OUT, name + '.json')))
        v = np.array(d['verts'], float); self.V, self.B = v[:, :3], v[:, 3].astype(int)
        self.N = np.array(d['normals'], float); t = np.array(d['tris'], int)
        self.T, self.UV = t[:, :3], t[:, 3:].reshape(-1, 3, 2)
        self.dbl = np.zeros(len(t), bool); self.dbl[d['double']] = True
        self.bias = np.array(d.get('bias') or np.zeros(len(t)))      # optional: meters added to the sorting depth
        self.heads = np.array([b['head'] for b in d['bones']], float); self.par = [b['parent'] for b in d['bones']]
        s = np.array(d['shadow']['verts'], float).reshape(-1, 4); self.SV, self.SB = s[:, :3], s[:, 3].astype(int)
        self.ST = np.array(d['shadow']['tris'], int).reshape(-1, 3)
        f = d.get('shadow_fine')                                       # optional finer shadow body
        if f: s = np.array(f['verts'], float); self.FV, self.FB, self.FT = s[:, :3], s[:, 3].astype(int), np.array(f['tris'], int)
        im = Image.open(os.path.join(OUT, tex or ('people.png' if name in ('vera', 'jonas', 'lamp') else 'props.png')))
        self.tex = np.array(im); self.pal = np.array(im.getpalette()[:768]).reshape(-1, 3)
        if len(self.pal) < 256: self.pal = np.vstack([self.pal, np.zeros((256 - len(self.pal), 3), int)])
    def frame(self, anim, i):
        a = self.d['anims'][anim]; n = len(a['frames'])
        return a['frames'][i % n if a['loop'] else min(i, n - 1)]
    def matrices(self, fr=None):
        R, P = [], []
        for i, p in enumerate(self.par):
            r = np.eye(3) if fr is None else quat_mat(fr['rot'][i])
            if p < 0: R.append(r); P.append(self.heads[i] if fr is None else np.array(fr['root'], float))
            else: R.append(R[p] @ r); P.append(P[p] + R[p] @ (self.heads[i] - self.heads[p]))
        return np.array(R), np.array(P)
    def pose(self, fr=None):
        R, P = self.matrices(fr); h = self.heads
        f = lambda v, b: np.einsum('nij,nj->ni', R[b], v - h[b]) + P[b]
        V = f(self.V, self.B); N = np.einsum('nij,nj->ni', R[self.B], self.N)
        S = f(self.SV, self.SB) if len(self.SV) else self.SV
        return V, N, S, (R, P)
    def point(self, mats, bone, pos): R, P = mats; return R[bone] @ (np.array(pos, float) - self.heads[bone]) + P[bone]

class Cam:
    def __init__(self, eye, at, f=320., w=320, h=240):
        self.e = np.array(eye, float); z = np.array(at, float) - self.e; z /= np.linalg.norm(z)
        up = np.array([0, 0, 1.]) if abs(z[2]) < .99 else np.array([0, 1., 0])
        x = np.cross(z, up); x /= np.linalg.norm(x); y = np.cross(z, x)
        self.M = np.array([x, y, z]); self.f, self.w, self.h = f, w, h
    def __call__(self, P):
        q = (np.asarray(P) - self.e) @ self.M.T; z = np.maximum(q[:, 2], .02)
        return np.stack([np.round(self.w / 2 + self.f * q[:, 0] / z), np.round(self.h / 2 + self.f * q[:, 1] / z)], 1), q[:, 2]

AMB = np.array([.20, .24, .36]); MOON = np.array([.22, .30, .50]); WARM = np.array([1.75, 1.25, .78])
def light(P, N, lamp, amb=AMB, moon_dir=(-.6, -.6, .5), power=1.0):
    """light per corner, 1.0 = texture unchanged, at most 2"""
    m = np.array(moon_dir, float); m /= np.linalg.norm(m)
    c = amb * (.75 + .25 * N[:, 2:3]) + MOON * np.maximum(0, N @ m)[:, None]
    if lamp is not None:
        d = np.asarray(lamp) - P; r = np.linalg.norm(d, axis=1, keepdims=True); l = d / np.maximum(r, 1e-6)
        k = np.maximum(0, ((N * l).sum(1, keepdims=True) * .8 + .2)) * power / (1 + (r / .9) ** 2)
        c = c + WARM * k
    return np.clip(c, 0, 1.99)
def flat_light(P, N): return np.clip(np.full((len(P), 3), .82) + .2 * N[:, 2:3] + .12 * N[:, :1], 0, 1.99)

class Screen:
    def __init__(self, w=320, h=240, bg=(20, 18, 26)):
        self.w, self.h = w, h; self.a = np.zeros((h, w, 3), np.float32) + np.array(bg, np.float32); self.q = []
    def tri(self, p, uv, col, tex, pal):
        (x0, y0), (x1, y1), (x2, y2) = p
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if a == 0: return
        if a < 0: (x1, y1), (x2, y2) = (x2, y2), (x1, y1); uv = uv[[0, 2, 1]]; col = col[[0, 2, 1]]; a = -a
        l, r = int(max(0, min(x0, x1, x2))), int(min(self.w - 1, max(x0, x1, x2)))
        t, b = int(max(0, min(y0, y1, y2))), int(min(self.h - 1, max(y0, y1, y2)))
        if l > r or t > b: return
        X = np.arange(l, r + 1)[None, :]; Y = np.arange(t, b + 1)[:, None]
        def e(ax, ay, bx, by):
            w = (bx - ax) * (Y - ay) - (by - ay) * (X - ax)
            top = (ay == by and bx > ax) or (by < ay)
            return w, (w >= 0) if top else (w > 0)
        w2, i2 = e(x0, y0, x1, y1); w0, i0 = e(x1, y1, x2, y2); w1, i1 = e(x2, y2, x0, y0)
        m = i0 & i1 & i2
        if not m.any(): return
        w0, w1, w2 = (w0 / a)[m], (w1 / a)[m], (w2 / a)[m]
        u = np.floor(w0 * uv[0, 0] + w1 * uv[1, 0] + w2 * uv[2, 0] + 1e-4).astype(int) % tex.shape[1]
        v = np.floor(w0 * uv[0, 1] + w1 * uv[1, 1] + w2 * uv[2, 1] + 1e-4).astype(int) % tex.shape[0]
        c = w0[:, None] * col[0] + w1[:, None] * col[1] + w2[:, None] * col[2]
        i = tex[v, u]; k = i != 0
        yy, xx = np.nonzero(m)
        self.a[yy[k] + t, xx[k] + l] = np.minimum(255, (pal[i] * c)[k])
    def add(self, model, V, N, cam, lit):
        s, z = cam(V); C = lit(V, N) if callable(lit) else lit
        T = model.T; q = s[T]
        ar = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])
        ok = (z[T].min(1) > .05) & ((ar < 0) | (model.dbl & (ar != 0)))
        zz = z[T].mean(1) + model.bias
        for i in np.nonzero(ok)[0]: self.q.append((zz[i], q[i], model.UV[i].astype(float), C[T[i]], model.tex, model.pal))
    def draw(self, dither=True):
        for it in sorted(self.q, key=lambda x: -x[0]): self.tri(*it[1:])
        self.q = []
        a = self.a
        if dither:
            D = np.array([[-4, 0, -3, 1], [2, -2, 3, -1], [-3, 1, -4, 0], [3, -1, 2, -2]], np.float32)
            a = a + np.tile(D, (self.h // 4 + 1, self.w // 4 + 1))[:self.h, :self.w, None]
        a = np.floor(np.clip(a, 0, 255) / 8) * 8
        return Image.fromarray((a * 255 / 248).astype(np.uint8))

def silhouette(P, T, cam, bg=(214, 196, 160), fg=(20, 18, 26), im=None):
    from PIL import ImageDraw
    im = im or Image.new('RGB', (cam.w, cam.h), bg); d = ImageDraw.Draw(im); s, _ = cam(P)
    for t in T: d.polygon([tuple(s[i]) for i in t], fill=fg)
    return im

def lamp_world(vera, mats, lampm):
    g = vera.d['grip']; return vera.point(mats, g['bone'], g['pos'])

def draw_people(cam, items, lamp='auto', bg=(20, 18, 26), lit=None, dither=True, w=320, h=240):
    """items: list of (model, frame or None, (x,y,z), yaw degrees, holds lamp model or None)"""
    s = Screen(w, h, bg); todo = []; lp = None
    for m, fr, at, yaw, hold in items:
        V, N, S, mats = m.pose(fr); a = np.radians(yaw); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        at = np.array(at, float); todo.append((m, V @ R.T + at, N @ R.T))
        if hold is not None:
            g = R @ lamp_world(m, mats, hold) + at; LV = hold.V @ R.T + g; todo.append((hold, LV, hold.N @ R.T))
            lp = g + np.array(hold.d['flame'])
    if isinstance(lamp, str): lamp = lp
    for m, V, N in todo:
        if lit == 'flat': s.add(m, V, N, cam, flat_light)
        elif m.name == 'lamp': s.add(m, V, N, cam, np.clip(np.full((len(V), 3), 1.) * np.array([1.6, 1.3, .95]), 0, 1.99))
        else: s.add(m, V, N, cam, lambda P, Q: light(P, Q, lamp))
    return s.draw(dither)

def around(deg, dist, height=1.05, at=(0, 0, .85), f=320., w=320, h=240):
    a = np.radians(deg); at = np.array(at, float)
    return Cam((at[0] + dist * np.sin(a), at[1] + dist * np.cos(a), height), at, f, w, h)

def sheet(ims, cols, pad=2, bg=(60, 60, 60)):
    W, H = max(i.width for i in ims), max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
    o = Image.new('RGB', (cols * (W + pad), rows * (H + pad)), bg)
    for k, i in enumerate(ims): o.paste(i, ((k % cols) * (W + pad), (k // cols) * (H + pad)))
    return o

def turn(name, anim=None, fi=0, tall=1.66, lit=None, zoom=4, sizes=(60, 110, 170), angles=(0, 45, 90, 135, 180, 225, 270, 315), hold=True, out=None, big=170):
    m = Model(name); L = Model('lamp') if (name == 'vera' and hold and os.path.exists(OUT + '/lamp.json')) else None
    fr = m.frame(anim, fi) if anim else None; ims = []
    cw, ch = int(big * .95) // 2 * 2, int(big * 1.2) // 2 * 2
    for a in angles:
        d = 320 * tall / big; cam = around(a, d, .62 * tall, (0, 0, .52 * tall))
        im = draw_people(cam, [(m, fr, (0, 0, 0), 0, L)], lamp='auto' if L else (.6, .9, .9 * tall), lit=lit, bg=(70, 66, 72) if lit == 'flat' else (30, 27, 36))
        ims.append(im.crop((160 - cw // 2, 120 - ch // 2, 160 + cw // 2, 120 + ch // 2)).resize((cw * zoom, ch * zoom), 0))
    p = os.path.join(WORK, out or f'turn_{name}{"_"+anim+str(fi) if anim else ""}{"_flat" if lit else ""}.png'); sheet(ims, 4).save(p); print(p); return p

def small(name, anim=None, fi=0, tall=1.66, sizes=(60, 110, 170), angles=(0, 60, 180, 270), out=None, zoom=2, hold=True):
    m = Model(name); L = Model('lamp') if (name == 'vera' and hold) else None; fr = m.frame(anim, fi) if anim else None; ims = []
    for h in sizes:
        for a in angles:
            ims.append(draw_people(around(a, 320 * tall / h, .8 * tall, (0, 0, .5 * tall)), [(m, fr, (0, 0, 0), 0, L)], lamp='auto' if L else (.18, .55, 1.15), bg=(30, 27, 36)).crop((70, 15, 250, 225)).resize((180 * zoom, 210 * zoom), 0))
    p = os.path.join(WORK, out or f'small_{name}.png'); sheet(ims, len(angles)).save(p); print(p)

def strip(name, anim, step=1, tall=1.66, views=(90, 0), speed=0., hold=None, big=150, zoom=1, cols=12, lit=None, out=None, first=0, last=None):
    m = Model(name); n = len(m.d['anims'][anim]['frames']); hold = (name == 'vera' and not anim.startswith(('nolamp', 'run', 'startle', 'kneel'))) if hold is None else hold
    L = Model('lamp') if hold else None; ims = []
    for a in views:
        for i in range(first, last or n, step):
            fr = m.frame(anim, i); r = fr['root']
            cam = around(a, 320 * tall / big, .62 * tall, (0, 0, .5 * tall))
            im = draw_people(cam, [(m, fr, (0, 0, 0), 0, L)], lamp='auto' if L else (.6, .9, .9 * tall), lit=lit, bg=(50, 46, 56)); w = int(big * .95) // 2; h = int(big * 1.2) // 2
            im = im.crop((160 - w, 120 - h, 160 + w, 120 + h)); ims.append(im.resize((im.width * zoom, im.height * zoom), 0))
        while len(ims) % cols: ims.append(Image.new('RGB', ims[0].size))
    p = os.path.join(WORK, out or f'strip_{name}_{anim}.png'); sheet(ims, cols).save(p); print(p)

def shadow(name, anim=None, fi=0, tall=1.66, out=None, size=240, mesh='shadow'):
    m = Model(name); fr = m.frame(anim, fi) if anim else None; V, N, S, mats = m.pose(fr); ims = []
    R_, P_ = mats; P, T = (S, m.ST) if mesh == 'shadow' else (np.einsum('nij,nj->ni', R_[m.FB], m.FV - m.heads[m.FB]) + P_[m.FB], m.FT) if mesh == 'fine' else (V, m.T)
    for a in (0, 30, 60, 90, 180, 270, 300, 330):
        cam = around(a, size * 1.33 * tall / (size * .8), .5 * tall, (0, 0, .5 * tall), f=size * 1.33, w=size, h=size); ims.append(silhouette(P, T, cam))
    p = os.path.join(WORK, out or f'shadow_{name}.png'); sheet(ims, 4).save(p); print(p)

def big(name, anim=None, fis=(0,), cams=None, lamp=(.25, .45, .45), lit=None, out=None, zoom=2, cols=2, amb=None):
    m = Model(name); ims = []
    for i in fis:
        fr = m.frame(anim, i) if anim else None; V, N, S, mats = m.pose(fr)
        for c in cams:
            s = Screen(bg=(8, 8, 8)); s.add(m, V, N, c, flat_light if lit == 'flat' else (lambda P, Q: light(P, Q, lamp, amb if amb is not None else AMB, power=1.2))); ims.append(s.draw().resize((320 * zoom, 240 * zoom), 0))
    p = os.path.join(WORK, out or f'big_{name}.png'); sheet(ims, cols).save(p); print(p)

def prop(name='lamp', dist=.62, at=(0, 0, -.15), f=320., zoom=2, out=None):
    m = Model(name); ims = []
    for a in (0, 40, 90, 200):
        s = Screen(bg=(30, 27, 36)); V, N, S, _ = m.pose(None); s.add(m, V, N, around(a, dist, at[2] + .12, at, f), np.clip(np.full((len(V), 3), 1.) * np.array([1.6, 1.3, .95]), 0, 1.99) if name == 'lamp' else flat_light); ims.append(s.draw().crop((80, 0, 240, 240)).resize((160 * zoom, 240 * zoom), 0))
    p = os.path.join(WORK, out or f'prop_{name}.png'); sheet(ims, 4).save(p); print(p)

if __name__ == '__main__':
    a = sys.argv[1:]; tall = {'jonas': 1.12}.get(a[1], 1.66)
    if a[0] == 'turn': turn(a[1], a[2] if len(a) > 2 else None, int(a[3]) if len(a) > 3 else 0, tall)
    elif a[0] == 'strip': strip(a[1], a[2], int(a[3]) if len(a) > 3 else 1, tall)
    elif a[0] == 'shadow': shadow(a[1], a[2] if len(a) > 2 else None, int(a[3]) if len(a) > 3 else 0, tall)
    elif a[0] == 'small': small(a[1], a[2] if len(a) > 2 else None, int(a[3]) if len(a) > 3 else 0, tall)
    elif a[0] == 'prop': prop(a[1])
    elif a[0] == 'big':
        c = {'musicbox': Cam((.22, .42, .30), (0, 0, .07)), 'door1': Cam((0, 4.6, 1.3), (0, 0, 1.25)), 'door2': Cam((0, 3.6, 1.2), (0, 0, 1.05))}[a[1]]
        big(a[1], a[2], [int(x) for x in a[3:]] or [0], [c], lamp=(.4, 1.6, 1.4) if a[1] != 'musicbox' else (.25, .45, .45))
