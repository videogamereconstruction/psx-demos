#!/usr/bin/env python3
# SEEK: the whole sound timeline. Move times here when the picture's edit changes, then run  sound/make.sh
# All cue times are film seconds. Everything below them is written relative to a cue.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import GRIP
BLACK, SLIPS = 0, 2.6                                               # the note comes under the door
EXT, TITLE, DOOR1, HALL, WALL = 21, 25.2, 31, 35.5, 47.5
DOOR2, DINING, HEADS = 58, 60.5, (69.1, 72.9)
CORR, HAND, GIGGLE, STOPS = 76, 78.8, 87, 88.6
NURS, ITEM, CHOKE, SLIDE, GLIDE = 89.5, 107.5, 121.6, 125.7, 128
RUG, ASK, CHOSEN, BLOW = 131, 140.4, 145.4, 146.4
GOLD, CANDLE, MYTURN, GROWS, DARK = 152.5, 153, 179.8, 181.3, 185.5
ALONE, NODOOR, RUN, SHUT, PULL, INSIDE = 186.2, 189.6, 194, 203.17, 206.28, 207
COUNT = [190 + 2 * i for i in range(20)]                            # five, ten ... one hundred: every two seconds, whatever happens
READY, LIGHT, FOUND = 231.5, 234, 243
CUT, GONE, DAYS, HIDE, END = 244, 246, 247, 263.2, 269

Q = 25                                                              # candle tempo: ticks (1/60 s) per beat, 3 beats a bar
CANDLES = [round(CANDLE * 60) + Q * b for b in (0, 1, 3, 4, 6, 7, 8, 9, 12, 13, 15, 16)]   # best film ticks for FX_CANDLE: the tune's own rhythm

# The lullaby. (beat, length, note). Bars of three: one-two--, three-four--, five-six-seven, eight---
TUNE = [(0,1,'A5'),(1,2,'D6'), (3,1,'C6'),(4,2,'A5'), (6,1,'Bb5'),(7,1,'A5'),(8,1,'G5'), (9,3,'A5'),
        (12,1,'A5'),(13,2,'F6'), (15,1,'E6'),(16,2,'D6'), (18,1,'Bb5'),(19,1,'G5'),(20,1,'E5'), (21,3,'D5')]
LEFT = [(0,'D4'),(2,'F4'), (3,'C4'),(5,'F4'), (6,'Bb3'),(8,'D4'), (9,'A3'),(11,'E4'), (12,'Bb3'),(14,'F4'), (15,'G3'),(17,'Bb3'), (18,'A3'),(20,'C#4'), (21,'D4'),(22,'A4')]   # the box's few low teeth

from compiler import *
S = Song('film', round(END * 60))
def beats(t0, durs):   # beat number (may be a fraction) -> tick, from the length of each beat
    c = [t0]; [c.append(c[-1] + d) for d in durs]; return lambda b: c[min(int(b), len(c) - 1)] + (b - int(b)) * (durs[min(int(b), len(durs) - 1)])
def lullaby(T, first=0, last=24, db=-20, low=-27, cents=0, shift=0, inst='box', pan=0, left=True, len_=1.6, song=None):
    s = song or S
    for b, l, n in TUNE:
        if first <= b < last: s.n(T(b - first), inst, note(n) + shift, max(30, (T(b - first + l) - T(b - first)) * len_), db + (0 if b % 3 == 0 else -1.5 if l > 1 else -2.5), pan, cents)
    for b, n in LEFT:
        if left and first <= b < last: s.n(T(b - first), inst, note(n) + shift, max(40, (T(b - first + 1) - T(b - first)) * len_ * 1.6), low - (0 if b % 3 == 0 else 3), pan - 8, cents)
def chord(s, t, dur, inst, notes, db, spread=30, cents=0, **k):
    m = notes.split(); [s.n(t, inst, note(n), dur, db, round(spread * (2 * i / max(1, len(m) - 1) - 1)) if len(m) > 1 else 0, cents, **k) for i, n in enumerate(m)]

# ---- 0: the count in the dark, then the house in the snow
S.reverb(BLACK, 62); S.amb(BLACK, wind=-60, house=-70, lamp=-80, ramp=.05); S.amb(BLACK + .1, wind=-46, ramp=4)
for i,t in enumerate([9.4,12.4,15.2,211,213]): S.say(t,'verse%d'%i,-21 if i < 3 else -19)
NIGHTS = [8.85, 10.65, 12.15, 13.35]                                # in the dark she scratches: one more each time it grows light (rooms/movies.py)
for t,db,pan,c in [(SLIPS,-34,0,-710),(SLIPS+.32,-38,0,-440),(93.2,-27,44,50),(93.68,-29,42,-150),(94.65,-25,44,-310),(217.6,-40,-20,-520),(219.4,-41,24,-380)] + [(DAYS+t,-25.5,-12,c) for t,c in zip(NIGHTS,(-260,-180,-330,-60))]:
    S.n(sec(t),'scratch',None,42,db,pan,c)
