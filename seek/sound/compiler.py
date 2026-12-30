# Score -> events of 8 bytes, voices handed out ahead of time, samples packed -> cd/SOUND.DAT
import struct, pickle, numpy as np; from lib import note, HERE
FPS = 60; sec = lambda t: round(t * FPS); POOL = 16; CANDLE_V = (12, 13, 14, 15); NOTE, OFF, AMB, BEND, REV, STOP, GO, VOL = range(8); LAYER = dict(wind=0, house=1, lamp=2)
# instrument: samples by highest note, attack s, dying away (tau s, None: holds), release tau s, reverb, wide zones' own tau times this
INST = dict(scratch=([('scratch',127)],0,None,.04,0),
 box     = ([('box0', 72), ('box1', 79), ('box2', 127)], 0, 1.0, .30, 1),   boxfar = ([('box0', 72), ('box1', 79), ('box2', 127)], .012, .8, .4, 1),
 celesta = ([('cel0', 78), ('cel1', 127)], 0, .9, .22, 1),                  harp   = ([('harp0', 49), ('harp1', 59), ('harp2', 70), ('harp3', 127)], 0, 1.0, .30, 1),
 harpg  = ([('harp0', 49), ('harp1', 59), ('harp2', 70), ('harp3', 127)], 0, 1.0, .13, 1), celg = ([('cel0', 78), ('cel1', 127)], 0, .9, .12, 1), choirg = ([('chr0', 65), ('chr1', 127)], .16, None, .07, 1), pizzg = ([('piz0', 127)], 0, .4, .06, 1),
 piano   = ([('pno0', 57), ('pno1', 68), ('pno2', 127)], .006, 1.0, .22, 1),
 pad     = ([('str0', 47), ('str1', 60), ('str2', 73), ('str3', 127)], .9, None, .26, 1), violin = ([('str2', 71), ('str3', 127)], .06, None, .07, 1), violow = ([('str1', 58), ('str2', 73), ('str3', 127)], .08, None, .07, 1),
 cello   = ([('str0', 44), ('str1', 127)], .10, None, .08, 1), short = ([('str0', 47), ('str1', 60), ('str2', 127)], .012, .22, .06, 0),
 bowpad  = ([('bow0', 48), ('str1', 127)], 1.3, None, .32, 1), bowslow = ([('bow0', 48)], 5.0, None, .1, 0), bowed = ([('bow0', 48), ('str1', 127)], .10, None, .08, 1), lowhit = ([('bow0', 127)], .012, .20, .06, 0),
 pizz    = ([('piz0', 127)], 0, .45, .10, 1), choir = ([('chr0', 65), ('chr1', 127)], .30, None, .17, 1), glass = ([('gls0', 127)], 1.6, None, .45, 1),
 bells   = ([('slb0', 127)], 0, None, .1, 1), ratchet = ([('rat0', 127)], 0, None, .05, 1), damp = ([('cmove', 127)], 0, None, .05, 1), boom = ([('boom', 127)], 0, None, .8, 1), beat = ([('beat', 127)], 0, None, .1, 0),
 brin    = ([('brin', 127)], 0, None, .1, 0), brout = ([('brout', 127)], 0, None, .1, 0),
 gust    = ([('wind', 127)], .02, None, .02, 1), gulp = ([('gulp', 127)], 0, None, .02, 1))
TAU = dict(harp0=2.0, harp1=1.5, harp2=1.15, harp3=.85, pno0=2.0, pno1=1.5, pno2=1.2, piz0=.9)      # s; the recordings' own fall, evened out
WET_SAY = ('far', 'gig', 'near_turn', 'deep')
def adsr(attack, tau, rel):   # (decay as slow as it goes: with a fast one the chip drops to half level at once) registers for: linear attack s, exponential fall tau s or None, exponential release tau s
    best = min(((abs(np.log(32767 / (st * 2. ** (11 - sh)) / 44100 / max(attack, .0005))), sh, 7 - st) for sh in range(0, 24) for st in (7, 6, 5, 4)))
    a1 = best[1] << 10 | best[2] << 8 | 15 << 4 | 15; dec = lambda x, steps: min((abs(np.log(32768 / (s * 2. ** (11 - sh)) / 44100 / x)), sh, 8 - s) for sh in range(2, 28) for s in steps)
    s = (0, 0x7f, 0)[1] << 6 | 1 << 14 if tau is None else 1 << 15 | 1 << 14 | dec(tau, (8, 7, 6, 5))[1] << 8 | dec(tau, (8, 7, 6, 5))[2] << 6
    return a1, s | 1 << 5 | dec(rel, (8,))[1]
