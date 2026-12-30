"""the two together: walking hand in hand, and holding hands"""
import numpy as np, preview as pv
V, J, L = pv.Model('vera'), pv.Model('jonas'), pv.Model('lamp'); ims = []
for i in range(0, 34, 3):
    ims.append(pv.draw_people(pv.Cam((-.2, 4.2, 1.2), (-.25, 0, .8)), [(V, V.frame('walk_hold', i), (0, 0, 0), 0, L), (J, J.frame('walk_hold', i), J.d['anims']['walk_hold']['beside_vera'], 0, None)], bg=(50, 46, 56)).crop((70, 20, 250, 220)))
for i in range(0, 34, 3):
    ims.append(pv.draw_people(pv.Cam((-4.0, .1, 1.2), (-.2, 0, .8)), [(V, V.frame('walk_hold', i), (0, 0, 0), 0, L), (J, J.frame('walk_hold', i), J.d['anims']['walk_hold']['beside_vera'], 0, None)], bg=(50, 46, 56)).crop((70, 20, 250, 220)))
pv.sheet(ims, 6).save('work/pair_walk.png'); ims = []
for a in (90, 60, 20, 270, 200, 130):
    c = pv.around(a, 2.6, 1.1, (0, .28, .62))
    ims.append(pv.draw_people(c, [(V, V.frame('kneel_hold', 0), (0, 0, 0), 0, None), (J, J.frame('tilt' if a in (20, 130) else 'hold', 29 if a in (20, 130) else 0), (0, .55, 0), 180, None)], lamp=(.7, .6, 1.5), bg=(50, 46, 56)).crop((40, 0, 280, 240)).resize((480, 480), 0))
pv.sheet(ims, 3).save('work/pair_kneel.png')
