# SEEK, nursery: shots N1 (the room), N2 (straight down beside the table), W1 (out of the wardrobe). Call it with ONE shot name at a time: a few things move between the shots
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, props; from lib import *; from props import *
SHOT = ARGV[1] if len(ARGV) > 1 else 'N1'; assert SHOT in ('N1', 'N2', 'W1', 'N1R', 'W1R') and len(ARGV) < 3, 'one shot at a time'
NAME, RED = SHOT, SHOT.endswith('R'); SHOT = SHOT.rstrip('R')      # N1R, W1R: the ruin once more, but outside the window there is no world any more, only red and black paint that flows (tools/pour.py)
s = reset(); X, Y, Z, YN = 6.4, 5.2, 3.05, -.5; WZ = .62      # YN: the wall behind the camera of N1
TAB = (3.45, 2.55); TH = .55                                   # the low round table with the music box
FEET = [(.45, 1.72), (1.6, 1.72), (2.92, 2.12)]                # N1: door to table
FEET2 = [(2.92, 2.12), (1.80, 1.70)]                           # N2: one step aside
WY = 1.90                                                      # the wardrobe's middle, right wall, looks at the door
DOOR = (1.72, .92, 2.10)                                       # door in the left wall: middle y, width, height

# --- surfaces
papP = paper('paperP', ART + '/nursery.png', 1.05, (1.0, .97, .90), .78, .9, soft=.12); papN = paper('paperN', ART + '/nursery.png', 1.05, (.72, .82, .92), .52, .5, ruin=.45, damp=.6, seed=17, soft=.2, plaster=(.24, .25, .27))
whiteP, whiteN = plain('white paint', (.50, .465, .385), .45), tex('worn_planks', 2.0, val=.85, sat=.35); floorP = calm(tex('plank_flooring', 2.2, rough=.35, val=.82, bump=.3), .55); floorN = tex('old_wood_floor', 2.2, rough=.8, val=.6, sat=.5); plasterP, plasterN = plain('ceiling', (.26, .245, .21), .9), tex('plastered_wall_04', 2.5, val=.6, sat=.4)
woodP, woodN = tex('dark_wood', 1.2, rough=.3, val=1.2, bump=.3), tex('dark_wood', 1.2, rough=.8, val=.6, sat=.4); brass = shiny('brass', (.85, .58, .22), .25); lathM = plain('lath', (.30, .25, .20), .9); hollow = plain('hollow', (.012, .012, .014), .9)

# --- shell: big window in the back wall, moon through it onto the table
WX, WW, W0, W1 = 3.40, 2.05, .62, 2.62
hide = SHOT != 'W1'
for c, pa, wo, fl, pl in (('PAST', papP, whiteP, floorP, plasterP), ('PRESENT', papN, whiteN, snowed(floorN, 'floor snow', .04, [(WX, Y - .4, 1.5, 1.8, .75), (2.6, 1.5, 1.2, .8, .20)], seed=2), plasterN)):
    with into(c):
        B('floor', (-1.9, YN, -.1), (X, Y, 0), fl); wall('wall back', 'x', Y, 0, X, 0, Z, pa, thick=.3, holes=[(WX - WW / 2, WX + WW / 2, W0, W1)]); wall('wall left', 'y', 0, YN, Y, 0, Z, pa, side=-1, thick=.14, holes=[(DOOR[0] - DOOR[1] / 2, DOOR[0] + DOOR[1] / 2, -.01, DOOR[2])]); wall('wall right', 'y', X, YN, Y, 0, Z, pa)
        n = wall('wall near', 'x', YN, 0, X, 0, Z, pa, side=-1); k = B('ceiling', (0, YN, Z), (X, Y, Z + .1), pl); n.visible_camera = not hide; k.visible_camera = SHOT != 'N2'
        g = [(DOOR[0] - DOOR[1] / 2 - .1, DOOR[0] + DOOR[1] / 2 + .1)]; wainscot('wainscot back', 'x', Y, 0, X, WZ, wo, panel=.40); wainscot('wainscot left', 'y', 0, YN, Y, WZ, wo, side=1, panel=.40, gaps=g); wainscot('wainscot right', 'y', X, YN, Y, WZ, wo, panel=.40)
        if not hide: wainscot('wainscot near', 'x', YN, 0, X, WZ, wo, side=1, panel=.40); cornice('cornice near', 'x', YN, 0, X, Z, wo, side=1, s=.7)
        for a in (('back', 'x', Y, 0, X, -1), ('left', 'y', 0, YN, Y, 1), ('right', 'y', X, YN, Y, -1)): cornice('cornice ' + a[0], a[1], a[2], a[3], a[4], Z, wo, side=a[5], s=.7)
        with at('door frame', (0, DOOR[0], 0), 90): casing('casing', DOOR[1], DOOR[2], wo)
        with at('window frame', (WX, Y, W0)): casing('window casing', WW, W1 - W0, wo, head=.12, side=.10)
        # the passage outside the door, so that light comes in only through it
        wall('passage far', 'y', -1.9, YN, Y, 0, Z, pl, side=-1); wall('passage a', 'x', .4, -1.9, -.14, 0, Z, pl, side=-1); wall('passage b', 'x', 3.2, -1.9, -.14, 0, Z, pl); B('passage top', (-2.0, YN, 2.7), (-.14, Y, 2.8), pl)
