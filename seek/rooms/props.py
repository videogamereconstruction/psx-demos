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
    rot = (0, 0, rot) if isinstance(rot, (int, float)) else rot; e = model(name, (0, 0, 0), (0, 0, 0), 1.0, COLL[coll or CUR[0]], res); lo, hi = Vector(e['lo']), Vector(e['hi'])
    if keep:   # one part of a set, moved to the middle
        for o in list(e.children_recursive):
            if o.type == 'MESH' and not any(k in o.name for k in keep): bpy.data.objects.remove(o)
        bpy.context.view_layer.update(); C = [o.matrix_world @ Vector(c) for o in e.children_recursive if o.type == 'MESH' for c in o.bound_box]; lo, hi = Vector([min(c[k] for c in C) for k in range(3)]), Vector([max(c[k] for c in C) for k in range(3)])
        for o in e.children: o.location -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    if height: scale = height / (hi.z - lo.z)
    e.location = loc; e.rotation_euler = Euler([math.radians(a) for a in rot]); e.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; return e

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
def calm(m, k=.5):
    'less contrast in a printed or grown pattern: small noise costs picture quality'
    N, K = nodes(m); b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); i = b.inputs['Base Color']; src = i.links[0].from_socket; t = next(n for n in N if n.type == 'TEX_IMAGE' and n.image.colorspace_settings.name != 'Non-Color'); a = np.empty(t.image.size[0] * t.image.size[1] * 4, np.float32); t.image.pixels.foreach_get(a); c = tuple(float(q) for q in (a.reshape(-1, 4)[::97, :3] ** 2.2).mean(0))
    h = next((n for n in N if n.type == 'HUE_SAT'), None); v = h.inputs['Value'].default_value if h else 1; K.new(mixc(N, K, k, src, tuple(q * v for q in c)), i); return m
def ruin(e, amount=.6, sat=.6, val=.8):
    'give the ruin look to an object and everything it carries'
    for o in [e, *e.children_recursive]:
        if o.type == 'MESH':
            for i, s in enumerate(o.material_slots):
                if s.material: s.link = 'OBJECT'; s.material = dusted(o.data.materials[i] if o.data.materials[i] else s.material, amount, sat, val)
    return e
