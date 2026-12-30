#!/usr/bin/env python3
# The paint behind the nursery window (scene RUN2): the marble field, its palette, and the same integer sums the console does, so that the baked light and the live window agree.
# pour.py            writes cd/POUR.DAT (128 x 128 field, 256 colors) and a preview, out/pour.png
import os, sys, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N = 128; PERIOD = 960      # 60ths of a second until everything is back where it was
def field(seed=5):
    'tileable 0..255: soft noise, bent twice by other soft noise, spread evenly over all values'
    rng = np.random.default_rng(seed); fx = np.fft.fftfreq(N) * N; q = np.hypot(*np.meshgrid(fx, fx))
    def soft(lo, hi): g = np.fft.fft2(rng.normal(size=(N, N))); a = np.fft.ifft2(g * np.exp(-(q / hi) ** 2) * (q >= lo)).real; return a / a.std()
    def at(a, x, y): x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - x0, y - y0; g = lambda i, j: a[(y0 + j) % N, (x0 + i) % N]; return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
    Y, X = np.mgrid[0:N, 0:N].astype(float); a, b, c, d, h = (soft(1, k) for k in (1.7, 1.7, 2.4, 2.4, 1.9)); x1, y1 = X + 11 * a, Y + 11 * b; x2, y2 = x1 + 4 * at(c, x1, y1), y1 + 4 * at(d, x1, y1); f = at(h, x2, y2)
    r = np.empty(N * N); r[np.argsort(f.ravel())] = np.arange(N * N); r = r.reshape(N, N) / (N * N); return np.clip(255 * (.65 * r + .35 * (f - f.min()) / np.ptp(f)), 0, 255).astype(np.uint8)
STOPS = [(0, 3, 0, 1), (50, 8, 0, 2), (72, 46, 1, 3), (96, 122, 5, 5), (112, 205, 18, 9), (121, 250, 60, 22), (126, 255, 168, 104), (131, 250, 60, 22), (137, 90, 4, 4), (145, 10, 0, 2), (170, 3, 0, 1), (186, 34, 1, 3), (202, 150, 7, 7), (216, 224, 26, 12), (229, 140, 7, 7), (242, 36, 1, 3), (256, 3, 0, 1)]
def palette(): s = np.array(STOPS, float); i = np.arange(256); return np.stack([np.interp(i, s[:, 0], s[:, k]) for k in (1, 2, 3)], 1)
def frame(H, t, w, h):
    't in 60ths of a second. Two looks into the same field: the first bends the second, and both drift, so that drops grow, touch, melt together and tear off'
    t = t % PERIOD; s = t * N * 2 // PERIOD; y, x = np.mgrid[0:h, 0:w]; a = H[(y + s) & 127, (x + (s >> 1)) & 127].astype(int); b = H[(y + (a >> 2) + s // 2) & 127, (x + (a >> 3) - (s >> 1)) & 127].astype(int); return (b + (a >> 1) + t * 256 // PERIOD) & 255
if __name__ == '__main__':
    H = field(); P = palette(); c = [0x8000 | int(r) >> 3 | (int(g) >> 3) << 5 | (int(b) >> 3) << 10 for r, g, b in P]; open(ROOT + '/cd/POUR.DAT', 'wb').write(H.tobytes() + np.array(c, '<u2').tobytes()); from PIL import Image
    ps = P // 8 * 8.2; rows = [np.concatenate([np.pad(ps[frame(H, t, 100, 100)], ((3, 3), (3, 3), (0, 0))) for t in range(r, r + 180, 30)], 1) for r in (0, 300, 600)]; Image.fromarray(np.clip(np.concatenate(rows), 0, 255).astype(np.uint8)).resize((1908, 954), 0).save(ROOT + '/out/pour.png')
