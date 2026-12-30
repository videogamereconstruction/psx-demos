#!/usr/bin/env python3
# cast/out/*.json + textures -> cd/CAST.DAT (people, always in memory), cd/PROPS.DAT (music box and doors with their texture) and src/cast.h (names)
import sys, os, json, struct, numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/cast/out'; U = 512; S = 4096
ps1 = lambda v: (v[0], -v[2], v[1]); H = []; al = lambda b: b + b'\0' * (-len(b) % 4)
def model(name, scale=U):
    m = json.load(open(f'{SRC}/{name}.json')); B = m['bones']; nb = len(B); head = [np.array(ps1(b['head'])) for b in B]; V = m['verts']; N = m['normals']; T = m['tris']; dbl = set(m.get('double', [])); bias = m.get('bias') or [0] * len(T)     # bias: added to a triangle's depth when sorting
    def sort(vs, ns=None):
        o = sorted(range(len(vs)), key=lambda i: int(vs[i][3])); new = {q: k for k, q in enumerate(o)}; cnt = [sum(1 for v in vs if int(v[3]) == b) for b in range(nb)]
        pos = b''.join(struct.pack('<4h', *[round(c * scale) for c in np.array(ps1(vs[i][:3])) - head[int(vs[i][3])]], 0) for i in o); nor = b''.join(struct.pack('<4h', *[max(-S, min(S, round(c * S))) for c in ps1(ns[i])], 0) for i in o) if ns else b''; return pos, nor, cnt, new
    pos, nor, cnt, new = sort(V, N); sh = m.get('shadow') or dict(verts=[], tris=[]); sp, _, sc, sn = sort(sh['verts']); clamp = lambda q: max(0, min(255, int(q)))
    tri = b''.join(struct.pack('<4H8B', *(new[q] for q in t[:3]), k in dbl, *map(clamp, t[3:9]), max(-127, min(127, round(bias[k] * scale))) & 255, 0) for k, t in enumerate(T)); st = b''.join(struct.pack('<4B', *(sn[q] for q in t), 0) for t in sh['tris'])
    bones = b''.join(struct.pack('<4h2H2H', *[round(c * scale) for c in (head[i] - head[b['parent']] if b['parent'] >= 0 else head[i])], b['parent'], cnt[i], sc[i], 0, 0) for i, b in enumerate(B)); A = []; H.append(f'// {name}: {nb} bones, {len(V)} corners, {len(T)} triangles, shadow {len(sh["tris"])}')
    for i, b in enumerate(B): H.append(f'#define {name.upper()}_{b["name"].upper().replace(".", "_")} {i}')
    for k, (an, a) in enumerate((m.get('anims') or {}).items()):
        F = a['frames']; H.append(f'#define {name.upper()}_A_{an.upper()} {k}   // {len(F)} frames'); b = struct.pack('<4h', len(F), a['fps'], a['loop'], 0); prev = None
        for f in F:
            b += struct.pack('<4h', *[round(c * scale) for c in np.array(ps1(f['root'])) - (head[0] if 'root_is' in m else 0)], 0)      # the engine adds the root to the hips' own place
            for j, q in enumerate(f['rot']):
                q = [q[0], *ps1(q[1:])]
                if prev is not None and sum(x * y for x, y in zip(q, prev[j])) < 0: q = [-x for x in q]
                b += struct.pack('<4h', *[max(-S, min(S, round(c * S))) for c in q]); 
                if prev is None: pass
                else: prev[j] = q
            if prev is None: prev = [[q[0], *ps1(q[1:])] for q in f['rot']]
        A.append(b)
    for k in ('flame',):
        if k in m: H.append(f'#define {name.upper()}_{k.upper()} {{{", ".join(str(round(c * scale)) for c in ps1(m[k]))}}}')
    if 'grip' in m:
        g = m['grip']; j = g['bone'] if isinstance(g['bone'], int) else [b['name'] for b in B].index(g['bone']); H.append(f'#define {name.upper()}_GRIP_BONE {j}'); H.append(f'#define {name.upper()}_GRIP {{{", ".join(str(round(c * scale)) for c in np.array(ps1(g["pos"])) - head[j])}}}')
    parts = [bones, pos, nor, tri, sp, st]; hs = 8 * 4 + 6 * 4 + 4 * 24; off = []; p = hs
    for q in parts: off.append(p); p += len(al(q))
    ao = []
    for a in A: ao.append(p); p += len(al(a))
    assert len(A) <= 24; return al(struct.pack('<8i6i', nb, len(V), len(T), len(sh['verts']), len(sh['tris']), len(A), 0, 0, *off) + struct.pack('<24i', *(ao + [0] * (24 - len(ao)))) + b''.join(al(q) for q in parts + A))
def page(name):
    i = Image.open(f'{SRC}/{name}.png'); assert i.mode == 'P', name; p = (i.getpalette() + [0] * 768)[:768]; a = np.array(i); c = [0] + [(r >> 3 | (g >> 3) << 5 | (b >> 3) << 10) or 0x0421 for r, g, b in zip(p[3::3], p[4::3], p[5::3])]; return a, struct.pack('<256H', *(c + [0] * 256)[:256])