with at('window', (WX, Y + .14, W0), 0): window('window', WW, W1 - W0, 4, 4, whiteP, bar=.045, shards=[(1, 2), (2, 1), (2, 2), (0, 3)], frame=.06)
B('window post', (WX - .035, Y + .08, W0), (WX + .035, Y + .19, W1), whiteP)
muslin, muslinN = cloth('muslin', (.70, .62, .50), .9, .25), cloth('muslin old', (.30, .32, .36), .95, .4); blueC = cloth('blue cotton', (.10, .20, .30), .9, .1)
for k in (-1, 1):
    with at('curtain', (WX + k * (WW / 2 + .04), Y - .10, .30), 0, coll='PAST'): curtain('curtain', .62, 2.45, blueC, 5, .05, tie=(.85, .5, k * .9), seed=3 + k)
    with at('curtain old', (WX + k * (WW / 2 - .02), Y - .10, .30), 0, coll='PRESENT'): curtain('curtain old', .60, 2.42, muslinN, 5, .045, torn=.72, seed=12 + k, lean=.12 * k)
B('curtain rod', (WX - WW / 2 - .40, Y - .115, 2.73), (WX + WW / 2 + .40, Y - .085, 2.76), brass, 'PAST'); B('curtain rod', (WX - WW / 2 - .40, Y - .115, 2.73), (WX + WW / 2 + .40, Y - .085, 2.76), plain('iron', (.03, .03, .03), .5), 'PRESENT')

# --- door: hinge at the far side of the frame; opens into the room
def door(coll, wo):
    with at('door ' + coll, (.0, DOOR[0] + DOOR[1] / 2, .025), -90, coll=coll) as e: leaf('door leaf', DOOR[1], DOOR[2] - .03, wo, brass)
    return e
dP, dN = door('PAST', whiteP), door('PRESENT', whiteN)
def swing(e, deg): e.rotation_euler = (0, 0, math.radians(-90 + deg))
swing(dP, 0 if SHOT == 'W1' else 97); swing(dN, 0 if SHOT == 'W1' or RED else 74)        # in N1R both doors are part of the picture and shut: the console opens and slams them itself

