"""does every file keep to the agreed format?"""
import json, numpy as np
from PIL import Image
from collections import Counter
lim = dict(vera=(22, None), jonas=(18, None), lamp=(9, None), musicbox=(9, 300), door1=(9, 160), door2=(9, 80))
for p, size in (('people', (128, 256)), ('props', (256, 256))):
    im = Image.open(f'out/{p}.png'); a = np.array(im); pal = np.array(im.getpalette()).reshape(-1, 3); u = np.unique(a); assert im.mode == 'P' and im.size == size; s = pal[u[u > 0]]; assert (s.max(1) >= 8).all(), 'black used'
    print(p, im.size, im.mode, len(u), 'entries used, transparent dots', int((a == 0).sum()))
for n, (mb, mt) in lim.items():
    d = json.load(open(f'out/{n}.json')); V = np.array(d['verts'], float); T = np.array(d['tris'], int); nb = len(d['bones']); assert nb <= mb and (V[:, 3] < nb).all() and T[:, :3].max() < len(V) and len(d['normals']) == len(V)
    assert all(b['parent'] < i for i, b in enumerate(d['bones'])); N = np.array(d['normals'], float); assert abs(np.linalg.norm(N, axis=1) - 1).max() < 1e-3; w, h = (127, 255) if n in ('vera', 'jonas', 'lamp') else (255, 255)
    assert T[:, 3::2].min() >= 0 and T[:, 3::2].max() <= w and T[:, 4::2].min() >= 0 and T[:, 4::2].max() <= h; assert mt is None or len(T) <= mt; e = np.cross(V[T[:, 1], :3] - V[T[:, 0], :3], V[T[:, 2], :3] - V[T[:, 0], :3]); assert (np.linalg.norm(e, axis=1) > 1e-9).all()
    out = []
    for k in ('shadow', 'shadow_fine'):
        if k in d and d[k]['tris']:
            c = Counter(); [c.update([(t[i], t[(i + 1) % 3])]) for t in d[k]['tris'] for i in range(3)]; op = sum(1 for (a, b), q in c.items() if c.get((b, a), 0) != q); out.append(f"{k} {len(d[k]['tris'])} triangles, {op} open edges")
    jump = 0
    for a, x in d['anims'].items():
        for f in x['frames']: q = np.array(f['rot']); assert q.shape == (nb, 4) and abs(np.linalg.norm(q, axis=1) - 1).max() < 1e-3
        Q = np.array([f['rot'] for f in x['frames']]); Q2 = np.vstack([Q, Q[:1]]) if x['loop'] else Q; dt = (Q2[1:] * Q2[:-1]).sum(2); jump = max(jump, 2 * np.degrees(np.arccos(np.clip(dt.min(), -1, 1))))
    print(f"{n}: {len(T)} triangles, {len(V)} corners, {nb} bones, {len(d['double'])} two-sided, {'; '.join(out)}; largest turn of a bone between frames {jump:.0f} degrees;", {a: f"{len(x['frames'])}{' loop' if x['loop'] else ''}" for a, x in d['anims'].items()})
