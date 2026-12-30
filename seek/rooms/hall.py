# SEEK the hall: shots H1 (wide, free walk), H2 (her shadow on the long wall), H3 (down on the rug), GOLD (every light comes on). One room, four cameras.
# left wall x=0 (window, front door), back wall y=Y (tree, fireplace, clock), right wall x=X (stairs up to a landing with a tall window), front wall y=0 (portraits; H1 looks through it)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random, hashlib
import hallkit; from hallkit import *
s = reset(); X, Y, Z = 9.6, 9.0, 6.6; RUG = (5.05, 4.5); DOOR = (0, 5.9); TREE = (1.38, 7.72); FIRE = (4.3, 8.65); STAIR = (7.0, 5.0)
AP, NP = 'PAST', 'PRESENT'; pi2 = 2 * math.pi
OTHER = any(w.endswith('R') for w in ARGV[1:])      # H1R, H4R: when the count begins. Red paint outside the windows, and the front door is gone: wallpaper, as if there had never been one

# ---------- own shapes ----------
def fast(name, v, f, mat=None, coll='BOTH', smooth=False):
    'numpy arrays (n, 3) and (m, 3) of triangles'
    v, f = np.asarray(v, np.float32), np.asarray(f, np.int32); m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(len(f)) * 3); m.update(calc_edges=True); m.validate()
    o = bpy.data.objects.new(name, m); COLL[coll].objects.link(o); mat and m.materials.append(mat); smooth and m.shade_smooth(); return o
def tube(name, pts, r, mat=None, coll='BOTH', n=7, r2=None):
    P = [Vector(p) for p in pts]; v, f = [], []; k = len(P)
    for i, p in enumerate(P):
        d = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized(); a = d.cross(Vector((.21, .33, .92))).normalized(); b = d.cross(a); q = r + ((r2 if r2 is not None else r) - r) * i / (k - 1); v += [tuple(p + (a * math.cos(pi2 * j / n) + b * math.sin(pi2 * j / n)) * q) for j in range(n)]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]; return mesh(name, v, f, mat, coll, smooth=True)
def arch(name, place, r, thick, mat, coll):
    'the two corners that turn a square opening of width 2r into a round arch; place(u, d, v): along the wall, out of the room, up from the spring line'
    for sg in (-1, 1):
        pts = [(sg * r * math.cos(math.pi / 2 * i / 12), r * math.sin(math.pi / 2 * i / 12)) for i in range(13)]; v = [place(u, d, w) for d in (0, thick) for u, w in pts + [(sg * r * 1.001, r * 1.001)]]; n = 14
        mesh(name, v, [(i, i + 1, 13) for i in range(12)] + [(n + i + 1, n + i, n + 13) for i in range(12)] + [(i, n + i, n + i + 1, i + 1) for i in range(12)], mat, coll)
def link(o, loc, coll, rot=None, name=None):
    q = o.copy(); q.location = loc; q.name = name or o.name; COLL[coll].objects.link(q)
    if rot: q.rotation_euler = rot
    return q
def art(file, cell=None, cols=1, rows=1, dark=False):
    'a painting: one cell of a sheet. dark = what is left of it'
    m = bpy.data.materials.new(f'art {file} {cell} {dark}'); N, K = nodes(m); b = N['Principled BSDF']; t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{ART}/{file}', check_existing=True); u = N.new('ShaderNodeUVMap'); K.new(u.outputs[0], t.inputs[0]); c = t.outputs[0]
    h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .35 if dark else 1.05; h.inputs['Value'].default_value = .30 if dark else 1.5; K.new(c, h.inputs['Color']); c = h.outputs[0]
    if dark: c = mixc(N, K, 1.0, c, ramp(N, K, noisy(N, K, 5, 4, cell or 0), .40, .60, .05, 1.0), 'MULTIPLY')
    K.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85 if dark else .55; k = cell or 0; x, y = k % cols, rows - 1 - k // cols; e = .012; return m, [((x + e) / cols, (y + e) / rows), ((x + 1 - e) / cols, (y + e) / rows), ((x + 1 - e) / cols, (y + 1 - e) / rows), ((x + e) / cols, (y + 1 - e) / rows)]
def framed(name, loc, w, h, picture, wall, coll, tilt=0.0, frame=.09, torn=False):
    'a gilded frame on a wall: wall = "x" (left, looks to +x), "y" (back, looks to -y), "f" (front wall, looks to +y)'
    m, uv = picture; gold = GOLDLEAF if coll == AP else dusted(GOLDLEAF, .35, .35, .45)
    with at(name, loc, (0, tilt, {'x': 90, 'y': 0, 'f': 180}[wall]), 1.0, coll):
        for a, b, c, d in ((-w / 2 - frame, w / 2 + frame, h / 2, h / 2 + frame), (-w / 2 - frame, w / 2 + frame, -h / 2 - frame, -h / 2), (-w / 2 - frame, -w / 2, -h / 2, h / 2), (w / 2, w / 2 + frame, -h / 2, h / 2)): B(name + ' frame', (a, -.05, c), (b, 0, d), gold, coll, .02)
        if not torn: M(name + ' canvas', [(-w / 2, -.02, -h / 2), (w / 2, -.02, -h / 2), (w / 2, -.02, h / 2), (-w / 2, -.02, h / 2)], [(0, 1, 2, 3)], m, coll, uvs=uv)
        else:
            q = lambda a, b, d=.02: (-w / 2 + a * w, -d, -h / 2 + b * h); U = lambda a, b: (uv[0][0] + a * (uv[1][0] - uv[0][0]), uv[0][1] + b * (uv[3][1] - uv[0][1])); T = [[(0, 0), (1, 0), (1, .42), (.62, .30), (.40, .36), (0, .22)], [(0, 1), (0, .40), (.22, .55), (.35, .82), (.48, 1)], [(1, 1), (.62, 1), (.70, .78), (1, .66)]]
            for p in T: M(name + ' canvas', [q(*c, d=.02 + (.05 if 0 < c[0] < 1 and 0 < c[1] < 1 else 0)) for c in p], [tuple(range(len(p)))], m, coll, uvs=[U(*c) for c in p])
            M(name + ' back', [q(0, 0, .004), q(1, 0, .004), q(1, 1, .004), q(0, 1, .004)], [(0, 1, 2, 3)], plain('hollow', (.012, .012, .014), .9), coll)

# ---------- materials ----------
def damask():
    'the pale gold wallpaper of the hall, drawn here'
    p = ART + '/hall_damask.png'; n = 256
    if os.path.exists(p): return p
    y, x = np.mgrid[0:n, 0:n] / n; out = np.zeros((n, n))
    for cx, cy in ((.25, .5), (.75, 0), (.75, 1)):   # leaf shapes on a half drop repeat
        u, v = (x - cx) * 4, (y - cy) * 2; r = np.hypot(u, v * 1.15); a = np.arctan2(u, v); out = np.maximum(out, np.clip((.62 + .22 * np.cos(a * 6) + .16 * np.cos(a * 2) - r) * 9, 0, 1)); out = np.minimum(out, 1 - .8 * np.clip((.16 - np.abs(r - .30 - .06 * np.cos(a * 6))) * 30 - 3.6, 0, 1))
    w = np.abs((np.abs(((x + .5 * 0) % .5) - .25) * 4) - (.5 + .46 * np.cos(2 * np.pi * (y + .25 * 0)))); out = np.maximum(out, np.clip((.09 - w) * 18, 0, 1) * .8)
    g, m = np.array([.86, .77, .58]), np.array([.78, .66, .44]); png((g + (m - g) * out[..., None]).astype(np.float32), p); return p
WALLP = paper('hall paper', damask(), .8, rough=.6); WALLN = paper('hall paper ruin', damask(), .8, tint=(.72, .80, .86), val=.75, sat=.35, ruin=.55, damp=.62, plaster=(.36, .35, .34), seed=4)
WOOD = tex('dark_wood', 1.6, rough=.38, val=1.15, sat=1.05); WOODN = dusted(tex('dark_wood', 1.6, rough=.7, val=.9, sat=.4), .35, .5, .9); LIGHTWOOD = tex('oak_veneer_01', 1.4, rough=.4)
FLOORP = tex('herringbone_parquet', 2.4, rough=.56, val=.95, sat=1.1, bump=.3); FLOORN = tex('old_wood_floor', 2.2, rough=.55, val=.75, sat=.40)
GOLDLEAF = shiny('gold leaf', (.95, .64, .24), .38, .75); BRASS = shiny('brass', (.92, .62, .24), .28, .9); BRASSN = plain('old brass', (.16, .15, .13), .6, .5); MARBLE = tex('marble_01', 1.5, rough=.3, val=1.1); MARBLEN = dusted(MARBLE, .35, .3, .55)
RED = plain('red velvet', (.42, .018, .020), .85); REDN = plain('old velvet', (.075, .055, .065), .95); RIBBON = plain('ribbon', (.60, .02, .025), .45); CREAM = plain('cream', (.80, .70, .52), .7); PLASTER = plain('plaster', (.55, .52, .47), .9); PLASTERN = tex('damaged_plaster', 2.5, val=.75, sat=.3); SOOT = plain('soot', (.018, .015, .014), .95)
GREEN = plain('fir', (.030, .115, .040), .65); BARK = plain('bark', (.10, .065, .045), .9); DEAD = dusted(plain('dead fir', (.20, .17, .16), .95), .9, .8, 1.0); XTAL = plain('crystal', (.85, .88, .92), .06)

