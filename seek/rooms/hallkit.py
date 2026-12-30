# SEEK props for the dining room, the corridor and the nursery: architecture, ruin, Christmas, toys, seated shadows. Everything is built in code on top of lib.py
import bpy, os, math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, Euler, noise
import lib
from lib import *
ART = ROOT + '/rooms/art'
CUR = ['BOTH']                                   # collection that new shapes go to
def M(name, v, f, mat=None, coll=None, **k): return mesh(name, v, f, mat, coll or CUR[0], **k)
def B(name, lo, hi, mat=None, coll=None, bevel=0): return box(name, [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)], mat, coll or CUR[0], bevel)
def L(name, profile, loc=(0, 0, 0), mat=None, coll=None, n=20): return lathe(name, profile, loc, mat, coll or CUR[0], n)
@contextmanager
def into(coll):
    old = CUR[0]; CUR[0] = coll; yield; CUR[0] = old
@contextmanager
def at(name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, coll=None):
    'shapes made inside are built round the origin and then carried to loc, rot (degrees)'
    before = set(bpy.data.objects); old = CUR[0]; CUR[0] = coll or old; e = bpy.data.objects.new(name, None); yield e
    new = [o for o in bpy.data.objects if o not in before and o != e and o.parent is None]; COLL[CUR[0]].objects.link(e); CUR[0] = old
    for o in new: o.parent = e
    rot = (0, 0, rot) if isinstance(rot, (int, float)) else rot
    e.location = loc; e.rotation_euler = Euler([math.radians(a) for a in rot]); e.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
def put(name, loc=(0, 0, 0), rot=0, scale=1.0, height=None, keep=None, coll=None, res='1k'):
    'Poly Haven model; keep= only the parts whose object name contains one of these words'
    rot = (0, 0, rot) if isinstance(rot, (int, float)) else rot; e = model(name, loc, rot, scale, COLL[coll or CUR[0]], res, height)
    if keep:
        for o in list(e.children_recursive):
            if o.type == 'MESH' and not any(k in o.name for k in keep): bpy.data.objects.remove(o)
    return e

# ---------- materials ----------
def nodes(m): m.use_nodes = True; return m.node_tree.nodes, m.node_tree.links
def ramp(N, L_, src, a, b, lo=0.0, hi=1.0):
    r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = a; r.inputs[2].default_value = b; r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; L_.new(src, r.inputs[0]); return r.outputs[0]
def noisy(N, L_, scale, detail=3, seed=0, stretch=(1, 1, 1)):
    g = N.new('ShaderNodeNewGeometry'); p = N.new('ShaderNodeMapping'); p.inputs['Location'].default_value = (seed * 7.3, seed * 3.1, seed * 5.7); p.inputs['Scale'].default_value = stretch; L_.new(g.outputs['Position'], p.inputs[0])
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; L_.new(p.outputs[0], n.inputs['Vector']); return n.outputs[0]
def mixc(N, L_, fac, a, b, mode='MIX'):
    x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode
    if isinstance(fac, (int, float)): x.inputs[0].default_value = fac
    else: L_.new(fac, x.inputs[0])
    for i, c in ((6, a), (7, b)):
        if isinstance(c, tuple): x.inputs[i].default_value = (*c, 1)
        else: L_.new(c, x.inputs[i])
    return x.outputs[2]
