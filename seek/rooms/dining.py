# SEEK, dining room: shot D1. She walks along the table; the family sits there only as shadows on the wall, and in the second half they all look down at the floor under her lamp
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, props; from lib import *; from props import *
s = reset(); X, Y, Z = 8.8, 6.6, 3.5; WZ = .84
TX, TY, TL, TW, TH = 4.4, 3.0, 3.7, 1.10, .76      # table: middle, length, width, height
FEET = [(0.65, 1.72), (6.85, 1.72)]

# --- surfaces
papP = paper('paperP', ART + '/dining.png', 1.25, (1.0, .93, .76), 1.75, .70, soft=.82); papN = paper('paperN', ART + '/dining.png', 1.25, (.66, .74, .84), .50, .35, ruin=.24, damp=.6, seed=11, soft=.82, plaster=(.15, .16, .18))
woodP = tex('dark_wood', 1.6, rough=.30, val=1.05, bump=.3); woodN = tex('dark_wood', 1.6, rough=.8, val=.5, sat=.5); floorP = tex('herringbone_parquet', 2.2, rough=.26, val=.60, bump=.3); floorN = tex('old_wood_floor', 2.4, rough=.75, val=.55, sat=.5)
white = plain('white paint', (.58, .53, .44), .5); whiteN = tex('worn_planks', 2.0, val=.9, sat=.4); brass, silver = shiny('brass', (.85, .58, .22), .22), shiny('silver', (.80, .80, .82), .18); plasterP, plasterN = plain('ceiling', (.20, .175, .14), .9), tex('plastered_wall_04', 2.5, val=.6, sat=.4)
china, gold = plain('china', (.80, .77, .70), .15), shiny('gold rim', (.9, .62, .22), .2); lathM = plain('lath', (.30, .25, .20), .9)

# --- shell
WIN = [1.05, 3.0, 4.95]; WW, W0, W1 = 1.25, .55, 3.15
for c, pa, wo, fl, pl, tr in (('PAST', papP, woodP, floorP, plasterP, white), ('PRESENT', papN, woodN, snowed(floorN, 'floor snow', .05, [(X - .3, y, 2.6, .95, .85) for y in WIN]), plasterN, whiteN)):
    with into(c):
        B('floor', (-.2, -.6, -.1), (X + .2, Y, 0), fl); wall('wall far', 'x', Y, -.2, X + .2, 0, Z, pa); wall('wall right', 'y', X, -.6, Y, 0, Z, pa, thick=.35, holes=[(y - WW / 2, y + WW / 2, W0, W1) for y in WIN])
        wall('wall left', 'y', 0, -.6, Y, 0, Z, pa, side=-1); wainscot('wainscot left', 'y', 0, -.6, Y, WZ, wo, side=1, panel=.74); cornice('cornice left', 'y', 0, -.6, Y, Z, tr, side=1); o = wall('wall near', 'x', -.6, -.2, X + .2, 0, Z, pa, side=-1); o.visible_camera = False
        B('ceiling', (-.2, -.6, Z), (X + .2, Y, Z + .1), pl); wainscot('wainscot', 'x', Y, 0, X, WZ, wo, panel=.74)
        g = [(y - WW / 2 - .1, y + WW / 2 + .1) for y in WIN]; wainscot('wainscot right', 'y', X, -.6, Y, .50, wo, panel=.6); cornice('cornice', 'x', Y, 0, X, Z, tr); cornice('cornice right', 'y', X, -.6, Y, Z, tr); molding('picture rail', 'x', Y, 0, X, [(0, 3.02), (.025, 3.02), (.03, 3.05), (.015, 3.07), (0, 3.07)], tr)
        for y in WIN:
            with at('window casing', (X, y, W0), -90): casing('casing', WW, W1 - W0, tr, head=.10, side=.10)