# ---------- walls, floor, ceiling ----------
WIN = (2.55, 4.15, .85, 4.7); LAND = (7.75, 9.15, 2.75, 4.7)     # left window, landing window: along, along, sill, spring line of the arch
D0, D1, DH = 5.0, 6.8, 2.75                                      # front door
SUNK = .32
for c, w, wd, pl in ((AP, WALLP, WOOD, PLASTER), (NP, WALLN, WOODN, PLASTERN)):
    r1, r2, rd = (WIN[1] - WIN[0]) / 2, (LAND[1] - LAND[0]) / 2, (D1 - D0) / 2
    wall('left wall', 'y', 0, 0, Y, 0, Z, w, -1, SUNK, [(WIN[0], WIN[1], WIN[2], WIN[3] + r1), (D0, D1, 0, DH + rd)][:1 if OTHER and c == NP else 2], c); wall('back wall', 'x', Y, 0, X, 0, Z, w, 1, SUNK, [(LAND[0], LAND[1], LAND[2], LAND[3] + r2)], c)
    arch('left wall', lambda u, d, v: (-d, (WIN[0] + WIN[1]) / 2 + u, WIN[3] + v), r1, SUNK, w, c); OTHER and c == NP or arch('left wall', lambda u, d, v: (-d, (D0 + D1) / 2 + u, DH + v), rd, SUNK, w, c); arch('back wall', lambda u, d, v: ((LAND[0] + LAND[1]) / 2 + u, Y + d, LAND[3] + v), r2, SUNK, w, c)
    wall('right wall', 'y', X, 0, Y, 0, Z, w, 1, SUNK, coll=c); front = wall('front wall', 'x', 0, 0, X, 0, Z, w, -1, SUNK, [(.55, 1.65, 0, 2.3)], c)
    wainscot('wainscot left', 'y', 0, 0, Y, 1.15, wd, 1, .66, [] if OTHER and c == NP else [(D0 - .12, D1 + .12)], c); wainscot('wainscot back', 'x', Y, 0, STAIR[0] + .1, 1.15, wd, -1, .66, [(3.15, 5.45)], c); wainscot('wainscot front', 'x', 0, 0, X, 1.15, wd, 1, .66, [(.42, 1.78)], c); wainscot('wainscot right', 'y', X, 0, STAIR[1], 1.15, wd, -1, .66, coll=c)
    for a, p, b, sd in (('y', 0, Y, 1), ('x', Y, X, -1), ('x', 0, X, 1), ('y', X, Y, -1)): cornice('cornice', a, p, 0, b, Z, CREAM if c == AP else pl, sd, 1.5, c); molding('rail', a, p, 0, b, [(0, 5.55), (.03, 5.55), (.03, 5.62), (0, 5.64)], wd, sd, c)
    box('floor', (0, 0, -.1), (X, Y, 0), FLOORP if c == AP else FLOORN, c); box('ceiling', (-.3, -.3, Z), (X + .3, Y + .3, Z + .1), pl, c)

# windows
NIGHT = plain('night glass', (.004, .006, .012), .08); NIGHT.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.12, .32, 1, 1); NIGHT.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .030
for nm, lo, hi, sill, top, plc in (('window left', WIN[0], WIN[1], WIN[2], WIN[3], 'x'), ('window landing', LAND[0], LAND[1], LAND[2], LAND[3], 'y')):
    w, h, r, c = hi - lo, top - sill, (hi - lo) / 2, (lo + hi) / 2; loc = (-.17, c, sill) if plc == 'x' else (c, Y + .17, sill); rot = 90 if plc == 'x' else 0; W1, W2 = plain('window paint', (.62, .56, .46), .5), plain('window ruin', (.10, .10, .11), .8)
    for coll, m in ((AP, W1), (NP, W2)):
        with at(nm, loc, rot, 1.0, coll):
            window(nm, w, h, 3, 6, m, False, [(0, 1), (2, 4), (1, 3), (2, 0)] if coll == NP else (), bar=.038, coll=coll)
            for k in range(1, 6): a = math.pi * k / 6; tube(nm, [(0, 0, h), (r * math.cos(a), 0, h + r * math.sin(a))], .018, m, coll, 5)
            for rr in (r - .03, r * .45): tube(nm, [(rr * math.cos(math.pi * k / 20), 0, h + rr * math.sin(math.pi * k / 20)) for k in range(21)], .035 if rr > r * .5 else .018, m, coll, 5)
    with at(nm, loc, rot, 1.0, AP):
        g = B(nm + ' night', (-w / 2, .02, 0), (w / 2, .03, h + r), NIGHT); g['see_through'] = True
        R = random.Random(3); fr = plain('frost', (.40, .47, .55), .8); ih = h / 6; iw = w / 3
        for k in range(6):
            for j in range(3):
                x0, z0 = -w / 2 + j * iw, k * ih; q = R.uniform(.10, .34) * (1.3 - k / 7); M('frost', [(x0, .015, z0), (x0 + iw * q * 1.3, .015, z0), (x0 + iw * q * .6, .015, z0 + ih * q * .3), (x0, .015, z0 + ih * q)], [(0, 1, 2, 3)], fr); M('frost', [(x0 + iw, .015, z0), (x0 + iw, .015, z0 + ih * q * .8), (x0 + iw * (1 - q * .5), .015, z0 + ih * q * .2), (x0 + iw * (1 - q), .015, z0)], [(0, 1, 2, 3)], fr)
    # the winter sky outside, only for the ruin
    m = bpy.data.materials.new('sky ' + nm); N, K = nodes(m); N.remove(N['Principled BSDF']); e = N.new('ShaderNodeEmission'); g = N.new('ShaderNodeNewGeometry'); x = N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Position'], x.inputs[0]); e.inputs[0].default_value = (.20, .40, 1, 1); K.new(ramp(N, K, x.outputs[2], 0, 6, .19, .075), e.inputs[1]); K.new(e.outputs[0], N['Material Output'].inputs[0])
    v = [(-7, -8, -2), (-7, 14, -2), (-7, 14, 9), (-7, -8, 9)] if plc == 'x' else [(2, Y + 7, -2), (16, Y + 7, -2), (16, Y + 7, 11), (2, Y + 7, 11)]
    if not OTHER: o = mesh('sky', v, [(0, 1, 2, 3)], m, NP); o.visible_shadow = False; o['see_through'] = True

# front door with a fanlight
def door(coll, m, ajar=0.0):
    w = D1 - D0; r = w / 2
    with at('front door', (-.14, (D0 + D1) / 2, 0), 90, 1.0, coll):
        for sg in (-1, 1):
            with at('door leaf', (sg * r, 0, 0), 0 if sg < 0 else 180, 1.0, coll): leaf('door leaf', r - .01, DH - .06, m, BRASS if coll == AP else BRASSN, coll)
        B('door bar', (-r, -.05, DH - .06), (r, .05, DH + .03), m, coll)
        for k in range(1, 6): a = math.pi * k / 6; tube('fanlight', [(0, 0, DH), (r * math.cos(a), 0, DH + r * math.sin(a))], .02, m, coll, 5)
        for rr in (r - .03, r * .5): tube('fanlight', [(rr * math.cos(math.pi * k / 20), 0, DH + rr * math.sin(math.pi * k / 20)) for k in range(21)], .035 if rr > r * .6 else .02, m, coll, 5)
    for a, b in ((D0 - .13, D0), (D1, D1 + .13)): box('door casing', (0, a, 0), (.03, b, DH), m, coll, .008)
    tube('door casing', [(.012, (D0 + D1) / 2 + (r + .065) * math.cos(math.pi * k / 24), DH + (r + .065) * math.sin(math.pi * k / 24)) for k in range(25)], .055, m, coll, 6)
door(AP, tex('dark_wood', 1.2, rough=.35, tint=(.75, .95, .80), val=1.1)); OTHER or door(NP, WOODN)
b = box('fanlight night', (-.13, D0, DH), (-.12, D1, DH + .9), NIGHT, AP); b['see_through'] = True
if not OTHER: box('night behind the door', (-.4, D0, 0), (-.33, D1, DH), SOOT, NP)

# ---------- stairs ----------
def stairs(coll):
    past = coll == AP; wd = WOOD if past else WOODN; x0, y0 = STAIR; n, rise, tr = 11, .17, .29; run = RED if past else dusted(plain('old runner', (.13, .05, .055), .95), .35, .6, .9); white = LIGHTWOOD if past else dusted(LIGHTWOOD, .3, .3, .55)
    for i in range(n):
        z, y = (i + 1) * rise, y0 + i * tr; e = y0 + n * tr if i < n - 1 else Y; box('stairs', (x0, y, 0 if i == 0 else z - rise - .01), (X, Y if i == n - 1 else y + tr + .02, z - .035), white, coll); box('stairs tread', (x0 - .05, y - .035, z - .035), (X, (Y if i == n - 1 else y + tr), z), wd, coll, .008)
        if i < n - 1 or True: box('stairs carpet', (x0 + .42, y - .045, z - rise if i else 0), (X - .45, y - .036, z), run, coll); box('stairs carpet', (x0 + .42, y - .045, z), (X - .45, (Y - .25 if i == n - 1 else y + tr), z + .012), run, coll)
        if past: box('stairs rod', (x0 + .38, y - .055, z - rise + .015), (X - .41, y - .043, z - rise + .032), BRASS, coll)
    lathe('stairs foot', [(0, 0), (.42, 0), (.42, .135), (.455, .137), (.455, .166), (0, .166)], (x0, y0 + .17, 0), tex('dark_wood', 1.6, rough=.7, val=1.1) if past else wd, coll, 28)
    H_ = n * rise; side = [(x0, y0 + .02, 0), (x0, Y, 0), (x0, Y, H_ - .05), (x0, y0 + (n - 1) * tr, H_ - .05)] + [q for i in range(n - 2, -1, -1) for q in ((x0, y0 + (i + 1) * tr + .02, (i + 1) * rise - .04), (x0, y0 + i * tr + .02, (i + 1) * rise - .04))]; mesh('stairs side', side, [tuple(range(len(side)))], wd, coll)
    for k in range(5):   # raised panels under the stairs
        a = y0 + .55 + k * .66; b = a + .54; t = lambda y: min(H_, (y - y0) / tr * rise) - .22
        if t(a) > .28: mesh('stairs side', [(x0 - d, y, z) for d in (0, .022) for y, z in ((a, .20), (b, .20), (b, t(b)), (a, t(a)))], [(4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2), (0, 1, 5, 4)], white if past else wd, coll)
    P = [(.026, 0), (.026, .10), (.014, .12), (.024, .18), (.030, .26), (.024, .40), (.013, .58), (.018, .66), (.026, .69), (.014, .72), (.022, .76), (.022, .86)]; o = lathe('baluster', P, (0, 0, 0), white, coll, 10); gone = {9, 10, 11, 12, 13, 16, 22, 23}; hx = x0 + .06; k = 0
    for i in range(n - 1):
        for h in (.25, .75):
            k += 1
            if past or k not in gone: link(o, (hx, y0 + (i + h) * tr, (i + 1) * rise), coll, None if past else (random.Random(k).uniform(-.05, .05), random.Random(k + 9).uniform(-.05, .05), 0))
    for i in range(7):
        k += 1
        if past or k not in gone: link(o, (hx, y0 + (n - 1) * tr + .17 + i * .15, H_), coll)
    o.location = (hx, y0 + (n - 1) * tr + .05, H_); rl = lambda t: Vector((hx, y0 + .02 + t * (n - 1) * tr, rise + .87 + t * (n - 1) * rise))
    def rail(a, b): d = b - a; q = Vector((0, 0, .035)); w = Vector((.045, 0, 0)); mesh('handrail', [tuple(p) for p in (a - w - q, a + w - q, a + w * .8 + q, a - w * .8 + q, b - w - q, b + w - q, b + w * .8 + q, b - w * .8 + q)], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], wd, coll, bevel=.012)
    top = rl(1); end = Vector((hx, Y, top.z))
    if past: rail(rl(0), top); rail(top, end)
    else:
        rail(rl(0), rl(.42)); rail(rl(.70), top); rail(top, end); a = Vector((5.9, 6.05, .05)); rail(a, a + Vector((.95, -.42, .03)))
        for i in range(4): q = link(o, (6.0 + i * .22, 5.85 + .11 * math.sin(i * 5), .035), coll, (math.radians(90), 0, 1.1 + i * 1.3))
    for y, z, h in ((y0 - .02, .17, 1.12), (y0 + (n - 1) * tr, H_ - .1, 1.25)):   # newel posts
        box('newel', (hx - .085, y - .085, z - .17), (hx + .085, y + .085, z + h), wd, coll, .012); box('newel', (hx - .115, y - .115, z + h), (hx + .115, y + .115, z + h + .05), wd, coll, .01); box('newel', (hx - .06, y - .092, z + .2), (hx + .06, y + .092, z + h - .2), white, coll, .01)