def paper(name, path, size=1.0, tint=(1, 1, 1), val=1.0, sat=1.0, ruin=0.0, plaster=(.33, .32, .30), rough=.75, damp=.5, seed=0, mirror=False, soft=0.0):
    'printed wallpaper mapped in world meters; ruin 0..1 tears it off the plaster in big pieces and stains it'
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); N, K = nodes(m); b = N['Principled BSDF']; g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; K.new(g.outputs['Position'], mp.inputs[0])
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.projection = 'BOX'; t.projection_blend = .02; t.extension = 'MIRROR' if mirror else 'REPEAT'; K.new(mp.outputs[0], t.inputs[0])
    h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val; a = np.empty(t.image.size[0] * t.image.size[1] * 4, np.float32); t.image.pixels.foreach_get(a); a = (a.reshape(-1, 4)[::97, :3] ** 2.2).mean(0); K.new(mixc(N, K, soft, t.outputs[0], tuple(float(q) for q in a)) if soft else t.outputs[0], h.inputs['Color']); c = mixc(N, K, 1.0, h.outputs[0], tint, 'MULTIPLY')
    if ruin:
        s = ramp(N, K, noisy(N, K, .9, 4, seed, (1, 1, .55)), .35, .62, 1 - damp, 1.0); c = mixc(N, K, 1.0, c, s, 'MULTIPLY')
        n = noisy(N, K, .75, 5, seed + 3, (1, 1, .6)); e = .62 - .2 * ruin; edge = ramp(N, K, n, e - .022, e, 1, .35); c = mixc(N, K, 1.0, c, edge, 'MULTIPLY')
        pl = mixc(N, K, 1.0, plaster, ramp(N, K, noisy(N, K, 3, 5, seed + 9), .3, .7, .55, 1.1), 'MULTIPLY'); c = mixc(N, K, ramp(N, K, n, e, e + .008), c, pl)
        u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .7; u.inputs['Distance'].default_value = .03; K.new(ramp(N, K, n, e - .01, e + .01, 1, 0), u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])
    K.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; return m
def dusted(m, amount=.6, sat=.6, val=.8, color=(.72, .78, .86), seed=0):
    'a copy of a material as the ruin has it: faded, with snow and dust on everything that faces up'
    key = f'{m.name}|d{amount}{sat}{val}'
    if key in bpy.data.materials: return bpy.data.materials[key]
    m = m.copy(); m.name = key; N, K = nodes(m); b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: return m
    i = b.inputs['Base Color']; h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val
    if i.links: K.new(i.links[0].from_socket, h.inputs['Color'])
    else: h.inputs['Color'].default_value = i.default_value
    if amount:
        g = N.new('ShaderNodeNewGeometry'); x = N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Normal'], x.inputs[0]); up = ramp(N, K, x.outputs[2], .55, .95); n = ramp(N, K, noisy(N, K, 3.2, 4, seed), .62 - .5 * amount, .74 - .4 * amount); u = N.new('ShaderNodeMath'); u.operation = 'MULTIPLY'; K.new(up, u.inputs[0]); K.new(n, u.inputs[1])
        K.new(mixc(N, K, u.outputs[0], h.outputs[0], color), i); r = b.inputs['Roughness']
        if not r.links: r.default_value = max(r.default_value, .6)
    else: K.new(h.outputs[0], i)
    return m
def ruin(e, amount=.6, sat=.6, val=.8):
    'give the ruin look to an object and everything it carries'
    for o in [e, *e.children_recursive]:
        if o.type == 'MESH':
            for i, s in enumerate(o.material_slots):
                if s.material: s.link = 'OBJECT'; s.material = dusted(o.data.materials[i] if o.data.materials[i] else s.material, amount, sat, val)
    return e
SNOW = lambda: tex('snow_02', 1.6, rough=.85, val=1.05, sat=.6, bump=1.2)
def cloth(name, color, rough=.9, through=0.0):
    'cloth; through = how much light shines through it'
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = plain(name, color, rough); N, K = nodes(m)
    if through:
        t = N.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = (*color, 1); x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = through; K.new(N['Principled BSDF'].outputs[0], x.inputs[1]); K.new(t.outputs[0], x.inputs[2]); K.new(x.outputs[0], N['Material Output'].inputs[0])
    return m
def shiny(name, color, rough=.25, metal=1.0): return plain(name, color, rough, metal)