# --- wardrobe with louvered doors (from inside, in W1, only its slats are there)
WD, WL, WH = .62, 1.50, 2.25
def wardrobe(coll, m, ajar):
    with into(coll):
        x0, y0, y1 = X - WD, WY - WL / 2, WY + WL / 2
        B('wardrobe', (x0, y0, .085), (X - .02, y0 + .035, WH), m); B('wardrobe', (x0, y1 - .035, .085), (X - .02, y1, WH), m); B('wardrobe', (x0, y0 + .036, WH - .04), (X - .02, y1 - .036, WH - .001), m); B('wardrobe', (x0, y0 + .036, .091), (X - .02, y1 - .036, .12), m); B('wardrobe back', (X - .05, y0, .08), (X - .03, y1, WH), hollow)
        B('wardrobe plinth', (x0 - .015, y0 - .01, 0), (X - .02, y1 + .01, .09), m, bevel=.008); molding('wardrobe crown', 'y', x0, y0 - .06, y1 + .06, [(0, WH), (.03, WH), (.06, WH + .06), (.06, WH + .09), (-.55, WH + .09), (-.55, WH)], m)
        with at('wardrobe door', (x0, y1 - .02, .10), -90 - ajar[0]): louvers('wardrobe leaf', WL / 2 - .022, WH - .14, m, hollow, knob=brass)
        with at('wardrobe door', (x0, y0 + .02, .10), 90 + ajar[1], (-1, 1, 1)) as e: louvers('wardrobe leaf', WL / 2 - .022, WH - .14, m, hollow, knob=brass)
        e.scale = (1, 1, 1); e.rotation_euler = (0, 0, math.radians(-90 + ajar[1])); e.location = (x0, y0 + .02 + WL / 2 - .022, .10)
        for y in (y0 + .1, y1 - .1): B('wardrobe foot', (x0 + .02, y - .04, 0), (x0 + .1, y + .04, .02), m)
if hide: wardrobe('PAST', plain('wardrobe paint', (.52, .50, .38), .4), (0, 0)); wardrobe('PRESENT', dusted(plain('wardrobe paint', (.52, .50, .38), .4), .5, .4, .75), (0, 0))

# --- bed with a canopy
BX = 1.15; bedP, bedN = cloth('quilt', (.62, .10, .08), .9), None
put('GothicBed_01', (BX, 4.08, 0), 0, (.92, 1.0, .92), coll='PAST'); ruin(put('GothicBed_01', (BX + .04, 4.05, -.10), (3.5, 4, 0), (.92, 1.0, .92), coll='PRESENT'), .8, .35, .55)
with into('PAST'):
    L('canopy crown', [(.20, 0), (.22, .02), (.20, .05), (.21, .09), (.0, .10)], (BX, Y - .16, 2.46), brass); canopy('canopy', BX, Y - .06, 2.50, .80, 1.25, .42, muslin, seed=2)
    M('blanket', [(BX + x * .66, 3.12 + 1.15 * y, .665 + .012 * math.sin(x * 5 + y * 9)) for y in (0, .25, .5, .75, 1) for x in (-1, -.5, 0, .5, 1)] + [], [(a * 5 + b, a * 5 + b + 1, a * 5 + b + 6, a * 5 + b + 5) for a in range(4) for b in range(4)], bedP, smooth=True)
    blob('pillow', [((BX, 4.75, .74), (.36, .20, .09))], cloth('pillow', (.74, .72, .66), .9), .02, 4); bear('bear', (BX + .16, 4.52, .68), 12, .85)
    st_ = paint('red', .9); blob('stocking', [((BX + .66, 3.02, 1.02), (BX + .66, 3.02, .78), .062, .055), ((BX + .66, 3.02, .76), (BX + .76, 3.00, .72), .055, .045)], st_, .012, 3); L('stocking cuff', [(.060, 0), (.078, .0), (.078, .07), (.060, .07)], (BX + .66, 3.02, 1.02), paint('white', .9))
with into('PRESENT'): L('canopy crown', [(.20, 0), (.22, .02), (.20, .05), (.21, .09), (.0, .10)], (BX, Y - .16, 2.46), plain('iron', (.03, .03, .03), .5)); canopy('canopy old', BX, Y - .06, 2.50, .76, 1.1, .5, muslinN, torn=.75, seed=5)

# --- table with room for the music box
def low_table(coll, old):
    e = put('round_wooden_table_01', (*TAB, 0), 0, (.56, .56, TH), coll=coll)
    if old: ruin(e, .12, .4, .75)