stairs(AP); stairs(NP); NEWEL = (STAIR[0] + .06, STAIR[1] - .02, 1.34)

# ---------- fireplace ----------
def fireplace(coll):
    past = coll == AP; m = MARBLE if past else MARBLEN; w = WALLP if past else WALLN; x, y = FIRE; a, b = x - 1.1, x + 1.1; ow, oh = .62, 1.02
    box('chimney breast', (a, y, 1.45), (b, Y, Z), w, coll); box('chimney breast', (a, y, 0), (x - ow, Y, 1.46), w, coll); box('chimney breast', (x + ow, y, 0), (b, Y, 1.46), w, coll); box('chimney breast', (x - ow, y, oh), (x + ow, Y, 1.46), w, coll)
    for p, q in ((x - ow, x - ow + .02), (x + ow - .02, x + ow)): box('firebox', (p, y - .02, 0), (q, Y + .25, oh), SOOT, coll)
    box('firebox', (x - ow, Y - .03, 0), (x + ow, Y, oh), SOOT, coll); box('firebox', (x - ow, y, oh - .02), (x + ow, Y + .25, oh), SOOT, coll); box('hearth', (a - .05, y - .62, 0), (b + .05, Y + .2, .05), m, coll, .012)
    for sg in (-1, 1): c = x + sg * (ow + .17); box('mantel', (c - .17, y - .14, .05), (c + .17, y, 1.12), m, coll, .012); box('mantel', (c - .20, y - .18, .05), (c + .20, y, .22), m, coll, .012); box('mantel', (c - .10, y - .165, .30), (c + .10, y - .13, 1.0), m, coll, .01); box('mantel', (c - .20, y - .18, 1.06), (c + .20, y, 1.20), m, coll, .012)
    box('mantel', (x - ow - .36, y - .12, oh), (x + ow + .36, y, 1.24), m, coll, .012); box('mantel', (x - .22, y - .16, oh - .05), (x + .22, y - .1, 1.22), m, coll, .012); box('mantel shelf', (a + .02, y - .30, 1.28), (b - .02, y, 1.35), m, coll, .014); box('mantel shelf', (a + .08, y - .23, 1.22), (b - .08, y, 1.29), m, coll, .012)
    R = random.Random(2)
    for i in range(5): q = -.32 + i * .16; tube('logs', [(x + q - .1, y + .10 + .05 * (i % 2), .12 + .06 * (i % 2)), (x + q + .22, y + .28, .16 + .07 * (i % 3))], .055, BARK if past else SOOT, coll, 8)
    for sg in (-1, 1): tube('andiron', [(x + sg * .38, y - .04, .05), (x + sg * .38, y - .04, .42)], .018, BRASS if past else BRASSN, coll); ball('andiron', (x + sg * .38, y - .04, .46), .045, BRASS if past else BRASSN, coll)
fireplace(AP); fireplace(NP)
framed('family portrait', (FIRE[0], FIRE[1], 2.55), 1.55, 1.16, art('hall_family.png'), 'y', AP, frame=.13); framed('family portrait', (FIRE[0] + .05, FIRE[1] - .02, 2.42), 1.55, 1.16, art('hall_family.png', dark=True), 'y', NP, tilt=7, frame=.13, torn=True)

# ---------- the rug and the great chandelier ----------
def rug(coll):
    past = coll == AP; m = bpy.data.materials.new('rug ' + coll); N, K = nodes(m); b = N['Principled BSDF']; t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ART + '/hall_rug.png', check_existing=True); u = N.new('ShaderNodeUVMap'); K.new(u.outputs[0], t.inputs[0]); h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = 1.1 if past else .38; h.inputs['Value'].default_value = 1.25 if past else .62; K.new(t.outputs[0], h.inputs['Color']); c = h.outputs[0]
    if not past: c = mixc(N, K, 1.0, c, ramp(N, K, noisy(N, K, 1.8, 5, 6), .38, .60, .22, .85), 'MULTIPLY'); c = mixc(N, K, ramp(N, K, noisy(N, K, 2.6, 5, 2), .56, .72, 0, .55), c, (.50, .56, .64))
    K.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; n = 72; r = 1.6; R = random.Random(8); k = [1 if past else (1 - .10 * max(0, noise.noise(Vector((math.cos(pi2 * i / n) * 2, math.sin(pi2 * i / n) * 2, 5)))) * 2) for i in range(n)]
    v = [(RUG[0], RUG[1], .018)] + [(RUG[0] + r * q * math.cos(pi2 * i / n), RUG[1] + r * q * math.sin(pi2 * i / n), .018) for i, q in enumerate(k)] + [(RUG[0] + r * q * math.cos(pi2 * i / n), RUG[1] + r * q * math.sin(pi2 * i / n), 0) for i, q in enumerate(k)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]; uv = [(.5 + (v[j][0] - RUG[0]) / (2 * r) * .985, .5 + (v[j][1] - RUG[1]) / (2 * r) * .985) for q in f for j in q]; return mesh('rug', v, f, m, coll, uvs=uv)
rug(AP); rug(NP)
FLAMES = []                      # every little light of GOLD: dict(group, order, light, flame, glow, watts)
CANDLE = (1.0, .66, .32)
def soft(name, color, strength, power=2.2):
    'a glow: a disc that only adds light, bright in the middle'
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); N, K = nodes(m); N.remove(N['Principled BSDF']); u = N.new('ShaderNodeUVMap'); l = N.new('ShaderNodeVectorMath'); l.operation = 'DISTANCE'; l.inputs[1].default_value = (.5, .5, 0); K.new(u.outputs[0], l.inputs[0]); r = ramp(N, K, l.outputs['Value'], 0, .5, 1, 0); p = N.new('ShaderNodeMath'); p.operation = 'POWER'; K.new(r, p.inputs[0]); p.inputs[1].default_value = power; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; K.new(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = strength; q.name = 'gain'
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); K.new(q.outputs[0], e.inputs[1]); t = N.new('ShaderNodeBsdfTransparent'); a = N.new('ShaderNodeAddShader'); K.new(e.outputs[0], a.inputs[0]); K.new(t.outputs[0], a.inputs[1]); K.new(a.outputs[0], N['Material Output'].inputs[0]); return m
EYE = Vector((8.1, -.4, 3.7))
FLAME = plain('flame', (1.0, .60, .20), .5, 0, .62); GLOW = soft('glow', (1.0, .46, .12), .26, 4.5)
_f = lathe('flame', [(.001, -.012), (.011, 0), (.014, .015), (.012, .035), (.006, .06), (.0005, .085)], (0, 0, 0), FLAME, AP, 8); _g = None
def lit(group, loc, watts=1.6, size=1.25, glow=.20):
    'a small flame with its own light'
    global _g
    f = link(_f, loc, AP, name='flame ' + group); f.scale = (size,) * 3; d = bpy.data.lights.new('l ' + group, 'POINT'); d.color = CANDLE; d.energy = watts; d.shadow_soft_size = .025; l = bpy.data.objects.new('l ' + group, d); COLL[AP].objects.link(l); l.location = Vector(loc) + Vector((0, 0, .05))
    if _g is None: _g = mesh('glow', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], GLOW, AP, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]); _g.hide_render = True
    c = Vector(loc) + Vector((0, 0, .03)); g = link(_g, c + (EYE - c).normalized() * .06, AP, name='glow ' + group); g.scale = (glow,) * 3; g.rotation_euler = (EYE - c).to_track_quat('Z', 'Y').to_euler()
    for o in (g, f): o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = False; o['see_through'] = True
    FLAMES.append(dict(group=group, light=l, flame=f, glow=g, watts=watts, size=size, order=len([q for q in FLAMES if q['group'] == group]))); return l