# ---------- architecture ----------
def wall(name, axis, pos, a0, a1, z0, z1, mat, side=1, thick=.2, holes=(), coll=None):
    'a wall along x (axis="x", at y = pos) or y; it grows away from the room in direction side; holes = [(a, b, z, z), ...]'
    A = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]}); Z = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]}); v, f = [], []
    for a, b in zip(A, A[1:]):
        for c, d in zip(Z, Z[1:]):
            if any(h[0] <= (a + b) / 2 <= h[1] and h[2] <= (c + d) / 2 <= h[3] for h in holes): continue
            p, q = sorted((pos, pos + side * thick)); n = len(v); lo, hi = ((a, p, c), (b, q, d)) if axis == 'x' else ((p, a, c), (q, b, d))
            v += [(x, y, z) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]; f += [tuple(n + i for i in k) for k in [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]]
    return M(name, v, f, mat, coll)
def molding(name, axis, pos, a0, a1, profile, mat, side=-1, coll=None):
    'a profile [(how far it stands into the room, height), ...] drawn along a wall'
    n = len(profile); v = []
    for a in (a0, a1):
        for d, z in profile: v.append((a, pos + side * d, z) if axis == 'x' else (pos + side * d, a, z))
    return M(name, v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))], mat, coll)
def cornice(name, axis, pos, a0, a1, z, mat, side=-1, s=1.0, coll=None): return molding(name, axis, pos, a0, a1, [(0, z), (.20 * s, z), (.19 * s, z - .04 * s), (.14 * s, z - .06 * s), (.09 * s, z - .12 * s), (.07 * s, z - .19 * s), (.03 * s, z - .21 * s), (.03 * s, z - .25 * s), (0, z - .26 * s)], mat, side, coll)
def wainscot(name, axis, pos, a0, a1, h, mat, side=-1, panel=.62, gaps=(), coll=None):
    'wood paneling, relief under 3 cm so that shadows lie flat on it; gaps = [(a, b), ...] left free for doors'
    runs = []; a = a0
    for g in sorted(gaps): runs.append((a, g[0])); a = g[1]
    runs.append((a, a1)); W_ = lambda n, p, q, z, y, d, r=0: B(n, (p, pos, z), (q, pos + side * d, y), mat, coll, r) if axis == 'x' else B(n, (pos, p, z), (pos + side * d, q, y), mat, coll, r)
    for p, q in runs:
        if q - p < .05: continue
        W_(name, p, q, 0, h, .008); W_(name, p, q, 0, .16, .026, .008); W_(name, p, q, h - .05, h, .030, .008); W_(name, p, q, h - .13, h - .05, .018); k = max(1, round((q - p) / panel)); s = (q - p) / k
        for i in range(k + 1): c = p + i * s; W_(name, max(p, c - .045), min(q, c + .045), .16, h - .13, .018)
        for i in range(k): W_(name, p + i * s + .10, p + (i + 1) * s - .10, .23, h - .20, .016, .008)
def window(name, w, h, nx=2, nz=4, mat=None, night=True, shards=(), sill=True, bar=.035, frame=.07, coll='BOTH', arch=False):
    'a window round the origin: x across, z up from 0, y = 0 its plane, room at -y. night: the past has dark panes that mirror the lamp. shards: broken panes (column, row)'
    B(name, (-w / 2, -.04, 0), (-w / 2 + frame, .04, h), mat, coll); B(name, (w / 2 - frame, -.04, 0), (w / 2, .04, h), mat, coll); B(name, (-w / 2, -.04, 0), (w / 2, .04, frame), mat, coll); B(name, (-w / 2, -.04, h - frame), (w / 2, .04, h), mat, coll)
    iw, ih = (w - 2 * frame) / nx, (h - 2 * frame) / nz
    for i in range(1, nx): B(name, (-w / 2 + frame + i * iw - bar / 2, -.03, 0), (-w / 2 + frame + i * iw + bar / 2, .03, h), mat, coll)
    for i in range(1, nz): B(name, (-w / 2, -.03, frame + i * ih - bar / 2), (w / 2, .03, frame + i * ih + bar / 2), mat, coll)
    if sill: B(name + ' sill', (-w / 2 - .1, -.16, -.05), (w / 2 + .1, .1, 0), mat, coll, .01)
    if night: B(name + ' night', (-w / 2 + .02, .0, .02), (w / 2 - .02, .01, h - .02), plain('night glass', (.004, .006, .012), .06), 'PAST')
    ice = cloth('ice', (.55, .68, .8), .3, .5); R = random.Random(name)
    for (i, k) in shards:   # what is left of a broken pane: a few sharp pieces in the corners
        x0, z0 = -w / 2 + frame + i * iw, frame + k * ih; c = [(x0, z0), (x0 + iw, z0), (x0 + iw, z0 + ih), (x0, z0 + ih)]
        for j in range(4):
            if R.random() < .25: continue
            p, a, b = c[j], c[(j + 1) % 4], c[j - 1]; s, t = R.uniform(.25, .7), R.uniform(.2, .55); M(name + ' shard', [(p[0], 0, p[1]), (p[0] + (a[0] - p[0]) * s, 0, p[1] + (a[1] - p[1]) * s), (p[0] + (b[0] - p[0]) * t, 0, p[1] + (b[1] - p[1]) * t)], [(0, 1, 2)], ice, 'PRESENT')