low_table('PAST', False); low_table('PRESENT', True); TOP = [TAB[0], TAB[1], round(TH * .9985, 3)]
with into('PAST'):
    L('doily', [(0, .002), (.24, .002), (.25, .001)], (*TAB, TH), cloth('lace', (.66, .62, .54), .9), n=32); candle('candle', (TAB[0] + .27, TAB[1] + .14, TH), .13, .016, color=(.75, .12, .08)); L('candle dish', [(0, 0), (.05, 0), (.055, .012), (.0, .006)], (TAB[0] + .27, TAB[1] + .14, TH), brass, n=14)
    for i in range(3): a = 2.5 + i * .33; L('tin soldier', [(0, 0), (.016, 0), (.013, .02), (.012, .045), (.016, .075), (.008, .082), (.010, .10), (.012, .13), (0, .135)], (TAB[0] + .29 * math.cos(a), TAB[1] + .29 * math.sin(a), TH), paint(('red', 'blue', 'red')[i], .3), n=8)

# --- rug, toys
rugA, rugB, rugC = cloth('rug', (.10, .17, .22), .95), cloth('rug band', (.55, .47, .32), .95), cloth('rug middle', (.36, .08, .06), .95); R0 = (TAB[0] + .42, TAB[1] - .05)
def rug(coll, a, b, c, r=1.35):
    with into(coll): [L('rug', [(0, h), (q, h)], (*R0, 0), m, n=48) for q, h, m in ((r, .010, a), (r - .09, .012, b), (r - .14, .014, c))]
rug('PAST', rugA, rugB, rugC); rug('PRESENT', cloth('rug old', (.09, .10, .12), .95), cloth('rug band old', (.20, .20, .21), .95), cloth('rug middle old', (.15, .12, .13), .95))
with into('PAST'):
    horse('rocking horse', (2.12, 3.42, 0), 196, 1.0); dollhouse("dolls' house", (5.55, 4.62, .47), -12, s=.98); B('toy chest', (5.02, 4.28, 0), (6.08, 4.95, .42), paint('blue', .5), bevel=.012); B('toy chest lid', (5.0, 4.25, .42), (6.1, 4.97, .45), paint('blue', .5), bevel=.01)
    blocks('blocks', (1.72, 1.08, 0), 20, tower=True, n=5, spread=.26, seed=3); toyball('toy ball', (2.45, .60, .115), .115); top('spinning top', (1.62, 2.52, 0), (0, 14, 40)); train('train', (4.55, .62, 0), 8, s=1.15); drum('drum', (4.95, 1.02, 0), 0); doll('doll', (3.84, 1.22, 0), 60, 1.1, dress='pink')
    # the toy shelf stands beside the door wall, far corner of the near side is seen only from the wardrobe
B('floor dark', (-1.9, YN - .2, -.12), (X, YN, -.1), hollow)
def shelf(coll, m, old):
    'white shelf with toys on the right wall, beside the wardrobe'
    with at('toy shelf', (X - .02, 3.62, 0), (0, 0, -90), coll=coll):
        w, d = 1.10, .30; [B('shelf', (x, -d, 0), (x + .03, 0, 1.55), m) for x in (-w / 2, w / 2 - .03)]; [B('shelf', (-w / 2, -d, z), (w / 2, 0, z + .025), m) for z in (.10, .50, .88, 1.24)]; M('shelf top', [(-w / 2, -.02, 1.55), (w / 2, -.02, 1.55), (w / 2, -.02, 1.24), (-w / 2, -.02, 1.24), (0, -.02, 1.74)], [(3, 2, 1, 4, 0)], m); B('shelf back', (-w / 2, -.015, .1), (w / 2, 0, 1.55), m)
        if not old:
            books('book', -.50, -.02, -.04, .525, seed=2); books('book', .12, .50, -.04, .905, seed=5); drum('drum', (.28, -.16, .525), 0, r=.10, h=.14); toyball('toy ball', (-.10, -.15, 1.36), .09, a='blue'); blob('clown', [((-.36, -.15, .98), (.06, .05, .08)), ((-.36, -.15, 1.10), .045)], paint('yellow', .8), .01, 2); L('clown hat', [(.045, 0), (0, .12)], (-.36, -.15, 1.13), paint('red')); train('train', (.10, -.15, .125), 0, s=1.2, wagons=1); put('carved_wooden_elephant', (.30, -.15, 1.265), 200, 1.7); star('star', (-.40, -.10, 1.38), .09, paint('yellow'))
        else: books('book old', -.50, .1, -.04, .525, seed=2, gap=.45); [B('book fallen', (.2 + .02 * i, -.24, .53 + .03 * i), (.42 + .02 * i, -.07, .555 + .03 * i), plain('book 4', (.22, .10, .05), .6)) for i in range(3)]