def snowed(m, name, amount=.5, spots=(), grain=1.3, seed=0, color=(.70, .76, .86), sat=.5, val=.7):
    'a floor with blown snow that thins out softly; spots = [(x, y, radius x, radius y, how much), ...] where it came in'
    m = dusted(m, 0, sat, val).copy(); m.name = name; N, K = nodes(m); b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); i = b.inputs['Base Color']; src = i.links[0].from_socket; g = N.new('ShaderNodeNewGeometry')
    def op(kind, a, c, d=None):
        x = N.new('ShaderNodeMath'); x.operation = kind
        for k, q in enumerate((a, c, d)):
            if q is None: continue
            if isinstance(q, (int, float)): x.inputs[k].default_value = q
            else: K.new(q, x.inputs[k])
        return x.outputs[0]
    f = op('MULTIPLY_ADD', noisy(N, K, grain, 5, seed), 1.5, -.75); f = op('ADD', f, amount)
    for (x, y, rx, ry, k) in spots:
        p = N.new('ShaderNodeMapping'); p.vector_type = 'TEXTURE'; p.inputs['Location'].default_value = (x, y, 0); p.inputs['Scale'].default_value = (rx, ry, 1e6); K.new(g.outputs['Position'], p.inputs[0]); l = N.new('ShaderNodeVectorMath'); l.operation = 'LENGTH'; K.new(p.outputs[0], l.inputs[0]); f = op('ADD', f, ramp(N, K, l.outputs[1], 0, 1.4, k, 0))
    K.new(mixc(N, K, ramp(N, K, f, .30, .95), src, color), i); b.inputs['Roughness'].default_value = .8; return m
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
    R = random.Random(seed); c, d = (a0 + a1) / 2, (z0 + z1) / 2; z = z0; dark = dark or plain('hollow', (.012, .012, .014), .9); n = 26
    rad = [min(1.15, max(.42, .82 + .75 * noise.noise(Vector((math.cos(6.283 * i / n) * 1.3 + seed * 5.1, math.sin(6.283 * i / n) * 1.3, seed))) + R.uniform(-.10, .10))) for i in range(n)]; ring = [(c + (a1 - a0) / 2 * math.cos(6.283 * i / n) * rad[i], d + (z1 - z0) / 2 * math.sin(6.283 * i / n) * rad[i]) for i in range(n)]
    def reach(h, s_):   # how far the hole goes at height h to the left or right
        t = (h - d) / ((z1 - z0) / 2); b = 0
        for k in range(40): x = s_ * k / 34; a = math.atan2(t, x) % 6.283 / 6.283 * n; r = rad[int(a) % n] * (1 - a % 1) + rad[(int(a) + 1) % n] * (a % 1); b = max(b, abs(x)) if math.hypot(x, t) < r * .97 else b
        return b * (a1 - a0) / 2
    w = lambda a, k, h: (a, pos + side * k, h) if axis == 'x' else (pos + side * k, a, h)
    M(name + ' hole', [w(a, .003, h) for a, h in ring] + [w(c, .003, d)], [(i, (i + 1) % n, n) for i in range(n)], dark, coll)
    while z < z1:
        l, r = reach(z + .016, -1), reach(z + .016, 1)
        if l + r > .08:
            b = -l if R.random() > .25 else -l * R.uniform(-.2, .5); e = r if R.random() > .25 else r * R.uniform(-.2, .5)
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
def peel(name, x, y, z, w, l, mat, coll='PRESENT', side=-1, curl=.16, seed=0):
    'a strip of wallpaper that has come off a wall along x: hangs from height z, leans out, its torn end rolls up'
    v, f = [], []; n, m = 24, 8; R = random.Random(seed); sk = R.uniform(-.10, .10); e = [R.uniform(.80, 1) for _ in range(m + 1)]; e = [(a + b) / 2 for a, b in zip(e, e[1:] + e[:1])]
    for j in range(n + 1):
        for i in range(m + 1):
            t = j / n * e[i]; q = i / m - .5; wd = w * (1 - .30 * t + .07 * math.sin(t * 9 + seed + (2 if q > 0 else 0))); r = max(0, t - .80) / .20; d = curl * t ** 1.4 + .05 * math.sin(r * 3.0) * (r > 0) + .03 * t * math.sin(q * 7 + seed); v.append((x + wd * q + sk * t * l, y + side * (.004 + d), z - l * (t if t < .8 else .8 + .2 * math.sin(r * 2.2) * .7)))
    for j in range(n):
        for i in range(m): b = j * (m + 1) + i; f.append((b, b + 1, b + m + 2, b + m + 1))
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
def sitter(name, kind):
    '''one of the family at the table: a body and a head that turns. Origin on the floor under the chair, looks along -y. They sit a little too tall: so their heads stand free on the wall'''
    g = plain('nobody', (.3, .3, .3), .9); k = kind
    S = dict(father=(1.20, .235, .125), mother=(1.13, .175, .095), grandmother=(1.06, .185, .11), uncle=(1.13, .235, .16))[k]; sh, w, d = S    # shoulder height, half width, depth
    with at(name, coll='GHOSTS') as e:
        P = [((0, 0, .50), (w * 1.05, d * 1.5, .16)), ((0, 0, .55), (0, .01, sh - .12), d * (1.7 if k == 'uncle' else 1.15), d * 1.15), ((-w + .05, .01, sh - .05), (w - .05, .01, sh - .05), .062, .062), ((0, .01, sh - .16), (w * .92, d, .22)), ((0, .01, sh - .36), (w * .70, d, .28)), ((0, .01, sh - .05), (0, -.005, sh + .09), .062 if k != 'father' else .07, .052)]
        if k == 'grandmother': P += [((0, .05, sh - .03), (w * .95, .11, .13)), ((0, .03, sh - .20), (w * 1.15, .15, .2))]
        if k == 'mother': P += [((-w, .01, sh - .09), .082), ((w, .01, sh - .09), .082)]          # puffed sleeves
        if k == 'uncle': P += [((0, -.07, .80), (w * .95, .2, .24))]
        for s in (-1, 1): P += [((s * w, .01, sh - .07), (s * (w + .06), -.07, sh - .33), .058, .046)]
        blob(name + ' body', P, g, .016, 5)
        A = []
        for s in (-1, 1):   # forearms with what they hold, each turns at its elbow
            with at(name + ' arm', (s * (w + .06), -.07, sh - .33)) as a:
                h = Vector((-s * .07, -.13, .24)) if (k, s) in (('father', 1), ('mother', 1), ('uncle', -1), ('grandmother', 1)) else Vector((-s * .10, -.26, .03)); blob('forearm', [((0, 0, 0), h, .044, .032), (h + Vector((0, -.01, .03)), (.036, .036, .045))], g, .012, 3); u = Vector((0, -.12, .99)).normalized(); up = h.z > .1; q = h + Vector((0, -.02, .03))
                if up and k == 'father': M('knife', [tuple(q + u * z + Vector((x, 0, 0))) for x, z in ((-.012, 0), (.012, 0), (.016, .06), (.034, .08), (.034, .24), (.0, .33), (-.012, .30))], [tuple(range(7))], g); B('grip', q + Vector((-.016, -.016, -.06)), q + Vector((.016, .016, .07)), g)
                elif up and k == 'mother': L('glass', [(0, .0), (.05, .0), (.05, .01), (.012, .02), (.012, .10), (.055, .15), (.062, .22), (.05, .28), (0, .28)], tuple(q), g, n=14)
                elif up: B('fork', q + Vector((-.008, -.008, -.05)), q + Vector((.008, .008, .13)), g); B('fork', q + Vector((-.026, -.006, .13)), q + Vector((.026, .006, .145)), g); [B('fork', q + Vector((x - .005, -.006, .14)), q + Vector((x + .005, .006, .21)), g) for x in (-.021, 0, .021)]
            a['side'] = s; a['up'] = h.z > .1; A.append(a)
        with at(name + ' head', (0, -.005, sh + .09)) as hd:   # the neck's top is the pivot; the face looks along -y
            H_ = [((0, .012, .155), (.082, .10, .115)), ((0, -.030, .105), (.060, .070, .085)), ((0, -.07, .045), (0, -.03, .06), .030, .045), ((0, -.095, .125), (0, -.128, .098), .012, .017)]   # skull, face, chin, nose
            for s in (-1, 1): H_ += [((s * .086, .012, .115), (.016, .026, .038))]   # ears
            if k == 'father': H_ += [((0, -.075, .035), (0, -.105, -.075), .055, .022), ((0, -.10, .080), (.045, .025, .016)), ((0, .03, .19), (.092, .098, .095))]
            if k == 'mother': H_ += [((0, .02, .19), (.110, .118, .095)), ((0, .045, .300), (.072, .072, .062)), ((0, .07, .235), (.085, .085, .06))]
            if k == 'grandmother': H_ += [((0, .015, .175), (.095, .110, .100)), ((0, .135, .165), (.056, .056, .056)), ((0, -.105, .02), (0, -.06, .04), .018, .03)]
            if k == 'uncle': H_ += [((0, -.03, .075), (.082, .085, .075)), ((-.075, -.125, .083), (.075, -.125, .083), .012, .012), ((-.085, -.115, .10), .013), ((.085, -.115, .10), .013), ((0, -.105, .105), .026)]
            blob(name + ' face', H_, g, .010, 3)
    hd.scale = (1.2,) * 3; e['head'] = hd.name; e['arms'] = [a.name for a in A]; shadow_only(e); return e