def casing(name, w, h, mat, coll=None, head=.14, side=.11, depth=.03):
    'the wooden frame round a door or window opening, x across, z up, wall at y = 0, room at -y'
    B(name, (-w / 2 - side, 0, 0), (-w / 2, -depth, h), mat, coll, .006); B(name, (w / 2, 0, 0), (w / 2 + side, -depth, h), mat, coll, .006); B(name, (-w / 2 - side - .02, 0, h), (w / 2 + side + .02, -depth, h + head), mat, coll, .006); B(name, (-w / 2 - side - .05, 0, h + head), (w / 2 + side + .05, -depth - .05, h + head + .04), mat, coll, .006)
def leaf(name, w, h, mat, knob=None, coll=None, thick=.045):
    'a paneled door leaf: hinge at the origin, leaf along +x, z up'
    B(name, (0, -thick / 2 + .008, 0), (w, thick / 2 - .008, h), mat, coll); r = .11
    for x0, x1, z0, z1 in [(0, r, 0, h), (w - r, w, 0, h), (r, w - r, 0, .2), (r, w - r, h - r, h), (r, w - r, h * .42, h * .42 + .15), (w / 2 - .04, w / 2 + .04, .2, h - r)]: B(name, (x0, -thick / 2, z0), (x1, thick / 2, z1), mat, coll, .006)
    if knob:
        for s in (-1, 1): e = L(name + ' knob', [(0, .07), (.02, .068), (.03, .05), (.02, .03), (.012, .02), (.012, 0), (.03, 0)], (0, 0, 0), knob, coll, 12); e.rotation_euler = (math.radians(90 * s), 0, 0); e.location = (w - .06, -s * (thick / 2), h * .47)
def curtain(name, w, h, mat, folds=7, depth=.07, tie=None, torn=0.0, seed=1, coll=None, lean=0.0):
    'hangs from z = h to 0 along x round the origin. tie = (height, how narrow 0..1, toward -1 left .. 1 right); torn 0..1 opens holes and ragged ends'
    nx, nz = 60, 44; v, f = [], []; R = random.Random(seed); ph = R.random() * 9
    for j in range(nz + 1):
        z = j / nz
        for i in range(nx + 1):
            u = i / nx - .5; s = 1.0; o = 0
            if tie: q = math.exp(-((z * h - tie[0]) / (.30 * h)) ** 2) if z * h > tie[0] else (.55 + .45 * math.exp(-((z * h - tie[0]) / (.12 * h)) ** 2)); s = 1 - (1 - tie[1]) * q; o = tie[2] * (1 - s) * w / 2
            y = depth * s ** .2 * math.sin(u * folds * 2 * math.pi + ph + .5 * math.sin(z * 3 + ph)) * (.55 + .45 * (1 - z)) + .03 * math.sin(u * 13 + z * 5)
            v.append((u * w * s + o + lean * (1 - z), y, z * h))
    for j in range(nz):
        for i in range(nx):
            if torn:
                u, z = i / nx, j / nz; n = noise.noise(Vector((u * 7 + seed, z * 1.6, seed))) * .5 + .5; edge = torn * .55 * (.4 + 1.1 * (noise.noise(Vector((u * 9, seed * 3.3, 0))) * .5 + .5))
                if z < edge or n > .86 - .22 * torn * (1.2 - z): continue
            a = j * (nx + 1) + i; f.append((a, a + 1, a + nx + 2, a + nx + 1))
    return M(name, v, f, mat, coll, smooth=True)

