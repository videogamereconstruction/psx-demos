import numpy as np
from rig import *
from meshkit import unit
import jonas_mesh as JM
from vera_anims import meet, child_hands, slerp
RIG = Rig(JM.BONES); H = RIG.head; TAU = 2 * np.pi
FT = {s: Foot(H('foot_' + s), heel=-.050, ball=.088, x=H('foot_' + s)[0]) for s in 'RL'}
OFFSET = np.array([-.625, .02, 0])                                        # where he walks, seen from Vera
def hframe(S):
    s = 1 if S == 'R' else -1; w = H('hand_' + S); d = unit(w - H('farm_' + S)); y = np.array([0, 1., 0]); lat = unit(np.cross(y, d)); return w, d, y, lat if lat[0] * s > 0 else -lat
def hand_rot(S, fingers, thumb): w, d, y, lat = hframe(S); return align(d, y, fingers, thumb)
PALM = {S: hframe(S)[0] + hframe(S)[1] * .060 - hframe(S)[3] * .010 for S in 'RL'}
def foot(S, y=0., x=None): return np.array([H('foot_' + S)[0] if x is None else x, H('foot_' + S)[1] + y, H('foot_' + S)[2]])
def legs(p, R, L):
    for S, (a, pitch, yaw) in (('R', R), ('L', L)):
        s = 1 if S == 'R' else -1; Q = Rz(yaw); p.ik('thigh_' + S, 'shin_' + S, 'foot_' + S, a, Q @ np.array([.05 * s, 1, .1]), (0, 1, 0)); p.world('foot_' + S, Q @ Rx(pitch))
def arm(p, S, swing, out, flex):
    s = 1 if S == 'R' else -1; l1, l2 = [np.linalg.norm(H(b) - H(a)) for a, b in (('uarm_' + S, 'farm_' + S), ('farm_' + S, 'hand_' + S))]
    U = Rx(swing) @ Ry(-s * out); t = p.pos('uarm_' + S) + U @ np.array([0, 0, -l1]) + U @ Rx(flex) @ np.array([0, 0, -l2]); p.ik('uarm_' + S, 'farm_' + S, 'hand_' + S, t, U @ np.array([s * .15, -1, 0]), (0, -1, 0))
def posture(p, spine=1., chest=2., head=2., hturn=0., hside=0., turn=0.):
    p.local('spine', body(spine, turn * .5)); p.local('chest', body(chest, turn * .5)); p.world('head', body(head, hturn, hside))
def stand(b=0., head=(1, 0, 0)):
    p = Pose(RIG, (0, 0, .553 + b * .0004), body(0)); posture(p, 0, 1 - b * .5, *head); legs(p, (foot('R'), 0, -5), (foot('L'), 0, 5)); return p
def still(n=45):
    P = []
    for i in range(n): p = stand(np.sin(TAU * i / n), (3, 0, 0)); arm(p, 'R', 1, 11, 7); arm(p, 'L', 1, 11, 7); P.append(p)
    return P
def reach(p, S, point, R, pole):
    w = np.asarray(point) - R @ (PALM[S] - H('hand_' + S)); p.ik('uarm_' + S, 'farm_' + S, 'hand_' + S, w, pole, (0, -1, 0)); p.world('hand_' + S, R)
def walk_hold(n=34, cycles=3, v=.95):
    T = n / 15 / cycles; st = .56; P = []; RH = hand_rot('R', (.62, .10, .78), (-.25, .95, .10))
    for i in range(n):
        ph = i / n * cycles; t = i / n; F = {S: FT[S].cycle(ph + (0 if S == 'R' else .5), v, T, st, .170, strike=10, off=-44, lift=.035, rise=.40, mid=-34) for S in 'RL'}
        hop = np.cos(2 * TAU * (ph - .30)); one = np.cos(TAU * (ph - .30)); z = .530 + .011 * hop + .005 * one; yaw = 6 * np.cos(TAU * ph)      # a small skip: he springs more off one foot
        p = Pose(RIG, (.010 * np.sin(TAU * (ph + .02)), .012, z), body(2, yaw, -2.5 * np.sin(TAU * ph))); posture(p, 2, 3, 0 + 2 * hop, 5 + 2 * np.sin(TAU * t), 2 * np.sin(TAU * ph), -yaw * 1.8)
        legs(p, (F['R'][0], F['R'][1], -3), (F['L'][0], F['L'][1], 3)); arm(p, 'L', 4 + 24 * np.cos(TAU * (ph - .02)), 15 + 3 * hop, 26 + 10 * np.cos(TAU * ph))
        reach(p, 'R', meet(t) - OFFSET, RH, (.25, -.7, -1)); P.append(p)
    return P