def gaze(e, look, lean=0.0, still=0.0, t=0.0):
    '''look = a point in the room the head turns to; lean = degrees the body bows after it; still = 0 eating .. 1 hands down'''
    hd = bpy.data.objects[e['head']]; e.rotation_euler = (0, 0, e.get('yaw', 0)); yaw = e.get('yaw', 0); o = Vector(e.location) + Vector((0, 0, (hd.location.z + .1) * e.scale.z)); d = (Matrix.Rotation(-yaw, 3, 'Z') @ (Vector(look) - o)).normalized(); a = math.atan2(d.x, -d.y); a = max(-1.75, min(1.75, a)); p = math.asin(max(-1, min(1, d.z)))
    hd.rotation_euler = Euler((0, 0, 0)); hd.rotation_euler = (Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(-p, 3, 'X')).to_euler()
    for i, n in enumerate(e['arms']): q = bpy.data.objects[n]; b = math.sin(t * 6.283 + i * 1.9 + len(e.name)) * 9 * (1 - still) if q['up'] else 0; q.rotation_euler = (math.radians((62 * still if q['up'] else 0) + b), 0, 0)
    f = Matrix.Rotation(yaw, 3, 'Z') @ Vector((math.sin(a), -math.cos(a), 0)); x = Vector((0, 0, 1)).cross(f); r = Matrix.Rotation(math.radians(lean), 3, x) @ Matrix.Rotation(yaw, 3, 'Z'); e.rotation_euler = r.to_euler()