shelf('PAST', whiteP, False); shelf('PRESENT', dusted(whiteP, .7, .4, .7), True)
with into('PAST'):
    paperchain('paper chain', swag((.05, 5.05, 2.88), (WX, Y - .16, 2.90), .28)); paperchain('paper chain', swag((WX, Y - .16, 2.90), (X - .05, 5.05, 2.88), .28)); garland('garland', [(WX - WW / 2 - .1, Y - .02, W0 - .02), (WX + WW / 2 + .1, Y - .02, W0 - .02)], .07, seed=2, dens=600)
    for i, (x, z, r) in enumerate(((2.75, 2.16, .10), (3.12, 1.98, .075), (3.62, 2.22, .11), (4.02, 1.95, .08))): star('hanging star', (x, 4.85, z), r, paint('yellow', .4), turn=.3 * (-1) ** i, thread=Z - z - r)
    put('fancy_picture_frame_02', (5.55, Y - .01, 2.05), 0, .75); put('fancy_picture_frame_01', (.012, 3.55, 1.75), 90, 1.0)
with into('PRESENT'):
    for i, (x, z, r) in enumerate(((2.75, 2.16, .10), (4.02, 1.72, .08))): star('hanging star old', (x, 4.85, z), r, plain('star old', (.42, .44, .46), .9), turn=.7, thread=Z - z - r)
    h = ruin(horse('rocking horse old', (2.16, 3.40, 0), -55, 1.0, rock=5), .55, .15, .55); dollhouse("dolls' house old", (5.55, 4.62, .47), -12, s=.98, old=True); ruin(B('toy chest', (5.02, 4.28, 0), (6.08, 4.95, .42), paint('blue', .5), bevel=.012), .8, .4, .5)
    ruin(blocks('blocks old', (1.72, 1.08, 0), 20, tower=False, n=9, spread=.42, seed=4), .3, .4, .6); ruin(toyball('toy ball old', (1.30, 2.30, .10), .10), .5, .3, .5); ruin(bear('bear old', (2.52, .82, .02), (-84, 0, 40), .95), .6, .3, .5); ruin(top('spinning top old', (2.10, 2.62, .07), (0, 74, 20)), .3, .4, .6); ruin(doll('doll old', (3.84, 1.22, 0), 78, 1.1, dress='pink', tilt=(0, 9)), .5, .25, .6); ruin(drum('drum old', (4.95, 1.02, .12), (82, 0, 30)), .5, .3, .5)
    lath('lath', 'x', Y, 4.85, 5.6, 1.9, 2.75, lathM, seed=2); lath('lath', 'y', 0, 2.75, 3.4, 1.5, 2.45, lathM, side=1, seed=5); pw = paper('paperB', ART + '/nursery.png', 1.05, (.55, .62, .70), .6, .3, soft=.6); peel('peel', 2.02, Y, 2.72, .42, 1.0, pw, seed=4); peel('peel', 5.95, Y, 2.72, .45, 1.2, pw, seed=6, curl=.22)
    def fl(x, y):
        h = .40 * math.exp(-(abs(x - WX - .1) / 1.15) ** 3 - ((y - Y) / .75) ** 2) - .05
        return max(h, .24 * math.exp(-((x - .5) / .5) ** 2 - ((y - 2.9) / .35) ** 2) - .05)
    drift('snow', .05, X - .05, 2.2, Y - .02, fl, n=100, rough=.02); drift('sill snow', WX - WW / 2, WX + WW / 2, Y - .02, Y + .22, lambda a, b: .13 - .10 * abs(a - WX - .2), n=36, z=W0, rough=.03)
    drift('bed snow', BX - .62, BX + .62, 3.2, 4.9, lambda a, b: .16 * math.exp(-((a - BX - .35) / .45) ** 2 - ((b - 4.0) / .7) ** 2) - .03, n=44, z=.62, rough=.03); drift('table snow', TAB[0] - .36, TAB[0] + .36, TAB[1] - .36, TAB[1] + .36, lambda a, b: .055 * math.exp(-((a - TAB[0] - .22) / .14) ** 2 - ((b - TAB[1] - .16) / .13) ** 2) - .014, n=40, z=TH, rough=.004)
    rubble('plaster', .2, 6.2, -.3, 5, 90, .07, plasterN, 1); rubble('plaster', 4.4, 6.2, 4, 5.1, 30, .07, plasterN, 2, near=(5.2, 4.2, .3)); rubble('glass', 2.2, 4.6, 3.6, 4.9, 30, .05, cloth('ice', (.55, .68, .8), .3, .5), 5, flat=.15, near=(3.3, 4.2, .4)); cobweb('web', (.02, Y - .02, Z - .2), (.9, 0, 0), (0, 0, -.8), seed=3)
    haze((0, YN, 0), (X, Y, Z), dict(N1=.045, N2=.008, W1=.02, N1R=.022, W1R=.014)[NAME], .5)