for i, y in enumerate(WIN):
    with at('window', (X + .15, y, W0), -90): window('window', WW, W1 - W0, 2, 4, white, bar=.045, shards=[(0, 2), (1, 1), (1, 3)][i:] + [(i % 2, 0)])

# --- windows dressed: red velvet then, rags now
velvet, rag = cloth('velvet', (.40, .025, .03), .85), cloth('rag', (.22, .21, .24), .95, .35)
for i, y in enumerate(WIN):
    for k in (-1, 1):
        with at('drape', (X - .10, y + k * (WW / 2 + .02), .03), -90, coll='PAST'): curtain('drape', .52, 3.16, velvet, 4, .05, tie=(1.25, .55, -k * -.9), seed=i * 2 + k)
        if (i, k) not in ((1, 1),):
            with at('rag', (X - .10, y + k * (WW / 2 - .02), .03), -90, coll='PRESENT'): curtain('rag', .50, 3.12, rag, 4, .045, torn=.75, seed=i * 5 + k + 7, lean=.10 * k)
    with into('PAST'): B('pelmet', (X - .20, y - WW / 2 - .28, 3.10), (X - .02, y + WW / 2 + .28, 3.32), velvet); molding('fringe', 'y', X - .20, y - WW / 2 - .28, y + WW / 2 + .28, [(0, 3.08), (.012, 3.08), (.012, 3.13), (0, 3.13)], gold)
    B('rod', (X - .12, y - WW / 2 - .30, 3.19), (X - .09, y + WW / 2 + .30, 3.215), plain('iron', (.03, .03, .03), .5), 'PRESENT')