def chandelier(coll):
    past = coll == AP; m = BRASS if past else BRASSN; c = (0, 0, 0); R = random.Random(12); wax = cloth('wax', (.85, .78, .62), .5, .25)
    with at('chandelier', (RUG[0], RUG[1], 3.05), (0, 0, 0) if past else (11, -9, 20), 1.0, coll) as e:
        lathe('chandelier', [(0, -.12), (.03, -.10), (.055, -.05), (.03, 0), (.10, .06), (.13, .14), (.08, .22), (.04, .30), (.05, .45), (.09, .55), (.10, .62), (.05, .70), (.03, .85), (.045, .95), (.02, 1.05), (.0, 1.1)], c, m, coll, 20)
        for tier, (n, r, z0, z1) in enumerate(((12, .92, .12, .30), (6, .48, .60, .80))):
            for i in range(n):
                if not past and (tier, i) in ((0, 2), (0, 7), (0, 8), (1, 3)): continue
                a = pi2 * (i + .5 * tier) / n; d = Vector((math.cos(a), math.sin(a), 0)); up = Vector((0, 0, 1)); pts = [d * (.08 + (r - .08) * t) + up * (z0 + (z1 - z0) * t * t - .22 * math.sin(math.pi * t) * (1 - .35 * t)) for t in [k / 10 for k in range(11)]]; tube('chandelier', pts, .016, m, coll, 6); q = pts[-1]
                lathe('chandelier', [(.0, -.01), (.05, .0), (.065, .02), (.02, .02), (.016, .05)], tuple(q), m, coll, 12)
                if past or R.random() < .6: lathe('chandelier candle', [(0, .02), (.017, .02), (.017, .15 if past else .02 + R.random() * .08), (0, .15)], tuple(q), wax, coll, 8)
                if past: LATER.append((Vector((RUG[0], RUG[1], 3.05)) + q + up * .165, i + 12 * tier))
                for k in range(3 if past else 1): x = pts[4 + 3 * k if past else 7]; ball('chandelier drop', x + Vector((0, 0, -.07 - .02 * (k == 2))), .020, XTAL, coll, 1.9)
            if past:
                for i in range(n):   # strings of crystal between the arms and up to the crown
                    a, b = pi2 * (i + .5 * tier) / n, pi2 * (i + 1 + .5 * tier) / n; p, q = Vector((math.cos(a) * r, math.sin(a) * r, z1 - .02)), Vector((math.cos(b) * r, math.sin(b) * r, z1 - .02))
                    for k in range(1, 7): t = k / 7; ball('chandelier crystal', p.lerp(q, t) + Vector((0, 0, -.16 * math.sin(math.pi * t) / (1 + tier))), .015, XTAL, coll)
                    if i % 2 == tier:
                        for k in range(1, 9): t = k / 9; ball('chandelier crystal', p.lerp(Vector((0, 0, 1.0 if tier else .62)), t) + Vector((0, 0, -.20 * math.sin(math.pi * t))), .014, XTAL, coll)
        if not past:
            for k in range(4): a = k * 1.7 + .4; cobweb('chandelier web', (0, 0, .75), (math.cos(a) * .85, math.sin(a) * .85, -.45), (0, 0, .28), coll, 5, 5, k, .006)
    tube('chandelier chain', [(RUG[0], RUG[1], Z), (RUG[0], RUG[1], 4.1)] if past else [(RUG[0], RUG[1], Z), (RUG[0] - .10, RUG[1] - .12, 4.1)], .014, m, coll, 5); lathe('chandelier rose', [(.4, 0), (.38, -.05), (.2, -.08), (.05, -.16), (0, -.17)], (RUG[0], RUG[1], Z), PLASTER, coll, 24)
LATER = []; chandelier(AP); chandelier(NP)
for p, o in LATER: lit('chandelier', p, 1.7, 1.5, .26); FLAMES[-1]['order'] = o

# ---------- Christmas tree: whole and dead ----------
def fir(coll, loc, height, radius, seed, bare=False):
    R = np.random.default_rng(seed); V, F, n = [], [], 0; TV, TF, tn = [], [], 0; tips = []; TH = 2.6 if bare else 1.0
    def tri(p, q, r): nonlocal n; k = len(p); V.append(np.stack([p, q, r], 1).reshape(-1, 3)); F.append(np.arange(n, n + 3 * k).reshape(-1, 3)); n += 3 * k
    def stick(p, q, r0, r1):
        nonlocal tn; d = q - p; d = d / np.linalg.norm(d); a = np.cross(d, [.2, .3, .93]); a /= np.linalg.norm(a); b = np.cross(d, a); c = [np.cos(i * 2.094) * a + np.sin(i * 2.094) * b for i in range(3)]; TV.append(np.array([p + c[i] * r0 for i in range(3)] + [q + c[i] * r1 for i in range(3)])); k = tn; TF.append(np.array([(k, k + 1, k + 4), (k, k + 4, k + 3), (k + 1, k + 2, k + 5), (k + 1, k + 5, k + 4), (k + 2, k, k + 3), (k + 2, k + 3, k + 5)])); tn += 6
    base = np.array(loc, float); stick(base, base + [0, 0, height * .97], .055 * height / 4, .01); levels = 13 if bare else 25; z0 = .42
    for L_ in range(levels):
        t = (L_ + R.random() * .4) / levels; z = z0 + (height - z0 - .12) * t; r = radius * (1 - t) ** .86 + .06; m = int(7 + 9 * (1 - t)) if not bare else int(4 + 3 * (1 - t)); ph = R.random() * 6.28
        for i in range(m):
            a = ph + 6.283 * (i + R.uniform(-.25, .25)) / m; l = r * R.uniform(.84, 1.08); d = np.array([np.cos(a), np.sin(a), 0]); sd = np.array([-np.sin(a), np.cos(a), 0]); dr = (.36 if not bare else .75) * l * R.uniform(.8, 1.2); K_ = 7; lift = .10 * l if not bare else 0
            c = [base + [0, 0, z] + d * l * u + np.array([0, 0, -dr * u ** 1.4 + lift * u ** 4]) for u in np.linspace(0, 1, K_)]
            for p, q, k in zip(c, c[1:], range(9)): stick(p, q, TH * .010 * (1.15 - k / K_), TH * .010 * (1.15 - (k + 1) / K_))
            tips.append((t, a, c[-1], c[-2]))
            for k in range(1, K_ * 2):
                u = k / (K_ * 2); p = base + [0, 0, z] + d * l * u + np.array([0, 0, -dr * u ** 1.4 + lift * u ** 4]); w = l * .42 * (1.08 - u) + .05
                for sg in (-1, 1):
                    if bare and R.random() < .62: continue
                    e = sd * sg * .80 + d * .62; e = e / np.linalg.norm(e); q = p + e * w + np.array([0, 0, -w * (.22 if not bare else .45)]); stick(p, q, TH * .005, TH * .002); cnt = int((11 + w * 60) if not bare else (5 if R.random() < .15 else 0))
                    if cnt: s_ = R.random((cnt, 1)); o = p + (q - p) * s_; di = R.normal(size=(cnt, 3)) * [1, 1, .8] + (q - p) / w * .8; di /= np.linalg.norm(di, axis=1, keepdims=True); ln = R.uniform(.05, .085, (cnt, 1)); pw = np.cross(di, [.3, .2, .9]); pw /= np.linalg.norm(pw, axis=1, keepdims=True); tri(o - pw * .007, o + pw * .007, o + di * ln)
    fast('tree wood', np.concatenate(TV), np.concatenate(TF), BARK if not bare else DEAD, coll)
    if V: fast('tree', np.concatenate(V), np.concatenate(F), GREEN if not bare else DEAD, coll)
    return tips
tips = fir(AP, (*TREE, 0), 4.15, 1.30, 5); deadtips = fir(NP, (*TREE, 0), 3.7, 1.15, 6, True)
def stand(coll, m): lathe('tree stand', [(0, 0), (.34, 0), (.36, .05), (.30, .32), (.34, .36), (0, .36)], (*TREE, 0), m, coll, 20)
stand(AP, RIBBON); stand(NP, BRASSN); R = random.Random(21); toward = lambda a: math.cos(a - math.atan2(EYE.y - TREE[1], EYE.x - TREE[0]))
OR = [plain('orn red', (.62, .02, .03), .15), shiny('orn gold', (.98, .66, .22), .2, .8), plain('orn cream', (.85, .78, .62), .2), plain('orn blue', (.06, .12, .38), .15)]
cand = [q for q in tips if toward(q[1]) > -.15]; R.shuffle(cand); cand.sort(key=lambda q: q[0]); pick = [q for i, q in enumerate(cand) if i % 3 == 0][:44]
for t, a, p, q in pick:   # candles near the ends of the boughs, facing the room
    c = Vector(p * .7 + q * .3) + Vector((0, 0, .02)); lathe('tree candle', [(0, 0), (.028, .0), (.03, .012), (.010, .014), (.010, .095), (0, .10)], tuple(c), CREAM, AP, 8); lit('tree', c + Vector((0, 0, .105)), .75, 1.0, .17)
_t = [q for q in FLAMES if q['group'] == 'tree']; _f0 = min(_t[2:12], key=lambda q: (q['light'].location - EYE).length); _f0['order'], _t[0]['order'] = 0, _f0['order']     # the very first candle is one that everybody sees
for i, (t, a, p, q) in enumerate(q for q in cand if not any(q[2] is k[2] for k in pick)): ball('ornament', Vector(p) + Vector((0, 0, -.07)), .045 + .018 * ((i * 7) % 3) / 2, OR[(i * 5) % 4], AP)
for k in range(5):      # strings of gold beads
    z = .75 + k * .62; tt = (z - .42) / 3.6; r = 1.30 * (1 - tt) ** .86 * .93 + .05
    tube('beads', [(TREE[0] + r * (1 - .10 * u) * math.cos(w), TREE[1] + r * (1 - .10 * u) * math.sin(w), z - .16 * tt + .30 * u - .10 * abs(math.sin(w * 3.5))) for u, w in [(j / 60, k * 1.1 + pi2 * j / 60) for j in range(61)]], .013, OR[1], AP, 5)
def star(c, r, m):
    v = [tuple(c + Vector((0, 0, 0)))]; u = Vector((.75, .66, 0));
    for i in range(10): a = math.pi / 2 + math.pi * i / 5; q = r if i % 2 == 0 else r * .42; v.append(tuple(c + u * math.cos(a) * q + Vector((0, 0, math.sin(a) * q))))
    n = Vector((.66, -.75, 0)) * r * .25; v[0] = tuple(c + n); return mesh('tree star', v, [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)], m, AP)
STARM = plain('star', (1.0, .72, .28), .3, .6, .001); star(Vector((*TREE, 4.22)), .20, STARM); lit('star', Vector((*TREE, 4.2)) + Vector((.05, -.06, 0)), 2.0, .6, .42)
def present(x, y, w, d, h, m, rb, rot, z=0.0):
    with at('present', (x, y, z), rot, 1.0, AP): B('present', (-w / 2, -d / 2, 0), (w / 2, d / 2, h), m, bevel=.006); B('present', (-w / 2 - .004, -.025, 0), (w / 2 + .004, .025, h + .004), rb); B('present', (-.025, -d / 2 - .004, 0), (.025, d / 2 + .004, h + .004), rb); bow('present', (0, 0, h + .02), .16, rb, None, (0, -1, 0))