S.n(sec(5.0),'bowpad',note('D2'),sec(2.6),-32,0,bend=-500,over=sec(2.4))
S.n(sec(2),'bowpad',note('D2'),sec(7),-36,-10)
S.amb(EXT - .2, wind=-32, ramp=1.6); S.say(READY, 'farready', -23.5)
S.n(sec(EXT + 1), 'bowpad', note('D2'), sec(6.6), -35, -10); S.n(sec(EXT + 4), 'glass', note('A5'), sec(9.), -40, 25)
T = beats(sec(TITLE), [42, 42, 44] * 4); lullaby(T, 0, 12, -24, -40, shift=-12, inst='piano', left=False, len_=1.25)
for b, l, n, lo in ((0, 3, 'D3 F3 A3', 'D2'), (3, 3, 'C3 F3 A3', 'C2'), (6, 3, 'D3 G3 Bb3', 'Bb1'), (9, 3.4, 'E3 A3 D4', 'A1')): chord(S, T(b), T(b + l) - T(b), 'pad', n, -33); S.n(T(b), 'bowpad', note(lo), T(b + l) - T(b), -32, 0)
for b, n in ((0, 'D3'), (3, 'C3'), (6, 'Bb2'), (9, 'A2')): S.n(T(b), 'piano', note(n), 110, -30, -12)
S.amb(DOOR1 + .4, wind=-46, ramp=1.2); S.amb(HALL - 1.6, wind=-44, house=-36, lamp=-41, ramp=1.6)

# ---- 25: the hall. A quiet room to be safe in: harp and felt piano, the tune in very long notes
CALM = [('D3 A3 E4 F4 E4 A3', 'D2'), ('Bb2 F3 D4 A4 D4 F3', 'Bb1'), ('A2 F3 C4 G4 C4 F3', 'A1'), ('C3 G3 C4 E4 C4 G3', 'C2'), ('G2 D3 Bb3 A4 Bb3 D3', 'G1'), ('C3 Bb3 D4 E4 D4 Bb3', 'C2'), ('A2 E3 A3 D4 A3 E3', 'A1'), ('A2 E3 G3 C#4 G3 E3', 'A1'),
        ('D3 A3 E4 F4 E4 A3', 'D2'), ('Bb2 F3 D4 A4 D4 F3', 'Bb1'), ('C3 G3 E4 G4 E4 G3', 'C2'), ('F3 C4 F4 A4 F4 C4', 'A1'), ('G2 D3 Bb3 F4 Bb3 D3', 'G1'), ('E3 Bb3 D4 G4 D4 Bb3', 'C2'), ('A2 E3 G3 C#4 G3 E3', 'A1'), ('D3 A3 D4 E4 D4 A3', 'D2')]
AIR = [(0, 'A4'), (3, 'D5'), (6, 'C5'), (9, 'A4'), (12, 'Bb4'), (14, 'A4'), (15, 'G4'), (18, 'A4'), (24, 'A4'), (27, 'F5'), (30, 'E5'), (33, 'D5'), (36, 'Bb4'), (39, 'G4'), (42, 'E4')]
def calm(s, t0, bar, first, last, harp=-29, air=-25, detune=lambda t: 0, bass=-33, inst='piano'):
    for i in range(first, last):
        t = t0 + (i - first) * bar; arp, lo = CALM[i % 16]
        for k, n in enumerate(arp.split()): u = t + k * bar / 6; s.n(u + (k % 2) * 1.5, 'harp', note(n), bar * .62, harp + (2 if k == 0 else -1.5 if k % 2 else 0), -26 + 9 * k, detune(u))
        if bass: s.n(t, 'bowpad', note(lo), bar - 8, bass, 6, detune(t))
        for b, n in AIR:
            if air and i * 3 <= b < i * 3 + 3: u = t + (b - i * 3) * bar / 3; s.n(u, inst, note(n), bar * .95, air, 14, detune(u))
S.reverb(HALL - 1, 50); t0 = sec(HALL + 1.4); calm(S, t0, 88, 0, 9)
S.n(t0 + 432, 'glass', note('E5'), 400, -40, 34)
# ---- 43: her shadow on the wall. The same music, but something answers it: a second music box, a quarter tone too high, far off
t1 = t0 + 9 * 88; calm(S, t1, 88, 9, 14, -30.5, -28, lambda t: -14 * (t - t1) / 540, -31.5)
T = beats(t1 + 60, [50, 52, 54, 54, 56, 60]); lullaby(T, 0, 6, -35, cents=50, inst='boxfar', left=False, pan=-52)
S.n(sec(WALL + 4), 'bowpad', note('Eb2'), sec(6), -40, -20)
S.amb(DOOR2 - .3, lamp=-60, house=-40, ramp=.8); S.amb(DINING - .8, lamp=-41, house=-34, wind=-42, ramp=1.2)

