# The four shots that run as film from the disc: NOTE (a scrap comes under her door), SHADOW (two shadows on the golden wall), CLOSET (on the floor of the closet: the other half, then the wall), DAYS (the music box, and what she adds).
# Blender -b -P rooms/movies.py -- NOTE [draft] [first last [step]]   -> bake/movies/NOTE/f0000.npy ... (linear light, 240 x 320 x 3). Times are seconds of the shot, 15 pictures a second
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, props, red; from lib import *; from props import *
NAME = ARGV[0]; DRAFT = 'draft' in ARGV; num = [int(a) for a in ARGV[1:] if a.isdigit()]; FPS = 15; LEN = dict(NOTE=20.6, SHADOW=9.2, CLOSET=17.4, DAYS=16.2)[NAME]; N = round(LEN * FPS)
s = reset(); C = ROOT + '/art/closet/'; BODY = np.load(ROOT + '/out/v7/bodies.npz'); [c.__setattr__('hide_render', False) for c in COLL.values()]
def smooth(t, a, b): t = min(1, max(0, (t - a) / (b - a))); return t * t * (3 - 2 * t)
def keys(t, *k):        # (time, value or vector) ...: soft from one to the next
    for (a, p), (b, q) in zip(k, k[1:]):
        if t < b: f = smooth(t, a, b); return Vector(p).lerp(Vector(q), f) if hasattr(p, '__len__') else p + (q - p) * f
    return Vector(k[-1][1]) if hasattr(k[-1][1], '__len__') else k[-1][1]
def noise(t, seed, f=1.0): return sum(math.sin(t * f * q * 2 * math.pi + seed * (i + 2.3) * 1.7) * w for i, (q, w) in enumerate(((.31, .5), (.73, .3), (1.37, .2))))
def floats(name, a):    # numpy -> image, untouched
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; b = np.ones((h, w, 4), np.float32); b[..., :3] = a if a.ndim == 3 else a[..., None]; i.pixels.foreach_set(b[::-1].ravel()); i.update(); return i
def sheet_mesh(name, w, h, img, place, curl, coll='BOTH'):
    'a piece of paper, bent a little; image with alpha over the whole sheet (w x h), only the part that is there is seen'
    nx, ny = 40, 24; V = []; U = []
    for j in range(ny + 1):
        for i in range(nx + 1): a, b = i / nx, j / ny; V.append(((a - .5) * w, (b - .5) * h, .0015 + curl(a, b))); U.append((a, b))
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    m = bpy.data.materials.new(name); K, L_ = nodes(m); t = K.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); b = K['Principled BSDF']; b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; L_.new(t.outputs[0], b.inputs['Base Color']); L_.new(t.outputs[1], b.inputs['Alpha'])
    o = mesh(name, V, F, m, coll, uvs=[U[k] for f in F for k in f], smooth=True); o.location = place[:3]; o.rotation_euler = place[3]; return o
def sun(d, energy, deg, color): l = bpy.data.lights.new('sun', 'SUN'); l.energy = energy; l.angle = math.radians(deg); l.color = color; o = bpy.data.objects.new('sun', l); s.collection.objects.link(o); aim(o, d); return o
def aim(o, d): o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
def point(p, watts, r, color): l = bpy.data.lights.new('p', 'POINT'); l.energy = watts; l.shadow_soft_size = r; l.color = color; o = bpy.data.objects.new('p', l); o.location = p; s.collection.objects.link(o); return o
def unseen(o): o.visible_camera = o.visible_diffuse = o.visible_glossy = False; return o
WARM = (1, .56, .22); COLD = (.42, .60, 1.0)
cam = camera(NAME, (0, -1, 1), (0, 0, 1), lens=29); BLUR = []
def look(eye, at, roll=0.0): cam.matrix_world = Matrix.Translation(eye) @ ((Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, 'Z'))