# --- the family portrait. Where the boy stood the ruin's picture is only a dark round stain
PX = 7.50
def portrait(coll, img, rot, frame, z=2.40):
    w, h = 1.62, 1.08
    with at('portrait', (PX, Y - .02, z), (0, rot, 0), coll=coll):
        M('painting', [(-w / 2, -.03, -h / 2), (w / 2, -.03, -h / 2), (w / 2, -.03, h / 2), (-w / 2, -.03, h / 2)], [(0, 1, 2, 3)], picture(img), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        for a, b in (((-w / 2 - .09, -h / 2 - .09), (w / 2 + .09, -h / 2)), ((-w / 2 - .09, h / 2), (w / 2 + .09, h / 2 + .09)), ((-w / 2 - .09, -h / 2), (-w / 2, h / 2)), ((w / 2, -h / 2), (w / 2 + .09, h / 2))): B('portrait frame', (a[0], -.07, a[1]), (b[0], 0, b[1]), frame, bevel=.015)
portrait('PAST', ART + '/portrait.png', 0, shiny('gilt', (.80, .52, .18), .35)); portrait('PRESENT', ART + '/portrait_ruin.png', 5, plain('gilt old', (.20, .16, .10), .7), 2.38)

# --- table
def table(coll, wood):
    with into(coll):
        B('table', (TX - TL / 2, TY - TW / 2, TH - .05), (TX + TL / 2, TY + TW / 2, TH - .004), wood); B('table apron', (TX - TL / 2 + .12, TY - TW / 2 + .1, TH - .16), (TX + TL / 2 - .12, TY + TW / 2 - .1, TH - .05), wood)
        for x in (-1, 1):
            for y in (-1, 1): L('table leg', [(.03, 0), (.045, .04), (.03, .1), (.04, .3), (.06, .5), (.035, .58), (.055, .62), (.055, TH - .05)], (TX + x * (TL / 2 - .2), TY + y * (TW / 2 - .16), 0), wood)
def tablecloth(name, coll, mat, drop, torn=0.0, seed=0, slip=0.0):
    'top and hanging sides in soft folds'
    v, f = [], []; hx, hy = TL / 2 + .015, TW / 2 + .015; P = []; n = 150
    per = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]; tot = 4 * (hx + hy); R = random.Random(seed)
    for i in range(n):
        q = tot * i / n
        for k in range(4):
            a, b = Vector(per[k]), Vector(per[(k + 1) % 4]); l = (b - a).length
            if q <= l: d = (b - a) / l; P.append((a + d * q, Vector((d.y, -d.x)), min(q, l - q))); break
            q -= l
    m = 7
    for j in range(m + 1):
        for i, (p, o, c) in enumerate(P):
            t = j / m; e = drop * (1 + .25 * math.exp(-c / .12)) + slip * o.y * -1; e *= 1 - torn * max(0, noise.noise(Vector((i * .16, seed, 0))) + .15) * 1.1; w = t * (.020 + .030 * math.sin(i * .92 + seed) + .012 * math.sin(i * 2.1)); q = p + o * (w + .015 * t); v.append((TX + q.x, TY + q.y, TH + .004 - e * t))
    for j in range(m):
        for i in range(n):
            if torn and j > 2 and noise.noise(Vector((i * .22, j * .5, seed + 4))) > .42: continue
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    f.append(tuple(range(n))); return M(name, v, f, mat, coll, smooth=False)
table('PAST', woodP); table('PRESENT', woodN); tablecloth('tablecloth', 'PAST', cloth('linen', (.70, .66, .58), .8), .30, seed=2); tablecloth('tablecloth old', 'PRESENT', cloth('linen old', (.34, .35, .38), .95), .42, .8, 5, .10)
with into('PAST'):
    B('runner', (TX - TL / 2 + .1, TY - .17, TH + .005), (TX + TL / 2 - .1, TY + .17, TH + .009), cloth('red linen', (.45, .02, .03), .8))
    garland('fir runner', [(TX - 1.45, TY, TH + .03), (TX - .45, TY, TH + .03)], .10, seed=3, dens=700); garland('fir runner', [(TX + .45, TY, TH + .03), (TX + 1.45, TY, TH + .03)], .10, seed=4, dens=700)
    for i, x in enumerate((-1.25, -.75, .75, 1.25)): L('candlestick', [(0, 0), (.045, 0), (.045, .008), (.012, .02), (.012, .06), (.022, .07), (.022, .09), (0, .09)], (TX + x, TY, TH + .02), brass, n=12); candle('candle', (TX + x, TY, TH + .11), .15, .012, color=(.75, .12, .08) if i % 2 else (.85, .78, .62))
    L('platter', [(0, 0), (.16, 0), (.25, .02), (.255, .025), (.16, .010), (0, .010)], (TX, TY, TH + .010), silver); roast = plain('roast', (.42, .17, .05), .28)
    with at('goose', (TX, TY, TH + .03), 25, 1.0): blob('goose', [((0, 0, .075), (.17, .115, .085)), ((.12, 0, .075), (.10, .09, .07)), ((-.08, -.10, .06), (-.20, -.075, .11), .045, .018), ((-.08, .10, .06), (-.20, .075, .11), .045, .018), ((-.21, -.073, .115), .02), ((-.21, .073, .115), .02), ((.06, -.12, .08), (-.03, -.14, .06), .032, .02), ((.06, .12, .08), (-.03, .14, .06), .032, .02)], roast, .010, 3)
    for i in range(9): w = i * .698; ball('chestnut', (TX + .21 * math.cos(w), TY + .185 * math.sin(w), TH + .045), .026, plain('chestnut', (.16, .05, .02), .25) if i % 3 else plain('orange', (.75, .28, .03), .5))
    def setting(x, y, r):
        with at('setting', (x, y, TH + .006), r):
            L('plate', [(0, .004), (.085, .004), (.135, .018), (.137, .021), (.085, .010), (0, .009)], (0, 0, 0), china, n=22); L('rim', [(.128, .0185), (.138, .0225), (.1385, .021)], (0, 0, 0), gold, n=22); L('napkin', [(.055, 0), (.045, .05), (0, .14)], (0, 0, .012), cloth('napkin', (.72, .70, .64), .8), n=5)
            for k, w in ((-.175, .012), (.17, .010), (.205, .014)): B('cutlery', (k - w / 2, -.10, .001), (k + w / 2, .09, .006), silver)
            L('glass', [(0, .003), (.032, .003), (.006, .012), (.005, .075), (.034, .10), (.040, .145), (.034, .18), (.031, .18), (.036, .145), (.03, .106), (0, .085)], (.17, .19, 0), plain('crystal', (.62, .60, .55), .06), n=14); L('wine', [(0, .09), (.032, .106), (.0365, .135), (0, .135)], (.17, .19, 0), plain('wine', (.20, .005, .01), .1), n=14)
    SIT = [(TX - 1.15, 1), (TX - .02, 1), (TX + 1.10, 1)]; KID = [TX - .62, TX + .60]
    for x, _ in SIT: setting(x, TY + TW / 2 - .19, 180)
    for x in KID: setting(x, TY - TW / 2 + .19, 0)
    setting(TX + TL / 2 - .20, TY, 90); setting(TX - TL / 2 + .20, TY, -90)
    put('brass_goblets', (TX - TL / 2 + .55, TY + .33, TH + .005), 40, .62); put('food_pears_asian_01', (TX + .42, TY - .02, TH + .05), 0, 1.25)