# ---------- toys ----------
PAINT = dict(red=(.55, .035, .03), blue=(.05, .13, .34), cream=(.72, .64, .47), green=(.06, .22, .10), yellow=(.78, .48, .08), brown=(.20, .085, .03), white=(.74, .72, .66), black=(.02, .02, .022), pink=(.70, .34, .30))
def paint(c, rough=.38): return plain('paint ' + c, PAINT[c], rough)
def horse(name, loc, rot=0, scale=1.0, coll=None, coat='white', trim='red', rock=0.0):
    'a rocking horse, looks along +x'
    with at(name, loc, (0, rock, rot), scale, coll) as e:
        P = [((0, 0, .63), (.31, .125, .145)), ((.19, 0, .66), (.15, .125, .165)), ((-.22, 0, .66), (.16, .135, .155)), ((.22, 0, .70), (.40, 0, 1.00), .115, .070), ((.40, 0, 1.02), (.585, 0, .895), .072, .045), ((.43, 0, 1.0), (.08, .055, .075)), ((.36, -.035, 1.08), (.355, -.045, 1.16), .02, .006), ((.36, .035, 1.08), (.355, .045, 1.16), .02, .006)]
        for s_ in (-1, 1): P += [((.20, s_ * .075, .58), (.40, s_ * .10, .40), .065, .038), ((.40, s_ * .10, .40), (.43, s_ * .13, .19), .036, .030), ((-.24, s_ * .08, .60), (-.36, s_ * .11, .40), .075, .038), ((-.36, s_ * .11, .40), (-.46, s_ * .13, .19), .036, .030)]
        blob(name, P, paint(coat, .3), .014, 4); dk = paint('black', .8)
        blob(name + ' mane', [((.30 - .02 * k, 0, 1.10 - .075 * k), (.055, .030, .065)) for k in range(6)] + [((.40, 0, 1.105), (.05, .028, .035)), ((-.37, 0, .74), (-.52, 0, .60), .035, .045), ((-.52, 0, .60), (-.56, 0, .34), .045, .012)], dk, .014, 2)
        blob(name + ' saddle', [((-.02, 0, .735), (.16, .128, .055)), ((-.14, 0, .79), (.03, .10, .05))], paint(trim, .35), .012, 2); B(name + ' girth', (-.03, -.133, .55), (.03, .133, .74), paint(trim, .35))
        for s_ in (-1, 1):
            v, f = [], []; n = 16
            for k in range(n + 1): x = -.72 + 1.44 * k / n; z = .02 + .17 * (x / .72) ** 2; v += [(x, s_ * .13 - .02, z), (x, s_ * .13 + .02, z), (x, s_ * .13 + .02, z + .055), (x, s_ * .13 - .02, z + .055)]
            for k in range(n): f += [(k * 4 + a, k * 4 + (a + 1) % 4, k * 4 + 4 + (a + 1) % 4, k * 4 + 4 + a) for a in range(4)]
            M(name + ' rocker', v, f + [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)], paint(trim, .35)); ball(name + ' eye', (.465, s_ * .058, 1.02), .012, dk)
        for x in (-.46, .43): B(name + ' slat', (x - .04, -.17, .135), (x + .04, .17, .165), paint(trim, .35))
        M(name + ' rein', [(.545, -.052, .93), (.545, -.052, .915), (.10, -.12, .77), (.10, -.12, .79)], [(0, 1, 2, 3)], paint(trim, .5))
    return e
def bear(name, loc, rot=0, scale=1.0, coll=None, mat=None):
    'a sitting bear, looks along -y, about 0.42 m'
    m = mat or tex('curly_teddy_natural', .35, rough=1.0, tint=(.75, .42, .20)); d = paint('black', .3)
    with at(name, loc, rot, scale, coll) as e:
        blob(name, [((0, 0, .13), (.10, .09, .13)), ((0, -.01, .30), (.085, .08, .078)), ((-.068, .005, .365), .032), ((.068, .005, .365), .032), ((-.05, -.05, .05), (-.09, -.20, .045), .042, .042), ((.05, -.05, .05), (.09, -.20, .045), .042, .042), ((-.09, -.01, .20), (-.13, -.10, .10), .032, .030), ((.09, -.01, .20), (.13, -.10, .10), .032, .030)], m, .010, 3)
        ball(name + ' snout', (0, -.085, .28), .036, plain('snout', (.55, .38, .22), .9)); ball(name + ' nose', (0, -.122, .29), .012, d); [ball(name + ' eye', (x, -.078, .325), .010, d) for x in (-.03, .03)]
    return e
