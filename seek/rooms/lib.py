# SEEK room toolkit. Runs inside Blender 5.1:  Blender -b --python-exit-code 1 -P rooms/<room>.py -- [draft|moon|lamp|depth|all] [camera ...]
# A room script builds two versions of one room (collections PAST and PRESENT, plus BOTH), then calls bake(). See rooms/README.md.
import bpy, sys, os, json, math, time, urllib.request, numpy as np
from mathutils import Vector, Matrix, Euler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ASSETS = ROOT + '/assets'; BAKE = ROOT + '/bake'
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

# ---------- free CC0 assets from Poly Haven, cached in assets/ ----------
def _get(url, path):
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r = urllib.request.Request(url, headers={'User-Agent': 'asset-client'})
    with urllib.request.urlopen(r, timeout=120) as f, open(path + '.part', 'wb') as o: o.write(f.read())
    os.rename(path + '.part', path); return path
def _files(name):
    p = _get('https://api.polyhaven.com/files/' + name, f'{ASSETS}/{name}/files.json'); return json.load(open(p))
def fetch(name, res='1k'):
    'download a model as .blend with its textures, return the path'
    f = _files(name)['blend']; res = res if res in f else sorted(f)[0]; f = f[res]['blend']; d = f'{ASSETS}/{name}'
    for rel, i in f.get('include', {}).items():
        q = os.path.normpath(f'{d}/{rel}'); assert q.startswith(d); _get(i['url'], q)
    return _get(f['url'], f'{d}/{name}_{res}.blend')
def model(name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, coll=None, res='1k', height=None):
    'place a Poly Haven model. loc in meters, rot in degrees, height= scales it to that many meters. Returns an empty that carries it'
    path = fetch(name, res)
    with bpy.data.libraries.load(path) as (a, b): b.objects = a.objects
    objs = [o for o in b.objects if o and o.type in ('MESH', 'EMPTY', 'CURVE')]
    e = bpy.data.objects.new(name, None); (coll or COLL['BOTH']).objects.link(e)
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs: (coll or COLL['BOTH']).objects.link(o)
    bpy.context.view_layer.update()
    for o in objs:
        if o.type == 'MESH':
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
        if o.parent is None: o.parent = e
    e['lo'] = lo; e['hi'] = hi
    if height: scale = height / (hi.z - lo.z)
    e.location = loc; e.rotation_euler = Euler([math.radians(a) for a in rot]); e.scale = (scale,) * 3; return e

# ---------- materials ----------
def tex(name, size=2.0, res='1k', rough=None, tint=None, bump=1.0, val=1.0, sat=1.0, rot=0):
    'Poly Haven texture as a material, box mapped in world meters (size = meters per repeat)'
    key = f'{name}/{size}/{rough}/{tint}/{val}/{sat}/{rot}'
    if key in bpy.data.materials: return bpy.data.materials[key]
    f = _files(name); m = bpy.data.materials.new(key); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot)); L.new(g.outputs['Position'], mp.inputs[0])
    def img(kind, data):
        k = next((k for k in f if k.lower() == kind), None)
        if not k: return None
        r = f[k]; r = r.get(res) or r[sorted(r)[0]]; e = r.get('jpg') or r.get('png'); p = _get(e['url'], f'{ASSETS}/{name}/{os.path.basename(e["url"])}')
        n = N.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p, check_existing=True); n.projection = 'BOX'; n.projection_blend = .1; L.new(mp.outputs[0], n.inputs[0])
        if data: n.image.colorspace_settings.name = 'Non-Color'
        return n
    d = img('diffuse', False) or img('col_01', False) or img('col1', False); out = d.outputs[0]
    h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val; L.new(out, h.inputs['Color']); out = h.outputs[0]
    if tint:
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; L.new(out, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); out = x.outputs[2]
    L.new(out, b.inputs['Base Color']); r = img('rough', True)
    if rough is not None: b.inputs['Roughness'].default_value = rough
    elif r: L.new(r.outputs[0], b.inputs['Roughness'])
    dsp = img('displacement', True)
    if dsp and bump: u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .6 * bump; u.inputs['Distance'].default_value = .02; L.new(dsp.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal'])
    return m
def plain(name, color, rough=.7, metal=0.0, emit=0.0, **kw):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def picture(path, name=None, rough=.4, emit=0.0):
    'an image file on a surface through its UV map'
    m = bpy.data.materials.new(name or os.path.basename(path)); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    b = N['Principled BSDF']; L.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if emit: L.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    return m

# ---------- shapes ----------
COLL = {}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in ('BOTH', 'PAST', 'PRESENT', 'GHOSTS'): c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); COLL[n] = c
    s = bpy.context.scene; s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; return s