PM = [plain('wrap red', (.55, .03, .035), .5), plain('wrap cream', (.80, .70, .50), .6), plain('wrap green', (.05, .20, .09), .5), plain('wrap blue', (.05, .10, .30), .5), plain('wrap gold', (.75, .48, .14), .35)]
for q in ((2.45, 6.75, .52, .40, .30, 0, 4, 20), (2.0, 6.45, .36, .36, .36, 1, 0, -12), (2.85, 7.30, .42, .34, .22, 3, 4, 40), (1.45, 6.35, .44, .30, .20, 2, 0, 8), (2.42, 6.72, .34, .28, .20, 1, 2, 50, .30), (2.55, 7.85, .40, .40, .44, 2, 4, 10), (3.0, 6.85, .24, .24, .16, 4, 0, 25)): present(q[0], q[1], q[2], q[3], q[4], PM[q[5]], PM[q[6]], q[7], q[8] if len(q) > 8 else 0.0)
rubble('needles', .3, 2.9, 6.3, 8.8, 900, .035, DEAD, 3, near=(1.38, 7.5, .8), flat=.2)

# ---------- furniture ----------
def thing(name, loc, rot, coll, amount=.5, **k):
    e = put(name, loc, rot, coll=coll, **k)
    for o in list(e.children_recursive):
        if o.name.startswith('wdg'): bpy.data.objects.remove(o)
    return ruin(e, amount, .4, .55) if coll == NP else e
thing('vintage_grandfather_clock_01', (.32, 4.57, 0), 90, AP); thing('vintage_grandfather_clock_01', (.34, 4.55, 0), (0, 0, 84), NP)
thing('ArmChair_01', (5.95, 7.55, 0), -52, AP, height=1.18); thing('ArmChair_01', (5.75, 7.75, .52), (96, 0, -20), NP, height=1.18)
thing('Ottoman_01', (5.15, 7.20, 0), 30, AP, height=.42)
thing('side_table_tall_01', (6.55, 8.35, 0), 0, AP); thing('side_table_tall_01', (6.4, 8.0, .19), (90, 0, 30), NP)

# ---------- garlands, wreath, candles (past) ----------
with into(AP):
    g = GREEN; x, y = FIRE; hx = STAIR[0] - .02
    garland('garland mantel', [(x - 1.12, y - .32, .95), (x - 1.1, y - .32, 1.33)] + swag((x - 1.05, y - .32, 1.36), (x, y - .33, 1.36), .16) + swag((x, y - .33, 1.36), (x + 1.05, y - .32, 1.36), .16) + [(x + 1.1, y - .32, 1.33), (x + 1.12, y - .32, .95)], .085, AP, 1, mat=g, dens=900)
    for q in (-1.05, 0, 1.05): bow('bow', (x + q, y - .40, 1.36), .24, RIBBON)
    p0, p1 = Vector((hx, 5.05, 1.05)), Vector((hx, 5.05 + 10 * .29, 1.05 + 1.7)); n = 4
    for i in range(n): a, b = p0.lerp(p1, i / n), p0.lerp(p1, (i + 1) / n); garland('garland stairs', swag(a, b, .17), .080, AP, 10 + i, mat=g, dens=900); bow('bow', tuple(a + Vector((-.06, 0, 0))), .24, RIBBON, n=(-1, 0, 0))
    garland('garland landing', swag(p1, (hx, Y, p1.z), .14), .08, AP, 15, mat=g, dens=900); bow('bow', tuple(p1 + Vector((-.06, 0, 0))), .24, RIBBON, n=(-1, 0, 0))
    r = (D1 - D0) / 2 + .14; garland('garland door', [(.07, (D0 + D1) / 2 - r, 1.5)] + [(.07, (D0 + D1) / 2 - r * math.cos(math.pi * k / 24), DH + r * math.sin(math.pi * k / 24)) for k in range(25)] + [(.07, (D0 + D1) / 2 + r, 1.5)], .09, AP, 16, mat=g, dens=900); bow('bow', (.16, 5.9, DH + r), .34, RIBBON, n=(1, 0, 0))
    garland('wreath', [(-.04, 5.45 + .24 * math.cos(pi2 * k / 20), 1.75 + .24 * math.sin(pi2 * k / 20)) for k in range(21)], .075, AP, 17, mat=g, dens=1300); bow('bow', (.05, 5.45, 1.52), .22, RIBBON, n=(1, 0, 0)); garland('wreath', [(-.04, 6.35 + .24 * math.cos(pi2 * k / 20), 1.75 + .24 * math.sin(pi2 * k / 20)) for k in range(21)], .075, AP, 18, mat=g, dens=1300); bow('bow', (.05, 6.35, 1.52), .22, RIBBON, n=(1, 0, 0))
    for i in range(6): q = x - .82 + i * .33 + (.0 if i < 3 else -.02); h = (.16, .24, .32, .32, .24, .16)[i]; lathe('mantel candle', [(0, 0), (.045, 0), (.045, .015), (.012, .03), (.012, .06), (.022, .07), (.013, .072), (.013, .07 + h), (0, .075 + h)], (q, y - .13, 1.35), CREAM, AP, 10); lit('mantel', (q, y - .13, 1.35 + h + .08), .8, 1.1, .20)
def sconce(coll, wall, u, z):
    m = BRASS if coll == AP else BRASSN
    with at('sconce', (0, u, z) if wall == 'x' else (u, Y, z) if wall == 'y' else (u, 0, z), {'x': 90, 'y': 0, 'f': 180}[wall], 1.0, coll):
        L('sconce', [(0, -.16), (.03, -.14), (.06, 0), (.03, .14), (0, .18)], (0, -.012, 0), m)
        for sg in (-1, 1): tube('sconce', [(0, -.03, 0), (sg * .07, -.10, -.05), (sg * .14, -.14, -.01), (sg * .15, -.14, .04)], .011, m, coll, 6); L('sconce', [(0, 0), (.045, .01), (.03, .02), (.013, .02), (.013, .14 if coll == AP else .06), (0, .145 if coll == AP else .06)], (sg * .15, -.14, .04), CREAM if coll == AP else m, n=10)
    if coll == AP:
        for sg in (-1, 1): p = {'x': (.14, u + sg * .15, z + .19), 'y': (u - sg * .15, Y - .14, z + .19), 'f': (u + sg * .15, .14, z + .19)}[wall]; lit('sconce ' + wall, p, 1.6, 1.1, .24)
for c in (AP, NP):
    for q in (('x', 4.57, 3.15), ('x', 7.35, 2.35), ('y', 2.75, 2.35), ('y', 6.35, 2.35)): sconce(c, *q)
    for u in (4.35, 6.72): sconce(c, 'f', u, 2.35)
with at('candelabra', NEWEL, 0, 1.0, AP):
    L('candelabra', [(0, 0), (.09, 0), (.09, .02), (.03, .05), (.02, .12), (.035, .16), (.015, .20), (.015, .42), (0, .43)], (0, 0, 0), BRASS)
    for i in range(5): a = pi2 * i / 5; q = (math.cos(a) * .17, math.sin(a) * .17); (tube('candelabra', [(0, 0, .2), (q[0] * .6, q[1] * .6, .16), (*q, .28)], .010, BRASS, AP, 6), L('candelabra', [(0, 0), (.03, .01), (.011, .012), (.011, .13), (0, .135)], (*q, .28), CREAM, n=8))
    L('candelabra', [(.011, 0), (.011, .13), (0, .135)], (0, 0, .42), CREAM, n=8)
for i in range(6): lit('newel', Vector(NEWEL) + Vector((math.cos(pi2 * i / 5) * .17 * (i < 5), math.sin(pi2 * i / 5) * .17 * (i < 5), .42 if i < 5 else .56)), .8, 1.3, .20)
# velvet curtains
for sg in (-1, 1):
    with at('curtain', (.10, 3.35 + sg * .92, .02), 90, 1.0, AP): curtain('curtain', .85, 5.3, RED, 5, .06, (1.7, .5, sg), seed=4 + sg)
    with at('curtain', (.08, 3.35 + sg * .98, 1.0 if sg < 0 else .2), 90, 1.0, NP): curtain('curtain', .60, 4.3 if sg < 0 else 5.1, REDN, 5, .05, None, torn=.95, seed=9 + sg)
tube('curtain rod', [(.10, 2.2, 5.36), (.10, 4.5, 5.36)], .025, BRASS, AP)