# ---- 57: dinner. A waltz from a room that has been empty for years; as the heads turn it sinks and tires
t0 = sec(DINING + 1.0); h0, h1 = sec(HEADS[0]), sec(HEADS[1]); c = [t0]
while c[-1] < h1 + 30: c.append(c[-1] + 30 + 16 * max(0, (c[-1] - h0) / (h1 - h0)) ** 1.3)
sink = lambda t: -12 - 170 * max(0, min(1.2, (t - h0) / (h1 - h0))) ** 1.6
T = lambda b: c[min(int(b), len(c) - 1)] + (b % 1) * 30
for b, l, n in TUNE:
    if T(b) < h1 - 20: u = T(b); S.n(u, 'celesta', note(n) - (0 if note(n) > 76 else 0), T(b + l) - u + 14, -29, 22, sink(u) - 6, bend=sink(T(b + l)) - sink(u))
for i, (lo, up) in enumerate((('D3', 'F3 A3 D4'), ('C3', 'F3 A3 C4'), ('Bb2', 'G3 Bb3 D4'), ('A2', 'E3 A3 C#4'), ('Bb2', 'F3 Bb3 D4'), ('G2', 'G3 Bb3 E4'), ('A2', 'G3 Bb3 C#4'), ('D3', 'F3 A3 D4'))):
    if T(3 * i) < h1 - 40:
        u = T(3 * i); S.n(u, 'piano', note(lo), 50, -30, -24, sink(u))
        for k in (1, 2): u = T(3 * i + k); [S.n(u + 1.5 * j, 'piano', note(x), 17, -36.5, -10 + 8 * j, sink(u)) for j, x in enumerate(up.split())]
S.n(sec(HEADS[0]), 'bowpad', note('D2'), sec(6.6), -28, -14, bend=-100, over=sec(4)); S.n(sec(HEADS[0]) + 6, 'bowpad', note('A2'), sec(6.4), -31, 14, bend=-130, over=sec(4)); S.n(sec(HEADS[1]) - 20, 'glass', note('C#6'), sec(3.4), -40, 40, -30)
S.amb(HEADS[1], house=-31, ramp=2)

# ---- 75: the corridor. The tenderest music so far, for a hand that is not there
S.amb(CORR - .4, house=-37, wind=-39, lamp=-40, ramp=1.5); S.n(sec(CORR + .6), 'pad', note('D3'), sec(3.6), -35, -20); S.n(sec(CORR + 1.2), 'pad', note('A3'), sec(3.), -36, 20)
T = beats(sec(HAND), [34, 34, 35] * 5); lullaby(T, 0, 12, -26, shift=-12, inst='celesta', left=False, pan=10, len_=1.4)
for i, (n, lo, arp) in enumerate((('F3 A3 D4', 'Bb1', 'Bb2 F3 A3 D4 A3 F3'), ('F3 A3 C4', 'A1', 'A2 F3 A3 C4 A3 F3'), ('F3 Bb3 D4', 'G1', 'G2 D3 Bb3 F4 Bb3 D3'), ('E3 A3 D4', 'A1', 'A2 E3 A3 D4'))):
    d = 100 if i < 3 else 170; chord(S, T(3 * i), d, 'pad', n, -28.5 + i * .5); S.n(T(3 * i), 'bowpad', note(lo), d, -32, 0); [S.n(T(3 * i + k / 2), 'harp', note(x), 30, -32, -30 + 10 * k) for k, x in enumerate(arp.split())]
S.say(GIGGLE, 'giggle', -26, pan=30); S.n(sec(STOPS - .4), 'glass', note('A5'), sec(2.6), -40, -30, 25); S.amb(STOPS, house=-35, ramp=1)

# ---- 94: his room. Low bows that beat against each other, and the wrong music box again, nearer
S.amb(NURS - .6, house=-33, wind=-40, lamp=-41, ramp=1.2)
S.n(sec(NURS + .8), 'bowpad', note('D2'), sec(8.4), -30, -30); S.n(sec(NURS + 1.4), 'bowpad', note('D2'), sec(7.8), -32, 30, 22); S.n(sec(NURS + 9.6), 'bowpad', note('Bb1'), sec(6.4), -30, -30); S.n(sec(NURS + 10.), 'bowpad', note('Bb1'), sec(6.), -32, 30, 26); S.n(sec(NURS + 10.4), 'pad', note('F3'), sec(5), -37, 0, 10)
T = beats(sec(NURS + 4.0), [50, 54, 60, 58, 62, 70, 66, 74, 86]); lullaby(T, 12, 20, -33, cents=50, inst='boxfar', left=False, pan=44)
S.n(sec(NURS + 3), 'piano', note('D3'), 150, -30, -16); S.n(sec(NURS + 10), 'piano', note('Bb2'), 150, -30, -16)