def doll(name, loc, rot=0, scale=1.0, coll=None, dress='blue', hair=(.35, .16, .05), tilt=(0, 0)):
    'a sitting porcelain doll, looks along -y, about 0.45 m'
    with at(name, loc, (tilt[0], tilt[1], rot), scale, coll) as e:
        L(name + ' dress', [(0, 0), (.15, 0), (.155, .02), (.10, .12), (.055, .20), (.065, .27), (.02, .29)], (0, 0, 0), paint(dress, .8), n=16); sk = plain('porcelain', (.72, .55, .45), .2); blob(name + ' face', [((0, 0, .36), (.055, .055, .064))], sk, .008, 1)
        blob(name + ' hair', [((0, .018, .375), (.066, .062, .068)), ((-.058, .02, .32), (-.065, .015, .25), .022, .016), ((.058, .02, .32), (.065, .015, .25), .022, .016)], plain(name + ' hair', hair, .6), .008, 2)
        for x in (-1, 1): blob(name + ' limb', [((x * .06, 0, .25), (x * .12, -.07, .15), .018, .014)], sk, .007, 1); blob(name + ' leg', [((x * .04, -.12, .03), (x * .06, -.24, .03), .020, .018)], paint('white'), .008, 1); ball(name + ' eye', (x * .02, -.052, .37), .007, paint('black'))
    return e
def blocks(name, loc, rot=0, coll=None, tower=True, seed=0, s=.075, spread=.5, n=7):
    'wooden building blocks: a tower, or scattered'
    R = random.Random(seed); C = ('red', 'blue', 'yellow', 'green', 'cream')
    with at(name, loc, rot, 1, coll) as e:
        if tower:
            for k, (x, y, z, r) in enumerate([(0, 0, 0, 4), (.082, .01, 0, -6), (.03, .085, 0, 12), (.035, .015, 1, 20), (.06, .05, 1, -12), (.045, .03, 2, 35)]):
                with at(name, (x, y, z * s), r): B(name, (-s / 2, -s / 2, 0), (s / 2, s / 2, s), paint(C[k % 5]), bevel=.004)
        for k in range(n):
            with at(name, (R.uniform(-spread, spread), R.uniform(-spread, spread), 0), R.uniform(0, 90)): B(name, (-s / 2, -s / 2, 0), (s / 2, s / 2, s), paint(C[(k + seed) % 5]), bevel=.004)
    return e
def toyball(name, c, r, coll=None, a='red', b='cream'):
    'a striped ball'
    v = []; f = []; n, m = 24, 10
    for j in range(m + 1): t = math.pi * j / m; v += [(c[0] + r * math.sin(t) * math.cos(6.2832 * i / n), c[1] + r * math.sin(t) * math.sin(6.2832 * i / n) * .8 + r * math.cos(t) * .6, c[2] + r * math.cos(t) * .8 - r * math.sin(t) * math.sin(6.2832 * i / n) * .6) for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)]; o = M(name, v, f, paint(a, .25), coll, smooth=True); o.data.materials.append(paint(b, .25))
    for k, p in enumerate(o.data.polygons): p.material_index = (k % n) // 4 % 2
    return o
def top(name, loc, rot=(0, 0, 0), coll=None, s=1.0):
    with at(name, loc, rot, s, coll) as e: L(name, [(0, 0), (.008, .01), (.03, .04), (.085, .085), (.09, .10)], mat=paint('red', .2)); L(name, [(.09, .10), (.07, .125), (.045, .135)], mat=paint('yellow', .2)); L(name, [(.045, .135), (.012, .15), (.010, .24), (.018, .25), (0, .26)], mat=paint('blue', .2))
    return e
def drum(name, loc, rot=0, coll=None, r=.14, h=.18):
    with at(name, loc, rot, 1, coll) as e:
        L(name, [(0, .01), (r, .01), (r, h - .01), (0, h - .01)], mat=paint('red')); L(name + ' skin', [(0, h), (r - .01, h), (r - .01, h - .02)], mat=paint('cream', .7)); [L(name + ' hoop', [(r, z), (r + .010, z), (r + .010, z + .022), (r, z + .022)], mat=paint('blue')) for z in (0, h - .02)]
        n = 12; v = [((r + .004) * math.cos(6.2832 * k / n), (r + .004) * math.sin(6.2832 * k / n), .025 if k % 2 else h - .025) for k in range(n)]
        for k in range(n): a, b = Vector(v[k]), Vector(v[(k + 1) % n]); u = Vector((0, 0, .006)); M(name + ' cord', [tuple(a - u), tuple(a + u), tuple(b + u), tuple(b - u)], [(0, 1, 2, 3)], paint('cream', .7))
    return e
