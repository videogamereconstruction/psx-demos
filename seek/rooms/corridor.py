# SEEK, upstairs corridor: shot C1. Long wall opposite the windows; two live shadows walk along it
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, props; from lib import *; from props import *
s = reset(); X, Y, Z = 11.0, 2.5, 3.45; WZ = .84; YN = -1.85   # YN: the window wall
FEET = [(0.55, 1.50), (9.0, 1.50)]
OTHER = 'C1R' in ARGV     # when she flees: red paint outside, its light on the long wall
SIDE = .40     # the light sits this much further toward us than the lamp we see: along the view, so nobody notices, and her shadow gets a readable shape

# --- surfaces
papP = paper('paperP', ART + '/corridor.png', 1.15, (1.0, .93, .80), .52, 1.1, soft=.2)
papN = paper('paperN', ART + '/corridor.png', 1.15, (.80, .86, .92), .55, .5, ruin=.55, damp=.55, seed=4, soft=.25)
woodP = tex('dark_wood', 1.6, rough=.32, val=1.15, bump=.3); woodN = tex('dark_wood', 1.6, rough=.8, val=.55, sat=.5)
floorP = tex('herringbone_parquet', 2.2, rough=.30, val=.62, bump=.3); floorN = tex('old_wood_floor', 2.4, rough=.75, val=.62, sat=.5)
white = plain('white paint', (.62, .58, .50), .5); whiteN = tex('worn_planks', 2.0, val=.9, sat=.4); brass = shiny('brass', (.85, .58, .22), .25); lathM = plain('lath', (.30, .25, .20), .9)
plasterP = plain('ceiling', (.34, .31, .27), .9); plasterN = tex('plastered_wall_04', 2.5, val=.6, sat=.4)

# --- shell. The window wall stands between us and the room: it is never seen but it shapes the moon
WIN = [1.35, 3.95, 6.55, 9.15]; WW, W0, W1 = 1.25, .70, 3.20
for c, pa, wo, fl, pl, tr in (('PAST', papP, woodP, floorP, plasterP, white), ('PRESENT', papN, woodN, snowed(floorN, 'floor snow', .12, [(x - .2, YN + .2, 1.3, 2.0, .75) for x in WIN] + [(5.4, 2.3, 1.2, .5, .4), (8.4, 2.4, .9, .5, .4)]), plasterN, whiteN)):
    with into(c):
        B('floor', (-.2, YN, -.1), (X + .2, Y, 0), fl); wall('wall far', 'x', Y, -.2, X + .2, 0, Z, pa, holes=[(9.42, 10.38, -.01, 2.15)]); wall('wall left', 'y', 0, YN, Y, 0, Z, pa, side=-1, holes=[(.72, 1.78, -.01, 2.25)]); wall('wall right', 'y', X, YN, Y, 0, Z, pa)
        o = wall('wall windows', 'x', YN, -.2, X + .2, 0, Z, pa, side=-1, thick=.3, holes=[(x - WW / 2, x + WW / 2, W0, W1) for x in WIN]); o.visible_camera = False
        o = B('ceiling', (-.2, YN, Z), (X + .2, Y, Z + .1), pl)
        wainscot('wainscot', 'x', Y, 0, X, WZ, wo, panel=.72, gaps=[(9.39, 10.41)]); wainscot('wainscot left', 'y', 0, YN, Y, WZ, wo, side=1, panel=.6, gaps=[(.60, 1.90)]); wainscot('wainscot right', 'y', X, YN, Y, WZ, wo, panel=.6)
        cornice('cornice', 'x', Y, 0, X, Z, tr); cornice('cornice left', 'y', 0, YN, Y, Z, tr, side=1); cornice('cornice right', 'y', X, YN, Y, Z, tr)
        molding('picture rail', 'x', Y, 0, X, [(0, 2.80), (.025, 2.80), (.03, 2.83), (.015, 2.85), (0, 2.85)], tr)
        with at('door left', (0, 1.25, 0), 90): casing('casing left', 1.06, 2.25, wo)
        with at('door nursery', (9.90, Y, 0)): casing('casing nursery', .96, 2.15, tr if c == 'PAST' else wo)
for x in WIN:
    with at('window', (x, YN - .15, W0), 180) as e: window('window', WW, W1 - W0, 2, 4, white, night=False, sill=False, bar=.05)
    for q in e.children_recursive: q.visible_camera = False