# ---- 112: Jonas's music box, bare, a little slow, out of breath. It breaks off at CHOKE, one tooth before the end of the phrase
S.amb(ITEM - .3, house=-50, wind=-52, lamp=-55, ramp=.6); S.reverb(ITEM, 40); S.n(sec(ITEM + .45), 'ratchet', None, 60, -31, 0); S.n(sec(ITEM + .95), 'ratchet', None, 60, -32, 0, 40)
BOXQ = [37, 37, 40, 37, 38, 41, 36, 37, 39, 38, 38, 45, 38, 38, 41, 37, 38, 42, 39, 41]     # it takes a breath before the second phrase; two teeth of bar 7, then nothing
T = beats(sec(CHOKE) - sum(BOXQ), BOXQ); lullaby(T, 0, 20, -20.5, -27, left=True, len_=1.9, inst='box')
S.release(CHOKE); S.n(sec(CHOKE), 'damp', None, 10, -34, 0)
S.amb(CHOKE - 6, house=-38, wind=-42, lamp=-42, ramp=1); S.amb(CHOKE + 1, house=-34, ramp=3); S.reverb(CHOKE + 1, 55)
S.n(sec(SLIDE), 'bowpad', note('D2'), sec(2.9), -26, 0, bend=-500, over=sec(2.6)); S.n(sec(SLIDE), 'bowpad', note('D2'), sec(2.7), -28, 0, 30, bend=-560, over=sec(2.7))
for c_ in (0, 30): S.n(sec(GLIDE + .3), 'bowpad', note('A1') , sec(2.3), -26, 20, c_, bend=-400, over=sec(2.2))      # and comes to rest downstairs

# ---- 134: the circle waits on the rug
S.amb(RUG - .3, house=-35, wind=-40, lamp=-40, ramp=1); S.n(sec(RUG + 1), 'bowpad', note('A1'), sec(7.2), -31, -20); S.n(sec(RUG + 1.5), 'bowpad', note('E2'), sec(6.5), -34, 24, -8)
S.n(sec(RUG + 6), 'piano', note('D3'), 200, -29, -10); S.n(sec(RUG + 6) + 3, 'piano', note('A3'), 200, -31, 10); S.n(sec(RUG + 7.2), 'piano', note('E4'), 200, -31, 10)
S.n(sec(ASK), 'piano', note('A2'), 220, -28, -10); S.n(sec(ASK) + 4, 'piano', note('A4'), 220, -30, 14); S.n(sec(ASK + .3), 'glass', note('E5'), sec(CHOSEN - ASK - .3), -36, -28); S.n(sec(ASK + 1.2), 'glass', note('A5'), sec(CHOSEN - ASK - 1.2), -39, 28, 12)
S.n(sec(ASK + 1.6), 'boxfar', note('A5'), 60, -35, 0, 50); S.n(sec(ASK + 2.4), 'boxfar', note('D6'), 120, -36, 0, 50)
S.amb(BLOW, lamp=-80, ramp=.15); S.amb(BLOW + .3, house=-44, wind=-37, ramp=2); S.amb(BLOW + 4, wind=-46, ramp=2)

# ---- 156: Christmas. Twelve candles play the tune's first twelve notes (FX_CANDLE), the house joins in and finishes it
S.reserve(CANDLE - .3, CANDLE + 8.4); S.reverb(GOLD, 66); S.amb(CANDLE + 1, wind=-70, house=-70, ramp=4); g = lambda b: sec(CANDLE) + Q * b
for i, (n, lo, v) in enumerate((('D4 F4 A4', None, -41), ('C4 F4 A4', None, -39), ('Bb3 D4 F4', 'G2', -37), ('A3 D4 F4', 'D2', -35), ('Bb3 D4 F4', 'Bb1', -33), ('Bb3 D4 G4', 'G1', -31))):
    chord(S, g(3 * i), 3 * Q - 2, 'choir' if i < 4 else 'choirg', n, v, 44)
    if i >= 2: chord(S, g(3 * i), 3 * Q - 8, 'pad', ' '.join(n.split()[1:2]), v - 1, 30); S.n(g(3 * i), 'bowpad' if i < 4 else 'bowed', note(lo), 3 * Q - 4, v, 0)
    if i >= 4: [S.n(g(3 * i + k / 2), 'harpg', note(x), 14, v - 2 + k * .4, -30 + 12 * k) for k, x in enumerate(('Bb2 F3 A3 D4 F4 A4', 'G2 D3 Bb3 D4 G4 Bb4')[i - 4].split())]