def lz(d):
    'tiny packer: a byte c < 128: c + 1 bytes as they are; c >= 128: copy c - 125 bytes from distance given by the next 2 bytes'
    out = bytearray(); i = 0; lit = bytearray(); tab = {}
    def fl():
        for k in range(0, len(lit), 128): out.append(len(lit[k:k + 128]) - 1); out.extend(lit[k:k + 128])
        lit.clear()
    while i < len(d):
        best = (0, 0); key = bytes(d[i:i + 3])
        for j in reversed(tab.get(key, [])[-48:]):
            n = 3
            while n < 130 and i + n < len(d) and d[j + n] == d[i + n]: n += 1
            if n > best[0]: best = (n, i - j)
        n = best[0]
        if n >= 4: fl(); out += bytes([n + 125]) + struct.pack('<H', best[1]); 
        else: lit.append(d[i]); n = 1
        for k in range(i, i + n): tab.setdefault(bytes(d[k:k + 3]), []).append(k)
        i += n
    fl(); return bytes(out)
def span(a, pal, box, teal=False):       # the brass fitting inside a box of the drawing: in every row from the first yellow dot to the last
    x0, y0, x1, y1 = box; q = pal[a[y0:y1, x0:x1]].astype(int); y = (q[..., 1] * 100 > q[..., 0] * 70) & (q[..., 2] * 100 < q[..., 1] * 66) & (q[..., 0] > 100); m = np.zeros(a.shape, bool)
    if teal: y = q[..., 0] > q[..., 1] + 6        # on the teal door everything warm is brass
    for r in range(y1 - y0):
        k = np.where(y[r])[0]
        if len(k): m[y0 + r, x0 + k[0]:x0 + k[-1] + 1] = 1
    if teal: m[y0:y1, x0:x1] &= q[..., 0] > q[..., 1] - 4
    return m
def doors(a, pal):          # the doors in the colors of the house: first palette the front door in green like outside, second the inner doors in dark red. All of the wood goes through one ramp from dark to light; brass keeps its color
    a = a.copy(); P = np.array([[(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3] for c in struct.unpack('<256H', pal)]); area = [np.zeros(a.shape, bool) for _ in 'ab']; area[0][:, :76] = 1; area[1][:200, 76:160] = 1; brass = np.zeros(a.shape, bool); brass[200:228, 76:104] = 1
    fit = [span(a, P, (62, 76, 76, 119)) | span(a, P, (32, 27, 45, 43)), span(a, P, (149, 73, 159, 98), True)]; wood = [set(np.unique(a[area[k] & ~fit[k]])) for k in (0, 1)]; taken = wood[0] | wood[1]; free = [i for i in range(1, 256) if i not in taken]
    for i in np.unique(a[fit[0] | fit[1] | brass]):        # a brass dot that shares its number with wood gets the nearest number that no wood uses
        if i in taken: a[(fit[0] | fit[1] | brass) & (a == i)] = min(free, key=lambda k: ((P[k] - P[i]) ** 2 * (3, 5, 1)).sum())
    out = []
    gold = set(np.unique(a[fit[0] | brass])) - {0}
    for k, (dark, light) in enumerate((((8, 30, 24), (92, 186, 146)), ((58, 14, 10), (196, 84, 58)))):
        c = list(struct.unpack('<256H', pal)); L = {i: float(P[i] @ (3, 5, 1)) / 9 for i in wood[k]}; lo, hi = np.percentile([L[i] for i in a[area[k] & ~fit[k]]], (1, 99.5))
        for i in wood[k]: t = min(1, max(0, (L[i] - lo) / (hi - lo))) ** (1.15, .85)[k]; r, g, b = (min(31, round((d + (l - d) * t) / 8)) for d, l in zip(dark, light)); c[i] = r | g << 5 | b << 10 or 1
        if k == 0:
            for i in gold: r, g, b = P[i] / 8; c[i] = min(31, round(r)) | min(31, round(g * 1.30)) << 5 | min(31, round(b * 1.05)) << 10 or 1      # the lamp in front of this door is so warm that gold would turn orange
        out.append(struct.pack('<256H', *c))
    return a, out
def bundle(path, models, tex):
    a, pal = page(tex); a, more = doors(a, pal) if tex == 'props' else (a, []); t = lz(a.tobytes()) if tex == 'people' else a.tobytes(); M = [model(n) for n in models]; hs = 4 * (2 + 8); p = hs; off = []
    for m in M: off.append(p); p += len(m)
    pal_at = p; p += 512 * (1 + len(more)); tex_at = p; p += len(t); d = struct.pack('<2i8i', pal_at, tex_at, *(off + [0] * (8 - len(off)))) + b''.join(M) + pal + b''.join(more) + t
    open(path, 'wb').write(d); print(os.path.basename(path), len(d), 'bytes, texture', len(t)); [H.append(f'#define M_{n.upper()} {i}') for i, n in enumerate(models)]
bundle(ROOT + '/cd/CAST.DAT', ['vera', 'jonas', 'lamp'], 'people')
if os.path.exists(f'{SRC}/musicbox.json'): bundle(ROOT + '/cd/PROPS.DAT', ['musicbox', 'door1', 'door2'], 'props')
open(ROOT + '/src/cast.h', 'w').write('// made by tools/castpack.py\n' + '\n'.join(H) + '\n')
