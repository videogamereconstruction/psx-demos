#!/usr/bin/env python3
# The darkness that comes after her. For each red room a picture of 160 x 120 numbers: how far the dark has to come before it swallows this place. The console only moves a palette over it.
# bake/ROOM/depth.npz -> cd/DARK.DAT (H4R, H1R, C1R, 19200 bytes each). src/film.c knows the same distances (DARK_FROM, DARK_TO)
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pack import ROOT, curve, GL, GM
from PIL import Image
ROOMS = dict(H4R=(1, 2.0, 8.4), H1R=(0, -.4, 11.4), C1R=(0, -1., 11.5))      # along which axis it comes (0 x, 1 y), from where, to where (meters)
def places(n):
    s = json.load(open(f'{ROOT}/bake/{n}/shot.json')); c = s['cam']; z = np.load(f'{ROOT}/bake/{n}/depth.npz')['z'].astype(float); z = np.where(z < .3, 30, np.minimum(z, 30))[0::2, 0::2]; H, W = z.shape
    x, y = np.meshgrid((np.arange(W) * 2 + .5 - 160) / c['focal'], (np.arange(H) * 2 + .5 - 120) / c['focal']); r, u, b, e = (np.array(c[k]) for k in ('right', 'up', 'back', 'eye')); D = x[..., None] * r - y[..., None] * u - b
    for k, side, sign in ((0, 0., -1), (1, 9.4, 1)):      # what one sees through a window belongs to the window
        with np.errstate(divide='ignore', invalid='ignore'): t = np.where(D[..., k] * sign > 1e-6, (side - e[k]) / D[..., k], 1e9)
        z = np.minimum(z, np.where(t > 0, t, 1e9))
    return e + z[..., None] * D
def around(a, n, f): q = np.pad(a, n, 'edge'); w = np.lib.stride_tricks.sliding_window_view(q, (2 * n + 1, 2 * n + 1)); return f(w, (-1, -2))
def calm(q): m = around(around(q, 6, np.min), 6, np.max); return around(np.minimum(q, m + .1), 1, np.mean)      # thin things in the air (chandelier, twigs) go dark with what is behind them
def field(P, axis, seed=5):     # soft noise in the room itself, long in the direction in which the dark runs: fingers
    g = np.random.default_rng(seed); out = np.zeros(P.shape[:2]); Q = P * np.where(np.arange(3) == axis, .42, 1.0)
    for f, a in ((1.1, 1.), (2.3, .6), (4.9, .33), (9.7, .16)):
        t = 0
        for _ in range(7): d = g.normal(size=3); d /= np.linalg.norm(d); t = t + np.sin((Q @ d) * f * 2 + g.random() * 6.283 + .8 * np.sin((Q @ d[::-1]) * f * 1.3 + g.random() * 6))
        out += a * t / 2.6
    return out / 1.4
if __name__ == '__main__':
    body = b''; show = []
    for n, (ax, a, b) in ROOMS.items():
        P = places(n); s = P[..., ax] + (np.clip((P[..., 0] - 6.6) / 1.2, 0, 1) * np.clip(P[..., 1] - 5, 0, 3) * .7 if n == 'H1R' else 0);        # in the hall it follows her up the stairs: they lie to the right and lead away from us
        f = field(P, ax); z = P[..., 2]; edge = np.exp(-(z / .35) ** 2) + np.clip((z - 1.7) / 1.4, 0, 1); q = s - .55 * edge + .42 * np.clip(f, -1.6, 1.6); q = calm(q)
        i = np.clip((q - a) / (b - a) * 240 + 8, 1, 250).round().astype(np.uint8); body += i.tobytes(); print(n, i.shape, i.min(), i.max())
        g = curve(np.load(f'{ROOT}/bake/{n}/moon.npy'), GM) + curve(np.load(f'{ROOT}/bake/{n}/n002.npy'), GL)
        for k in (.32, .5, .7): d = np.clip((k * 250 - i.astype(float)) / 22, 0, 1).repeat(2, 0).repeat(2, 1)[..., None]; show.append(np.clip(g - d, 0, 1))
    assert len(body) == 3 * 19200; open(ROOT + '/cd/DARK.DAT', 'wb').write(body); im = np.concatenate([np.concatenate(show[k:k + 3], 1) for k in range(0, 9, 3)]); Image.fromarray((im * 255).astype(np.uint8)).save(ROOT + '/out/z.png')