S.dense(CANDLE + 3, CANDLE + 7.5, -56); S.dense(CANDLE + 7.5, MYTURN - 4, -50); S.dense(HAND, GIGGLE, -57); q = 22                                                                                                         # the waltz proper: about 22 ticks a beat, 66 a bar
RUNQ = [22, 22, 22, 23, 23, 24, 25, 27, 29]                                                                     # the box alone at its end, running down
LILT = [w * k for bar_ in ((1, 1, 1), (1, 1.03, 1.08), (1.03, 1, 1), (1, 1, 1), (1, 1, 1), (1, 1.02, 1.05), (1, 1, 1), (1, 1, 1), (1, 1, 1.02), (1.02, 1.08, 1.2), (1.08, 1, 1), (1.02, 1, 1.02), (1, 1.02, 1.05), (1.03, 1.08, 1.12)) for w, k in zip(bar_, (.95, 1.04, 1.01))]   # breathing: the second beat a little early, slower into every new phrase
w0 = g(18); w1 = sec(MYTURN) - sum(RUNQ); W_ = [w0 + (w1 - w0) * sum(LILT[:b]) / sum(LILT) for b in range(len(LILT) + 1)] + [w1 + 22 * k for k in range(1, 6)]; W = lambda b: W_[int(b)] + (b - int(b)) * (W_[int(b) + 1] - W_[int(b)])
SECOND = {(0,'A5'): 'F5', (0,'D6'): 'A5', (1,'C6'): 'A5', (1,'A5'): 'F5', (2,'Bb5'): 'G5', (2,'A5'): 'F5', (2,'G5'): 'D5', (3,'A5'): 'F5', (4,'A5'): 'F5', (4,'F6'): 'D6', (5,'E6'): 'C6', (5,'D6'): 'A5', (6,'Bb5'): 'G5', (6,'G5'): 'D5', (6,'E5'): 'Bb4', (7,'D5'): 'A4'}   # second violins: sixths and thirds under the tune
def bar(b0, i, chords, bass, arp, v, top=0, bells=-37, choirdb=-6, second=True, pah=None):
    for b, l, n in M[i]:
        t = W(b0 + b); d = q * l; S.n(t, 'violin', note(n), d, v - (2.5 if l > 1 else .5), -20, swell=(3, .6) if l > 1 else None)
        if second: S.n(t, 'violow', note(SECOND[i, n]), d, v - (6 if l > 1 else 4.5), 20, swell=(2.5, .6) if l > 1 else None)
        S.n(t, 'box' if top else 'celg', note(n) + (0 if top else 0), 20, v - 6, 26)
    for b, l, n in chords: chord(S, W(b0 + b), q * l - 2, 'choirg', n, v + choirdb + 1, 48)
    for b, l, n in bass: S.n(W(b0 + b), 'pizzg', note(n), 30, v - 1, 0); S.n(W(b0 + b), 'bowed', note(n), q * l - 2, v - 5, 6)
    for k, x in enumerate(arp.split()):
        if x != '-': S.n(W(b0 + k / 2) + (k % 2), 'harpg', note(x), 18, v - 6.5 + (1 if k == 0 else 0), -36 + 10 * k)
    if pah: [S.n(W(b0 + k) + j, 'short', note(x), 7, v - 9 - (k - 1), -30 + 60 * j) for k in (1, 2) for j, x in enumerate(pah.split())]      # one-two-three
    if bells: [S.n(W(b0 + k), 'bells', None, 20, bells - (0 if k == 1 else 3), 40, 60 * k) for k in (1, 2)]
M = [[(b - 3 * i, l, n) for b, l, n in TUNE if 3 * i <= b < 3 * i + 3] for i in range(8)]
bar(0, 6, [(0, 3, 'Bb3 E4 G4')], [(0, 3, 'C2')], 'C3 - G3 - E4 -', -27.5, choirdb=-4.5, second=False, bells=None)
bar(3, 7, [(0, 2, 'Bb3 D4 F4'), (2, 1, 'Bb3 E4 G4')], [(0, 2, 'Bb1'), (2, 1, 'C2')], 'Bb2 F3 D4 F4 C5 E5', -28.3, choirdb=-5, second=False, bells=None)
A = [([(0, 3, 'A3 C4 F4')], [(0, 3, 'F2')], 'F3 C4 F4 A4 F4 C4', 'F4 A4'), ([(0, 3, 'G3 C4 E4')], [(0, 3, 'E2')], 'E3 C4 E4 G4 E4 C4', 'E4 G4'), ([(0, 3, 'Bb3 D4 G4')], [(0, 3, 'D2')], 'D3 Bb3 D4 G4 D4 Bb3', 'D4 G4'), ([(0, 3, 'A3 C4 F4')], [(0, 3, 'C2')], 'C3 A3 C4 F4 A4 C5', 'F4 A4'),
     ([(0, 3, 'A3 D4 F4')], [(0, 3, 'Bb1')], 'Bb2 F3 D4 F4 A4 F4', 'D4 F4'), ([(0, 3, 'A3 C4 F4')], [(0, 3, 'A1')], 'A2 F3 C4 F4 A4 F4', 'C4 F4'), ([(0, 2, 'Bb3 D4 G4'), (2, 1, 'Bb3 E4 G4')], [(0, 2, 'G1'), (2, 1, 'C2')], 'G2 D3 Bb3 D4 E4 G4', 'D4 G4'), ([(0, 3, 'A3 C4 F4')], [(0, 2, 'F2'), (2, 1, 'A1')], 'F3 C4 F4 A4 C5 F5', 'F4 A4')]