TRIM = 2.0   # everything outside the golden waltz a little louder than written
OUT = -2.5 - TRIM   # the emulator's output stage: full scale comes out 2.5 dB lower (it still clips inside at the real full scale)
def vol(db): return int(np.clip(round(127 + 2 * (db - OUT)), 0, 127))          # half dB steps, 127 = full
class Song:
    def __init__(s, name, length): s.name, s.length, s.notes, s.ev, s.holds, s.floors = name, length, [], [], [], []
    def n(s, t, inst, m, dur, db, pan=0, cents=0, bend=0, over=None, swell=None): s.notes.append(dict(t=int(round(t)), inst=inst, m=m, dur=max(2, int(round(dur))), db=db, pan=int(np.clip(pan, -64, 63)), cents=cents, bend=bend, over=over, swell=swell, order=len(s.notes)))
    def say(s, t, w, db, pan=0): s.n(sec(t), 'say:' + w, None, 0, db, pan)
    def amb(s, t, ramp=1, **k):
        for l, db in k.items(): s.ev.append((sec(t), AMB, LAYER[l], db, max(1, sec(ramp))))
    def reverb(s, t, depth, wall=None, ramp=.5): s.ev.append((sec(t), REV, depth, wall, max(1, sec(ramp))))
    def stop(s, t): s.ev.append((sec(t), STOP, 0, 0, 0)); s.release(t, tau=.004); s.amb(t + .1, wind=-80, house=-80, lamp=-80, ramp=.02)
    def go(s, t): s.ev.append((sec(t), GO, 0, 0, 0))
    def release(s, t, slow=False, tau=None):       # everything that sounds is let go at t
        for n in s.notes:
            if n['t'] < sec(t) and n['t'] + n['dur'] > sec(t) and not n['inst'].startswith('say'): n['dur'] = sec(t) - n['t']; n['cut'] = tau or (.10 if slow else .035)
            elif n['t'] < sec(t) and not n['inst'].startswith('say') and tau is None and not slow and n['t'] + n['dur'] > sec(t) - 90: n['off2'] = sec(t)
    def dense(s, a, b, floor): s.floors.append((sec(a), sec(b), floor))      # so full here that a tail below this level cannot be heard: its voice may be taken
    def reserve(s, a, b): s.holds.append((sec(a), sec(b)))