doorP = plain('door past', (.50, .46, .36), .35)
with at('leaf nursery', (9.42, Y - .01, 0), 0, coll='PAST'): leaf('nursery door', .96, 2.15, doorP, brass)
with at('leaf nursery old', (9.42, Y + .02, 0), 48, coll='PRESENT'): leaf('nursery door old', .96, 2.15, whiteN, brass)
with at('leaf left', (.02, 1.78, 0), -90, coll='PAST'): leaf('left door', 1.06, 2.25, woodP, brass)
with at('leaf left old', (-.05, 1.78, 0), -62, coll='PRESENT'): leaf('left door old', 1.06, 2.25, woodN, brass)
B('dark behind', (9.2, Y + 1.3, 0), (10.7, Y + 1.35, 3), plain('dark', (.02, .02, .025))); B('dark behind left', (-1.4, YN, 0), (-1.35, Y, 3), plain('dark', (.02, .02, .025)))

# --- the runner
def runner(coll, a, b, red, band, dark):
    with into(coll):
        B('runner', (a, .90, 0), (b, 2.12, .008), red); [B('runner', (a, y, .008), (b, y + .05, .010), band) for y in (.98, 1.99)]; [B('runner', (a, y, .008), (b, y + .02, .010), band) for y in (1.08, 1.92)]
        n = int((b - a) / .85)
        for i in range(n): x = a + (i + .5) * (b - a) / n; M('runner', [(x - .30, 1.51, .011), (x, 1.26, .011), (x + .30, 1.51, .011), (x, 1.76, .011)], [(0, 1, 2, 3)], band); M('runner', [(x - .20, 1.51, .012), (x, 1.35, .012), (x + .20, 1.51, .012), (x, 1.67, .012)], [(0, 1, 2, 3)], dark)
runner('PAST', .3, 10.7, tex('velour_velvet', 1.0, rough=.95, tint=(.62, .06, .05), sat=0, val=1.5), cloth('band', (.62, .42, .18)), cloth('dark field', (.10, .03, .05)))
runner('PRESENT', .3, 6.4, snowed(tex('dirty_carpet', 1.4, rough=.95, tint=(.40, .34, .36), sat=.4), 'runner snow', .1, [(x - .2, YN + .8, 1.2, 2.6, .5) for x in WIN], seed=5), cloth('band old', (.22, .21, .20)), cloth('dark old', (.07, .07, .08)))

# --- Christmas Eve: fir along the picture rail, away from the shadows
ribbon = cloth('ribbon', (.60, .03, .03), .5); k = 6
for i in range(k):
    a, b = .25 + i * (8.9 / k), .25 + (i + 1) * (8.9 / k); garland('garland', swag((a, Y - .07, 2.90), (b, Y - .07, 2.90), .20), .085, seed=i); bow('bow', (b, Y - .13, 2.90), .30, ribbon) if i < k else 0
import math as mt
garland('wreath', [(9.90 + .23 * mt.cos(t * .5236), Y - .09, 1.55 + .23 * mt.sin(t * .5236)) for t in range(13)], .08, seed=9, dens=900); bow('wreath bow', (9.90, Y - .17, 1.30), .22, ribbon)
for x, z, h, n in ((.95, 1.95, .56, 'fancy_picture_frame_01'), (2.02, 2.02, .42, 'fancy_picture_frame_02')): put(n, (x, Y - .005, z), 0, height=h, coll='PAST')
with into('PAST'):
    put('GothicCommode_01', (.95, Y - .30, 0), 0, .72); v = put('antique_ceramic_vase_01', (.95, Y - .30, .87), 0, .62)
    for i in range(9): w = i * .7; garland('fir vase', [(.95, Y - .30, 1.10), (.95 + .20 * mt.cos(w), Y - .30 + .12 * mt.sin(w), 1.32 + .10 * (i % 3))], .05, seed=30 + i, dens=700)

# --- what is left of it
with into('PRESENT'):
    ruin(put('GothicCommode_01', (1.25, Y - .55, .06), (0, 82, 14), .72), .8, .4, .5)
    put('fancy_picture_frame_02', (8.55, Y - .16, .30), (-20, 0, 6), height=.52); f = put('fancy_picture_frame_01', (.95, Y - .02, 1.95), (0, 24, 0), height=.56); ruin(f, 0, .4, .5)
    ch = ruin(put('painted_wooden_chair_01', (7.55, 1.98, .20), (0, 88, 205)), .9, .4, .7)
    lath('lath', 'x', Y, 5.05, 6.15, 2.25, 3.10, lathM, seed=3); lath('lath low', 'x', Y, 2.55, 3.15, 1.05, 1.75, lathM, seed=6); lath('lath right', 'x', Y, 8.55, 9.25, 1.7, 2.7, lathM, seed=8)
    pw = paper('paperB', ART + '/corridor.png', 1.15, (.62, .66, .70), .75, .3, soft=.6)
    peel('peel', 4.35, Y, 2.78, .50, 1.25, pw, seed=1); peel('peel', 6.35, Y, 2.70, .36, .75, pw, seed=5); peel('peel', 7.75, Y, 2.78, .52, 1.55, pw, seed=2, curl=.22); peel('peel', 2.0, Y, 2.78, .36, .95, pw, seed=7)
    rubble('plaster', .4, 10.5, .3, 2.45, 150, .085, plasterN, 1, near=(5.6, 2.15, .55)); rubble('plaster', 1.6, 4, 1.4, 2.45, 50, .06, plasterN, 2, near=(2.9, 2.2, .3)); rubble('plaster', 7, 10, 1.4, 2.45, 60, .07, plasterN, 5, near=(8.9, 2.2, .35))
    def dr(x, y):
        h = -1
        for w, g in zip(WIN, (.8, 1.1, .75, 1.0)): d = ((x - w + .15) / .75) ** 2 + ((y - YN) / (.75 * g)) ** 2; h = max(h, .42 * g * mt.exp(-d * 1.2) - .05)
        return max(h, .22 * mt.exp(-((x - 7.0) / 1.0) ** 2 - ((y - 2.5) / .30) ** 2) - .05, .18 * mt.exp(-((x - 4.0) / .8) ** 2 - ((y - 2.5) / .25) ** 2) - .05)
    drift('snow', .1, 10.9, YN + .02, 2.49, dr, n=150, rough=.018)
    cobweb('web', (.02, 2.48, 3.15), (.95, 0, 0), (0, 0, -.8), seed=2)
    if not OTHER: fill('snow light', (5.5, YN + .1, 2.2), (5.5, 2.5, 1.0), (9.5, 1.6), 18)