def mesh(name, verts, faces, mat=None, coll='BOTH', uvs=None, smooth=False, bevel=0):
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update(); o = bpy.data.objects.new(name, m); COLL[coll].objects.link(o)
    if uvs: l = m.uv_layers.new(); [setattr(l.data[i], 'uv', uv) for i, uv in enumerate(uvs)]
    if mat: m.materials.append(mat)
    if smooth: m.shade_smooth()
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    return o
def box(name, lo, hi, mat=None, coll='BOTH', bevel=0):
    (a, b, c), (d, e, f) = lo, hi; v = [(x, y, z) for z in (c, f) for y in (b, e) for x in (a, d)]
    return mesh(name, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat, coll, bevel=bevel)
def lathe(name, profile, loc, mat=None, coll='BOTH', n=24):
    'profile: [(radius, height), ...] turned round the vertical axis'
    v = [(loc[0] + r * math.cos(2 * math.pi * i / n), loc[1] + r * math.sin(2 * math.pi * i / n), loc[2] + z) for r, z in profile for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]; return mesh(name, v, f, mat, coll, smooth=True)
def shadow_only(o):
    'casts shadows from the lamp but is never seen (the ones who sit at the table)'
    for q in [o, *o.children_recursive]: q.visible_camera = False; q.visible_diffuse = False; q.visible_glossy = False; q.visible_transmission = False

# ---------- light ----------
LAMP = dict(color=(1.0, .56, .22), watts=38.0, radius=.055)   # one oil lamp, the same in every room
MOON = dict(color=(.42, .60, 1.0), strength=1.6, angle=1.2)
def lamp_light():
    d = bpy.data.lights.new('LAMP', 'POINT'); d.color = LAMP['color']; d.energy = LAMP['watts']; d.shadow_soft_size = LAMP['radius']; o = bpy.data.objects.new('LAMP', d); bpy.context.scene.collection.objects.link(o); return o
def moon_light(direction, strength=None, sky=.05):
    d = bpy.data.lights.new('MOON', 'SUN'); d.color = MOON['color']; d.energy = MOON['strength'] if strength is None else strength; d.angle = math.radians(MOON['angle']); o = bpy.data.objects.new('MOON', d)
    o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); o['sky'] = sky; return o

# ---------- cameras, lamp positions ----------
def camera(name, eye, target, lens=24.0, roll=0.0):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.clip_start = .05; c.clip_end = 500; o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    q = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, 'Z'); o.matrix_world = Matrix.Translation(eye) @ q; return o
def chain(points, step=.28):
    'lamp positions along a walk: a line through the points, one position every step meters'
    P = [Vector(p) for p in points]; out = [P[0]]; left = step
    for a, b in zip(P, P[1:]):
        d = (b - a).length; t = left
        while t <= d: out.append(a.lerp(b, t / d)); t += step
        left = t - d
    if (out[-1] - P[-1]).length > step * .3: out.append(P[-1])
    return dict(kind='chain', nodes=[list(p) for p in out])
LAMP_FWD, LAMP_RIGHT, LAMP_Z = .38, .18, 1.15   # where Vera's lamp is, seen from the point between her feet
def walk(feet, step=.28):
    'lamp positions for a walk of Vera along a line on the floor [(x, y), ...]: the lamp is ahead of her and to her right'
    F = [Vector((*p, 0)) for p in feet]; out = []
    for i, p in enumerate(F):
        a, b = F[max(i - 1, 0)], F[min(i + 1, len(F) - 1)]; d = (b - a).normalized(); r = Vector((d.y, -d.x, 0)); out.append(p + d * LAMP_FWD + r * LAMP_RIGHT + Vector((0, 0, LAMP_Z)))
    return dict(feet=[list(p) for p in feet], **chain(out, step))
