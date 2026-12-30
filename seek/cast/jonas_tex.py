import numpy as np
from scipy import ndimage as nd
from bakekit import *
from layout import J
import jonas_mesh
def lerp_rows(t, rows):
    rows = np.array(rows, float); return [np.interp(t, rows[:, 0], rows[:, i]) for i in range(1, rows.shape[1])]
def bend(a, k=.6): return k * np.sin(a * np.pi / 2) + (1 - k) * a

def jonas(pg):
    B = filled('art/jonas_body.png'); H = filled('art/jonas_head.png', 20, 4, 5)
    vest = lambda c: grade(c, 1.15, 1.30, 1.20, (.98, 1.0, 1.05)); linen = lambda c: grade(c, 1.10, 1.10, .45, (1.0, .985, .95))
    def cloth(c):   # white shirt parts must not go through the dark cloth curve
        l = c @ np.array([.3, .59, .11]); k = np.clip((l - 105) / 50, 0, 1)[..., None]; return vest(c) * (1 - k) + linen(c) * k
    fr = [(203, 396, 484), (226, 358, 524), (250, 364, 520), (290, 366, 516), (380, 363, 517), (425, 355, 526), (445, 353, 530)]; r = np.array(fr, float)
    for ch, back in ((J['vestf'], 0), (J['vestb'], 1)):
        s, t = pg.st(ch); f = bend(2 * s - 1); y = np.interp(t, [0, .10, 1], [205, 228, 447]); xl, xr = np.interp(y, r[:, 0], r[:, 1]), np.interp(y, r[:, 0], r[:, 2])
        if back: xl, xr = 1532 - xr, 1532 - xl
        c = sharpen(cloth(B.at((xl + xr) / 2 + f * (xr - xl) / 2 * .97, y, 3.2)), 1.0, 1.0)
        c *= (1 - .22 * np.abs(2 * s - 1) ** 3)[..., None] * (1 - .30 * np.clip((t - .95) / .05, 0, 1))[..., None]; c *= (1 - .30 * np.clip((.08 - t) / .08, 0, 1))[..., None]
        pg.put(ch, np.clip(c, 0, 255))
    wool = lambda c: grade(c, 1.25, 1.42, 1.10, (1.0, .98, .95))
    for ch, back in ((J['shortf'], 0), (J['shortb'], 1)):
        s, t = pg.st(ch); f = 2 * s - 1; y = np.interp(t, [0, .3, 1], [474, 520, 679]); hw = np.interp(y, [445, 515, 605, 680], [90, 98, 107, 108]); c0 = 438 if not back else 1094
        x = c0 + f * hw * .97; gap = np.clip((y - 585) / 20, 0, 1) * (np.abs(f) < .06); x = np.where(gap > .5, c0 + np.sign(f + 1e-9) * 12, x)
        c = sharpen(wool(B.at(x, y, 3.0)), 1.0, 1.0); c *= (1 - .42 * np.exp(-(f / .07) ** 2) * (t > .25))[..., None] * (1 - .45 * np.clip((.22 - t) / .2, 0, 1))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = J['sleeve']; u, t = pg.st(ch); th = u * 2 * np.pi; lat, front = np.sin(th), np.cos(th) > 0
    cx, cy, hw = lerp_rows(t, [(0, 349, 222, 18), (.22, 333, 278, 25), (.54, 300, 366, 34), (.82, 264, 434, 35), (.90, 250, 456, 26), (1, 240, 478, 23)])
    l = np.sign(lat) * np.abs(bend(np.arcsin(np.abs(lat)) / (np.pi / 2))); x, y = cx - l * hw * .9, cy - l * hw * .42
    c = sharpen(linen(B.at(np.where(front, x, 1532 - x), y, 2.4)), 1.0, 1.0); c *= (1 - .18 * np.clip(-lat, 0, 1))[..., None] * (1 - .28 * np.exp(-((t - .885) / .025) ** 2))[..., None] * (1 - .25 * np.clip((.1 - t) / .1, 0, 1))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = J['collar']; s, t = pg.st(ch); c = np.array([236, 228, 214.]) * (1.0 - .22 * (1 - t) - .06 * np.cos(s * 38))[..., None]; c[0] *= .75; pg.put(ch, np.clip(c, 0, 255))
    ch = J['leg']; u, t = pg.st(ch); th = u * 2 * np.pi; lat, front = np.sin(th), np.cos(th) > 0; z = .385 - t * .325; y = 1003 - 888 * z
    cx = np.interp(y, [661, 695, 785, 875], [385, 385, 374, 374]); hw = np.interp(y, [661, 740, 785, 875, 905], [27, 25, 28, 19, 18]); x = cx - lat * hw * .95
    a = B.at(np.where(front, x, 1532 - x - 6), np.minimum(y, 896), 2.2); c = sharpen(grade(a, 1.10, 1.10, .92), .9, 1.0); c *= (1 - .16 * np.abs(lat))[..., None] * (1 - .30 * np.clip((.12 - t) / .12, 0, 1))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = J['shoe']; s, t = pg.st(ch); n = noise(ch.h, ch.w, 9, 1.0); base = np.array([128, 78, 50.])
    k = 1 + .08 * n + .45 * np.exp(-((s - .82) / .10) ** 2 - ((t - .55) / .13) ** 2) - .25 * np.exp(-((s - .62) / .03) ** 2) * (t < .8); c = base * k[..., None]; c[t > .84] = (50, 36, 28); c[(t > .72) & (t <= .84)] *= .7
    c[(np.abs(s - .48) < .13) & ((np.arange(ch.h)[:, None] % 3) == 0) & (t < .5)] *= 1.5; pg.put(ch, np.clip(c, 0, 255)); pg.put(J['sole'], np.full((4, 14, 3), (44, 34, 30))); pg.put(J['bow'], np.full((4, 14, 3), (170, 40, 40)))
    ch = J['hand']; s, t = pg.st(ch); j, i = np.mgrid[0:ch.h, 0:ch.w]; c = np.array([236, 190, 166.]) * (1 + .03 * noise(ch.h, ch.w, 2, 1))[..., None]
    for q in (2, 4, 9, 11): c[(t > .52) & (i == q)] *= .80
    c[..., 1:] *= (1 - .07 * t)[..., None]; c *= (.80 + .20 * np.clip(t / .15, 0, 1))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = J['ear']; s, t = pg.st(ch); c = sharpen(grade(H.at(984 - s * 86, 366 + t * 126, 4.5), 1.12, 1.08, .95), .9, 1); pg.put(ch, np.clip(c, 0, 255))
    # head
    M = jonas_mesh; m = M.build(); N = m.normals(); ch = J['head']; piv, HS = M.HEAD_PIVOT, M.HEAD_SCALE; SC = 2940
    def head(P, N_):
        P = (P - piv) / HS + piv; x, y, z = P[..., 0], P[..., 1], P[..., 2]; phi = np.degrees(np.arctan2(np.abs(x), y - M.YC))
        yf = 617 - (z - .922) * SC; ys = 605 - (z - .922) * SC
        F = H.at(345 - np.sign(x) * np.minimum(np.abs(x) * SC, 262), np.maximum(yf, 62), 6.0); S = H.at(np.clip(950 + (y + .005) * SC, 688, 1236), np.clip(ys, 62, 700), 6.0)
        Bk = H.at(1612 + np.sign(x) * np.minimum(np.abs(x) * SC, 245), np.clip(ys, 66, 575), 6.0)
        a = np.clip((phi - 50) / 12, 0, 1)[..., None]; b = np.clip((phi - 115) / 14, 0, 1)[..., None]; return (F * (1 - a) + S * a) * (1 - b) + Bk * b
    P, _ = pg.raster(m, N, ['neck', 'head', 'hair'], ch, head); c = pg.get(ch).copy(); P0 = (P - piv) / HS + piv
    c = sharpen(grade(c, 1.10, 1.06, 1.0, (1.0, 1.0, 1.0)), 1.0, 1.0); x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; ph = np.degrees(np.arctan2(x, y - M.YC)); front = np.abs(ph) < 60
    g = lambda px, pz, sx, sz: np.exp(-((np.abs(ph) - px) / sx) ** 2 - ((z - pz) / sz) ** 2) * front
    k = 1 - .30 * g(20, 1.0030, 4.5, .0050) - .10 * g(20, 1.0085, 9, .0025) + .10 * g(20, .992, 9, .005); c *= k[..., None]
    lip = np.exp(-(ph / 11) ** 2 - ((z - .9535) / .0045) ** 2) * front; c = c * (1 - .4 * lip[..., None]) + np.array([206, 122, 112.]) * .4 * lip[..., None]
    c *= (1 - .18 * np.exp(-(ph / 10) ** 2 - ((z - .9535) / .002) ** 2) * front)[..., None]; pg.put(ch, np.clip(c, 0, 255))