# ---------- ruin ----------
def drift(name, x0, x1, y0, y1, fn, mat=None, n=70, coll='PRESENT', z=0.0, rough=.03, seed=0):
    'snow on a flat place: fn(x, y) = height in meters, negative = none'
    nx = max(4, int(n * min(1, (x1 - x0) / max(x1 - x0, y1 - y0)))); ny = max(4, int(n * min(1, (y1 - y0) / max(x1 - x0, y1 - y0)))); v, f = [], []; H_ = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny; k = fn(x, y) + rough * (noise.fractal(Vector((x * 2.2, y * 2.2, seed)), 1.0, 2.0, 3)); H_.append(k); v.append((x, y, z + max(k, -.02)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; q = (a, a + 1, a + nx + 2, a + nx + 1)
            if max(H_[k] for k in q) > 0: f.append(q)
    return M(name, v, f, mat or SNOW(), coll, smooth=True)
def rubble(name, x0, x1, y0, y1, n, size, mat, seed=0, z=0.0, coll='PRESENT', flat=.5, near=None):
    'broken plaster and splinters; near = (x, y, radius) heaps them up there'
    R = random.Random(seed); v, f = [], []
    for _ in range(n):
        if near and R.random() < .75: a, r = R.random() * 6.283, abs(R.gauss(0, near[2])); x, y = near[0] + math.cos(a) * r, near[1] + math.sin(a) * r
        else: x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if not (x0 <= x <= x1 and y0 <= y <= y1): continue
        s = size * R.uniform(.35, 1) ** 1.5 * (1 if R.random() < .85 else 1.8); k = R.randint(4, 6); w = R.random() * 6; b = len(v); h = s * flat * R.uniform(.3, .8); tilt = Vector((R.uniform(-.3, .3), R.uniform(-.3, .3)))
        ring = [(math.cos(w + 6.283 * i / k) * s * R.uniform(.6, 1), math.sin(w + 6.283 * i / k) * s * R.uniform(.6, 1)) for i in range(k)]
        for t in (0, 1): v += [(x + p * (1 - .12 * t), y + q * (1 - .12 * t), z + t * h + p * tilt.x * .5 + q * tilt.y * .5 + s * .1) for p, q in ring]
        f += [tuple(b + k + i for i in range(k))] + [(b + i, b + (i + 1) % k, b + k + (i + 1) % k, b + k + i) for i in range(k)]
    return M(name, v, f, mat, coll)
def lath(name, axis, pos, a0, a1, z0, z1, mat, side=-1, seed=0, coll='PRESENT', dark=None):
    'a hole in the plaster that shows the wooden strips behind'
    R = random.Random(seed); c, d = (a0 + a1) / 2, (z0 + z1) / 2; z = z0; dark = dark or plain('hollow', (.012, .012, .014), .9); n = 18
    ring = [(c + (a1 - a0) / 2 * math.cos(6.283 * i / n) * R.uniform(.72, 1.08), d + (z1 - z0) / 2 * math.sin(6.283 * i / n) * R.uniform(.72, 1.08)) for i in range(n)]; w = lambda a, k, h: (a, pos + side * k, h) if axis == 'x' else (pos + side * k, a, h)
    M(name + ' hole', [w(a, .003, h) for a, h in ring] + [w(c, .003, d)], [(i, (i + 1) % n, n) for i in range(n)], dark, coll)
    while z < z1:
        t = (z - d) / ((z1 - z0) / 2); r = (a1 - a0) / 2 * math.sqrt(max(0, 1 - t * t)) * .94
        if r > .06:
            b = -r if R.random() > .2 else -r * R.uniform(-.2, .5); e = r if R.random() > .2 else r * R.uniform(-.2, .5)
            if e > b: B(name, w(c + b, .004, z), w(c + e, .014, z + .032), mat, coll)
        z += .048
def cobweb(name, corner, a, b, coll='PRESENT', rings=6, spokes=7, seed=0, thick=.004):
    'threads between two directions from a corner'
    m = cloth('web', (.6, .66, .75), .9, .4); C = Vector(corner); a, b = Vector(a), Vector(b); R = random.Random(seed); v, f = [], []
    def thread(p, q):
        d = (q - p).normalized(); s = d.cross(a.cross(b).normalized()) * thick / 2; n = len(v); v.extend([tuple(p - s), tuple(p + s), tuple(q + s), tuple(q - s)]); f.append((n, n + 1, n + 2, n + 3))
    S = [(a * math.cos(t) + b * math.sin(t)) * R.uniform(.75, 1.05) for t in [i / (spokes - 1) * math.pi / 2 for i in range(spokes)]]
    for s in S: thread(C, C + s)
    for k in range(1, rings + 1):
        for i in range(spokes - 1): p, q = C + S[i] * k / rings * .92, C + S[i + 1] * k / rings * .92; m_ = (p + q) / 2 + (C - (p + q) / 2) * .10; thread(p, m_); thread(m_, q)
    return M(name, v, f, m, coll)
def haze(lo, hi, density=.03, ahead=.35):
    'air full of ice dust: moon shafts become visible (ruin only)'
    m = bpy.data.materials.new('haze'); N, K = nodes(m); N.remove(N['Principled BSDF']); s = N.new('ShaderNodeVolumeScatter'); s.inputs['Density'].default_value = density; s.inputs['Anisotropy'].default_value = ahead; K.new(s.outputs[0], N['Material Output'].inputs['Volume']); o = B('haze', lo, hi, m, 'PRESENT'); o['see_through'] = True; return o
def bare_tree(name, loc, h, seed, mat, coll='PRESENT', lean=0.0):
    'a leafless winter tree of tapered branches'
    R = random.Random(seed); v, f = [], []
    def limb(p, d, l, r, k):
        q = p + d * l; s = d.cross(Vector((.3, 1, .1))).normalized(); t = d.cross(s); n = len(v); r2 = r * .68
        for c, rr in ((p, r), (q, r2)): v.extend(tuple(c + (s * math.cos(a) + t * math.sin(a)) * rr) for a in (0, 2.09, 4.19))
        f.extend([(n, n + 1, n + 4, n + 3), (n + 1, n + 2, n + 5, n + 4), (n + 2, n, n + 3, n + 5)])
        if k == 0: return
        for _ in range(2 if k > 1 else 3): e = (d + Vector((R.uniform(-.75, .75), R.uniform(-.75, .75), R.uniform(-.1, .5)))).normalized(); limb(q, e, l * R.uniform(.62, .88), r2 * .85, k - 1)
    limb(Vector(loc), Vector((lean, 0, 1)).normalized(), h * .27, h * .022, 7); return M(name, v, f, mat, coll)

def fill(name, loc, aim, size, watts, color=(.42, .60, 1.0), coll='PRESENT'):
    'a wide weak light that belongs to one version of the room (snow light, sky through a hole)'
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = size; d.energy = watts; d.color = color; o = bpy.data.objects.new(name, d); COLL[coll].objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = False; return o
def peel(name, x, y, z, w, l, mat, coll='PRESENT', side=-1, curl=.35, seed=0):
    'a strip of wallpaper that has come off a wall along x and hangs down from height z'
    v, f = [], []; n = 16; R = random.Random(seed); sk = R.uniform(-.25, .25)
    for j in range(n + 1):
        t = j / n; ang = t * t * 3.6; d = curl * t * t * (1 - .35 * t) + .004; h = z - l * (t if t < .75 else .75 + .25 * math.sin((t - .75) * 6.283) / 1.6)
        for i in range(5): q = i / 4 - .5; v.append((x + w * q * (1 - .15 * t) + sk * t * l, y + side * d * (1 + .25 * math.sin(i * 1.7 + seed)), h - .04 * abs(q) * t))
    for j in range(n):
        for i in range(4): a = j * 5 + i; f.append((a, a + 1, a + 6, a + 5))
    return M(name, v, f, mat, coll, smooth=True)

# ---------- Christmas ----------
def garland(name, pts, r=.09, coll='PAST', seed=0, balls=True, dens=520, mat=None):
    'fir twigs along a line, with red berries and gold'
    g = mat or plain('fir green', (.035, .10, .035), .6); R = random.Random(seed); v, f = [], []; P = [Vector(p) for p in pts]; tot = sum((b - a).length for a, b in zip(P, P[1:])); red, gold = plain('berries', (.55, .02, .02), .25), shiny('gold balls', (.95, .62, .22), .18)
    for a, b in zip(P, P[1:]):
        d = b - a; l = d.length
        if l == 0: continue
        d /= l; s = d.cross(Vector((0, .3, 1))).normalized(); t = d.cross(s)
        for _ in range(int(dens * l)):
            c = a + d * R.random() * l; w = R.random() * 6.283; o = (s * math.cos(w) + t * math.sin(w)); e = (o + d * R.uniform(-.8, .8)).normalized() * r * R.uniform(.7, 1.35); n = e.cross(d).normalized() * .008; k = len(v); v += [tuple(c - n), tuple(c + n), tuple(c + e)]; f.append((k, k + 1, k + 2))
    o = M(name, v, f, g, coll)
    if balls:
        for i in range(int(tot / .16)):
            q = R.random() * tot
            for a, b in zip(P, P[1:]):
                l = (b - a).length
                if q <= l: c = a.lerp(b, q / l) if l else a; break
                q -= l
            w = R.random() * 6.283; ball(name + ' ball', c + Vector((math.cos(w), -abs(math.sin(w)), math.sin(w))) * r * .75, .028 if i % 3 else .04, gold if i % 3 == 0 else red, coll)
    return o
def swag(a, b, sag, n=12):
    a, b = Vector(a), Vector(b); return [tuple(a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n)))) for i in range(n + 1)]