def steps(n):
    'a sequence of n pictures that is not about where the lamp is (candles being lit one by one): on_lamp() sets the light for picture i'
    return dict(kind='steps', nodes=[[0, 0, -50]] * n)
def rect(name, o, u, v): 'a flat floor or wall rectangle (corner, edge, edge) that takes the live shadows'; return dict(name=name, o=list(o), u=list(u), v=list(v))
def grid(poly, z, step=.5):
    'lamp positions on a triangle grid that covers a floor area (polygon in x, y): the lamp can then go anywhere'
    P = poly; x0, x1 = min(p[0] for p in P), max(p[0] for p in P); y0, y1 = min(p[1] for p in P), max(p[1] for p in P); h = step * math.sqrt(3) / 2
    def inside(x, y):
        c = False
        for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
        return c
    nr = int((y1 - y0) / h) + 2; nc = int((x1 - x0) / step) + 3; pt = lambda r, c: (x0 + (c - .5 * (r & 1)) * step, y0 + r * h); tris = []; use = {}
    for r in range(nr):
        for c in range(nc):
            for t in ([(r, c), (r, c + 1), (r + 1, c + (0 if r & 1 else 1))], [(r + 1, c + (0 if r & 1 else 1) - 0), (r + 1, c + (0 if r & 1 else 1) - 1), (r, c)]):
                q = [pt(*k) for k in t]; m = (sum(a for a, _ in q) / 3, sum(b for _, b in q) / 3)
                if any(inside(*p) for p in q + [m]): tris.append([use.setdefault(k, len(use)) for k in t])
    return dict(kind='grid', step=step, nodes=[[*pt(*k), z] for k in use], tris=tris)

# ---------- rendering ----------
W, H = 320, 240
def setup(samples):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    c = s.cycles; c.device = 'GPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4
    s.render.use_persistent_data = True; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W * 2, H * 2, 100; s.view_settings.view_transform = 'Raw' if 'Raw' in [v.name for v in s.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; return s
def shoot(cam, path):
    'render, halve, keep linear light as float16 (240, 320, 3)'
    s = bpy.context.scene; s.camera = cam; t = path + '.exr'; s.render.filepath = t; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(t); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); os.unlink(t)
    a = a.reshape(h, w, 4)[::-1, :, :3].reshape(H, 2, W, 2, 3).mean((1, 3)); np.save(path, a.astype(np.float16)); return a
GAIN_LAMP, GAIN_MOON, SAT = 8.0, 7.0, 1.1    # the film's grade, the same numbers as tools/pack.py: change light in the scene, not here
DITHER = np.array([[-4, 0, -3, 1], [2, -2, 3, -1], [-3, 1, -4, 0], [3, -1, 2, -2]])
def look(a, gain):
    a = np.maximum(a * gain, 0); l = (a @ np.array([.2126, .7152, .0722], np.float32))[..., None]; a = np.maximum(l + (a - l) * SAT, 0); a = a * (1 + a / 9) / (1 + a)
    return np.clip(np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055), 0, 1)