for i in range(8): bar(6 + 3 * i, i, *A[i][:3], -26 + .25 * i, bells=-41, pah=A[i][3])
B = [([(0, 3, 'Bb3 D4 F4')], [(0, 3, 'Bb1')], 'Bb2 F3 D4 F4 A4 D5', 'D4 F4'), ([(0, 3, 'A3 C4 F4')], [(0, 3, 'A1')], 'A2 F3 C4 F4 A4 C5', 'C4 F4'), ([(0, 2, 'Bb3 D4 G4'), (2, 1, 'Bb3 E4 G4')], [(0, 2, 'G1'), (2, 1, 'C2')], 'G2 D3 Bb3 D4 E4 G4', 'D4 G4'), ([(0, 3, 'A3 C4 F4')], [(0, 3, 'F2')], 'F3 C4 F4 - - -', None)]
for i in range(4): bar(30 + 3 * i, i, *B[i][:3], (-25.2, -25, -25.8, -29)[i], top=i < 3, bells=(-39, -39, -41, None)[i], pah=B[i][3])
for b, l, n in ((30, 2, 'F4'), (32, 1, 'G4'), (33, 3, 'A4'), (36, 2, 'D4'), (38, 1, 'E4'), (39, 3, 'F4')): S.n(W(b), 'cello', note(n), q * l, -30 if b < 39 else -34, -40, swell=(2.5, .7) if l > 1 else None)     # an answering voice in the cellos
S.n(W(42) - 40, 'glass', note('A5'), 200, -31, 0)
# the box alone, running down; "My turn" is spoken where its last note should be
T = beats(sec(MYTURN) - sum(RUNQ), RUNQ); lullaby(T, 12, 21, -20.5, -27, len_=2.1)
S.reverb(MYTURN - 1, 45); S.say(MYTURN, 'near_turn', -20)

# ---- 181: his shadow grows on the golden wall, until nothing else is left
GROW = sec(DARK) - sec(GROWS)
for m, pan, db in ((33, -40, -24), (38, 40, -26)): S.n(sec(GROWS), 'gust', m, GROW, db - 24, pan, 0, bend=900, swell=(24, .97))
for m, pan in (('D3', -30), ('Eb3', 30)): S.n(sec(GROWS + .4), 'choir', note(m), GROW - 24, -52, pan, 0, bend=-200, swell=(22, .96))
S.n(sec(GROWS), 'bowslow', note('D2'), GROW, -27, 0, -20)
# ---- 185: every light goes out in one blow
S.release(DARK, slow=True); S.reverb(DARK, 80, wall=-.80, ramp=.05); S.n(sec(DARK), 'boom', None, sec(4), -18.4, 0); S.n(sec(DARK) + 3, 'boom', None, sec(4), -28, 0, -700)
S.amb(DARK + .2, wind=-33, house=-34, lamp=-80, ramp=2.5); S.reverb(DARK + 3, 55, wall=-.5, ramp=1)
S.n(sec(DARK + .9), 'bowslow', note('D2'), sec(RUN - DARK - .9), -30, -20, -30); S.n(sec(DARK + 1.6), 'bowslow', note('D2'), sec(RUN - DARK - 1.6), -31, 20, 15)
# 189.6: the door is gone. A soft blow, and his own voice as a choir in three wrong notes that swells until he says "five"
S.n(sec(NODOOR), 'boom', None, sec(3), -24, 0, -400)
for m, pan in (('D4', -44), ('Eb4', 44), ('A4', 0)): S.n(sec(NODOOR - .6), 'choir', note(m), sec(.95), -44, pan, 0, swell=(14, .95))
# He does not count alone. Under each number lies the same word in a deep voice, left and right of him, a little apart in pitch and time. It takes him over along the hyperbola GRIP (lib.py):
# it comes up by 18 dB, he goes down by 9 and gets thinner, until from ninety on it is the other one who counts and the boy is only its edge
def count(t, w, db, sink=0):
    g = GRIP[w]; S.say(t, 'near' + w, db - 9 * g); wide = int(16 + 44 * g)
    for side, late, cents in ((-1, 0, -10), (1, 1, 10)): S.n(sec(t) + late, 'say:deep' + w, None, 0, db - 18 + 19 * g, side * wide, cents, bend=sink)