C_ = 'GreenChair_01'
with into('PAST'):
    for x, _ in SIT: put(C_, (x, TY + TW / 2 + .34, 0), 0)
    for x in KID: put('painted_wooden_chair_01', (x, TY - TW / 2 - .24, 0), 180, tint) if False else put('painted_wooden_chair_01', (x, TY - TW / 2 - .22, 0), 180)
    put(C_, (TX + TL / 2 + .36, TY, 0), -90); put(C_, (TX - TL / 2 - .36, TY, 0), 90); put('GothicCommode_01', (PX, Y - .30, 0), 0, .78); [candle('candle', (PX + q, Y - .30, .945), .22, .018) for q in (-.32, .32)]; put('brass_goblets', (PX, Y - .28, .945), 20, .8)
    put('Chandelier_03', (TX, TY + .1, Z), 0, 1.05); L('rose', [(0, 0), (.30, 0), (.26, -.03), (.12, -.05), (0, -.05)], (TX, TY + .1, Z), white)
    k = 5; a0 = .2
    for i in range(k): a, b = a0 + i * 8.4 / k, a0 + (i + 1) * 8.4 / k; garland('garland', swag((a, Y - .07, 3.22), (b, Y - .07, 3.22), .15), .09, seed=20 + i); bow('bow', (b, Y - .14, 3.22), .32, cloth('ribbon', (.60, .03, .03), .5)) if i < k - 1 else 0
    B('carpet', (TX - 2.75, TY - 1.35, 0), (TX + 2.75, TY + 1.55, .008), cloth('carpet field', (.20, .03, .04), .95)); [B('carpet', (TX - 2.75 + d, TY - 1.35 + d, .008), (TX + 2.75 - d, TY - 1.35 + d + w, .010), cloth('carpet band', (.45, .28, .10), .95)) for d, w in ((.10, .05), (.22, .02))]; [B('carpet', (TX + s_ * (2.75 - d) - (w if s_ > 0 else 0), TY - 1.35 + d, .008), (TX + s_ * (2.75 - d) + (0 if s_ > 0 else w), TY + 1.55 - d, .010), cloth('carpet band', (.45, .28, .10), .95)) for s_ in (-1, 1) for d, w in ((.10, .05), (.22, .02))]