# ---------- ruin ----------
WX = (WIN[0] + WIN[1]) / 2
drift('snow window', 0, 2.6, 1.6, 5.0, lambda x, y: .50 * math.exp(-(x / .75) ** 2 - ((y - WX) / .85) ** 2) + .05 * math.exp(-(x / 1.9) ** 2 - ((y - WX + .4) / 1.0) ** 2) - .025, rough=.05)
if not OTHER: drift('snow door', 0, 2.2, 4.6, 7.4, lambda x, y: .30 * math.exp(-(x / .55) ** 2 - ((y - 5.6) / .6) ** 2) + .04 * math.exp(-(x / 1.3) ** 2 - ((y - 5.7) / .8) ** 2) - .022, rough=.05, seed=3)
drift('snow stairs', 7.3, X, 7.9, Y, lambda x, y: .22 * math.exp(-((y - Y) / .5) ** 2 - ((x - 8.45) / .8) ** 2) - .015, z=1.875, rough=.04, seed=5)
B('snow sill', (-.30, WIN[0], WIN[2] - .02), (.10, WIN[1], WIN[2] + .07), SNOW(), NP, .03)
rubble('plaster', .2, 7, 6.9, 8.95, 150, .11, PLASTERN, 4, near=(3.3, 8.2, .55)); rubble('plaster', .2, 6.8, 1.0, 8.6, 110, .07, PLASTERN, 5); rubble('plaster', 6.0, 7.0, 7.0, 8.95, 70, .10, PLASTERN, 8, near=(6.6, 8.6, .35)); rubble('plaster', 0, 9, .05, 1.2, 160, .10, PLASTERN, 9)
for i, (ax, ps, u, z, w, h) in enumerate((('x', Y, 2.55, 3.9, .55, .9), ('x', Y, 2.35, 3.3, .40, .7), ('x', Y, 2.75, 4.5, .28, .5), ('x', Y, 6.15, 3.5, .62, .75), ('x', Y, 6.55, 3.05, .40, .5), ('x', Y, 5.9, 4.05, .34, .5), ('y', 0, 7.75, 4.1, .45, .8), ('y', 0, 8.0, 3.5, .33, .6))): lath('lath', ax, ps, u - w, u + w, z - h, z + h, WOODN, -1 if ax == 'x' else 1, 11 + i)
for i, (x, z, w, l) in enumerate(((5.75, 5.3, .5, 1.6), (6.7, 5.4, .45, 1.1), (2.6, 5.4, .55, 1.5), (.9, 5.5, .5, 1.3))): peel('paper strip', x, Y - .01, z, w, l, WALLN, seed=i, curl=.4)
cobweb('web', (0, Y, 5.4), (1.3, 0, 0), (0, 0, -1.2), seed=1, thick=.008); cobweb('web', (FIRE[0] - .62, FIRE[1] - .02, 1.0), (.55, 0, 0), (0, 0, -.45), seed=2, thick=.006); cobweb('web', (STAIR[0] + .06, 8.95, 2.75), (0, -.9, 0), (0, 0, -.7), seed=4, thick=.006)
for i in range(9): u = WIN[0] + .12 + i * .17; lathe('icicle', [(.018, 0), (.012, -.10 - .1 * ((i * 5) % 4) / 3), (.0, -.20 - .22 * ((i * 7) % 5) / 4)], (-.05, u, WIN[3] + .1), cloth('ice', (.55, .68, .8), .3, .5), NP, 7)
if not OTHER: bare_tree('outside tree', (-4.6, 5.2, -.8), 8.5, 5, plain('night bark', (.012, .014, .02), .9)); bare_tree('outside tree', (10.8, 13.5, -.8), 9.5, 8, plain('night bark', (.012, .014, .02), .9))
haze((.01, .01, .01), (X - .01, Y - .01, Z - .01), .016 if OTHER else .030, .45)
if not OTHER: fill('sky fill', (5.0, 1.2, 6.2), (4.2, 6.0, 0), (6, 3), 70); fill('stair moon', (8.45, 12.6, 9.4), (8.35, 6.4, .8), (.5, .5), 0)
sp = bpy.data.lights.new('stair moon', 'SPOT'); sp.energy = 0 if OTHER else 5200; sp.color = MOON['color']; sp.spot_size = math.radians(24); sp.spot_blend = .4; sp.shadow_soft_size = .12; so = bpy.data.objects.new('stair moon', sp); COLL[NP].objects.link(so); so.location = (9.3, 16.4, 11.4); so.rotation_euler = (Vector((8.2, 7.0, 1.2)) - so.location).to_track_quat('-Z', 'Y').to_euler()

def beam(name, loc, aim, watts, deg, blend=.5, size=.10):
    d = bpy.data.lights.new(name, 'SPOT'); d.energy = 0 if OTHER else watts; d.color = MOON['color']; d.spot_size = math.radians(deg); d.spot_blend = blend; d.shadow_soft_size = size; o = bpy.data.objects.new(name, d); COLL[NP].objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
beam('hole in the roof', (1.9, 7.3, 6.5), (1.35, 7.6, .4), 950, 34)
drift('snow tree', .1, 3.0, 6.4, 8.9, lambda x, y: .26 * math.exp(-((x - 1.4) / .7) ** 2 - ((y - 7.55) / .6) ** 2) - .03, rough=.05, seed=8)
# ---------- front wall as H2 sees it ----------
PORT = [(0, 8.6, 2.55), (1, 7.5, 2.55), (2, 5.95, 3.15), (3, 3.3, 2.55), (4, 2.2, 2.55)]
for k, u, z in PORT:
    framed(f'portrait {k}', (u, .0, z), .62, .82, art('hall_sheet.png', k, 3, 2), 'f', AP)
    if k != 4: framed(f'portrait {k}', (u, .0, z - (.05 if k % 2 else 0)), .62, .82, art('hall_sheet.png', k, 3, 2, dark=True), 'f', NP, tilt=(3, -9, 2, 5)[k], torn=k in (1, 2))

# where the boy hung there is only a pale patch now; his frame leans on the skirting
B('portrait patch', (2.2 - .40, .0, 2.55 - .50), (2.2 + .40, .004, 2.55 + .50), paper('hall paper pale', damask(), .8, tint=(.95, 1.0, 1.05), val=.95, sat=.45), NP); framed('portrait fallen', (2.55, .16, .52), .62, .82, art('hall_sheet.png', 4, 3, 2, dark=True), 'f', NP, tilt=12, torn=True)
for o in bpy.data.objects:
    if o.name.startswith('portrait fallen') and o.type == 'EMPTY': o.rotation_euler = (math.radians(-9), math.radians(7), math.radians(180))
# the door to the dining room
for c, m, op in ((AP, tex('dark_wood', 1.2, rough=.38, val=1.1), 0), (NP, WOODN, 52)):
    with at('side door', (1.1, 0, 0), 180, 1.0, c): casing('side door', 1.10, 2.3, WOOD if c == AP else WOODN, c, .20, .13, .03)
    with at('side door', (1.65, -.16, 0), 180 + op, 1.0, c): leaf('side door', 1.09, 2.28, m, BRASS if c == AP else BRASSN, c)
box('side door dark', (.4, -.75, -.05), (1.8, -.7, 2.5), SOOT); box('side door dark', (.4, -.75, -.05), (.45, -.3, 2.5), SOOT); box('side door dark', (1.75, -.75, -.05), (1.8, -.3, 2.5), SOOT); box('side door dark', (.4, -.75, 2.45), (1.8, -.3, 2.5), SOOT); box('side door dark', (.4, -.75, -.1), (1.8, -.32, 0), SOOT)
for i in range(5): a, b = 9.2 - i * 1.62, 9.2 - (i + 1) * 1.62; garland('garland front', swag((a, .09, 4.25), (b, .09, 4.25), .34, 14), .085, AP, 40 + i, mat=GREEN, dens=900); bow('bow front', (a, .18, 4.27), .32, RIBBON, n=(0, 1, 0))
bow('bow front', (1.1, .18, 4.27), .32, RIBBON, n=(0, 1, 0))
for i, (x, z, w, l) in enumerate(((4.7, 5.3, .5, 1.7), (7.9, 5.4, .45, 1.2), (1.9, 5.4, .55, 1.0))): peel('front paper strip', x, .01, z, w, l, WALLN, side=1, seed=20 + i, curl=.4)
# ---------- the family that is only seen as shadows ----------
def dancer(kind):
    P = {'man': [((0, 0, 1.66), (.10, .095, .135)), ((0, 0, 1.42), (0, 0, 1.55), .07, .05), ((0, -.17, 1.42), (0, .17, 1.42), .08, .08), ((0, 0, 1.36), (0, 0, 1.02), .19, .15), ((0, 0, 1.0), (-.07, 0, .72), .15, .20), ((0, -.09, .95), (.02, -.10, .06), .085, .06), ((0, .09, .95), (-.10, .11, .08), .085, .06), ((.02, .20, 1.40), (.32, .32, 1.30), .06, .05), ((.32, .32, 1.30), (.55, .28, 1.45), .05, .04), ((.02, -.20, 1.40), (.26, -.22, 1.18), .06, .05), ((.26, -.22, 1.18), (.42, -.08, 1.14), .05, .04)],
         'woman': [((0, 0, 1.54), (.085, .08, .12)), ((-.06, 0, 1.66), .075), ((0, 0, 1.32), (0, 0, 1.44), .055, .045), ((0, -.14, 1.32), (0, .14, 1.32), .06, .06), ((0, 0, 1.28), (0, 0, 1.03), .13, .09), ((0, 0, .98), (-.08, 0, .30), .12, .40), ((-.08, 0, .30), (-.12, 0, .08), .42, .47), ((.0, -.17, 1.31), (.24, -.30, 1.32), .05, .04), ((.24, -.30, 1.32), (.50, -.28, 1.45), .04, .035), ((0, .17, 1.31), (.22, .24, 1.36), .05, .04), ((.22, .24, 1.36), (.42, .14, 1.40), .04, .035)],
         'girl': [((0, 0, 1.24), (.085, .08, .11)), ((-.07, 0, 1.12), (-.13, 0, .82), .03, .02), ((0, 0, 1.05), (0, 0, 1.14), .045, .04), ((0, -.10, 1.04), (0, .10, 1.04), .055, .055), ((0, 0, 1.0), (0, 0, .82), .10, .085), ((0, 0, .80), (0, 0, .42), .10, .27), ((0, -.06, .42), (.03, -.06, .05), .045, .04), ((0, .06, .42), (-.10, .06, .10), .045, .04), ((0, -.12, 1.03), (.20, -.26, 1.16), .04, .03), ((.20, -.26, 1.16), (.34, -.20, 1.34), .03, .03), ((0, .12, 1.03), (.16, .30, 1.10), .04, .03), ((.16, .30, 1.10), (.34, .24, 1.26), .03, .03)],
         'boy': [((0, 0, 1.01), (.085, .08, .105)), ((0, 0, .84), (0, 0, .92), .045, .04), ((0, -.09, .83), (0, .09, .83), .05, .05), ((0, 0, .80), (0, 0, .56), .11, .10), ((0, -.06, .54), (.06, -.07, .05), .06, .045), ((0, .06, .54), (-.12, .07, .12), .06, .045), ((0, -.11, .82), (.18, -.22, .94), .04, .03), ((.18, -.22, .94), (.30, -.18, 1.10), .03, .03), ((0, .11, .82), (.16, .24, .92), .04, .03), ((.16, .24, .92), (.30, .20, 1.08), .03, .03)],
         'granny': [((.04, 0, 1.42), (.085, .08, .11)), ((-.03, 0, 1.51), .07), ((.02, 0, 1.22), (.04, 0, 1.32), .05, .045), ((.01, -.13, 1.21), (.01, .13, 1.21), .07, .07), ((0, 0, 1.18), (-.02, 0, .95), .15, .13), ((-.02, 0, .92), (-.04, 0, .10), .16, .34), ((.02, -.16, 1.20), (.24, -.20, 1.02), .05, .04), ((.24, -.20, 1.02), (.42, -.10, 1.10), .04, .035), ((.02, .16, 1.20), (.24, .22, 1.04), .05, .04), ((.24, .22, 1.04), (.42, .12, 1.12), .04, .035)]}[kind]
    P = [(p[0], p[1]) if len(p) == 2 else p for p in P]
    with at('dancer ' + kind, (0, 0, 0), 0, 1.0, 'GHOSTS') as e: blob('dancer ' + kind, P, None, .022, 5)
    shadow_only(e); return e