def train(name, loc, rot=0, coll=None, s=1.0, wagons=2):
    'a wooden train, runs along +x'
    with at(name, loc, rot, s, coll) as e:
        def wheels(x, r=.028):
            for y in (-1, 1): w = L(name + ' wheel', [(0, -.008), (r, -.008), (r, .008), (0, .008)], mat=paint('black', .4), n=14); w.rotation_euler = (math.radians(90), 0, 0); w.location = (x, y * .052, r)
        B(name, (-.11, -.045, .035), (.13, .045, .06), paint('green')); o = L(name + ' boiler', [(0, -.01), (.040, 0), (.040, .13), (0, .14)], mat=paint('green'), n=16); o.rotation_euler = (0, math.radians(90), 0); o.location = (-.01, 0, .10); B(name + ' cab', (-.11, -.045, .06), (-.02, .045, .165), paint('red')); B(name + ' roof', (-.125, -.055, .165), (-.01, .055, .178), paint('black')); L(name + ' chimney', [(.012, 0), (.012, .05), (.022, .075), (0, .075)], (.09, 0, .135), paint('black')); [wheels(x) for x in (-.07, .02, .09)]
        for k in range(wagons): x = -.29 - .23 * k; B(name + ' wagon', (x - .09, -.045, .035), (x + .09, .045, .10), paint(('yellow', 'blue', 'red')[k % 3])); [B(name + ' load', (x - .07 + .05 * q, -.03, .10), (x - .03 + .05 * q, .03, .13), paint(('cream', 'red', 'green')[q % 3])) for q in range(3)]; [wheels(x + q) for q in (-.05, .05)]; B(name + ' link', (x + .09, -.006, .045), (x + .14, .006, .055), paint('black'))
    return e
def dollhouse(name, loc, rot=0, coll=None, s=1.0, old=False):
    'the big house in small, front toward -y, about 1 m wide'
    wall_, roof, trim, dark = (plain('doll wall', (.62, .54, .40), .6), plain('doll roof', (.34, .06, .04), .6), paint('white'), plain('doll dark', (.02, .02, .03), .15)) if not old else (plain('doll wall old', (.36, .36, .36), .9), plain('doll roof old', (.15, .12, .13), .9), plain('doll trim old', (.45, .46, .48), .9), plain('doll dark', (.02, .02, .03), .15))
    with at(name, loc, rot, s, coll) as e:
        B(name, (-.45, -.20, 0), (.45, .20, .56), wall_); B(name + ' base', (-.52, -.27, -.03), (.52, .24, 0), trim); M(name + ' gable', [(-.45, -.20, .56), (.45, -.20, .56), (.45, .20, .56), (-.45, .20, .56), (-.45, 0, .84), (.45, 0, .84)], [(0, 4, 3), (1, 2, 5)], wall_)
        def roofing(y, tilt): return M(name + ' roof', [(-.50, y * .25, .52), (.50, y * .25, .52), (.50, 0, .87), (-.50, 0, .87), (-.50, y * .25, .545), (.50, y * .25, .545), (.50, 0, .90), (-.50, 0, .90)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4)], roof)
        if old:   # the front of the roof has slid down
            o = roofing(-1, 0); o.location = (.10, -.10, -.10); o.rotation_euler = (.15, .10, .06); roofing(1, 0)
        else: roofing(-1, 0); roofing(1, 0)
        B(name + ' front', (-.17, -.27, 0), (.17, -.20, .60), wall_); M(name + ' front gable', [(-.21, -.29, .58), (.21, -.29, .58), (0, -.29, .84), (-.21, 0, .58), (.21, 0, .58), (0, 0, .84)], [(0, 1, 2)], wall_); M(name + ' front roof', [(-.23, -.31, .57), (0, -.31, .87), (0, .0, .87), (-.23, .0, .57), (.23, -.31, .57), (.23, .0, .57)], [(0, 1, 2, 3), (1, 4, 5, 2)], roof)
        for x, z, w, h, y in [(-.32, .10, .13, .16, -.20), (.32, .10, .13, .16, -.20), (-.32, .35, .13, .15, -.20), (.32, .35, .13, .15, -.20), (0, .35, .14, .16, -.27)]: B(name + ' pane', (x - w / 2, y - .004, z), (x + w / 2, y, z + h), dark); [B(name + ' sash', (x + a, y - .010, z + b), (x + c, y - .003, z + d), trim) for a, b, c, d in ((-w / 2 - .012, -.012, w / 2 + .012, 0), (-w / 2 - .012, h, w / 2 + .012, h + .012), (-w / 2 - .012, 0, -w / 2, h), (w / 2, 0, w / 2 + .012, h), (-.005, 0, .005, h), (-w / 2, h * .5 - .005, w / 2, h * .5 + .005))]
        B(name + ' door', (-.05, -.278, .02), (.05, -.27, .21), plain('doll door', (.25, .05, .03), .4) if not old else dark); B(name + ' step', (-.08, -.33, 0), (.08, -.27, .02), trim); B(name + ' chimney', (.22, .02, .72), (.31, .11, .98), plain('doll brick', (.32, .12, .08), .8))
    return e
