import numpy as np
from PIL import Image
from scipy import ndimage as nd

def load(path): return np.array(Image.open(path).convert('RGB')).astype(np.float32)
class Pic:
    """picture with bilinear lookups in blurred copies"""
    def __init__(s, path): s.a = load(path); s.c = {}
    def blur(s, k):
        k = round(float(k), 1)
        if k not in s.c: s.c[k] = nd.gaussian_filter(s.a, (k, k, 0)) if k > 0 else s.a
        return s.c[k]
    def at(s, x, y, k=2.5):
        a = s.blur(k); x, y = np.asarray(x, float), np.asarray(y, float)
        return np.stack([nd.map_coordinates(a[..., i], [y, x], order=1, mode='nearest') for i in range(3)], -1)

class Page:
    def __init__(s, w, h): s.w, s.h = w, h; s.c = np.zeros((h, w, 3), np.float32); s.m = np.zeros((h, w), bool); s.clear = np.zeros((h, w), bool)
    def st(s, ch):
        """s,t of the texel middles of a chart (0..1 as the corners use them)"""
        j, i = np.mgrid[0:ch.h, 0:ch.w]; return np.clip((i + .5) / (ch.w - 1), 0, 1), np.clip((j + .5) / (ch.h - 1), 0, 1)
    def put(s, ch, col, clear=None):
        sl = (slice(ch.y, ch.y + ch.h), slice(ch.x, ch.x + ch.w)); s.c[sl] = col; s.m[sl] = True
        if clear is not None: s.clear[sl] = clear
    def get(s, ch): return s.c[ch.y:ch.y + ch.h, ch.x:ch.x + ch.w]
    def raster(s, mesh, normals, parts, ch, fn, order=None):
        """for every texel of the chart covered by triangles of the given parts, call fn(positions, normals) -> colors"""
        W = np.zeros((ch.h, ch.w)); Pp = np.zeros((ch.h, ch.w, 3)); Np = np.zeros((ch.h, ch.w, 3)); V = np.array(mesh.v)
        idx = [k for part in parts for k in range(len(mesh.t)) if mesh.part[k] == part]
        for grow in (.8, .02):          # first a slightly grown pass so borders are filled
            for k in idx:
                uv = np.array(mesh.uv[k]) - (ch.x, ch.y); t = mesh.t[k]
                a = (uv[1, 0] - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (uv[1, 1] - uv[0, 1])
                if abs(a) < 1e-6: continue
                l, r = int(max(0, uv[:, 0].min() - 1)), int(min(ch.w - 1, uv[:, 0].max() + 1)); t0, b = int(max(0, uv[:, 1].min() - 1)), int(min(ch.h - 1, uv[:, 1].max() + 1))
                if l > r or t0 > b: continue
                Y, X = np.mgrid[t0:b + 1, l:r + 1] + .5
                w1 = ((X - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (Y - uv[0, 1])) / a
                w2 = ((uv[1, 0] - uv[0, 0]) * (Y - uv[0, 1]) - (X - uv[0, 0]) * (uv[1, 1] - uv[0, 1])) / a; w0 = 1 - w1 - w2
                e = grow / max(1, np.sqrt(abs(a))); m = (w0 > -e) & (w1 > -e) & (w2 > -e)
                if not m.any(): continue
                B = np.stack([w0, w1, w2], -1)[m]; yy, xx = np.nonzero(m); yy += t0; xx += l
                Pp[yy, xx] = B @ V[list(t)]; Np[yy, xx] = B @ normals[list(t)]; W[yy, xx] = 1
        ok = W > 0
        i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)
        Pp, Np = Pp[i[0], i[1]], Np[i[0], i[1]]; n = np.linalg.norm(Np, axis=-1, keepdims=True); Np = Np / np.maximum(n, 1e-6)
        s.put(ch, fn(Pp, Np)); return Pp, Np

def grade(c, gain=1.0, gamma=1.0, sat=1.0, tint=(1, 1, 1)):
    c = 255 * np.clip(np.asarray(c, float) / 255, 0, 1) ** (1 / gamma) * gain; g = c @ np.array([.3, .59, .11])
    return np.clip((g[..., None] + (c - g[..., None]) * sat) * np.array(tint), 0, 255)
def sharpen(c, k=.6, s=1.0): return np.clip(c + k * (c - nd.gaussian_filter(c, (s, s, 0), mode='nearest')), 0, 255)
def noise(h, w, seed, s=0):
    n = np.random.default_rng(seed).normal(size=(h, w)); n = nd.gaussian_filter(n, s) if s else n; return n / n.std()

def quantize(pages_rgb, clear, n=255, seed=1, weights=None, it=24):
    """one palette for the page; entry 0 stays free for 'transparent'. K-means in a perceptual-ish space."""
    p = pages_rgb.reshape(-1, 3).astype(float); m = ~clear.reshape(-1); X = np.clip(p[m], 8, 255)
    f = lambda c: np.sqrt(c / 255) * np.array([1.0, 1.25, .75]); Y = f(X); w = np.ones(len(Y)) if weights is None else weights.reshape(-1)[m]
    rng = np.random.default_rng(seed); C = [Y[rng.integers(len(Y))]]; d = ((Y - C[0]) ** 2).sum(1)
    for _ in range(n - 1):
        q = d * w; C.append(Y[rng.choice(len(Y), p=q / q.sum())] if q.sum() > 0 else Y[rng.integers(len(Y))]); d = np.minimum(d, ((Y - C[-1]) ** 2).sum(1))
    C = np.array(C)
    for _ in range(it):
        l = ((Y[:, None] - C[None]) ** 2).sum(2).argmin(1)
        for k in range(n):
            s = l == k
            if s.any(): C[k] = (Y[s] * w[s, None]).sum(0) / w[s].sum()
    pal = np.clip(np.round((C / np.array([1.0, 1.25, .75])) ** 2 * 255), 8, 255).astype(np.uint8)
    pal = np.clip((np.round(pal / 255 * 31) * 255 / 31).round(), 8, 255).astype(np.uint8)   # the console has 5 bits a channel
    o = np.argsort(pal.astype(int) @ [3, 6, 1]); pal = pal[o]; inv = np.empty(n, int); inv[o] = np.arange(n)
    l = ((Y[:, None] - f(pal.astype(float))[None]) ** 2).sum(2).argmin(1)
    out = np.zeros(len(p), np.uint8); out[m] = l + 1
    return out.reshape(clear.shape), np.vstack([[0, 0, 0], pal]).astype(np.uint8)

def save_indexed(path, idx, pal):
    im = Image.fromarray(idx, 'P'); im.putpalette(pal.reshape(-1).tolist() + [0] * (768 - pal.size)); im.save(path)

def filled(path, thr=20, erode=3, opening=3):
    """picture whose background is replaced by the nearest dot of the figure, so edges never pick up background"""
    P = Pic(path); a = P.a; bg = np.median(a[:, :30].reshape(-1, 3), 0); m = np.abs(a - bg).max(2) > thr
    m = nd.binary_fill_holes(nd.binary_closing(m, iterations=2)); m = nd.binary_opening(m, iterations=opening)
    l, n = nd.label(m); sz = nd.sum(m, l, range(1, n + 1)); m = np.isin(l, 1 + np.nonzero(sz > 3000)[0]); m = nd.binary_erosion(m, iterations=erode)
    i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); f = a[i[0], i[1]]; s = nd.gaussian_filter(f, (4, 4, 0)); f[~m] = s[~m]
    P.a = f; P.mask = m; return P