def ball(name, c, r, mat, coll=None, squash=1.0): return L(name, [(r * math.sin(math.pi * i / 8) + 1e-4, -r * squash * math.cos(math.pi * i / 8)) for i in range(9)], tuple(c), mat, coll, 14)
def bow(name, c, s, mat, coll='PAST', n=(0, -1, 0)):
    'a ribbon bow that looks toward n (only -y or +-x)'
    with at(name, c, (0, 0, {(0, -1, 0): 0, (1, 0, 0): 90, (-1, 0, 0): -90, (0, 1, 0): 180}[n]), s, coll) as e:
        for k in (-1, 1): M(name, [(0, -.02, .02), (k * .5, -.12, .28), (k * .62, -.02, .05), (k * .5, -.12, -.12), (0, -.02, -.02)], [(0, 1, 2), (0, 2, 4), (2, 3, 4)], mat); M(name, [(0, -.03, 0), (k * .16, -.05, -.45), (k * .30, -.05, -.95), (k * .10, -.05, -.88), (k * .02, -.04, -.40)], [(0, 1, 4), (1, 2, 3, 4)], mat)
        ball(name, (0, -.05, 0), .09, mat)
    return e
def candle(name, loc, h=.18, r=.012, lit=False, coll=None, color=(.85, .78, .62)):
    L(name, [(0, 0), (r, 0), (r, h * .97), (r * .7, h), (0, h * .985)], loc, cloth('wax', color, .5, .25), coll, 10); B(name + ' wick', (loc[0] - .0015, loc[1] - .0015, loc[2] + h * .98), (loc[0] + .0015, loc[1] + .0015, loc[2] + h + .012), plain('wick', (.02, .02, .02)), coll)