# ---------- the closet: seen from inside, the wall opposite the doors
if NAME in ('CLOSET', 'DAYS'):
    WW, WH = 1.28, 1.92; T = {k: np.load(C + k + '.npy').astype(np.float32) for k in ('wood', 'height', 'join', 'old')}; new = [np.load(C + f'new{i}.npy').astype(np.float32) for i in range(5)]
    m = bpy.data.materials.new('closet wall'); K, L_ = nodes(m); b = K['Principled BSDF']; tc = K.new('ShaderNodeTexImage'); th = K.new('ShaderNodeTexImage'); bp = K.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .0042; L_.new(tc.outputs[0], b.inputs['Base Color']); L_.new(th.outputs[0], bp.inputs['Height']); L_.new(bp.outputs[0], b.inputs['Normal']); b.inputs['Roughness'].default_value = .62
    looks = {}
    def carve(k):       # the wall with k of the new strokes
        if k not in looks:
            w = T['wood'] * np.array([.62, .70, .80]) * (.9 if NAME == 'DAYS' else 1.25); w = w * (1 - .75 * T['join'][..., None]); o = np.clip(T['old'] * 2.6, 0, 1)[..., None]; w = w * (1 - o) + o * np.array([.47, .37, .26]); h = T['height'] - T['old'] * 1.0
            for c in new[:k]: q = np.clip(c * 2.6, 0, 1)[..., None]; w = w * (1 - q) + q * np.array([.98, .84, .60]); h = h - c * 1.25
            looks[k] = (floats(f'wood{k}', w), floats(f'height{k}', h))
        tc.image, th.image = looks[k]
    mesh('closet wall', [(-WW / 2, 0, 0), (WW / 2, 0, 0), (WW / 2, 0, WH), (-WW / 2, 0, WH)], [(0, 1, 2, 3)], m, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]); carve(0)
    side = tex('dark_wood', 1.2, rough=.7, val=.5, sat=.7); boards = tex('old_wood_floor', 1.5, rough=.65, val=.75, sat=.7)
    for k in (-1, 1): B('closet side', (k * WW / 2, -1.0, 0), (k * (WW / 2 + .03), .02, 2.3), side).visible_shadow = False
    B('closet floor', (-WW / 2, -1.0, -.03), (WW / 2, .02, 0), boards); B('closet back', (-WW / 2, .003, WH), (WW / 2, .02, 2.3), side); B('closet top', (-WW / 2, -1, 2.3), (WW / 2, .02, 2.32), side); B('skirting', (-WW / 2, -.012, 0), (WW / 2, .001, .035), side, bevel=.004)
    if NAME == 'DAYS': B('shelf', (-WW / 2, -.19, 1.424), (WW / 2, .001, 1.452), side, bevel=.004); B('shelf ledge', (-WW / 2, -.03, 1.385), (WW / 2, .001, 1.424), side)
    slat = plain('slat', (.02, .02, .02), .9)
    for i in range(24): z = -.3 + i * .15; o = mesh('slat', [(-2, -1.16, z), (2, -1.16, z), (2, -1.12, z + .070), (-2, -1.12, z + .070)], [(0, 1, 2, 3)], slat); o.visible_camera = o.visible_diffuse = False
    s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    def halves(): return [sheet_mesh('top half', .272, .16, C + 'note_top.png', (.0, -.50, .0, (0, 0, 0)), lambda a, b: .010 * (b - .3) ** 2 + .016 * abs(a - .5) ** 2.4 + .004 * math.sin(a * 9 + b * 4) * b), sheet_mesh('bottom half', .272, .16, C + 'note_bottom.png', (.0, -.50, .0, (0, 0, 0)), lambda a, b: .013 * abs(a - .45) ** 2 + .0016 * math.sin(a * 13 + 1))]