for i, (x, y, h) in enumerate(() if OTHER else ((9.95, -3.2, 6.6), (6.75, -3.2, 5.4), (4.75, -3.3, 6.2), (1.65, -3.2, 5.6))): t = bare_tree('tree outside', (x, y, -1.2), h, 21 + i, plain('bark', (.05, .05, .05), .9), lean=.12 * (-1) ** i); t.visible_camera = False
if not OTHER: fill('light behind the door', (10.6, Y + 1.2, 1.7), (9.6, 2.2, .6), (.9, 1.6), 30)
moon = moon_light((-.22, .80, -.235), 2.2, sky=.07); moon.data.angle = math.radians(.45)
cam = camera('C1', (9.20, -3.3, 1.45), (6.42, 2.5, 1.60), lens=25)
lam = walk(FEET, .28); lam['nodes'] = [[x, y - SIDE, z] for x, y, z in lam['nodes']]
VERA = os.environ.get('VERA'); st = standin() if VERA else None; ch = standin(child=True) if VERA else None
for o in ([*st.children_recursive, *ch.children_recursive] if VERA and 'x' in os.environ.get('KIND', '') else []): o.visible_shadow = False
def on_lamp(shot, i, p):
    if VERA: pose_standin(st, FEET, (p[0], p[1] + SIDE, p[2])); dx, dy = [float(q) for q in os.environ.get('CH', '-.1,.42').split(',')]; ch.location = (st.location.x + dx, 1.5 + dy, 0)
if OTHER:
    import red; moon.data.energy = 0; moon['sky'] = 0; red.sun((-.22, .80, -.235), 30); PW = red.pane((10.9, YN - .45, .3), (-1, 0, 0), 10.6, 3.3); C_ = (1, .045, .02)
    red.GLOW += [fill('red glow', (5.5, YN + .1, 2.2), (5.5, 2.5, 1.0), (9.5, 1.6), 5, color=C_), fill('light behind the door', (10.6, Y + 1.2, 1.7), (9.6, 2.2, .6), (.9, 1.6), 34, color=C_), fill('front light', (5.5, YN + .1, 3.2), (5.5, 2.5, .5), (9.5, .5), 2, color=(.62, .12, .22))]
    studio({'C1R': dict(cam=cam, lamps=steps(9), feet=[list(p) for p in FEET], uneven=.13, room=[X, Y, Z], nursery_door=[9.90, Y, 0],
          receivers=[rect('floor', (0, YN, 0), (X, 0, 0), (0, Y - YN, 0)), rect('wall far', (0, Y, 0), (X, 0, 0), (0, 0, Z)), rect('wall right', (X, YN, 0), (0, Y - YN, 0), (0, 0, Z))])}, moon, lambda n, i, p: red.light(i, 45), lambda n: red.light(-1, 45), present=('BOTH', 'PRESENT'), past=('BOTH', 'PRESENT'))
else: studio({'C1': dict(cam=cam, lamps=lam, light_side=SIDE, room=[X, Y, Z], nursery_door=[9.90, Y, 0],
      receivers=[rect('floor', (0, YN, 0), (X, 0, 0), (0, Y - YN, 0)), rect('wall far', (0, Y, 0), (X, 0, 0), (0, 0, Z)), rect('wall left', (0, YN, 0), (0, Y - YN, 0), (0, 0, Z)), rect('wall right', (X, YN, 0), (0, Y - YN, 0), (0, 0, Z))])}, moon, on_lamp)