# ---------- rounded bodies ----------
def blob(name, parts, mat=None, voxel=.02, smooth=6, coll=None):
    'one smooth body out of balls (center, (rx, ry, rz)) and tapered limbs (a, b, ra, rb)'
    v, f = [], []
    def ring(c, s, t, r, n=12): k = len(v); v.extend(tuple(c + (s * math.cos(6.283 * i / n) + t * math.sin(6.283 * i / n)) * r) for i in range(n)); return k
    def shell(rows, n=12):
        for a, b in zip(rows, rows[1:]): f.extend((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n))
        f.append(tuple(rows[0] + i for i in range(n))[::-1]); f.append(tuple(rows[-1] + i for i in range(n)))
    for p in parts:
        if len(p) == 2:
            c, r = Vector(p[0]), p[1] if hasattr(p[1], '__len__') else (p[1],) * 3; rows = []
            for j in range(1, 10): t = math.pi * j / 10; k = len(v); rows.append(k); v.extend((c.x + r[0] * math.sin(t) * math.cos(6.283 * i / 12), c.y + r[1] * math.sin(t) * math.sin(6.283 * i / 12), c.z - r[2] * math.cos(t)) for i in range(12))
            shell(rows)
        else:
            a, b, ra, rb = Vector(p[0]), Vector(p[1]), p[2], p[3]; d = (b - a).normalized(); s = d.cross(Vector((.13, .91, .37))).normalized(); t = d.cross(s); rows = []
            for k in range(1, 5): g = math.pi / 2 * (k / 5 - 1); rows.append(ring(a + d * ra * math.sin(g), s, t, ra * math.cos(g)))
            for k in range(0, 5): rows.append(ring(a.lerp(b, k / 4), s, t, ra + (rb - ra) * k / 4))
            for k in range(1, 5): g = math.pi / 2 * k / 5; rows.append(ring(b + d * rb * math.sin(g), s, t, rb * math.cos(g)))
            shell(rows)
    o = M(name, v, f, mat, coll); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True
    if smooth: m = o.modifiers.new('s', 'SMOOTH'); m.iterations = smooth; m.factor = .5
    return o