if NAME == 'NOTE':
    floor = tex('old_wood_floor', 1.7, rough=.55, val=.85, sat=.8, bump=.16); wood = tex('dark_wood', 1.5, rough=.45, val=1.0, sat=.9); GAP = .034
    B('floor', (-2, -3, -.05), (2, 2.5, 0), floor)
    with at('door', (-.5, .03, GAP), 0): leaf('door', 1.0, 2.1, wood, shiny('brass', (.85, .58, .22), .25))
    with at('frame', (0, 0, 0), 0): casing('casing', 1.02, 2.12, wood)
    wall('wall', 'x', .0, -2, 2, 0, 3, plain('wall paint', (.12, .13, .13), .85), side=1, thick=.12, holes=[(-.505, .505, -.01, 2.14)]); [B('skirting', (a, -.02, 0), (b_, .0, .16), wood, bevel=.006) for a, b_ in ((-2, -.62), (.62, 2))]
    B('mat outside', (-2, .16, -.02), (2, 2.4, .001), plain('snow', (.6, .65, .75), .9))
    street = fill('street', (0, 1.5, .55), (0, 0, .0), (2.2, 1.0), 60, color=(.55, .72, 1.0), coll='BOTH'); low = fill('street low', (0, .9, .05), (0, -2, -.02), (1.6, .09), 9, color=(.55, .72, 1.0), coll='BOTH'); room_ = fill('night', (-1.6, -2.4, 2.2), (0, 0, 0), (1.5, 1.5), 5, color=(.35, .5, 1.0), coll='BOTH')
    beam = sun((-.10, -1, -.034), 26, 1.6, (.62, .78, 1.0)); legs = [unseen(L('leg', [(1, 0), (1, .7)], (0, 0, 0), plain('leg', (0, 0, 0), 1), n=20)) for _ in (0, 1)]; lamp = point((.42, -.95, .55), 0, .05, WARM)
    top = sheet_mesh('note', .272, .16, C + 'note_top.png', (0, 0, 0, (0, 0, 0)), lambda a, b: .008 * (b - .5) ** 2 + .013 * abs(a - .5) ** 2.2 + .003 * math.sin(a * 8 + b * 5) * b)
    def scene(t):
        go = smooth(t, 1.5, 2.6); p = Vector((.03, .16, .004)).lerp(Vector((-.01, -.50, 0)), 1 - (1 - go) ** 2); top.location = p; top.rotation_euler = (0, 0, math.radians(-9 + 9.6 * go))
        u = smooth(t, 3.3, 4.1); q = max(0, t - 4.0); off = q * q * .9        # the two legs run into one, and what is left glides away
        for k, o in enumerate(legs): o.location = (-.045 + (k * 2 - 1) * .085 * (1 - u) + off, .20, 0); r = .042 + .045 * u; o.scale = (r, r, 1)
        for o in (street, low, beam): o.data.energy = o['w'] * (1 + .03 * noise(t, 3, 2)) * (1 - .80 * smooth(t, 4.6, 7.8))      # a cloud before the moon: now her lamp is brighter
        lamp.data.energy = 3.6 * smooth(t, 5.0, 7.6) * (1 + .10 * noise(t, 1, 2.2)); lamp.location = (.46 + .02 * noise(t, 5, .5), -.98 + .02 * noise(t, 6, .4), .46 + .01 * noise(t, 7, .6))
        eye = keys(t, (0, (.30, -1.75, .50)), (3.0, (.26, -1.62, .47)), (8.4, (-.006, -.640, .262)), (21, (-.006, -.622, .246))); at_ = keys(t, (0, (.0, -.10, .10)), (3.0, (.0, -.16, .08)), (8.4, (-.006, -.478, 0)), (21, (-.006, -.476, 0))); look(eye + Vector((noise(t, 11, .4), noise(t, 12, .4), noise(t, 13, .4))) * .003, at_, 0)
    for o in (street, low, beam): o['w'] = o.data.energy