# --- the ruin
with into('PRESENT'):
    ruin(put(C_, (SIT[0][0] - .1, TY + 1.05, .30), (-86, 0, 24)), .8, .5, .55); ruin(put(C_, (SIT[1][0] + .15, TY + TW / 2 + .42, 0), -28), .8, .5, .55); ruin(put(C_, (SIT[2][0] + .3, TY + 1.0, .32), (0, 87, 70)), .8, .5, .55)
    ruin(put('painted_wooden_chair_01', (KID[0] - .35, TY - 1.35, .22), (0, 88, 200)), .55, .4, .45); ruin(put('painted_wooden_chair_01', (KID[1] + .15, TY - 1.02, .02), (0, 0, 150)), .8, .4, .6); ruin(put(C_, (TX + TL / 2 + .75, TY - .1, 0), -118), .8, .5, .55); ruin(put(C_, (TX - TL / 2 - .7, TY - .2, .32), (88, 0, 60)), .8, .5, .55)
    ruin(put('GothicCommode_01', (PX, Y - .30, 0), 0, .78), .8, .4, .6)
    ruin(put('Chandelier_03', (TX + .02, TY + .1, Z - .42), (9, 15, 30), 1.05), .9, .7, 1.0); B('chain', (TX + .015, TY + .095, Z - .43), (TX + .030, TY + .110, Z), plain('iron', (.03, .03, .03), .5)); lath('lath ceiling', 'x', Y, .35, 1.35, 2.25, 3.0, lathM, seed=4); lath('lath', 'x', Y, 5.6, 6.3, 2.35, 3.0, lathM, seed=9)
    pw = paper('paperB', ART + '/dining.png', 1.25, (.60, .66, .74), .5, .25, soft=.7); peel('peel', 1.75, Y, 2.98, .50, .95, pw, seed=3, curl=.22); peel('peel', 5.45, Y, 2.98, .40, .60, pw, seed=8)
    def tb(x, y):
        ex = min(x - (TX - TL / 2), TX + TL / 2 - x); ey = min(y - (TY - TW / 2), TY + TW / 2 - y); e = min(1, max(0, min(ex, ey)) / .16); u = (x - (TX - TL / 2)) / TL
        return -.03 + e ** .6 * (.03 + .20 * u ** 1.6 + .05 * math.exp(-((x - TX - .55) / .5) ** 2))
    drift('table snow', TX - TL / 2, TX + TL / 2, TY - TW / 2, TY + TW / 2, tb, n=90, z=TH + .004, rough=.022, seed=3)
    def fl(x, y):
        h = -1
        for w, g in zip(WIN, (1.0, 1.25, .9)): h = max(h, .50 * g * math.exp(-((x - X) / (1.15 * g)) ** 2 - ((y - w) / .62) ** 2) - .05)
        return max(h, .30 * math.exp(-((x - 2.0) / .9) ** 2 - ((y - Y) / .35) ** 2) - .05)
    drift('snow', .1, X - .01, -.55, Y - .02, fl, n=120, rough=.02)
    for y in WIN: drift('sill snow', X - .16, X + .12, y - WW / 2, y + WW / 2, lambda a, b, y=y: .09 - .10 * abs(b - y), n=24, z=W0, rough=.02)
    for i, (x, y, r) in enumerate(((SIT[0][0], TY + .3, 9), (SIT[2][0] - .1, TY + .34, -14), (KID[1], TY - .33, 5), (TX - 1.55, TY, 20))): L('plate old', [(0, .004), (.085, .004), (.135, .018), (.137, .021), (.085, .010), (0, .009)], (x, y, TH + .03 + .03 * (i == 1)), plain('china old', (.42, .44, .46), .4), n=20)
    rubble('plaster', .3, 8.5, .2, 6.0, 90, .08, plasterN, 1); rubble('plaster', .2, 3, 4.8, 6.1, 50, .09, plasterN, 3, near=(1.2, 5.75, .4)); rubble('china', 2, 6, 1.6, 2.4, 26, .05, plain('china old', (.42, .44, .46), .4), 6, near=(3.6, 2.1, .4))
    cobweb('web', (X - .02, Y - .02, Z - .28), (-1.0, 0, 0), (0, 0, -.9), seed=4); haze((0, -.6, 0), (X, Y, Z), .022, .55); fill('snow light', (X - .3, 3.0, 2.0), (4, 3.4, .6), (4.8, 2.0), 18); fill('left light', (1.6, .6, 3.3), (2.6, 2.6, 0), (2.4, 1.6), 13); fill('portrait light', (5.0, 3.8, 2.6), (PX, Y, 2.35), (.6, .6), 9)