WANT = ARGV[1:]; MODE = ARGV[0] if ARGV else 'draft'
PAIRS = []
if not WANT or 'GOLD' in WANT:
    for a, b, c, r, turns, ph, gap in (('man', 'woman', (3.72, 3.05), .0, 1, .4, .30), ('girl', 'boy', (5.35, 2.05), .0, -1, 1.2, .36)): PAIRS.append((dancer(a), dancer(b), c, turns, ph, gap))
def keylight(name, loc, words):
    'a low warm light that throws one pair of dancers onto one wall only'
    d = bpy.data.lights.new(name, 'POINT'); d.color = (1.0, .52, .18); d.shadow_soft_size = .05; o = bpy.data.objects.new(name, d); COLL[AP].objects.link(o); o.location = loc; c = bpy.data.collections.new(name + ' takes'); L_ = [q for q in COLL[AP].objects if q.type == 'MESH' and any(q.name.startswith(w) for w in words)]
    for q in L_: c.objects.link(q)
    o.light_linking.receiver_collection = c; return o
KEYS = [(keylight('key back', (3.0, .3, .75), ('back wall', 'wainscot back', 'chimney', 'mantel', 'family', 'ArmChair', 'side_table', 'sconce', 'rail', 'garland mantel', 'newel', 'baluster', 'handrail', 'stairs')), 1080), (keylight('key left', (7.9, .25, .72), ('left wall', 'wainscot left', 'front door', 'door', 'floor', 'garland door', 'wreath', 'curtain', 'vintage', 'fanlight', 'window left', 'rug')), 640)]

# ---------- fire ----------
FIREM = bpy.data.materials.new('fire'); N, K = nodes(FIREM); N.remove(N['Principled BSDF']); e = N.new('ShaderNodeEmission'); g = N.new('ShaderNodeNewGeometry'); x = N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Position'], x.inputs[0]); rr = N.new('ShaderNodeValToRGB'); q = N.new('ShaderNodeMapRange'); K.new(x.outputs[2], q.inputs[0]); q.inputs[1].default_value = .1; q.inputs[2].default_value = .85; K.new(q.outputs[0], rr.inputs[0]); rr.color_ramp.elements[0].color = (1, .62, .20, 1); rr.color_ramp.elements[1].color = (1, .16, .02, 1); K.new(rr.outputs[0], e.inputs[0]); e.inputs[1].default_value = .60; K.new(e.outputs[0], N['Material Output'].inputs[0])
TONGUES = []
for i in range(9):
    o = lathe('fire', [(.03, 0), (.075, .10), (.07, .28), (.045, .55), (.018, .82), (.001, 1.0)], (0, 0, 0), FIREM, AP, 8); o.location = (FIRE[0] - .36 + i * .09, FIRE[1] + .14 + .07 * (i % 2), .16); o.visible_diffuse = o.visible_shadow = False; o['see_through'] = True; TONGUES.append(o)
fl = bpy.data.lights.new('fire', 'AREA'); fl.shape = 'RECTANGLE'; fl.size, fl.size_y = .8, .5; fl.color = (1.0, .42, .12); flo = bpy.data.objects.new('fire', fl); COLL[AP].objects.link(flo); flo.location = (FIRE[0], FIRE[1] - .05, .45); flo.rotation_euler = Vector((0, -1, .05)).to_track_quat('-Z', 'Y').to_euler(); flo.visible_camera = False
fg = mesh('fire glow', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], soft('fire glow', (1, .34, .07), .16, 2.6), AP, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]); fg.location = (FIRE[0], FIRE[1] - .35, .5); fg.rotation_euler = (EYE - fg.location).to_track_quat('Z', 'Y').to_euler(); fg.visible_diffuse = fg.visible_glossy = fg.visible_shadow = False; fg['see_through'] = True

# ---------- cameras, lights, bake ----------
cam = camera('H1', EYE, (4.05, 6.35, .60), lens=26)
cam2 = camera('H2', (5.1, 7.0, .95), (5.1, 0, 1.75), lens=27)
cam3 = camera('H3', (RUG[0], RUG[1] - 1.75, 4.55), (RUG[0], RUG[1] - .34, 0), lens=34)
moon = moon_light((.80, .145, -.58), 5.0, sky=.05)
OPEN = [(.95, 2.7), (2.4, 1.9), (4.0, 1.65), (5.2, 2.05), (6.4, 2.9), (6.5, 4.6), (6.05, 6.3), (4.7, 6.75), (3.4, 6.6), (2.75, 5.95), (.95, 5.85)]
FEET = [(.75, 5.80), (1.7, 5.75), (2.6, 5.95), (3.2, 5.85), (3.72, 5.42)]
SHADE = [rect('floor', (0, 0, 0), (X, 0, 0), (0, Y, 0)), rect('left wall', (0, 0, 0), (0, Y, 0), (0, 0, Z)), rect('back wall', (0, Y, 0), (STAIR[0], 0, 0), (0, 0, Z)), rect('chimney breast', (FIRE[0] - 1.1, FIRE[1], 1.36), (2.2, 0, 0), (0, 0, Z - 1.36))]
WALKABLE = [[.55, 2.6], [2.4, 1.75], [4.0, 1.6], [5.2, 2.05], [6.5, 3.0], [6.6, 4.3], [6.3, 6.5], [5.2, 6.8], [3.3, 7.1], [2.9, 6.1], [.55, 6.1]]
BLOCK = [[0, 6.15, 3.2, 9], [3.1, 7.9, 5.5, 9], [4.75, 6.75, 7, 9], [6.55, 4.4, X, 9], [0, 4.15, .75, 5.0], [0, 2.2, .35, 4.5]]
def clear(g):
    'the lamp cannot be inside the clock or the newel post: drop triangles there, move a node that only touches'
    bad = [i for i, n in enumerate(g['nodes']) if n[0] < .62 and abs(n[1] - 4.57) < .32]; T = [t for t in g['tris'] if not set(t) & set(bad)]; keep = sorted({i for t in T for i in t}); new = {i: k for k, i in enumerate(keep)}; N_ = [list(g['nodes'][i]) for i in keep]
    for n in N_:
        if abs(n[0] - .65) < .1 and abs(n[1] - 4.25) < .1: n[0] = .80
        if abs(n[0] - 7.06) < .30 and abs(n[1] - 4.98) < .30: n[0], n[1] = 6.78, 4.72
    return dict(g, nodes=N_, tris=[[new[i] for i in t] for t in T])
H3L = walk([(RUG[0] - 3.0, RUG[1]), (RUG[0], RUG[1])], .27); H3N = len(H3L['nodes'])
for t in (.25, .5, .75, 1.0): a = Vector((RUG[0] + LAMP_FWD, RUG[1] - LAMP_RIGHT, LAMP_Z)); H3L['nodes'].append(list(a.lerp(Vector((RUG[0] + .27, RUG[1] - .07, 1.45)), t)))   # she lifts the lamp to her face
shots = {'H1': dict(cam=cam, lamps=clear(grid(OPEN, 1.15, .60)), feet=[list(p) for p in FEET], walk=WALKABLE, blockers=BLOCK, rug=list(RUG), door=list(DOOR), receivers=SHADE),
         'H2': dict(cam=cam2, lamps=walk([(9.1, 2.0), (1.15, 2.0)], .33), receivers=[rect('floor', (0, 0, 0), (X, 0, 0), (0, Y, 0)), rect('front wall', (0, 0, 0), (X, 0, 0), (0, 0, Z))]),
         'H3': dict(cam=cam3, lamps=H3L, lift_from=H3N, receivers=[rect('floor', (0, 0, 0), (X, 0, 0), (0, Y, 0))], rug=list(RUG)),
         'GOLD': dict(cam=cam, lamps=steps(40), rug=list(RUG), receivers=SHADE)}
if OTHER:       # the turn. H1R: the same camera as the golden hall, a moment later. H4R: she stands before the wall
    import red; moon.data.energy = 0; moon['sky'] = 0; red.sun((.80, .145, -.58), 38); red.sun((-.14, -.80, -.55), 44)
    PL = red.pane((-.40, WIN[0] - .6, .3), (0, 1, 0), 2.8, 5.7); PR = red.pane((LAND[0] - .45, Y + .40, 2.3), (1, 0, 0), 2.3, 3.9, shift=400); C_ = (1, .045, .02)
    red.GLOW += [fill('red glow left', (.45, 3.35, 3.0), (5.5, 4.4, .6), (1.5, 3.6), 26, color=C_), fill('red glow stairs', (8.45, 8.7, 4.2), (8.0, 5.0, 1.2), (1.2, 2.0), 12, color=C_), fill('front light', (5.0, 1.2, 6.2), (4.2, 6.0, 0), (6, 3), 7, color=(.62, .12, .22)), fill('wall light', (3.0, 7.2, 3.9), (0, 5.8, 1.9), (.35, .35), 22, color=(1, .07, .04))]
    r_, ym = (D1 - D0) / 2 + .14, (D0 + D1) / 2; dead = plain('withered', (.34, .27, .22), .95)       # what hung on the door still hangs there, withered, on the wallpaper
    garland('garland door old', [(.07, ym - r_, .9)] + [(.07, ym - r_ * math.cos(math.pi * k / 24), DH + r_ * math.sin(math.pi * k / 24)) for k in range(25)] + [(.07, ym + r_, .55)], .085, NP, 16, mat=dead, dens=620)
    for y_ in (5.45, 6.35): garland('wreath old', [(.07, y_ + .24 * math.cos(pi2 * k / 20), 1.75 + .24 * math.sin(pi2 * k / 20)) for k in range(21)], .07, NP, 17, mat=dead, dens=900); bow('bow old', (.15, y_, 1.52), .22, REDN, NP, n=(1, 0, 0))
    way = [[.95, 5.85], [5.05, 4.0], [6.5, 4.5], [8.2, 8.2]]
    shots = {'H1R': dict(cam=cam, lamps=steps(10), feet=way, rug=list(RUG), door=list(DOOR), outside=1, uneven=.13, receivers=SHADE, panes=[dict(PL, live=[0, 2.8, 0, 5.7], stride=2), dict(PR, live=[0, 2.3, 0, 3.9], stride=2)]),
             'H4R': dict(cam=camera('H4R', (4.4, 5.2, 1.5), (0, 5.25, 1.55), lens=30), lamps=steps(5), feet=[[.95, 5.85], [2.4, 5.0]], outside=1, uneven=.13, receivers=SHADE, panes=[dict(PL, live=[.5, 2.3, 2.2, 5.2], stride=1)])}