if NAME == 'SHADOW':
    papG = paper('gold paper', ART + '/hall_damask.png', .8, rough=.6); wood = tex('dark_wood', 1.6, rough=.38, val=1.15, sat=1.05); gold = shiny('gold leaf', (.95, .64, .24), .38, .75)
    wall('wall', 'x', 0, -4, 4, 0, 5, papG); wainscot('wainscot', 'x', 0, -4, 4, .95, wood); B('floor', (-4, -5, -.1), (4, 0, 0), tex('herringbone_parquet', 2.4, rough=.56, val=.95, sat=1.1, bump=.3))
    garland('garland', swag((-2.6, -.10, 3.55), (-.2, -.10, 3.55), .30) + swag((-.2, -.10, 3.55), (2.6, -.10, 3.55), .30), .10, seed=4, dens=560)
    fx, fz, fw, fh = 1.18, 2.30, .84, .66; [B('frame', (fx + a, -.05, fz + c), (fx + b_, 0, fz + d), gold, bevel=.02) for a, b_, c, d in ((-fw / 2 - .09, fw / 2 + .09, fh / 2, fh / 2 + .09), (-fw / 2 - .09, fw / 2 + .09, -fh / 2 - .09, -fh / 2), (-fw / 2 - .09, -fw / 2, -fh / 2, fh / 2), (fw / 2, fw / 2 + .09, -fh / 2, fh / 2))]
    mesh('picture', [(fx - fw / 2, -.02, fz - fh / 2), (fx + fw / 2, -.02, fz - fh / 2), (fx + fw / 2, -.02, fz + fh / 2), (fx - fw / 2, -.02, fz + fh / 2)], [(0, 1, 2, 3)], picture(ART + '/hall_family.png', rough=.5), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    fire = point((-.25, -3.9, .95), 210, .055, WARM); glow = fill('glow', (0, -3.6, 3.4), (0, 0, 1.6), (3, 1.4), 15, color=(1, .60, .28), coll='BOTH'); hell = fill('red from the left', (-.44, -3.92, .98), (-2.5, 0, 1.9), (.16, .16), 1, color=(1, .022, .010), coll='BOTH'); hell.data.spread = math.radians(float(os.environ.get('SPREAD', 100))); graze = fill('red along the wall', (-3.0, -1.5, 1.6), (-.6, 0, 1.7), (.7, 2.2), 1, color=(1, .022, .010), coll='BOTH'); black = plain('body', (0, 0, 0), 1)
    def body(n): t_ = BODY[n + '_tri']; o = mesh(n, [(0, 0, 0)] * int(t_.max() + 1), [tuple(int(i) for i in q) for q in t_], black); return unseen(o)
    vera, boy = body('vera'), body('jonas'); robe = unseen(L('robe', [(1, 0), (.97, .15), (.86, .45), (.74, .70), (.62, .86), (.35, .96), (.12, 1)], (0, 0, 0), black, n=28))
    BJ = np.load(ROOT + '/cast/out/none.npy') if 0 else BODY['jonas_bone']; JOINT = json.load(open(ROOT + '/cast/out/jonas.json'))['bones']; ARMS = np.array([('arm' in b_['name'] or 'hand' in b_['name']) for b_ in JOINT])[BJ]; HEAD = np.array([b_['name'] == 'head' for b_ in JOINT])[BJ]
    RED_ = float(os.environ.get('RED', 46)); CX, CY = .02, -1.45     # where they stand; the light is behind us, so their shadows fall on the wall, half as large again
    def put_verts(o, v): o.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); o.data.update()
    def scene(t):
        f = t * 15 / 2; i = int(f) % 30; a = f - int(f); V = BODY['vera_kneel_hold']; v = V[i] * (1 - a) + V[(i + 1) % 30] * a
        q = min(29, max(0, (t - 2.6) * 11)); k = int(q); a = q - k; J = BODY['jonas_tilt']; H = BODY['jonas_hold']; j = J[k] * (1 - a) + J[min(29, k + 1)] * a; h = H[i]; w = smooth(t, 2.4, 2.9); j = h * (1 - w) + j * w
        g = smooth(t, 4.3, 7.6); g = g * (.35 + .65 * g); st = max(0, t - 6.9); near = st * st * .42                       # he grows out of himself, then comes toward the light until nothing is left of it
        j = j.copy(); z = j[:, 2]; j[:, 2] = z * (1 + 1.18 * g) + np.where(HEAD, -(z - .86) * .55 * g, 0); wide = 1 + g * np.where(HEAD, .12, np.where(ARMS, .35, .55)); j[:, 0] *= wide; j[:, 1] = np.where(ARMS, j[:, 1] * (1 + .25 * g), j[:, 1] * wide)
        # Vera looks along +y at him; turned so that they stand side by side in front of the wall: he left, she right
        put_verts(vera, np.stack([CX + .30 + v[:, 1] * -1, CY + v[:, 0], v[:, 2] - .03 * g * v[:, 2]], 1)); put_verts(boy, np.stack([CX - .25 + j[:, 1], CY - near + j[:, 0] * -1, j[:, 2]], 1))
        robe.location = (CX - .27, CY - near, 0); r = .02 + .40 * g; robe.scale = (r, r * .8, (.62 + 1.33 * g))
        d = smooth(t, 8.2, 9.0); sink = 1 - float(os.environ.get('SINK', .88)) * smooth(t, 4.2, 7.2); fire.data.energy = 210 * sink * (1 + .05 * noise(t, 2, 2.4) + .10 * g * noise(t, 4, 5)) * (1 - d); glow.data.energy = 15 * sink * (1 - .6 * g) * (1 - d); hell.data.energy = 1e-4 + RED_ * float(os.environ.get('CORE', 1)) * smooth(t, 4.2, 7.0) * (1 + .13 * noise(t, 31, 1.3) + .05 * noise(t, 32, 4)) * (1 - .35 * d); graze.data.energy = hell.data.energy * float(os.environ.get('GRAZE', .06));       # the red comes from the side where the two are standing, as he begins to grow, and is still there when the golden light has gone
        fire.location = (-.25 + .012 * noise(t, 8, 1.5), -3.9, .95 + .012 * noise(t, 9, 1.7))
        look(keys(t, (0, (.10, -4.3, 1.62)), (9.2, (.02, -3.85, 1.72))), keys(t, (0, (.10, 0, 1.58)), (4.2, (.08, 0, 1.62)), (9.2, (.0, 0, 1.92))))
    cam.data.lens = 38