def star(name, c, r, mat, coll=None, face='y', turn=0.0, thread=0.0):
    p = [(math.cos(math.pi * k / 5 + 1.5708) * r * (1 if k % 2 == 0 else .42), math.sin(math.pi * k / 5 + 1.5708) * r * (1 if k % 2 == 0 else .42)) for k in range(10)]; a, b = math.cos(turn), math.sin(turn)
    o = M(name, [(c[0] + x * a, c[1] + x * b, c[2] + z) for x, z in p] + [(c[0] - b * .02, c[1] + a * .02, c[2]), (c[0] + b * .02, c[1] - a * .02, c[2])], [(k, (k + 1) % 10, 10) for k in range(10)] + [((k + 1) % 10, k, 11) for k in range(10)], mat, coll)
    if thread: B(name + ' thread', (c[0] - .0015, c[1] - .0015, c[2] + r), (c[0] + .0015, c[1] + .0015, c[2] + r + thread), paint('cream', .8), coll)
    return o
def paperchain(name, pts, coll='PAST', r=.05, colors=('red', 'cream', 'green', 'cream')):
    'rings of colored paper'
    P = [Vector(p) for p in pts]; tot = sum((b - a).length for a, b in zip(P, P[1:])); q = 0; k = 0; V = {c: ([], []) for c in colors}
    while q < tot:
        d = q
        for a, b in zip(P, P[1:]):
            l = (b - a).length
            if d <= l: c = a.lerp(b, d / l); t = (b - a).normalized(); break
            d -= l
        s = t.cross(Vector((0, 0, 1))).normalized(); u = s if k % 2 else t.cross(s); w = t.cross(u); v, f = V[colors[k % len(colors)]]; o = len(v); n = 12
        for i in range(n): e = t * math.cos(6.2832 * i / n) * r + u * math.sin(6.2832 * i / n) * r; v += [tuple(c + e - w * .014), tuple(c + e + w * .014)]
        f += [(o + 2 * i, o + 2 * i + 1, o + 2 * ((i + 1) % n) + 1, o + 2 * ((i + 1) % n)) for i in range(n)]; q += r * 1.55; k += 1
    return [M(name, *V[c], paint(c, .8), coll) for c in set(colors)]
def books(name, x0, x1, y, z, coll=None, seed=0, depth=.16, gap=.1):
    R = random.Random(seed); x = x0; C = [(.30, .04, .03), (.05, .10, .20), (.10, .20, .09), (.45, .28, .10), (.22, .10, .05), (.50, .42, .30)]
    while x < x1 - .03:
        w = R.uniform(.018, .045); h = R.uniform(.15, .23)
        if R.random() > gap: k = R.randrange(6); B(name, (x, y - depth, z), (x + w - .002, y, z + h), plain(f'book {k}', C[k], .6), coll)
        x += w
def louvers(name, w, h, mat, dark, coll=None, n=17, frame=.075, knob=None):
    'a wardrobe door with slats, hinge at the origin, along +x, front toward -y'
    B(name, (0, -.012, 0), (frame, .018, h), mat, coll, .004); B(name, (w - frame, -.012, 0), (w, .018, h), mat, coll, .004); [B(name, (frame, -.012, a), (w - frame, .018, b), mat, coll, .004) for a, b in ((0, .12), (h - .10, h), (h * .5 - .04, h * .5 + .04))]; B(name + ' dark', (frame, .030, .12), (w - frame, .034, h - .1), dark, coll)
    for a, b in ((.12, h * .5 - .04), (h * .5 + .04, h - .10)):
        k = max(3, round((b - a) / (h / (n + 4)))); s = (b - a) / k
        for i in range(k): z = a + (i + .5) * s; M(name + ' slat', [(frame, -.008, z - s * .42), (w - frame, -.008, z - s * .42), (w - frame, .020, z + s * .30), (frame, .020, z + s * .30), (frame, -.008, z - s * .42 - .008), (w - frame, -.008, z - s * .42 - .008), (w - frame, .020, z + s * .30 - .008), (frame, .020, z + s * .30 - .008)], [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0)], mat, coll)
    if knob: ball(name + ' knob', (w - frame / 2, -.035, h * .5), .020, knob, coll)