FX = {}      # filled by build
def build(S, F, candle_ticks, candle_notes):
    import samples, voices
    B = pickle.load(open(HERE + '/bank.pkl', 'rb'))
    inst, table = {}, []
    def entry(smp, a, tau, rel, wet, sus, mus=1):
        k = (smp, a, tau, rel, wet)
        if k not in inst: inst[k] = len(table); a1, a2 = adsr(a, tau, rel); table.append([smp, a1, a2, wet | sus << 1 | mus << 2])
        return inst[k]
    ctab = lambda v: 10 ** (-(127 - v) / 40)
    warn = []
    def song(s):
        out = []; nn = sorted(s.notes, key=lambda n: (n['t'], n['order'])); busy = [(-1, 0.)] * POOL; peak = 0
        for p in range(2 if s.name == 'free' else 1):
            tails = [(b[0] - s.length, 0) for b in busy] if p else [(-1, 0)] * POOL; busy = tails; out = []; now = []
            for n in nn:
                t = n['t']; name = n['inst']
                if name.startswith('say:'): w = name[4:]; b = B[w]; dur = int(len(b.y) / b.sr / b.tune * 60) + 2; i = entry(getattr(b, 'slot', w), 0, None, .03, int(w.startswith(WET_SAY)), 0, 0); pit = b.pitch(None) * b.tune * 2 ** (n['cents'] / 1200); db0 = b.loud; end = t + dur + 1; off = None
                else:
                    zones, a, tau, rel, wet = INST[name]; m = n['m']; z = next(z for z, hi in zones if m is None or m <= hi); b = B[z]; tau = None if tau is None else tau * (TAU.get(z) or b.tau or 1); rel = n.get('cut', rel); once = b.loop is None
                    i = entry(z, a, tau, rel, wet, int(tau is None and not once)); pit = b.pitch(m if b.base is not None and m is not None else None, 0) * 2 ** (n['cents'] / 1200); db0 = b.loud
                    dur = min(n['dur'], int(len(b.y) / b.sr * 60) + 2) if once else n['dur']; off = t + dur; drop = np.clip(n['db'] - next((f for a_, b_, f in s.floors if a_ <= t < b_), -64), 12, 60) - (8.686 * dur / 60 / tau if tau else 0); end = off + int(max(0, drop) / 8.686 * rel * 60) + 2
                    if once: off = None if dur >= int(len(b.y) / b.sr * 60) else off; end = t + dur + 2 if off is None else end
                    if tau: end = min(end, t + int(tau * 60 * 7))
                v = n['db'] - db0 - OUT
                if v > .3: warn.append('%s too loud by %.1f dB at %.2f s' % (name, v, t / 60))
                pool = [k for k in range(POOL) if not (k in CANDLE_V and any(x - 150 < t < y for x, y in s.holds))]; free = [k for k in pool if busy[k][0] < t]
                if free: k = min(free, key=lambda k: busy[k][0])       # longest at rest
                else: k = min(pool, key=lambda k: busy[k][0]); warn.append('no free voice at %.2f s for %s (%d ticks short)' % (t / 60, name, busy[k][0] - t)); out = [e for e in out if not (e[1] == OFF and e[2] == k and e[0] >= t - 1)] + [(t - 1, OFF, k, 0, 0, 0, 0)]
                busy[k] = (end, v); out.append((t, NOTE, k, i, int(round(min(pit, 16383))), vol(v), n['pan']))
                if n['bend']: over = int(n['over'] or dur - 1); out.append((t, BEND, k, 0, int(round(pit * 2 ** (n['bend'] / 1200))), 0, 0, over))
                if n['swell']: d_, t_ = n['swell']; out.append((t + 1, VOL, k, 0, max(2, int(dur * t_)), vol(v + d_), 0))     # grows (dB, over which part of the note)
                if off is not None: out.append((off, OFF, k, 0, 0, 0, 0))
                peak = max(peak, sum(1 for b_ in busy if b_[0] >= t))
        for e in s.ev:
            t, op = e[:2]
            if op == AMB: out.append((t, AMB, e[2], 0, e[4], vol(e[3] - B[('wind', 'house', 'lamp')[e[2]]].loud) if e[3] > -75 else 0, 0))
            elif op == REV: out.append((t, REV, 0, 0, e[4], e[2], 0 if e[3] is None else int(e[3] * 100)))
            else: out.append((t, op, 0, 0, 0, 0, 0))
        out = [((e[0] % s.length if s.name == 'free' else min(e[0], s.length)),) + e[1:] for e in out]; rank = {OFF: 0, STOP: 1, GO: 1, AMB: 2, REV: 2, NOTE: 3, BEND: 4, VOL: 4}; out.sort(key=lambda e: (e[0], rank[e[1]])); ev = b''
        for e in out:
            t, op, v, i, p, vo, pan = e[:7]
            if op == BEND: ev += struct.pack('<HBBHH', t, op << 5 | v, 0, p, e[7])
            else: ev += struct.pack('<HBBHBb', t, op << 5 | v, i, p, vo, pan)
        assert all(0 <= e[0] <= s.length for e in out), [e for e in out if not 0 <= e[0] <= s.length]; print('%s: %d notes, %d events, at most %d of %d voices' % (s.name, len(nn), len(out), peak, POOL)); return ev + struct.pack('<HBBHBb', 0xffff, 0, 0, 0, 0, 0), out
    fe, fo = song(S); re_, ro = song(F)
    # effects: parts (delay ticks, sample, pitch factor, dB, random pitch %, reverb, turns: which call of several this part belongs to)
    fx = []
    def part(id, smp, db, delay=0, k=1., wet=1, rnd=0, turn=0, turns=1, m=None, inst_=None): b = B[smp]; i = inst_ if inst_ is not None else entry(smp, 0, None, .05, wet, 0, 0); fx.append(struct.pack('<BBBBHBBBBBB', id, delay, i, vol(db - b.loud), int(round(b.pitch(m) * k * getattr(b, 'tune', 1))), rnd, turn, turns, 0, 0, 0))
    ids = 'STEP_WOOD STEP_SNOW STEP_RUG RUN LATCH OPEN CLOSE LAMP BLOW TEXT MOVE CHOOSE GIGGLE FLOOR GLASS CANDLE RATTLE SLAM SUCK THUD'.split(); I = {n: i for i, n in enumerate(ids)}
    for j, db in enumerate((-28.5, -30, -29)): part(I['STEP_WOOD'], 'step%d' % j, db, rnd=6, turn=j, turns=3)
    for j in range(2): part(I['STEP_SNOW'], 'snow%d' % j, -31, wet=0, rnd=8, turn=j, turns=2); part(I['RUN'], 'run%d' % j, -28, rnd=7, turn=j, turns=2)
    part(I['STEP_RUG'], 'rug0', -33, rnd=8); part(I['LATCH'], 'latch', -25); part(I['OPEN'], 'creak', -24); part(I['CLOSE'], 'close', -20); part(I['LAMP'], 'lampup', -28); part(I['BLOW'], 'blow', -21, wet=0)
    part(I['TEXT'], 'tick', -46, wet=0, rnd=5); part(I['MOVE'], 'cmove', -32, wet=0); part(I['CHOOSE'], 'cmove', -34, wet=0); part(I['CHOOSE'], 'cmove', -33, 5, 1.5, 1); part(I['GIGGLE'], 'giggle', -26); part(I['FLOOR'], 'floor', -29); part(I['GLASS'], 'glass', -34); part(I['RATTLE'], 'rattle', -25)
    part(I['SLAM'], 'slam', -15.5); part(I['SLAM'], 'boom', -23, k=1.9); part(I['SUCK'], 'gulp', -18.5, k=1.86); part(I['THUD'], 'boom', -19.5, k=1.35); part(I['THUD'], 'slam', -21, 1, k=.62)
    zones, a, tau, rel, wet = INST['box']; cz, ca, ct, cr, cw = INST['celesta']
    for j, m in enumerate(candle_notes):
        part(I['CANDLE'], 'flame', -34, k=.9 + .02 * j, turn=j, turns=12); z = next(z for z, hi in zones if m <= hi); e = entry(z, a, tau * B[z].tau, .4, 1, 0, 1); table[e][3] |= 8; part(I['CANDLE'], z, -23.5, 3, turn=j, turns=12, m=m, inst_=e)
        z = next(z for z, hi in cz if m - 12 <= hi); e = entry(z, ca, ct * B[z].tau * 1.0001, .4, 1, 0, 1); table[e][3] |= 8; part(I['CANDLE'], z, -29, 3, turn=j, turns=12, m=m - 12, inst_=e)
    # samples into sound memory: the first 4 KB belong to the chip, the last part to the reverb
    ADDR0, REVERB = 0x1010, 0xade0; blob = b'\0' * 16; pos = {}; used = {t[0] for t in table} | {'wind', 'house', 'lamp'}
    amb = [entry(x, .4, None, .1, w, 1, 0) for x, w in (('wind', 0), ('house', 0), ('lamp', 0))]
    for n in B:
        if n in used: pos[n] = 0x1000 + len(blob); blob += B[n].data
    blob += b'\0' * (-len(blob) % 64); room = 0x80000 - REVERB - 0x1000; unused = [n for n in B if n not in used and not hasattr(B[n], 'slot')]
    print('samples %d of %d bytes (%d %%), unused: %s' % (len(blob), room, 100 * len(blob) / room, unused)); assert len(blob) <= room
    tab = b''.join(struct.pack('<HHHBB', pos[s] >> 3, a1, a2, fl, 0) for s, a1, a2, fl in table); g = np.random.default_rng(3); T = np.arange(256) / 256
    gust = lambda ks: sum(np.sin(2 * np.pi * (k * T + g.random())) / k ** .6 for k in ks); c1 = gust((1, 2, 3, 5, 8)); c2 = gust((3, 7, 11, 17, 23, 31)); cur = b''.join((np.clip(c / np.abs(c).max() * 127, -127, 127)).astype(np.int8).tobytes() for c in (c1, c2))
    vt = [0] + [round(16383 * ctab(v)) for v in range(1, 128)]; pl = [round(255 * np.cos(p / 127 * np.pi / 2)) for p in range(128)]
    parts = [tab, b''.join(fx), fe, re_, struct.pack('<128H', *vt) + bytes(pl) + cur, struct.pack('<4H', *amb, 0) + struct.pack('<4H', B['wind'].pitch(), B['house'].pitch(), B['lamp'].pitch(), 0)]; off = [48]
    for p in parts: off.append(off[-1] + len(p) + (-len(p) % 4))
    head = struct.pack('<4sIII', b'SEEK', len(blob), off[-1], 0) + struct.pack('<8H', len(table), len(fx), len(fo), len(ro), S.length, F.length, 0, 0) + struct.pack('<6H', *off[:6]) + b'\0' * 4; assert len(head) == 48
    say = [n for n in S.notes if n['inst'].startswith('say:near') and hasattr(B[n['inst'][4:]], 'slot')]; at = 24 + 20 * len(say); rows = blob2 = b''; addr = [pos[n] for n in ('near_a', 'near_b', 'deep_a', 'deep_b')]; at += -at % 64
    for n in sorted(say, key=lambda n: n['t']):
        k = n['inst'][8:]; d = [B[v + k].data + b'\0' * (-len(B[v + k].data) % 64) for v in ('near', 'deep')]; o = at + len(blob2); rows += struct.pack('<iIIII', n['t'], o, o + len(d[0]), len(d[0]), len(d[1])); blob2 += d[0] + d[1]
    c = struct.pack('<4sI4I', b'CNT ', len(say), *addr) + rows; open(HERE + '/../cd/COUNT.DAT', 'wb').write(c + b'\0' * (at - len(c)) + blob2); print('COUNT.DAT', at + len(blob2), 'bytes,', len(say), 'numbers')
    score = head + b''.join(p + b'\0' * (-len(p) % 4) for p in parts); print('score %d bytes, %d instruments, %d effect parts' % (len(score), len(table), len(fx))); assert len(score) <= 26 * 1024
    open(HERE + '/../cd/SOUND.DAT', 'wb').write(score + b'\0' * (-len(score) % 64) + blob); print('SOUND.DAT', len(score) + len(blob))
    hist = {}; [hist.setdefault(int(float(w.split(' at ')[1].split()[0]) // 5) * 5, []).append(w) for w in warn if 'no free' in w]; print('voices taken early:', {k: '%d, worst %s' % (len(v), max(v, key=lambda w: int(w.split('(')[1].split()[0]))) for k, v in hist.items()})
    for w in warn: 'no free' in w or print('!', w)
    pickle.dump(dict(film=fo, free=ro, table=table, notes=S.notes, candle=candle_ticks, fnotes=F.notes), open(HERE + '/song.pkl', 'wb'))
    open(HERE + '/../src/sndcues.h', 'w').write('// written by sound/score.py\n#define SND_FILM_TICKS %d\n#define SND_SCORE_BYTES (26 * 1024) // main memory the driver keeps for the score\nstatic const unsigned short SND_CANDLE_AT[12] = {%s}; // film ticks (1/60 s) for the twelve FX_CANDLE calls: the rhythm of the tune\n' % (S.length, ', '.join(map(str, candle_ticks))))