def hold_pose(t, tilt=0., side=0., b=0.):
    """hands forward in Vera's; she kneels 0.55 m in front of him, turned toward him"""
    p = Pose(RIG, (0, .006, .553 + b * .0004), body(1)); posture(p, 1, 3 - b * .4, 1 + tilt, 0, side); legs(p, (foot('R'), 0, -5), (foot('L'), 0, 5)); C = child_hands(t)
    for S, V in (('R', 'L'), ('L', 'R')):
        s = 1 if S == 'R' else -1; q = C[V]; pt = np.array([-q[0], .55 - q[1], q[2] + .014]); reach(p, S, pt, hand_rot(S, (-.10 * s, .97, -.16), (-s, .0, .20)), (s * .6, -.6, -1))
    return p
def hold(n=30): return [hold_pose(i / n, 0, 0, np.sin(TAU * i / n)) for i in range(n)]
def tilt(n=30):
    P = []
    for i in range(n): a = ease(i / 15, .15, 1.75); P.append(hold_pose(0, -15 * a, 21 * a))
    return P
def count(n=30):
    P = []
    for i in range(n):
        b = np.sin(TAU * i / n); p = Pose(RIG, (0, -.004, .551 + b * .0004), body(1)); posture(p, 6, 9 - b * .7, 31 + .6 * b); legs(p, (foot('R'), 0, -4), (foot('L'), 0, 4)); p.pos('head'); hr = p.rot('head')
        for S in 'RL':
            s = 1 if S == 'R' else -1; eye = (np.array([s * .031, .100, .997]) - JM.HEAD_PIVOT) * JM.HEAD_SCALE + JM.HEAD_PIVOT; pt = p.pos('head') + hr @ (eye - H('head')); R = hr @ hand_rot(S, (-.34 * s, -.10, .93), (s * .94, .10, .33)); reach(p, S, pt, R, (s * .55, .10, -1))
        P.append(p)
    return P
def lantern(walking=False, closing=False):
    poses = walk_hold() if walking else still(26 if closing else 16)
    for i,p in enumerate(poses):
        t = i / len(poses)
        sway = np.sin(6*np.pi*t if walking else 2*np.pi*t)
        close = ease(t, .18, .98) if closing else 0
        if not walking:
            posture(p, 3+6*close, 2+2*close, 2+17*close, -9*close, 3+5*close)
            if closing:
                reach(p, 'L', (-.33+.25*close,.145+.17*close,.84-.07*close),
                      hand_rot('L', (0,.25,.97), (1,0,0)), (-1,-.5,-1))
            else: arm(p,'L',5,16,14)
        reach(p, 'R', (.284+.012*sway, .27, .824+.009*sway-.105*close),
              hand_rot('R', (0,.84,-.52), (-1,0,0)), (.54,-.5,-1))
    return poses

def build_all():
    return {'still': to_anim(still(), True), 'walk_hold': to_anim(walk_hold(), True, extra=dict(speed=.95, travel=round(.95 * 34 / 15, 4), beside_vera=[round(float(x), 4) for x in OFFSET])),
            'hold': to_anim(hold(), True), 'tilt': to_anim(tilt(), False), 'count': to_anim(count(), True),
            'carry': to_anim(lantern(walking=True), True), 'wait': to_anim(lantern(), True),
            'shut': to_anim(lantern(closing=True), False)}