stand_ = standin() if os.environ.get('STAND') and MODE == 'draft' else None
lampw = LAMP['watts'] * 1.15
def smooth(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
GROUPS = {'tree': (0, 11, 0), 'star': (11, 11, 0), 'sconce x': (12, 14, 0), 'mantel': (13, 16, 0), 'sconce y': (15, 17, 0), 'newel': (16, 18, 0), 'sconce f': (18, 19, 0), 'chandelier': (23, 27, 0)}
def on_lamp(shot, i, pos):
    sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 64; gold = shot == 'GOLD'; lp = bpy.data.objects['LAMP']; lp.data.energy = 0 if gold else lampw * (.58 if shot == 'H3' else 1); lp.hide_render = gold; reach(lp, *((1.9, 6.2, .03) if shot == 'H1' else (2.4, 6.6, .06) if shot == 'H2' else (2.0, 5.5, .10)))
    hide_for(shot); loop = pi2 * (i - 28) / 12
    if stand_ and not gold: F = shots[shot].get('feet') or shots[shot]['lamps'].get('feet'); pose_standin(stand_, F, pos)
    for q in FLAMES:
        a, b, _ = GROUPS[q['group']]; n = max(1, len([k for k in FLAMES if k['group'] == q['group']]) - 1); born = a + (b - a) * q['order'] / n if b > a else a; on = gold and i >= born - 1e-6; young = 1.0 if i > born + .9 else .75; h = hash_(q['order'] + 31 * len(q['group'])); fk = 1 + (.10 * math.sin(loop * (1 + int(h * 2)) + h * 6.28))
        for k in ('light', 'flame', 'glow'): q[k].hide_render = not on
        q['light'].data.energy = (.01 if os.environ.get('SOLO') else 1) * q['watts'] * young * fk * DIM(i) * (3.2 - 2.2 * smooth(i / 6) if q['group'] == 'tree' and gold else 1); q['flame'].scale = (q['size'], q['size'], q['size'] * (1 + 1.2 * (fk - 1)))
    f = smooth((i - 19) / 4.5) if gold else 0; flick = 1 + .10 * math.sin(loop * 2 + 1) + .07 * math.sin(loop * 3 + 2.2); flo.hide_render = fg.hide_render = f <= 0; fl.energy = 60 * f * flick
    for j, o in enumerate(TONGUES): o.hide_render = f <= 0; k = hash_(j); w = (.42 + .30 * math.sin(math.pi * (j + .5) / 9)) * f; o.scale = (.9 + .2 * k, .9, max(.01, w * (.82 + .22 * math.sin(loop * (2 + j % 2) + k * 6.28)))); o.rotation_euler = (0, .12 * math.sin(loop * (1 + j % 3) + k * 9), 0)
    for o in bpy.data.materials['star'].node_tree.nodes:
        if o.type == 'BSDF_PRINCIPLED': o.inputs['Emission Strength'].default_value = .30 if gold and i >= 11 else .001
    NIGHT.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .030 if gold else .004
    kf = smooth((i - 26) / 2.0) if gold else 0; 
    for o, w in KEYS: o.data.energy = w * kf; o.hide_render = kf <= 0
    for a, b, c, turns, ph, gap in PAIRS:
        th = ph + turns * loop; u = Vector((math.cos(th), math.sin(th), 0)); bob = .03 * abs(math.sin(loop * 2 + ph))
        for e, sg in ((a, -1), (b, 1)):
            e.location = Vector((*c, bob)) + u * sg * gap; e.rotation_euler = (0, 0, th + (0 if sg < 0 else math.pi))
            for o in e.children_recursive: o.hide_render = not gold or i < 27
def reach(lamp, near, far, rest):
    'the hall is large: beyond the circle of the lamp the past fades and the ruin stays. Full light up to near meters, only rest of it from far on'
    if lamp.data.use_nodes and 'reach' in lamp.data.node_tree.nodes: m = lamp.data.node_tree.nodes['reach']
    else:
        lamp.data.use_nodes = True; N, K = lamp.data.node_tree.nodes, lamp.data.node_tree.links; e = next(n for n in N if n.type == 'EMISSION'); lp = N.new('ShaderNodeLightPath'); m = N.new('ShaderNodeMapRange'); m.name = 'reach'; m.interpolation_type = 'SMOOTHSTEP'; K.new(lp.outputs['Ray Length'], m.inputs[0]); K.new(m.outputs[0], e.inputs['Strength'])
    m.inputs[1].default_value = near; m.inputs[2].default_value = far; m.inputs[3].default_value = 1; m.inputs[4].default_value = rest
def hash_(i): return (math.sin(i * 12.9898 + 4.1) * 43758.5453) % 1.0
def DIM(i): return .02 if os.environ.get('SOLO') else 1 - .84 * smooth((i - 26) / 2.0)
def hide_for(shot):
    f = shot not in ('H1', 'GOLD', 'H1R')
    for o in bpy.data.objects:
        if o.get('front'): o.visible_camera = f
        if o.name.startswith('chandelier'): o.visible_camera = shot != 'H3'
        if o.name.startswith('rug'): o.visible_camera = shot != 'H2'; o.hide_render = shot == 'H2'     # a calm floor under the text there
wm = bpy.data.lights.new('window on the wall', 'SPOT'); wm.energy = 1900; wm.color = MOON['color']; wm.spot_size = math.radians(30); wm.spot_blend = .3; wm.shadow_soft_size = .012; wo = bpy.data.objects.new('window on the wall', wm); COLL[NP].objects.link(wo); wo.location = (9.9, 14.2, 6.9); wo.rotation_euler = (Vector((6.0, 0, 2.3)) - wo.location).to_track_quat('-Z', 'Y').to_euler(); wo.hide_render = True
def on_moon(shot): wo.hide_render = shot != 'H2'; bpy.context.scene.cycles.samples = 256 if MODE == 'draft' else 1500; hide_for(shot)
for o in bpy.data.objects:
    if o.name.startswith(('front wall', 'wainscot front', 'portrait', 'side door', 'garland front', 'bow front', 'front paper')) or (o.parent and o.parent.name.startswith(('portrait', 'side door', 'bow front'))) or o.name.startswith(('flame sconce f', 'glow sconce f')) or (o.name.startswith('sconce') and (o if o.parent is None else o.parent).location.y < .5): o['front'] = 1
def after_moon(): bpy.context.scene.cycles.samples = 48 if MODE == 'draft' else 192
_on = on_lamp
def on_lamp(shot, i, pos): after_moon(); _on(shot, i, pos)
def closer():
    'hi SHOT, NODES=picture (or moon), BOX=x0,y0,x1,y1 in console dots: that part of the picture four times as large, for checking'
    name = WANT[0]; q = shots[name]; s_ = setup(64); lamp_light(); N_ = q['lamps']['nodes']; i = os.environ.get('NODES', '0'); bg = s_.world.node_tree.nodes['Background']
    if i == 'moon': show('BOTH', NP); bg.inputs[0].default_value = (.25, .42, 1, 1); bg.inputs[1].default_value = moon['sky']; bpy.data.objects['LAMP'].hide_render = True; on_moon(name)
    else: show('BOTH', AP, 'GHOSTS'); moon.hide_render = True; bg.inputs[1].default_value = 0; bpy.data.objects['LAMP'].location = N_[int(i)]; on_lamp(name, int(i), N_[int(i)])
    x0, y0, x1, y1 = [float(k) for k in os.environ.get('BOX', '0,0,320,240').split(',')]; r = s_.render; r.resolution_percentage = 200; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 320, x1 / 320, 1 - y1 / 240, 1 - y0 / 240
    s_.camera = q['cam']; t = ROOT + '/out/sets/_h.exr'; r.filepath = t; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(t); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); png(look(a.reshape(h, w, 4)[::-1, :, :3], GAIN_MOON if i == 'moon' else GAIN_LAMP), ROOT + '/out/sets/hi.png'); print('## hi')
def peek():
    'look SHOT with NODES=..: the chosen pictures without the moonlit one, large contact sheet in out/sets/look.png'
    name = WANT[0]; q = shots[name]; s_ = setup(48); lamp_light(); N_ = q['lamps']['nodes']; show('BOTH', AP, 'GHOSTS'); moon.hide_render = True; s_.world.node_tree.nodes['Background'].inputs[1].default_value = 0; P = []; mo = f'{BAKE}/{name}/moon.npy' if os.environ.get('MOON') else None
    for i in [int(k) for k in os.environ.get('NODES', '0').split(',')]: bpy.data.objects['LAMP'].location = N_[i]; on_lamp(name, i, N_[i]); P.append(console(shoot(q['cam'], ROOT + '/out/sets/_l'), np.load(mo) if mo else np.zeros((H, W, 3))))
    P += [P[0] * 0] * (len(P) & 1); a = np.concatenate([np.concatenate(P[k:k + 2], 1) for k in range(0, len(P), 2)], 0); png(np.repeat(np.repeat(a, 2, 0), 2, 1), ROOT + '/out/sets/look.png'); print('## look')
if __name__ == '__main__' and WANT: hide_for(WANT[0])
if OTHER and __name__ == '__main__':
    def still(n): red.light(-1, 45); hide_for(n); bpy.context.scene.cycles.samples = 48 if MODE == 'draft' else 400
    def moving(n, i, p): red.light(i, 45); hide_for(n); bpy.context.scene.cycles.transparent_max_bounces = 64; bpy.context.scene.cycles.samples = 48 if MODE == 'draft' else 256
    bake(shots, moon, moving, still, present=('BOTH', NP), past=('BOTH', NP))
elif __name__ == '__main__': peek() if MODE == 'look' else closer() if MODE == 'hi' else bake(shots, moon, on_lamp, on_moon)
