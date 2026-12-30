"""oil lamp: brass bowl, glass chimney, cap, two side wires and a ring handle. Origin where the hand holds the ring."""
import numpy as np
from meshkit import *
from layout import L as C
from bakekit import noise, sharpen
FLAME = (0, 0, -.165)
def build():
    m = Mesh(); n = 6
    def tube(rows, ch, part, double=False, n=n):
        m.part_now = part; z0, z1 = rows[0][0], rows[-1][0]
        return m.grid([ring(z, r, r, r, n) for z, r in rows], 0, [[ch(i / n, (z0 - z) / (z0 - z1)) for i in range(n + 1)] for z, r in rows], double=double)
    I = tube([(-.232, .022), (-.250, .046), (-.285, .052), (-.300, .044)], C['body'], 'body')            # oil bowl
    m.cap(I[-1], [C['cap'](.5, .9)] * n, (0, 0, -1))
    tube([(-.084, .020), (-.150, .034), (-.236, .024)], C['glass'], 'glass')                               # chimney
    I = tube([(-.056, .012), (-.088, .034)], C['cap'], 'cap', n=6)
    m.part_now = 'wire'
    for s in (1, -1):                                                                                      # side wires
        P = [(s * .012, -.058), (s * .058, -.110), (s * .060, -.215), (s * .046, -.258)]
        P = [[(x, -.0035, z), (x + s * .006, .0035, z)] for x, z in P]
        m.grid(P, 0, [[C['brass'](.1 + .2 * i, .2 + .2 * r) for i in range(2)] for r in range(4)], wrap=False, double=True, center=(0, 0, -.16))
    k = 6                                                                                                  # ring
    R = [[(.0265 * np.sin(a), y, -.030 + .0265 * np.cos(a)) for y, q in ((-.0035, 1), (.0035, 1))] for a in np.arange(k + 1) / k * 2 * np.pi]
    for r in R: r[1] = (r[1][0] * 1.22, r[1][1], -.030 + (r[1][2] + .030) * 1.22)
    m.grid(R, 0, [[C['brass'](.6 + .2 * i, r / k) for i in range(2)] for r in range(k + 1)], wrap=False, double=True, center=(0, 0, -.030))
    return m
def paint(pg):
    def cyl(ch, col, hi=.8, lo=.35, seed=1, w=.10):
        s, t = pg.st(ch); d = lambda c: np.minimum(np.abs(s - c), 1 - np.abs(s - c)); k = lo + .45 * np.cos((s - .3) * 2 * np.pi) ** 2 + hi * np.exp(-(d(.28) / w) ** 2) + hi * .6 * np.exp(-(d(.75) / w) ** 2) + .05 * noise(ch.h, ch.w, seed, 1)
        return np.array(col, float) * k[..., None], s, t
    c, s, t = cyl(C['body'], (190, 134, 58)); c *= (1.15 - .5 * t)[..., None]; c[(t > .28) & (t < .33)] *= .55; c[(t > .74) & (t < .78)] *= .55; c += np.array([60, 48, 24]) * (np.exp(-((t - .45) / .06) ** 2))[..., None]; pg.put(C['body'], np.clip(c, 0, 255))
    ch = C['glass']; s, t = pg.st(ch); z = np.exp(-((t - .72) / .30) ** 2); c = np.array([255, 206, 120.]) * (.42 + .75 * z)[..., None] + np.array([0, 30, 60]) * z[..., None]
    c *= (.92 + .16 * np.cos(s * 14 * np.pi))[..., None]; c = np.where((t < .22)[..., None], c * (.45 + 2.2 * t[..., None]), c); st = np.exp(-((((s * 3.5) % 1) - .5) / .10) ** 2) * (t < .8); c += 70 * st[..., None]; pg.put(ch, np.clip(c, 0, 255))
    c, s, t = cyl(C['brass'], (182, 128, 56), seed=4); c[((t * 12) % 1) < .18] *= .7; pg.put(C['brass'], np.clip(c, 0, 255))
    c, s, t = cyl(C['cap'], (150, 104, 48), seed=6, w=.14); c *= (1.1 - .3 * t)[..., None]; c[(t > .8)] *= .6; pg.put(C['cap'], np.clip(c, 0, 255))
if __name__ == '__main__':
    m = build(); print(len(m.t), 'triangles')
    export('out/lamp.json', m, [('lamp', -1, (0, 0, 0))], {}, extra=dict(flame=list(FLAME)), shadow=dict(verts=[[*map(float, p), 0] for p in m.v], tris=[list(t) for t in m.t]))