def standin(coll='PAST', child=False):
    'a plain figure of Vera (1.66 m) or Jonas for composing; never in the final bake. Built at the origin looking along +x'
    g = plain('stand-in', (.45, .42, .40), .9); k = 1.12 / 1.66 if child else 1.0
    with at('stand-in', (0, 0, 0), 0, k, coll) as e:
        blob('stand-in', [((0, 0, 1.53), (.095, .08, .125)), ((-.07, 0, 1.55), .075), ((0, 0, 1.30), (0, 0, 1.42), .06, .05), ((0, -.13, 1.33), (0, .13, 1.33), .06, .06), ((0, 0, 1.28), (0, 0, 1.02), .13, .10), ((0, 0, 1.0), (0, 0, .35), .13, .27), ((0, 0, .35), (-.05, 0, .10), .27, .29), ((0, -.16, 1.32), (.14, -.2, 1.10), .045, .04), ((.14, -.2, 1.10), (.36, -.18, 1.20), .04, .03), ((0, .16, 1.32), (-.08, .2, 1.05), .045, .04), ((-.08, .2, 1.05), (0, .22, .82), .04, .03)], g, .02, 4)
    return e
def pose_standin(e, feet, i_pos):
    'stand the figure where her lamp is at i_pos, looking along the walk'
    F = [Vector((*p, 0)) for p in feet]; best = None
    for a, b in zip(F, F[1:]):
        d = (b - a).normalized(); r = Vector((d.y, -d.x, 0)); q = Vector(i_pos) - d * LAMP_FWD - r * LAMP_RIGHT; q.z = 0; t = max(0, min((b - a).length, (q - a).dot(d))); c = a + d * t; k = (c - q).length
        if best is None or k < best[0]: best = (k, c, d)
    e.location = best[1]; e.rotation_euler = (0, 0, math.atan2(best[2].y, best[2].x))
def sheet(paths, out, cols=4, moon=None):
    'finished pictures side by side as the console shows them'
    m = np.load(moon) if moon else None; P = [console(np.load(p), m) for p in paths]; P += [P[0] * 0] * (-len(P) % cols); png(np.concatenate([np.concatenate(P[k:k + cols], 1) for k in range(0, len(P), cols)], 0), out)