for i, (x, y, h) in enumerate(((13.5, 3.9, 8), (14.5, .2, 9), (17, 6.5, 10))): bare_tree('tree outside', (x, y, -2.2), h, 31 + i, plain('bark', (.05, .05, .05), .9))

# --- they
WHO = [('mother', SIT[0][0], TY + .80, 0), ('grandmother', SIT[1][0], TY + .80, 0), ('uncle', SIT[2][0], TY + .80, 0), ('father', TX + TL / 2 + .30, TY, -90)]; G = {}
for k, x, y, r in WHO: e = sitter(k, k); e.location = (x, y, 0); e['yaw'] = math.radians(r); e.scale = (1.25,) * 3; e.location.z = .76 * (1 - 1.25); G[k] = e
def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
HEAD = {k: Vector((x, y, 1.42)) for k, x, y, r in WHO}
def family(i, n, p):
    t = i / (n - 1); down = Vector((p[0], p[1], 0))
    for j, (k, x, y, r) in enumerate(WHO):   # who they look at while they still eat: (until, whom)
        talk = dict(mother=((.16, 'grandmother'), (.30, 'plate'), (1, 'grandmother')), grandmother=((.22, 'mother'), (.36, 'uncle'), (1, 'mother')), uncle=((.12, 'plate'), (.30, 'father'), (1, 'grandmother')), father=((.20, 'uncle'), (.34, 'plate'), (1, 'uncle')))[k]
        at_ = lambda w: HEAD[w] if w != 'plate' else Vector((x, y, .8)) + (Vector((0, -.42, 0)) if k != 'father' else Vector((-.42, 0, 0)))
        look, last = None, 0
        for m, (u, w) in enumerate(talk):
            q = at_(w); look = q if look is None else look.lerp(q, ease((t - last) / .05)); last = u
            if t <= u: break
        a = ease((t - .46 - .012 * j) / .26); gaze(G[k], look.lerp(down, a), 13 * a, a, t * 7)
moon = moon_light((-.90, -.06, -.37), 3.0, sky=.06); moon.data.angle = math.radians(.6)
cam = camera('D1', (1.75, -2.25, 2.62), (4.42, 4.6, 1.28), lens=28)
lam = walk(FEET, .178); VERA = os.environ.get('VERA'); st = standin() if VERA else None
for o in (st.children_recursive if VERA and 'x' in os.environ.get('KIND', '') else []): o.visible_shadow = False
def on_moon(shot): bpy.context.scene.cycles.diffuse_bounces = 4
def on_lamp(shot, i, p):
    bpy.data.lights['LAMP'].shadow_soft_size = .018; bpy.context.scene.cycles.diffuse_bounces = 2   # a small flame and little stray light: the family must be sharp on the wall
    family(i, len(lam['nodes']), p)
    if VERA: pose_standin(st, FEET, p)
if __name__ == '__main__':
    studio({'D1': dict(cam=cam, lamps=lam, room=[X, Y, Z], table=[TX, TY, TH, TL, TW], turn=[.46, .75],
        receivers=[rect('floor', (0, -.6, 0), (X, 0, 0), (0, Y + .6, 0))],
        note='her own shadow would cover the family on the far wall (she is half a step from the lamp): let it fall on the floor only', more_receivers=[rect('wall far', (0, Y, 0), (X, 0, 0), (0, 0, Z)), rect('table', (TX - TL / 2, TY - TW / 2, TH + .005), (TL, 0, 0), (0, TW, 0)), rect('wall right', (X, -.6, 0), (0, Y + .6, 0), (0, 0, Z))])}, moon, on_lamp, on_moon)