def console(lamp, moon):
    'what the PlayStation will show: both layers cut to 32 shades with its dither, then added'
    d = np.tile(DITHER, (H // 4, W // 4))[..., None]; q = lambda a: np.clip(np.floor((a * 255 + d) / 8), 0, 31)
    return np.clip((q(look(lamp, GAIN_LAMP) * .9) if lamp is not None else 0) + q(look(moon, GAIN_MOON) * .8), 0, 31) / 31
def png(a, path):
    h, w = a.shape[:2]; i = bpy.data.images.new('p', w, h); b = np.ones((h, w, 4), np.float32); b[..., :3] = a[::-1]; i.pixels.foreach_set(b.ravel()); i.filepath_raw = path; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
def show(*names):
    for n, c in COLL.items(): c.hide_render = n not in names; c.hide_viewport = n not in names
def cam_json(cam):
    m = cam.matrix_world; f = cam.data.lens / cam.data.sensor_width * W; return dict(eye=list(m.translation), right=list(m.col[0][:3]), up=list(m.col[1][:3]), back=list(m.col[2][:3]), focal=f)
def bake(shots, moon, on_lamp=None, on_moon=None, samples=192, present=('BOTH', 'PRESENT'), past=('BOTH', 'PAST', 'GHOSTS')):
    '''shots: {name: dict(cam=, lamps=chain()|grid(), ...extra json)}. For every lamp position the PAST is rendered with only the lamp; the PRESENT once with only the moon.
    on_lamp(shot, i, position) may pose ghosts or doors before each picture. Finished files are kept: delete bake/<shot>/ files to redo them'''
    mode = ARGV[0] if ARGV else 'draft'; want = ARGV[1:]; s = setup(48 if mode == 'draft' else samples); lamp = lamp_light(); bg = s.world.node_tree.nodes['Background']
    for name, q in shots.items():
        if want and name not in want: continue
        d = f'{BAKE}/{name}'; os.makedirs(d, exist_ok=True); N = q['lamps']['nodes']; print(f'## {name}: {len(N)} lamp positions', flush=True)
        json.dump(dict(cam=cam_json(q['cam']), **q['lamps'], **{k: v for k, v in q.items() if k not in ('cam', 'lamps')}), open(d + '/shot.json', 'w'), indent=1)
        def moonlit(p):
            show(*present); lamp.hide_render = True; moon.hide_render = False; bg.inputs[0].default_value = (.25, .42, 1, 1); bg.inputs[1].default_value = moon['sky']
            if on_moon: on_moon(name)
            return shoot(q['cam'], p)
        def lamplit(i, p):
            show(*past); lamp.hide_render = False; moon.hide_render = True; bg.inputs[1].default_value = 0; lamp.location = N[i]
            if on_lamp: on_lamp(name, i, N[i])
            return shoot(q['cam'], p)
        if mode == 'draft':   # moon, three lamp positions and their sum, in one contact sheet
            m = moonlit(d + '/_d'); pick = [0, len(N) // 2, len(N) - 1] if len(want) == 0 or not os.environ.get('NODES') else [int(x) for x in os.environ['NODES'].split(',')]
            L = [lamplit(i, d + '/_d') for i in pick]; os.path.exists(d + '/_d.npy') and os.unlink(d + '/_d.npy')
            P = [console(None, m)] + [console(l, m) for l in L]; P += [P[0] * 0] * (len(P) & 1); png(np.concatenate([np.concatenate(P[k:k + 2], 1) for k in range(0, len(P), 2)], 0), d + '/draft.png'); print('## wrote', d + '/draft.png', flush=True); continue
        t = time.time()
        if mode in ('moon', 'all') and not os.path.exists(d + '/moon.npy'): png(console(None, moonlit(d + '/moon')), d + '/moon.png')
        if mode in ('lamp', 'all'):
            for i in range(len(N)):
                if not os.path.exists(f'{d}/n{i:03d}.npy'): lamplit(i, f'{d}/n{i:03d}'); print(f'## {name} {i + 1}/{len(N)} {time.time() - t:.0f} s', flush=True)
        if mode in ('depth', 'all'): depth(s, q['cam'], d, past)
def depth(s, cam, d, past):
    'distance along the view axis in meters, traced exactly at each picture dot, and which object it is (for walking behind things)'
    show(*past); bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); m = cam.matrix_world; e = m.translation; f = cam.data.lens / cam.data.sensor_width * W; Z = np.full((H, W), 999, np.float32); I = np.zeros((H, W), np.uint16); names = {}
    for y in range(H):
        for x in range(W):
            v = m.to_3x3() @ Vector(((x + .5 - W / 2) / f, -(y + .5 - H / 2) / f, -1)); at = e.copy(); far = 0
            for _ in range(60):
                hit, p, n, k, o, _m = s.ray_cast(g, at, v.normalized())
                if not hit: break
                if o.original.visible_camera and not o.original.get('see_through'): Z[y, x] = (p - e).dot(-m.col[2].to_3d()); I[y, x] = names.setdefault(o.original.name, len(names) + 1); break
                at = p + v.normalized() * .002
    np.savez_compressed(d + '/depth.npz', z=Z, id=I); json.dump({v: k for k, v in names.items()}, open(d + '/ids.json', 'w'), indent=0); print('## depth done', d, flush=True)