def canopy(name, cx, wall_y, z, half, reach, low, mat, coll=None, torn=0.0, seed=0):
    'cloth that falls from a crown on the wall to both sides of a bed head'
    for s in (-1, 1):
        v, f = [], []; nu, nt = 40, 34
        for j in range(nt + 1):
            for i in range(nu + 1):
                t, u = j / nt, i / nu; g = t ** .55; x = s * (.03 + .13 * u * (1 - t)) * (1 - g) + s * half * g; y = wall_y - .03 - (.20 * u) * (1 - g) - reach * u * t ** .8; k = .035 * t ** .5 * math.sin(u * 7 * 6.2832 + seed); v.append((cx + x + s * k, y + k * .4, z + (low - z) * t + .06 * math.sin(u * 9) * t))
        for j in range(nt):
            for i in range(nu):
                if torn:
                    n = noise.noise(Vector((i * .20, j * .07, seed + s))) * .5 + .5
                    if j / nt > 1 - torn * (.3 + .9 * n) or n > .80 - .10 * torn: continue
                a = j * (nu + 1) + i; f.append((a, a + 1, a + nu + 2, a + nu + 1))
        M(name, v, f, mat, coll, smooth=True)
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
def studio(shots, moon, on_lamp=None, on_moon=None, **k):
    '''bake() with one more mode for looking closely: see SHOT with NODES=.. writes $OUT/see.png, every picture twice as large; MODE string per picture: m moon, l lamp alone, s sum'''
    if not ARGV or ARGV[0] != 'see': return lib.bake(shots, moon, on_lamp, on_moon, **k)
    name = ARGV[1]; q = shots[name]; N = q['lamps']['nodes']; s = setup(int(os.environ.get('SPP', 48))); lamp = lamp_light(); bg = s.world.node_tree.nodes['Background']; out = os.environ['OUT']; cols = int(os.environ.get('COLS', 2)); big = int(os.environ.get('BIG', 2)); kinds = os.environ.get('KIND', 'ms'); P = []
    show('BOTH', 'PRESENT'); lamp.hide_render = True; moon.hide_render = False; bg.inputs[0].default_value = (.25, .42, 1, 1); bg.inputs[1].default_value = moon['sky']
    if on_moon: on_moon(name)
    m = shoot(q['cam'], out + '/_s'); P += [console(None, m)] if 'm' in kinds else []
    for i in [int(x) for x in os.environ.get('NODES', str(len(N) // 2)).split(',')]:
        show(*k.get('past', ('BOTH', 'PAST', 'GHOSTS'))); lamp.hide_render = False; moon.hide_render = True; bg.inputs[1].default_value = 0; lamp.location = N[i % len(N)]
        if on_lamp: on_lamp(name, i % len(N), N[i % len(N)])
        l = shoot(q['cam'], out + '/_s')
        if 'x' in kinds:   # what the live shadows will do: no lamp layer where a stand-in is between the lamp and the surface
            k = live_shadow(q['cam'], N[i % len(N)]); P += [console(l * k[..., None], m)]
        P += [console(l, m * 0)] if 'l' in kinds else []; P += [console(l, m)] if 's' in kinds else []
    P = [p.repeat(big, 0).repeat(big, 1) for p in P]; P += [P[0] * 0] * (-len(P) % cols); png(np.concatenate([np.concatenate(P[a:a + cols], 1) for a in range(0, len(P), cols)], 0), out + '/' + os.environ.get('NAME', 'see') + '.png'); print('## seen', len(P), len(N))
def live_shadow(cam, lamp):
    from mathutils.bvhtree import BVHTree
    s = bpy.context.scene; bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); T = []; O = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('stand-in')]; p0 = Vector(lamp)
    for o in O: e = o.evaluated_get(g); w = o.matrix_world; me = e.to_mesh(); T.append(BVHTree.FromPolygons([w @ v.co for v in me.vertices], [tuple(f.vertices) for f in me.polygons])); e.to_mesh_clear()
    m = cam.matrix_world; e = m.translation; f = cam.data.lens / cam.data.sensor_width * W; K = np.ones((H, W), np.float32); R = m.to_3x3()
    for y in range(H):
        for x in range(W):
            v = (R @ Vector(((x + .5 - W / 2) / f, -(y + .5 - H / 2) / f, -1))).normalized(); at_ = e.copy()
            for _ in range(60):
                hit, p, n, k, o, _m = s.ray_cast(g, at_, v)
                if not hit: break
                if o.original in O: break
                if o.original.visible_camera: d = p - p0; l = d.length; d /= l; K[y, x] = 0 if any(t.ray_cast(p0, d, l - .01)[0] for t in T) else 1; break
                at_ = p + v * .002
    return K