if not hide:   # W1 also sees the wall behind N1's camera
    with into('PAST'):
        put('GothicCommode_01', (3.3, YN + .32, 0), 180, .80); put('ornate_mirror_01', (3.3, YN + .015, 1.62), 180, 1.1); put('painted_wooden_chair_01', (4.7, YN + .5, 0), 205, .72); e = put('fir_sapling', (1.75, .10, .26), 0, height=1.35, keep=['sapling_a']); L('tree pot', [(0, 0), (.13, 0), (.17, .26), (.13, .26), (0, .24)], (1.75, .10, 0), paint('red')); garland('tree ribbon', [(1.75 + .30 * (1 - t / 26) * math.cos(t * .8), .10 + .30 * (1 - t / 26) * math.sin(t * .8), .55 + t * .036) for t in range(26)], .02, seed=3, dens=60, mat=paint('red'))
    with into('PRESENT'): ruin(put('GothicCommode_01', (3.3, YN + .32, 0), 180, .80), .6, .3, .5); ruin(put('ornate_mirror_01', (3.3, YN + .015, 1.60), (0, 14, 180), 1.1), 0, .3, .5); ruin(put('painted_wooden_chair_01', (4.75, YN + .55, .16), (0, 88, 150), .72), .6, .3, .6)
for i, (x, y, h) in enumerate(() if RED else ((2.35, 9.2, 8.0), (4.9, 8.6, 7.0), (1.2, 12, 9))): bare_tree('tree outside', (x, y, -3.4), h, 41 + i, plain('bark', (.05, .05, .05), .9), lean=.1 * (-1) ** i)

if SHOT == 'N2':   # from above: the plain pattern of the window on the floor, no table shadow (the only dark circle here is his)
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(o.name.startswith(k) for k in ('curtain old', 'window shard', 'hanging star old', 'tree outside')): o.visible_shadow = False
        if o.type == 'MESH' and o.users_collection[0] == COLL['PRESENT'] and o.parent and o.parent.name.startswith('round_wooden_table'): o.visible_shadow = False
        if o.name.startswith('table snow'): o.visible_shadow = False
        if o.name.startswith('rocking horse old'): o.hide_render = True
