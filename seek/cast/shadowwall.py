"""outlines thrown on a wall by the lamp: 110 triangle body, fine body, full mesh; also drawn with lamp-facing triangles only"""
import numpy as np, preview as pv
from PIL import Image, ImageDraw
def mask(P, T, eye, cull):
    t = (-2.2 - eye[0]) / (P[:, 0] - eye[0]); W = eye + (P - eye) * t[:, None]; s = np.stack([(W[:, 1] + 3) * 110, (3.6 - W[:, 2]) * 110], 1); im = Image.new('1', (760, 440)); d = ImageDraw.Draw(im)
    for a, b, c in T:
        if cull and np.dot(np.cross(P[b] - P[a], P[c] - P[a]), eye - P[a]) <= 0: continue
        d.polygon([tuple(s[a]), tuple(s[b]), tuple(s[c])], fill=1)
    return np.array(im)
ims = []
for n, a, f in (('vera', 'walk', 0), ('vera', 'walk', 5), ('vera', 'look_hand', 40), ('vera', 'kneel_hold', 0), ('jonas', 'walk_hold', 4), ('jonas', 'still', 0)):
    m = pv.Model(n); V, N, S, (R, Pm) = m.pose(m.frame(a, f)); eye = np.array([1.5, .6, 1.15]); F = np.einsum('nij,nj->ni', R[m.FB], m.FV - m.heads[m.FB]) + Pm[m.FB]; A = mask(V, m.T, eye, False); r = [n, a]
    for P, T in ((S, m.ST), (F, m.FT)):
        x = mask(P, T, eye, False); y = mask(P, T, eye, True); r += ['lost with lamp-facing only %.1f%%' % (100 * (x & ~y).sum() / x.sum()), 'differs from full %.1f%%' % (100 * (x ^ A).sum() / A.sum())]; ims.append(~x)
    ims.append(~A); print(*r, sep='; ')
pv.sheet([Image.fromarray((i * 200 + 20).astype(np.uint8)).convert('RGB').crop((150, 60, 600, 440)) for i in ims], 6).save('work/wall_shadows.png')