if NAME == 'CLOSET':
    PX = 60; W_ = 3.0; ims = {}; pm = bpy.data.materials.new('paint outside'); K, L_ = nodes(pm); ti = K.new('ShaderNodeTexImage'); tr = K.new('ShaderNodeBsdfTransparent'); L_.new(ti.outputs[0], tr.inputs[0]); L_.new(tr.outputs[0], K['Material Output'].inputs['Surface'])
    p = mesh('pane', [(-W_ / 2, -1.7, -.2), (W_ / 2, -1.7, -.2), (W_ / 2, -1.7, W_ - .2), (-W_ / 2, -1.7, W_ - .2)], [(0, 1, 2, 3)], pm, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)]); p.visible_camera = False
    HF, PAL = red.HF, red.PAL; ray = sun((.10, 1, -.36), 30, 2.4, (1, .82, .72)); glow = fill('red glow', (-.1, -1.0, 1.0), (0, 0, .55), (1.1, 1.5), 2.0, color=(1, .075, .04), coll='BOTH'); top, low = halves(); low.location = (.012, -.56, 0); low.rotation_euler = (0, 0, math.radians(3.5))
    def scene(t):
        k = round(t * 60 * .8) // 4 * 4; h = w = 64; a = PAL[red.pour.frame(HF, k + 300, 64, 64)]; a = np.maximum(a, [.05, .002, .002]); i = floats(f'pour{k}', a)
        old = ti.image; ti.image = i
        if old: bpy.data.images.remove(old)
        up = smooth(t, 7.4, 10.0); glow.data.energy = (2.0 + 3.2 * up) * (1 + .12 * noise(t, 2, .7)); ray.data.energy = 30 - 19 * up
        q = min(1, max(0, (t - .55) / 1.0)); q = 1 - (1 - q) ** 2; sw = math.sin(q * 7.5) * (1 - q); top.location = (-.006 + .10 * sw, -.528 + .03 * sw, .34 * (1 - q) ** 1.2); top.rotation_euler = (math.radians(28 * sw), math.radians(-34 * sw), math.radians(-1.6 + 14 * (1 - q)))       # her half has flown up with her and comes down beside it
        hit = math.exp(-t * 3.2) * math.cos(t * 17); shake = Vector((noise(t, 21, .5), noise(t, 22, .5), noise(t, 23, .5))) * .0045
        eye = keys(t, (0, (.05, -.80, .30)), (.7, (.004, -.665, .292)), (6.6, (.004, -.655, .280)), (10.4, (.02, -.93, .62)), (13.6, (.03, -.99, .96)), (17.4, (.03, -.985, 1.00))); at_ = keys(t, (0, (.16, -.50, .02)), (.7, (.004, -.524, 0)), (6.6, (.004, -.522, 0)), (8.4, (.0, -.10, .10)), (10.8, (.02, 0, .72)), (14.0, (.0, 0, 1.03)), (17.4, (.0, 0, 1.05)))
        look(eye + shake + Vector((0, 0, .03 * hit)), at_ + shake * .6, -16 * hit + .7 * noise(t, 24, .4))