# --- light, cameras
moon = moon_light((-.06, -.85, -.52), 3.4, sky=.06); moon.data.angle = math.radians(.5)
if not RED: fill('snow light', (WX, Y - .3, 1.7), (3.2, 1.0, .5), (1.9, 1.8), 16)
else:   # a pane of paint in front of the window: the light takes its colors from it, so its pattern lies on the floor and in the air
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/tools'); import pour; HF, PAL, PX = pour.field(), (pour.palette() / 255) ** 2.2, 90
    PANE = (WX - 1.2, W0 - .2, 2.4); PY_ = Y + .36; pane = M('pane', [(PANE[0], PY_, PANE[1]), (PANE[0] + 2.4, PY_, PANE[1]), (PANE[0] + 2.4, PY_, PANE[1] + 2.4), (PANE[0], PY_, PANE[1] + 2.4)], [(0, 1, 2, 3)], plain('pane', (0, 0, 0), 1)); pane.visible_camera = False
    uv = pane.data.uv_layers.new(name='pane'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    pm = bpy.data.materials.new('paint outside'); pn, pk = nodes(pm); t_ = pn.new('ShaderNodeTexImage'); g_ = pn.new('ShaderNodeBsdfTransparent'); u_ = pn.new('ShaderNodeUVMap'); u_.uv_map = 'pane'
    pk.new(u_.outputs[0], t_.inputs['Vector']); pk.new(t_.outputs['Color'], g_.inputs['Color']); pk.new(g_.outputs[0], pn['Material Output'].inputs['Surface']); pane.data.materials.clear(); pane.data.materials.append(pm)
    def paint_at(t):        # a new image each time: Cycles keeps the old dots of a changed one
        pi = bpy.data.images.new(f'pour {t}', PX, PX, float_buffer=True); pi.colorspace_settings.name = 'Non-Color'; a = np.ones((PX, PX, 4), np.float32); a[..., :3] = PAL[pour.frame(HF, t, PX, PX)][::-1]; pi.pixels.foreach_set(a.ravel()); pi.update(); t_.image = pi
    paint_at(0); moon.data.energy = 38; moon.data.angle = math.radians(1.6); moon['sky'] = 0; GLOW = [fill('red glow', (WX, Y - .3, 1.7), (3.2, 1.0, .5), (1.9, 1.8), 7, color=(1, .045, .02))]
VERA = os.environ.get('VERA'); st = standin() if VERA and SHOT != 'W1' else None
for o in (st.children_recursive if st and 'x' in os.environ.get('KIND', '') else []): o.visible_shadow = False
FLOOR = rect('floor', (0, YN, 0), (X, 0, 0), (0, Y - YN, 0)); extra = dict(room=[X, Y, Z], table_top=TOP, wardrobe=[X - WD, WY, 0], door=[0, DOOR[0], 0])
STEP = 30                                                      # N1R: one picture of the light per half second; W1R: one per two seconds, all round the period
if NAME == 'N1R':
    GLOW.append(fill('front light', (3.2, YN + .2, 2.7), (3.6, 3.6, .4), (3.5, .8), 1.6, color=(.62, .12, .22))); GLOW += [fill('door glow', (2.1, .1, 2.3), (0, 1.75, 1.0), (.9, .9), 26, color=(1, .085, .045)), fill('wardrobe glow', (3.9, .3, 2.4), (X - WD, WY, 1.1), (.6, .6), 8, color=(1, .07, .035)), fill('floor glow', (3.0, .6, 2.9), (2.6, 1.6, 0), (2.6, 1.0), 4, color=(1, .06, .03))]; cam = camera('N1R', (3.02, -2.95, 1.62), (3.02, 2.6, 1.12), lens=25); lam = steps(11)
    q = dict(cam=cam, lamps=lam, feet=[list(p) for p in FEET], outside=1, uneven=.13, field=1, panes=[dict(o=[PANE[0], PY_, PANE[1] + 2.4], u=[1, 0, 0], live=[0, 2.4, 0, 2.4], stride=1)], receivers=[FLOOR], **extra)
elif SHOT == 'N1':
    fill('front light', (3.2, YN + .2, 2.7), (3.6, 3.6, .4), (3.5, .8), 12); cam = camera('N1', (2.95, -3.35, 1.85), (3.28, 2.6, 1.05), lens=30); lam = walk(FEET, .108)
    q = dict(cam=cam, lamps=lam, receivers=[FLOOR, rect('wall back', (0, Y, 0), (X, 0, 0), (0, 0, Z)), rect('wall left', (0, YN, 0), (0, Y - YN, 0), (0, 0, Z))], **extra)
elif SHOT == 'N2':
    cam = camera('N2', (2.52, 1.62, 4.6), (2.52, 1.95, 0), lens=62); lam = walk(FEET2, .15); q = dict(cam=cam, lamps=lam, receivers=[FLOOR], **extra)
else:
    slat = plain('slat paint', (.13, .115, .085), .5); EYE = (X - .30, WY, .89); D_ = .26; F_ = 29 / 36 * 320; inside = plain('inside', (.03, .025, .02), .9)
    for y in (() if os.getenv('UNLATCH') else (-103, -8, 87, 182, 277)):   # louvers by their place in the picture (dots from the top), so that the lamp always stays in one gap
        z = EYE[2] + (120 - y) / F_ * D_; x = EYE[0] - D_; M('louver', [(x - .022, WY - .7, z - .017), (x - .022, WY + .7, z - .017), (x + .010, WY + .7, z + .012), (x + .010, WY - .7, z + .012), (x - .018, WY - .7, z - .023), (x - .018, WY + .7, z - .023), (x + .014, WY + .7, z + .006), (x + .014, WY - .7, z + .006)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7)], slat)
    x = EYE[0] - D_; B('inside', (X - .06, WY - .72, 0), (X - .03, WY + .72, WH), inside); B('inside', (x + .03, WY - .75, 0), (X - .03, WY - .72, WH), inside); B('inside', (x + .03, WY + .72, 0), (X - .03, WY + .75, WH), inside); B('inside', (x + .03, WY - .75, WH), (X - .03, WY + .75, WH + .03), inside); B('inside', (x + .03, WY - .75, .05), (X - .03, WY + .75, .08), inside)
    f_ = [fill('door light', (2.6, 3.4, 2.3), (0, 1.72, 1.0), (.5, .5), 4 if RED else 15, **(dict(color=(1, .05, .03)) if RED else {})), fill('side light', (2.6, YN + .1, 2.6), (1.6, 2.2, .3), (2.6, .8), 3 if RED else 16, **(dict(color=(.62, .10, .16)) if RED else {}))]
    if RED: GLOW += f_; STEP = 120
    cam = camera('W1', EYE, (.0, 1.96, .89), lens=29); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 4.2; cam.data.dof.aperture_fstop = 2.0
    N_ = [(-1.45, DOOR[0], .75), (-.95, DOOR[0], .75), (-.62, DOOR[0], .75), (-.42, DOOR[0], .75), (-.22, DOOR[0] - .02, .75), (0.0, DOOR[0] - .02, .75)]; a, b = Vector((.28, DOOR[0] - .01, .75)), Vector((X - .30 - .26 - .70, WY, .75)); n = 19
    lam = dict(kind='chain', nodes=[list(p) for p in N_] + [list(a.lerp(b, i / n)) for i in range(n + 1)]); q = dict(cam=cam, lamps=lam, door_open=2, door_angles=[0, 0, 14, 38, 68, 95], receivers=[FLOOR], **extra)
    if RED: q = dict(cam=cam, lamps=steps(8), receivers=[FLOOR], **extra)
def on_lamp(shot, i, p):
    if shot == 'W1': swing(dP, ([0, 0, 14, 38, 68, 95] + [95] * 99)[i])
    if st: pose_standin(st, FEET if shot == 'N1' else FEET2, p)
def red_light(i):       # the still part (i < 0): glow without a pattern. The moving part: only the light that comes through the paint
    bpy.data.objects['LAMP'].hide_render = True; moon.hide_render = i < 0
    for o in GLOW: o.hide_render = i >= 0
    if i >= 0: paint_at(i * STEP)
if RED: studio({NAME: q}, moon, lambda n, i, p: red_light(i), lambda n: red_light(-1), present=('BOTH', 'PRESENT'), past=('BOTH', 'PRESENT'))
elif os.getenv('UNLATCH'):
    assert SHOT == 'W1'
    ARGV[1] = 'OPEN'
    studio({'OPEN':q}, moon, lambda *args: swing(dP,95))
else: studio({SHOT: q}, moon, on_lamp)