for t, w in zip(COUNT, GRIP): count(t, w, -20.2 if t < INSIDE else -22.6 if t < 224 else -21.2, -200 if w == '100' else 0)      # while she is on the floor of the wardrobe he counts behind two doors

# ---- 190: the dark comes in from the left, a wind without air. It follows her and is cut off by the slamming door
for t0, t1, a, b, m in ((NODOOR + .7, RUN + .6, -46, -28.5, 30), (RUN - .4, SHUT, -33, -24.5, 34)):
    for pan, c in ((-50, 0), (34, 60)): S.n(sec(t0), 'gust', m, sec(t1 - t0), a, pan, c, bend=350, swell=(b - a, .95))
# ---- 194: she runs. The waltz's three beats without its tune, low. Six beats lie between two numbers, so he counts in time
q = 20; t = sec(RUN); k = 0; L = [('D2', 'A2 D3'), ('D2', 'A2 F3'), ('D2', 'Bb2 F3'), ('D2', 'Bb2 G3'), ('C#2', 'A2 G3')]
while t < sec(SHUT) - 8:
    lo, up = L[min(k // 6, len(L) - 1)]; p = (t - sec(RUN)) / sec(SHUT - RUN)
    if k % 3 == 0: S.n(t, 'lowhit', note(lo) + 12, 16, -33 + 3 * p, 0); S.n(t, 'lowhit', note(lo), 16, -34 + 3 * p, 0); S.n(t, 'beat', None, 20, -31.5 + 3 * p, 0)
    else: [S.n(t, 'short', note(x) + 12 * j, 12, -32 + 4 * p, -24 + 48 * j) for j, x in enumerate(up.split())]
    if p > .45 and k % 3 == 0: S.n(t + q // 2, 'beat', None, 20, -33 + 3 * p, 0, -200)
    t += q; k += 1
S.n(sec(RUN + 1), 'glass', note('A5'), sec(SHUT - RUN - 1.6), -39, 0, 30)
# ---- 203: the door is shut. Only her breath, her heart, and he goes on counting outside. Then the wardrobe opens
S.release(SHUT); S.reverb(SHUT, 62, wall=-.6, ramp=.05); S.amb(SHUT, wind=-60, house=-36, ramp=.2); S.reverb(SHUT + 1.4, 30, ramp=.6)
for t, w, v in ((.45, 'brout', -30), (1.55, 'brin', -31)): S.n(sec(SHUT + t), w, None, 80, v, -36)
S.n(sec(SHUT + 1.5), 'glass', note('C#6'), sec(1.7), -44, 50, -30, swell=(9, .9))
t = SHUT + .7
while t < PULL - .1: S.n(sec(t), 'beat', None, 20, -27, 0); S.n(sec(t + .22), 'beat', None, 20, -32, 0, -300); t += .62
# ---- 207: on the floor of the wardrobe. The other half of the page
S.release(INSIDE - .05); S.reverb(INSIDE - .1, 16, ramp=.1); S.amb(INSIDE, wind=-54, house=-37, ramp=.5); t = INSIDE + 1.0; gap = .74
while t < COUNT[-1] - .6: S.n(sec(t), 'beat', None, 20, -28 - 5 * (t - INSIDE) / 14, 0); S.n(sec(t + .24), 'beat', None, 20, -33 - 5 * (t - INSIDE) / 14, 0, -300); t += gap; gap += .012
for t, w, v in ((.8, 'brin', -29), (2.1, 'brout', -32), (8.6, 'brin', -35), (14.9, 'brout', -35), (18.2, 'brin', -34)): S.n(sec(INSIDE + t), w, None, 80, v, 0)
S.n(sec(INSIDE + 7.4), 'bowslow', note('D2'), sec(12), -32, -20, -20); S.n(sec(INSIDE + 8), 'bowslow', note('D2'), sec(11.4), -33, 20, 14); S.n(sec(INSIDE + 8.6), 'boxfar', note('A5') - 12, 60, -38, -30, 50); S.n(sec(INSIDE + 9.3), 'boxfar', note('D6') - 12, 100, -38, -30, 50); S.n(sec(INSIDE + 11.2), 'boxfar', note('C6') - 12, 60, -38, 30, 50); S.n(sec(INSIDE + 11.9), 'boxfar', note('A5') - 12, 100, -39, 30, 50)      # while she sees the drawings, the tune, very far
for t, d in zip(COUNT[8:], (18, 20, 24, 28, 32, 36, 40, 46, 56, 66, 74, 88)): S.reverb(t - .3, d, wall=-.65, ramp=.25)      # the room behind the voice grows with it
for c in COUNT:                                                     # the music steps back while he speaks: everything that starts under a number is 5 dB softer
    for q in S.notes:
        if sec(c - .04) <= q['t'] <= sec(c + .6) and not q['inst'].startswith('say'): q['db'] -= 5
S.amb(COUNT[-1] - .3, house=-80, wind=-80, ramp=.3); S.reverb(READY - .5, 60, wall=-.5, ramp=.3)      # silence
# ---- 234: light under the door. The tune's second phrase, an octave down, at half the pace, hidden in the floor
S.reverb(LIGHT, 34); S.amb(LIGHT, house=-42, ramp=2); S.amb(LIGHT + 3, house=-30, lamp=-38, ramp=6.5)
SLOWQ = [53, 53, 55, 54, 55, 58, 57, 58, 60]; T = beats(sec(LIGHT + 1.0), SLOWQ); lullaby(T, 12, 21, -29, -33, cents=-35, shift=-12, len_=2)
S.n(sec(LIGHT + 2.4), 'bowslow', note('D2'), sec(CUT - LIGHT - 2.4), -29, -16, -35); S.n(sec(LIGHT + 5), 'bowslow', note('D2'), sec(CUT - LIGHT - 5), -30, 16, -10); S.n(sec(LIGHT + 6.5), 'bowslow', note('A1'), sec(CUT - LIGHT - 6.5), -28, 0, -30)
S.say(FOUND, 'near_found', -17.5)
# ---- 244: black. A gasp, then wind that runs backwards: it rises in strictly even steps of loudness, as an echo played in reverse does, climbs three octaves and is cut off at its loudest
S.release(CUT); S.amb(CUT, wind=-80, house=-80, lamp=-80, ramp=.3); S.reverb(CUT - .1, 85, wall=-.75, ramp=.1); S.n(sec(CUT) + 2, 'brin', None, 60, -26, 0)
G = sec(GONE) - sec(CUT) - 10
for m, pan, up, db in ((57, -56, 3600, -23), (60, 56, 3500, -23), (45, 0, 2400, -25)): S.n(sec(CUT) + 10, 'gust', m, G, db - 27, pan, 0, bend=up, swell=(27, .97))
for m, pan in (('D4', -44), ('Eb4', 44), ('A4', 0)): S.n(sec(CUT) + 10, 'choir', note(m), G, -60, pan, 0, bend=700, swell=(27, .97))      # sung by his own voice
S.n(sec(GONE - .95), 'gulp', None, 60, -23.5, 0)
S.stop(GONE)                                                        # dead
# ---- 247: days. The box on the shelf breaks off in the first night. Every time it grows light it gives a few notes more, and there is one more scratch
S.go(DAYS); S.reverb(DAYS, 30); S.amb(DAYS + .1, house=-44, wind=-46, ramp=1.5); T = beats(sec(DAYS + .5), BOXQ); lullaby(T, 0, 13, -22, -31, cents=-18, len_=1.8)
S.release(DAYS + 8.75); S.n(sec(DAYS + 8.75), 'damp', None, 10, -34, 0)
for t, n, lo in ((9.45, 'F6', 'Bb3'), (11.2, 'E6', 'G3'), (11.75, 'D6', None), (12.7, 'Bb5', 'A3'), (13.05, 'G5', None), (14.1, 'E5', None)):
    S.n(sec(DAYS + t), 'box', note(n), 90, -24, 0, -18 - 4 * t); lo and S.n(sec(DAYS + t), 'box', note(lo), 90, -32, -8, -18)
S.amb(DAYS + 14.8, house=-60, wind=-60, ramp=.8); S.stop(HIDE - .1)
# ---- the one note the tune was never given, alone, under the word HIDE
S.go(HIDE); S.reverb(HIDE, 60); S.n(sec(HIDE + 1.0), 'box', note('D5'), 300, -25, 0); S.n(sec(HIDE + 1.0), 'box', note('D4'), 300, -31, 0)

# ---- START pressed: she walks about the hall. Harp, felt piano, and the box now and then. The last note stays missing here too
F = Song('free', 32 * 108); F.reverb(0, 50); F.amb(0, wind=-44, house=-35, lamp=-41, ramp=2)
calm(F, 0, 108, 0, 16, -30, None); T = beats(6 * 108, [36] * 24); calm(F, 16 * 108, 108, 0, 16, -30, -26); T = beats(0, [36] * 24); lullaby(T, 0, 21, -24, left=False, song=F, len_=1.7); T = beats(8 * 108, [36] * 24); lullaby(T, 0, 21, -25, left=False, song=F, len_=1.7)

if __name__ == '__main__': build(S, F, CANDLES, [note(n) for _, _, n in TUNE[:12]])