if NAME == 'DAYS':
    ray = sun((.3, 1, -.4), 5, 1.2, (.62, .76, 1.0)); glow = fill('night glow', (-.1, -1.0, 1.0), (0, 0, .7), (1.1, 1.6), 1.0, color=(.40, .55, 1.0), coll='BOTH')
    im = plain('box', (1, 1, 1), .4); K, L_ = nodes(im); t_ = K.new('ShaderNodeTexImage'); t_.image = bpy.data.images.load(ROOT + '/cast/out/props.png'); t_.interpolation = 'Cubic'; L_.new(t_.outputs[0], K['Principled BSDF'].inputs['Base Color']); tri, uv, MB = BODY['musicbox_tri'], BODY['musicbox_uv'], BODY['musicbox_play']
    box_ = mesh('music box', MB[0].tolist(), [tuple(int(i) for i in q) for q in tri], im, uvs=[((u + .5) / 256, 1 - (v + .5) / 256) for q in uv for u, v in q]); box_.location = (.04, -.105, 1.4535); box_.rotation_euler = (0, 0, math.radians(180 + 14)); box_.scale = (1.12,) * 3
    top, low = halves(); low.location = (-.10, -.20, 0); low.rotation_euler = (0, 0, math.radians(17)); top.location = (-.112, -.158, 0); top.rotation_euler = (0, 0, math.radians(11)); red_ = cloth('scarf', (.20, .008, .008), .95)
    P = [(-.62 + .055 * i, -.075 - .05 * math.sin(i * .55) + .018 * math.sin(i * 1.7), .014 + .012 * abs(math.sin(i * .9))) for i in range(9)]
    def ribbon(P, w, seed):
        v = []; n = 14
        for i, p in enumerate(P):
            for j in range(n + 1): a = j / n - .5; v.append((p[0] + .010 * math.sin(j * 1.3 + i * .8 + seed), p[1] + a * w, p[2] + .013 * math.sin(j * 1.15 + i * .5 + seed) * (1 - .5 * abs(a)) + .012))
        return M('scarf', v, [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(len(P) - 1) for j in range(n)], red_, smooth=True).modifiers.new('soft', 'SUBSURF')
    ribbon(P, .13, 1); ribbon([(x + .06, y - .07, z + .012) for x, y, z in P[:7]], .11, 4)
    NIGHT = [8.85, 10.65, 12.15, 13.35]; DAWN = [7.0, 9.35, 11.1, 12.55, 13.7, 14.9]     # in the dark one hears it; when the light comes back there is one more
    def scene(t):
        n = sum(t >= a for a in NIGHT) + 1; carve(n); d = sum(t >= a for a in DAWN[1:]); a, e = (0 if d == 0 else DAWN[d]), ([8.75, 10.55, 12.05, 13.25, 14.55, 99][d]); 
        if d == 0: day = keys(t, (0, .35), (1.2, 1), (7.4, 1), (8.75, 0)); u = max(0, (t - 7.2) / 1.5) ** 1.5 * .5 + .5 * min(1, t / 60)
        else: u = min(1, max(0, (t - a) / (e - a))); day = math.sin(math.pi * u) ** .6 if u < 1 else 0
        if t > 14.55: day = 0
        x = .30 if d == 0 and t < 7.2 else -.75 + 1.5 * u if d else .30 + .6 * (u - .5) * 2 * .8
        aim(ray, (x, 1, -.34 - .22 * math.sin(math.pi * u))); ray.data.energy = 5.2 * day; glow.data.energy = .22 + 1.0 * day
        f = t * 15; i = int(f) % 120; w = f - int(f); box_.data.vertices.foreach_set('co', (MB[i] * (1 - w) + MB[(i + 1) % 120] * w).astype(np.float32).ravel()); box_.data.update()
        look(keys(t, (0, (.10, -.98, 1.66)), (2.3, (.08, -.95, 1.64)), (7.2, (-.215, -.66, .37)), (16.2, (-.25, -.60, .355))) + Vector((noise(t, 31, .3), 0, noise(t, 32, .3))) * .002, keys(t, (0, (.05, 0, 1.56)), (2.3, (.05, 0, 1.54)), (7.2, (-.235, 0, .225)), (16.2, (-.262, 0, .245))))

if __name__ == '__main__':
    setup(24 if DRAFT else 128); s.cycles.max_bounces = 5; s.cycles.transparent_max_bounces = 40; s.view_layers[0].use_pass_combined = True; d = f'{BAKE}/movies/{NAME}' + ('_draft' if DRAFT else ''); os.makedirs(d, exist_ok=True); a, b_, st = (num + [N, 1])[:3] if len(num) == 1 else (num + [1])[:3] if num else (0, N, 1); t0 = time.time()
    if DRAFT: s.render.resolution_x, s.render.resolution_y = W * 2, H * 2
    for f in range(a, min(b_, N), st):
        p = f'{d}/f{f:04d}'
        if os.path.exists(p + '.npy') and 'again' not in ARGV: continue
        scene(f / FPS); bpy.context.view_layer.update(); shoot(cam, p)
    print(f'## {NAME} {time.time() - t0:.0f} s', flush=True)
