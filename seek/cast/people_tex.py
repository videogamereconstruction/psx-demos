"""paints people.png: Vera, Jonas, lamp"""
import numpy as np
from scipy import ndimage as nd
from bakekit import *
from layout import V, J, L
import vera_mesh

def lerp_rows(t, rows):
    rows = np.array(rows, float); return [np.interp(t, rows[:, 0], rows[:, i]) for i in range(1, rows.shape[1])]
def bend(a, k=.6): return k * np.sin(a * np.pi / 2) + (1 - k) * a   # -1..1 round the body -> across the picture

def vera(pg):
    B = filled('art/vera_body.png'); H = filled('art/vera_head.png', 24, 4, 5)
    # ---- coat. Take the hanging scarf out of the front view: mirror the clean side over it
    a = B.a; xs = np.arange(446, 516); ys = slice(182, 512)
    clean = a.copy(); clean[ys, 446:516] = a[ys][:, 868 - xs]
    red = (a[..., 0] > a[..., 1] * 1.35) & (a[..., 0] > 48); zone = np.zeros(red.shape, bool); zone[100:212, 340:530] = True; zone[100:172, 1000:1200] = True
    bad = nd.binary_dilation(red & zone, iterations=5); i = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); f = clean[i[0], i[1]]; f = nd.gaussian_filter(f, (6, 6, 0)); clean[bad] = f[bad]
    B.a = clean; B.c = {}
    G = lambda c: grade(c, 1.22, 1.30, 1.40, (.84, 1.02, 1.04))
    fr = [(165, 372, 500), (180, 345, 526), (200, 342, 528), (245, 351, 518), (290, 356, 508), (335, 369, 498), (347, 369, 498), (380, 356, 512), (425, 338, 529), (470, 327, 539), (515, 317, 548), (560, 308, 558), (605, 299, 567), (650, 290, 575), (695, 283, 582), (740, 275, 589), (775, 270, 594)]
    for ch, back in ((V['coatf'], 0), (V['coatb'], 1)):
        s, t = pg.st(ch); z = np.interp(t, [0, 36 / 93, 1], [1.40, 1.10, .365]); f = bend(2 * s - 1)
        y = np.where(z > 1.10, np.interp(z, [1.10, 1.40], [345, 170]), np.interp(z, [.365, 1.10], [778, 345])) + np.where(z < .8, 12 * (1 - f ** 2) * (.8 - z) / .435, 0)
        r = np.array(fr, float); xl, xr = np.interp(y, r[:, 0], r[:, 1]), np.interp(y, r[:, 0], r[:, 2])
        if back: xl, xr = 1533 - xr, 1533 - xl
        c = sharpen(G(B.at((xl + xr) / 2 + f * (xr - xl) / 2 * .975, y, 2.6)), .9, 1.1)
        # folds of the skirt, painted a little deeper than the drawing; shade under scarf, belt and arms
        fold = sum(np.cos((2 * s - 1) * w + p) * k for w, p, k in ((9, .4, .5), (17, 1.9, .3), (26, .8, .2))); below = np.clip((1.02 - z) / .5, 0, 1)
        c *= (1 + .20 * fold * below)[..., None]
        c *= (1 - .38 * np.clip((z - 1.335) / .05, 0, 1))[..., None] * (1 - .25 * np.exp(-((z - 1.075) / .018) ** 2))[..., None]
        c *= (1 - .18 * np.abs(2 * s - 1) ** 3 * (z > 1.1))[..., None] * (1 + .10 * np.clip((.42 - z) / .06, 0, 1))[..., None]
        if not back:
            i0 = int(.52 * 43)
            for j in range(ch.h):
                zz = z[j, 0]
                if zz < 1.08: c[j, i0 + 1] *= .62; c[j, i0] *= 1.12
        pg.put(ch, np.clip(c, 0, 255))
    # ---- sleeve, one for both arms
    ch = V['sleeve']; u, t = pg.st(ch); th = u * 2 * np.pi; lat, front = np.sin(th), np.cos(th) > 0
    cx, cy, hw = lerp_rows(t, [(0, 342, 186, 20), (.12, 331, 226, 28), (.5, 284, 342, 30), (.80, 250, 413, 32), (.82, 248, 419, 34), (1, 234, 455, 33)])
    l = np.sign(lat) * np.abs(bend(np.arcsin(np.abs(lat)) / (np.pi / 2))); x, y = cx - l * hw * .898, cy - l * hw * .44
    c = G(B.at(np.where(front, x, 1533 - x), y, 2.6)); c = sharpen(c, .9, 1.1)
    c *= (1 - .22 * np.clip(-lat, 0, 1))[..., None]; c *= (1 - .35 * np.exp(-((t - .795) / .02) ** 2))[..., None]; c *= (1 + .16 * np.exp(-((t - .85) / .03) ** 2))[..., None]
    c *= (1 + .10 * np.cos(t * 60 + 3 * np.sin(th)) * np.exp(-((t - .5) / .13) ** 2))[..., None]
    pg.put(ch, np.clip(c, 0, 255)); pg.put(V['cuff'], np.full((6, 8, 3), (22, 24, 20)))
    # ---- scarf
    ch = V['scarf']; u, t = pg.st(ch); th = u * 2 * np.pi + .2; lat, front = np.sin(th), np.cos(th) > 0
    B2 = Pic('art/vera_body.png'); q = B2.a; rd = nd.binary_erosion((q[..., 0] > q[..., 1] * 1.55) & (q[..., 0] > 45) & (q[..., 0] < 165), iterations=2)
    rz = np.zeros(rd.shape, bool); rz[118:200, 372:500] = True; rz[118:168, 1038:1170] = True; rz[190:512, 448:512] = True; rd &= rz; i = nd.distance_transform_edt(~rd, return_distances=False, return_indices=True); B2.a = q[i[0], i[1]]; R = lambda c: grade(c, 1.12, 1.12, 1.02, (.98, .98, 1.06))
    x = np.where(front, 435 - lat * 50, 1104 + lat * 52); y = np.where(front, 130 + t * 58 - 4 * lat ** 2, 126 + t * 32)
    c = sharpen(R(B2.at(x, y, 1.8)), 1.1, 1.0); c *= (.78 + .40 * np.sin(np.clip(t * 1.15, 0, 1) * np.pi))[..., None]
    pg.put(ch, np.clip(c, 0, 255))
    ch = V['scend']; s, t = pg.st(ch); c = sharpen(R(B2.at(457 + s * 47, 196 + t * 304, 1.8)), 1.0, 1.0); c *= (1.08 - .5 * np.abs(s - .5) ** 1.5 * 2)[..., None]
    j, i = np.mgrid[0:ch.h, 0:ch.w]; clr = (j >= ch.h - 6) & (i % 3 == 2); c[(j == ch.h - 7)] *= .75
    pg.put(ch, np.clip(c, 0, 255), clr)
    # ---- skirt
    ch = V['skirt']; s, t = pg.st(ch); y = np.interp(t, [0, .6, 1], [800, 803, 846]); c = sharpen(grade(B2.at(300 + s * 134, y, 2.2), 1.10, 1.40, .5, (.92, 1.0, 1.08)), .8, 1); c *= (1 - .45 * np.clip((.75 - t) / .3, 0, 1))[..., None]
    pg.put(ch, np.clip(c, 0, 255))
    # ---- stockings and boot shafts
    LT = lambda c: grade(c, 1.20, 1.30, .65, (.98, .99, .97))
    ch = V['stock']; u, t = pg.st(ch); th = u * 2 * np.pi; lat, front = np.sin(th), np.cos(th) > 0; y = np.interp(t, [0, .5, 1], [835, 890, 948])
    c = sharpen(LT(B2.at(np.where(front, 365 - lat * 18, 1164 + lat * 18), y, 1.6)), .9, 1); c[(t < .5)] *= .8; c *= (1 - .2 * np.abs(lat))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = V['boot']; s, t = pg.st(ch); n = noise(ch.h, ch.w, 3, 1.2); base = np.array([112, 72, 50.])
    k = 1 + .10 * n + .35 * np.exp(-((s - .82) / .10) ** 2 - ((t - .60) / .10) ** 2) - .25 * np.exp(-((s - .62) / .02) ** 2) * (t < .8) + .10 * np.cos(s * 40 + t * 8) * np.exp(-((s - .52) / .10) ** 2)
    c = base * k[..., None]; c[(t > .86)] = np.array([48, 36, 30.]); c[(t > .80) & (t <= .86)] *= .68; c *= (1.05 - .25 * t)[..., None]
    lace = (np.abs(s - .5) < .16) & (((np.arange(ch.h)[:, None] % 3) == 0)) & (t < .55); c[lace] = c[lace] * 1.5; pg.put(ch, np.clip(c, 0, 255))
    pg.put(V['sole'], np.full((6, 18, 3), (44, 34, 30)))
    # ---- hands: thumb side, back of the hand, little finger side, palm
    sk = np.array([226, 178, 150.])
    for ch, col, bare in ((V['handl'], sk, 1), (V['handr'], np.array([122, 76, 50.]), 0)):
        s, t = pg.st(ch); n = noise(ch.h, ch.w, 5 + bare, 1.0); k = 1 + .04 * n + .06 * np.cos((s - .25) * 2 * np.pi)
        c = col * k[..., None]; j, i = np.mgrid[0:ch.h, 0:ch.w]; fing = t > (.50 if bare else .60)
        for q in ((2, 4, 6) if bare else (2, 4, 6)): c[fing & (i == q)] *= (.80 if bare else .72)
        for q in (9, 11): c[fing & (i == q)] *= .84
        kn = np.exp(-((t - .5) / .05) ** 2) * (i < 7); c *= (1 + (.10 if bare else .22) * kn)[..., None]
        if bare:
            c[..., 1:] *= (1 - .06 * np.clip((t - .5) * 2, 0, 1))[..., None]; c[(t > .93) & (i < 7) & (i % 2 == 1)] *= 1.10; c[(i >= 8)] *= (1.0, .95, .93); c *= (.80 + .20 * np.clip(t / .15, 0, 1))[..., None]
        else:
            c[(t < .10)] *= .7; c[(t > .16) & (t < .22)] *= .8; c[(np.abs(s - .25) < .16) & (t < .55) & (i % 2 == 0)] *= .88
        pg.put(ch, np.clip(c, 0, 255))
    # ---- head, from three drawings
    m = vera_mesh.build(); N = m.normals(); ch = V['head']; HS = vera_mesh.HEAD_SCALE; piv = vera_mesh.HEAD_PIVOT
    def head(P, N_):
        P = (P - piv) / HS + piv; x, y, z = P[..., 0], P[..., 1], P[..., 2]; phi = np.degrees(np.arctan2(np.abs(x), y - .005))
        yf = 583 - (z - 1.438) * 2491; ys = 578 - (z - 1.438) * 2491
        F = H.at(340 - np.sign(x) * np.minimum(np.abs(x) * 2491, 222), np.maximum(yf, 58), 5.0); S = H.at(np.clip(915 + (y + .010) * 2491, 690, 1222), np.clip(ys, 60, 700), 5.0)
        top = np.sqrt(np.clip((yf - 28) / 150, .02, 1)); Bk = H.at(1557 + np.sign(x) * np.minimum(np.abs(x) * 2491, 205 * top), np.clip(ys - 5, 60, 700), 5.0)
        a = np.clip((phi - 50) / 12, 0, 1)[..., None]; b = np.clip((phi - 118) / 14, 0, 1)[..., None]; c = (F * (1 - a) + S * a) * (1 - b) + Bk * b
        return c
    P, Nn = pg.raster(m, N, ['neck', 'head', 'hair'], ch, head); c = pg.get(ch).copy(); P0 = (P - piv) / HS + piv
    lum = c @ np.array([.3, .59, .11]); skin = np.clip((lum - 78) / 40, 0, 1)[..., None]; skin = nd.gaussian_filter(skin, (.5, .5, 0))
    cs = grade(c, 1.20, 1.12, .92, (1.02, .99, .99)); ch_ = grade(c, 1.22, 1.16, 1.10, (1.03, .98, .93)); c = ch_ * (1 - skin) + cs * skin; c = sharpen(c, .9, 1.0)
    x, y, z = P0[..., 0], P0[..., 1], P0[..., 2]; ph = np.degrees(np.arctan2(x, y - .005)); front = np.abs(ph) < 60
    g = lambda px, pz, sx, sz: np.exp(-((np.abs(ph) - px) / sx) ** 2 - ((z - pz) / sz) ** 2) * front
    # features painted broad so they survive at 15 dots a face
    k = 1 - .16 * g(22, 1.548, 9, .006) - .40 * g(24, 1.5405, 6.0, .0040) - .10 * g(22, 1.563, 11, .0042) - .10 * g(7, 1.4965, 7, .004) - .08 * g(38, 1.505, 10, .012) + .10 * g(24, 1.527, 9, .005) + .16 * g(17, 1.4665, 6, .0040) + .14 * g(7, 1.556, 5, .005)
    c *= k[..., None]; lip = np.exp(-(ph / 12) ** 2 - ((z - 1.474) / .0050) ** 2) * front; c = c * (1 - .5 * lip[..., None]) + np.array([188, 104, 96.]) * .5 * lip[..., None]
    c *= (1 - .14 * np.exp(-(ph / 9) ** 2 - ((z - 1.4740 - .0014 * (ph / 10) ** 2) / .0022) ** 2) * front)[..., None]
    c *= (1 - .30 * np.clip((1.452 - z) / .012, 0, 1) * front)[..., None]
    pg.put(ch, np.clip(c, 0, 255))
    ch = V['neck']; s, t = pg.st(ch); c = np.array([196, 150, 126.]) * (1 - .30 * t - .18 * np.sin(s * np.pi) ** 2)[..., None]; pg.put(ch, c)
    # ---- bun and loose strands
    ch = V['bun']; s, t = pg.st(ch); dx, dy = (2 * s - 1), (2 * t - 1); r = np.hypot(dx, dy) + 1e-6; q = np.sin(np.minimum(r, 1.0) * np.pi / 2)
    c = sharpen(grade(H.at(1588 + dx / r * q * 100, 466 + dy / r * q * 105, 5), 1.22, 1.16, 1.10, (1.03, .98, .93)), 1.2, 1); c *= (1.05 - .45 * np.clip(r - .55, 0, 1))[..., None]; pg.put(ch, np.clip(c, 0, 255))
    ch = V['wisp']; s, t = pg.st(ch); c = np.array([74, 56, 46.]) * (1 + .22 * np.sin(s * 25 + 5 * t))[..., None]; w = np.zeros(s.shape, bool)
    for x0, dx_, le in ((.25, .1, .95), (.5, -.1, .8), (.72, .06, 1.), (.9, -.12, .6)): w |= (np.abs(s - x0 - dx_ * t - .05 * np.sin(t * 6 + x0 * 9)) < .085 * (1 - .5 * t)) & (t < le)
    w |= t < .16; pg.put(ch, np.clip(c, 0, 255), ~w)

if __name__ == '__main__':
    import os
    pg = Page(128, 256); vera(pg)
    try:
        import jonas_tex; jonas_tex.jonas(pg)
    except ImportError: pass
    try:
        import lamp; lamp.paint(pg)
    except ImportError: pass
    pg.clear |= ~pg.m
    w = np.ones(pg.clear.shape)
    for h in (V['head'], J['head']): w[h.y:h.y + h.h, h.x:h.x + h.w] = 2.5
    idx, pal = quantize(np.clip(pg.c, 8, 255), pg.clear, weights=w); save_indexed('out/people.png', idx, pal)
    Image.open('out/people.png').convert('RGB').resize((128 * 6, 256 * 6), 0).save('work/people_big.png'); print('people.png', len(np.unique(idx)), 'colors used')
