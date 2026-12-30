# Every sound the chip plays, except the voices (voices.py). Recordings: VCSL and VSCO 2 CE (Versilian, CC0), Kenney RPG Audio and Impact Sounds (CC0). Music box, celesta, choir, wind, lamp, breath and boom are computed here.
import numpy as np; from lib import *
BANK = {}
def add(s, tau=None, **k): s.tau = tau; s.__dict__.update(k); BANK[s.name] = s; return s
rng = np.random.default_rng(7)

def plucked(name, file, n, sr, t0, loop, pts=None, hold=.12):
    """struck or plucked string: real attack, then a loop of a few periods; the chip's envelope does the dying away"""
    a = trim(load(file)); f = f0(a[int(.05 * SR):], SR, hz(note(n))); k = max(1, round(loop * f)); m = max(1, round(k * sr / f / 28)); r = 28 * m * f / k
    if pts: a = eq(a, pts)
    b = rate(a[:int(3 * SR)], SR, r); b, e = even(b, r, max(.05, 4 / f), hold); t = np.arange(len(e)) / r; w = (t > .3) & (t < 1.8) & (e > e.max() * .003); tau = -1 / np.polyfit(t[w], np.log(e[w]), 1)[0]
    s = m28(t0 * r); x = xloop(b, r, s, 28 * m, min(s - int(.02 * r), 28 * m)); return add(Smp(name, fade(x, .001, 0, r), r, 69 + 12 * np.log2(f / 440), s), tau)
def bowed(name, file, n, sr, start, length, cross, pts=None, win=.3):
    """steady bowed or rubbed sound: only a long seamless loop"""
    a = load(file)[int(start * SR):]; f = f0(a, SR, hz(note(n)))
    if pts: a = eq(a, pts)
    b, _ = even(rate(a[:int((length + cross + .6) * SR)], SR, sr), sr, win); c = m28(cross * sr) + 28; N = m28(length * sr); x = xloop(b, sr, c, N, m28(cross * sr))[c:]; return add(Smp(name, x, sr, 69 + 12 * np.log2(f / 440), 0))

def box(name, n, sr, t0=.22, loop=.3, soft=0):
    """music box tooth: a steel reed plucked by a pin. Overtones of a clamped reed (6.27, 17.5) die at once, a faint slow beat stays"""
    f = hz(note(n)); k = round(loop * f); m = round(k * sr / f / 28); r = 28 * m * f / k; s = m28(t0 * r); t = np.arange(s + 28 * m) / r
    b = 1 / (28 * m / r); x = np.sin(2 * np.pi * f * t) + .16 * np.sin(2 * np.pi * (f + b) * t + 1) + .10 * np.sin(4 * np.pi * f * t + .5) + .035 * np.sin(6 * np.pi * f * t) + .02 * np.sin(8 * np.pi * f * t + 2)
    for q, g, d in ((2.0, .22, .09), (3.0, .16, .07), (4.02, .10, .05), (6.27, .30, .045), (6.41, .12, .06), (17.55, .10, .012)):
        if q * f < r * .47: x += g * (1 - .7 * soft) * np.exp(-t / d) * np.sin(2 * np.pi * q * f * t + q)
    c = rng.standard_normal(len(t)); tick = sum(g * bp(c, lo, hi, r, 1, True) for lo, hi, g in ((700, 1300, .5), (2200, 3400, .5), (4500, min(8000, r * .45), .35))) * np.exp(-t / .006); x = x * (1 - np.exp(-t / .0009)) + (1 - soft) * .55 * tick; w = np.arange(s, len(t)); x[s:] *= 1
    return add(Smp(name, x, r, note(n), s), 1.1 * (880 / f) ** .55)
def celesta(name, n, sr, t0=.16, loop=.05):
    """felt hammer, steel plate, wooden resonator"""
    f = hz(note(n)); k = round(loop * f); m = round(k * sr / f / 28); r = 28 * m * f / k; s = m28(t0 * r); t = np.arange(s + 28 * m) / r; x = np.sin(2 * np.pi * f * t) + .045 * np.sin(4 * np.pi * f * t) + .02 * np.sin(6 * np.pi * f * t + 1)
    for q, g, d in ((2, .10, .12), (4.0, .28, .07), (5.4, .06, .03), (9.1, .05, .012)):
        if q * f < r * .47: x += g * np.exp(-t / d) * np.sin(2 * np.pi * q * f * t + q)
    c = bp(rng.standard_normal(len(t)), 250, 1400, r, 1, True) * np.exp(-t / .012); return add(Smp(name, x * (1 - np.exp(-t / .003)) + .35 * c, r, note(n), s), 1.0 * (700 / f) ** .5)

def choir(name, n, sr, length, env, singers=9):
    """many singers, one vowel: the vowel is measured from the child's own voice (env: frequency -> dB)"""
    f = hz(note(n)); N = m28(length * sr); T = N / sr; t = np.arange(N) / sr; x = np.zeros(N)
    for i in range(singers):
        fc = round(f * 2 ** (rng.normal(0, 7) / 1200) * T) / T; vr = round(rng.uniform(4.6, 6.2) * T) / T; vd = rng.uniform(8, 20) / 1200 * np.log(2); drift = rng.uniform(4, 9) / 1200 * np.log(2); ph = 2 * np.pi * rng.random(3); k2 = rng.integers(1, 3) / T
        p = 2 * np.pi * fc * t - vd * fc / vr * np.cos(2 * np.pi * vr * t + ph[0]) - drift * fc / k2 * np.cos(2 * np.pi * k2 * t + ph[1]); am = 1 + .16 * np.sin(2 * np.pi * k2 * t + ph[2]); h = np.arange(1, int(sr * .46 / f)); g = 10 ** (env(h * f) / 20)
        for q, a in zip(h, g): x += am * a * np.sin(q * p + 2 * np.pi * rng.random())
    br = noise(N, sr, [(200, -60), (900, -14), (2500, -6), (5000, -10), (sr / 2, -20)]); x = x / x.std() + .05 * br / br.std(); return add(Smp(name, x, sr, note(n), 0))
def noise(N, sr, pts, seed=None):   # endless noise with a given spectrum: periodic in N samples
    g = np.random.default_rng(seed) if seed is not None else rng; F = np.fft.rfftfreq(N, 1 / sr); G = 10 ** (np.interp(np.log(F + 5), np.log(np.array([p[0] for p in pts]) + 5.), [p[1] for p in pts]) / 20); G[0] = 0; return np.fft.irfft(G * np.exp(2j * np.pi * g.random(len(F))) * np.sqrt(-np.log(g.random(len(F)) + 1e-9)), N) * N
def one(name, a, sr, new, i=.0005, o=.02, drive=0, **k):   # drive: press the first knock down, so that small speakers hear the body
    if drive: a = np.tanh(drive * a / np.abs(a).max())
    return add(Smp(name, fade(rate(a, sr, new), i, o, new), new, **k))
def ken(f): return load('kenney/' + f + '.ogg')
def slow(a, k): return resample(a, int(len(a) * k))   # k>1: longer and deeper
def mix(*p):   # (delay s, gain, sound)...
    n = max(int(d * SR) + len(a) for d, g, a in p); y = np.zeros(n)
    for d, g, a in p: i = int(d * SR); y[i:i + len(a)] += g * a / np.abs(a).max()
    return y

def music():
    box('box0', 'A4', 22050, .24, .30); box('box1', 'F5', 24000, .20, .22); box('box2', 'C6', 27000, .16, .18)
    celesta('cel0', 'D5', 20000, .26, .09); celesta('cel1', 'C6', 24000, .22, .07)
    for i, (n, sr, t0, lp) in enumerate((('A2', 11025, .70, .22), ('G3', 16000, .62, .16), ('F4', 20000, .52, .13), ('E5', 24000, .42, .10))): plucked('harp%d' % i, 'vcsl/KSHarp_%s_mf1.wav' % n, n, sr, t0, lp)
    felt = [(60, 2), (250, 2), (900, 0), (2000, -7), (4000, -16), (9000, -30)]
    for i, (f, n, sr) in enumerate((('D2', 'D3', 11025), ('F#3', 'F#4', 16000), ('C4', 'C5', 20000))): plucked('pno%d' % i, 'vcsl/GPiano_sus_%s_v1_rr1_Player.wav' % f, n, sr, (.85, .80, .72)[i], .20, felt)
    warm = [(60, 0), (300, 1), (1200, 0), (3000, -4), (8000, -9)]
    bowed('str0', 'vsco/susvib_E1_v1_1.wav', 'E2', 8000, 1.6, 1.5, .6, warm); bowed('str1', 'vsco/susvib_F2_v1_1.wav', 'F3', 13000, 1.6, 1.35, .6, warm)
    bowed('str2', 'vsco/VlnEns_susVib_F#3_v1.wav', 'F#4', 15000, 1.5, 1.7, .6, [(60, 0), (300, 1), (900, 0), (2000, -5), (4000, -11), (7500, -18)]); bowed('str3', 'vsco/VlnEns_susVib_E4_v2.wav', 'E5', 19000, 1.5, 1.7, .6, [(300, 1), (900, 0), (2000, -4), (3500, -9), (6000, -14), (9500, -20)])
    bowed('bow0', 'vsco/BKCtbss_SusNV_D1_v1_rr1.wav', 'D2', 7000, 2.5, 1.7, .7, [(40, -6), (75, 0), (150, 2), (400, 1), (1500, -5), (3500, -13)])
    plucked('piz0', 'vsco/BKCtbss_Pizz_D1_v1_rr1.wav', 'D2', 7000, .4, .14, [(40, -5), (80, 0), (160, 2), (600, 0), (2000, -7), (3500, -16)])
    bowed('gls0', 'vcsl/glass1_D#4_Slow_1_Main.wav', 'D#5', 11025, 6., 1.5, .7, [(100, -60), (400, -30), (550, 0), (5500, 0)])
    b = load('vcsl/sleighbell2_hit_2.wav'); one('slb0', bp(trim(b), 1500)[:int(.42 * SR)], SR, 26000, .001, .15)
    r = trim(load('vcsl/Ratchet2_Crank_v1_rr1_Mid.wav'), .05); one('rat0', bp(r, 500)[:int(.5 * SR)], SR, 20000, .001, .05)

def ambience():
    N = m28(2.45 * 11025); t = np.arange(N) / 11025; T = N / 11025; low = noise(N, 11025, [(20, -30), (90, -4), (250, 0), (600, -8), (1500, -20), (5500, -34)], 1); hi = noise(N, 11025, [(20, -60), (900, -34), (2000, -10), (3500, -6), (5500, -10)], 2); wh = noise(N, 11025, [(20, -80), (380, -50), (470, 0), (560, 0), (680, -40), (5500, -80)], 3)
    gust = lambda s, d: 1 + d * sum(np.sin(2 * np.pi * (k * t / T + p)) / k ** .5 for k, p in zip((1, 2, 3, 5), np.random.default_rng(s).random(4))) / 2
    x = low / low.std() + .30 * gust(4, .8) * hi / hi.std() + .34 * np.maximum(gust(5, 1.3), 0) * wh / wh.std(); add(Smp('wind', x, 11025, 69, 0))
    N = m28(3.4 * 4000); x = noise(N, 4000, [(20, -50), (45, -16), (75, 0), (105, 0), (150, -7), (240, -13), (400, -22), (445, -15), (480, -26), (2000, -46)], 6); add(Smp('house', x, 4000, 69, 0))
    # lamp: the flame breathes and flutters, now and then the glass ticks
    N = m28(1.85 * 9000); t = np.arange(N) / 9000; T = N / 9000; g = np.random.default_rng(8); fl = np.zeros(N)
    for _ in range(13): c, w = g.random() * T, g.uniform(.03, .11); d = (t - c + T / 2) % T - T / 2; fl += g.uniform(.3, 1) * np.exp(-(d / w) ** 2) * (1 + .7 * np.sin(2 * np.pi * g.uniform(17, 31) * d))
    x = .5 * noise(N, 9000, [(20, -20), (60, 0), (160, -2), (500, -14), (4500, -40)], 9) / 150 + fl * noise(N, 9000, [(20, -10), (80, 0), (300, -5), (900, -14), (4500, -30)], 10) / 90 + .25 * noise(N, 9000, [(20, -80), (1500, -30), (3500, 0), (4500, 0)], 11) / 90
    for c in (.31, 1.62): d = t - c * T / 2.3; x += np.where(d > 0, .8 * np.exp(-np.maximum(d, 0) / .004) * np.sin(2 * np.pi * 3100 * d), 0)
    add(Smp('lamp', x, 9000, 69, 0))

def hits():
    # the boom: a great hollow door shut on the whole house. Low drum, an empty hall's air (standing waves), a far wooden knock
    r = 11025; t = np.arange(int(2.6 * r)) / r; x = np.zeros(len(t))
    for f, g, d in ((36.7, .5, .8), (55.0, .8, .9), (73.4, .8, .8), (98, .4, .5), (146.8, .42, .45), (220, .22, .3), (293, .12, .22), (440, .05, .15)): x += g * np.exp(-t / d) * np.sin(2 * np.pi * f * (t + .010 * np.exp(-t / .03)) + f)
    d = rate(trim(load('vcsl/BDrumNew_hit_v7_rr1_Sum.wav'), .03)[:int(2 * SR)], SR, r); w = rate(slow(trim(ken('doorClose_4')), 2.3), SR, r); x = x / np.abs(x).max() * (1 - np.exp(-t / .004)); x[:len(d)] += .9 * d / np.abs(d).max(); x[:len(w)] += .45 * w / np.abs(w).max(); one('boom', np.tanh(1.6 * x), r, 7000, .002, .8)
    r = 4000; t = np.arange(int(.42 * r)) / r; one('beat', np.sin(2 * np.pi * (56 * t + .5 * (1 - np.exp(-t / .03)))) * np.exp(-t / .1) * (1 - np.exp(-t / .006)) + .45 * np.sin(2 * np.pi * 112 * t) * np.exp(-t / .06) + .15 * np.sin(2 * np.pi * 170 * t) * np.exp(-t / .03), r, r, .004, .1, drive=1.5)
    # breath: air over an open mouth, in and out
    r = 11025
    def air(T, up, pts, seed): n = int(T * r); t = np.arange(n) / n; e = np.sin(np.pi * t ** up) ** 1.5; q = 1 + .12 * np.sin(2 * np.pi * 7 * t * T) * t; return noise(n, r, pts, seed) / 200 * e * q
    one('brin', air(.95, 1.5, [(100, -40), (400, -22), (900, -12), (1700, -3), (2700, -8), (3600, 0), (5500, -14)], 21), r, r, .03, .06); one('brout', air(1.25, .6, [(100, -34), (350, -10), (650, 0), (1100, -9), (1500, -3), (2600, -14), (3900, -16), (5500, -28)], 22), r, r, .02, .2)

def effects():
    for i, k in enumerate((0, 2, 4)): one('step%d' % i, mix((0, 1, bp(slow(trim(ken('footstep_wood_00%d' % k)), 1.12), 80)), (.004, .35, bp(slow(trim(ken('impactSoft_heavy_00%d' % (i % 2))), 1.2)[:int(.22 * SR)], None, 300))), SR, 14000, .0005, .06, drive=3)
    for i, k in enumerate((1, 3)): one('snow%d' % i, slow(trim(ken('footstep_snow_00%d' % k)), 1.15), SR, 18000, .001, .06)
    one('rug0', slow(trim(ken('footstep_carpet_001')), 1.35), SR, 9000, .001, .05, drive=3)
    for i, k in enumerate((1, 3)): one('run%d' % i, mix((0, 1, bp(trim(ken('footstep_wood_00%d' % k)), 70)), (0, .75, bp(trim(ken('impactWood_heavy_00%d' % i))[:int(.2 * SR)], 80, 900))), SR, 14000, .0005, .06, drive=3)
    one('latch', mix((0, .7, trim(slow(ken('metalClick'), 1.25))[:int(.16 * SR)]), (.13, 1, slow(trim(ken('metalLatch')), 1.35))), SR, 20000, .0005, .08, drive=2)
    c = trim(ken('creak1'), .05); c2 = trim(ken('creak2'), .05); one('creak', mix((0, .55, slow(c2, 1.75)), (.95, .8, slow(c, 1.6))), SR, 8500, .02, .2)
    one('close', mix((0, 1, slow(trim(ken('doorClose_4')), 1.45)), (.01, .8, bp(slow(trim(ken('impactSoft_heavy_001')), 1.8), None, 220)), (.12, .35, slow(trim(ken('metalLatch')), 1.3))), SR, 14000, .0005, .15, drive=2.2)
    one('slam', mix((0, 1, slow(trim(ken('doorClose_4')), 1.12)), (0, .9, bp(slow(trim(ken('impactWood_heavy_001')), 1.5), None, 700)), (.004, .9, bp(slow(trim(ken('impactSoft_heavy_001')), 2.1), None, 180)), (.07, .4, slow(trim(ken('metalLatch')), 1.1)), (.16, .22, slow(trim(ken('metalLatch')), 1.4)))[:int(.62 * SR)], SR, 16000, .0003, .2, drive=4)
    one('lampup', mix((0, .7, trim(ken('metalPot2'))[:int(.3 * SR)]), (.09, .5, slow(trim(ken('impactGlass_light_001')), 1.1)), (.2, .35, trim(ken('metalClick'))[:int(.2 * SR)])), SR, 20000, .0005, .12)
    t = np.arange(3024) / 9000
    scrape = noise(len(t),9000,[(80,-32),(580,-6),(1350,0),(2200,-8),(4100,-16)],71)
    one('scratch', scrape * np.sin(np.pi*t/.336)**.6 * (.6+.4*np.sin(2*np.pi*(47*t+39*t*t))),9000,9000)
    # blow out: lips, a rush of air, the wick's last hiss
    r = 14000; n = int(1.35 * r); t = np.arange(n) / r; e = np.clip(t / .05, 0, 1) * np.clip((.46 - t) / .10, 0, 1); a = noise(n, r, [(60, -6), (300, 0), (900, -4), (1800, -2), (4000, -10), (7000, -16)], 31) / 100 * e * (1 + .4 * np.sin(2 * np.pi * 23 * t)); h = noise(n, r, [(60, -60), (1500, -30), (3500, 0), (7000, -2)], 32) / 160 * np.where(t > .4, np.exp(-(t - .4) / .22), 0) * (1 + .8 * np.sign(np.sin(2 * np.pi * 37 * t + 3 * np.sin(11 * t)))); one('blow', a + .5 * h, r, 10000, .01, .3)
    r = 22050; t = np.arange(int(.035 * r)) / r; one('tick', (np.sin(2 * np.pi * 1900 * t) + .6 * np.sin(2 * np.pi * 3150 * t)) * np.exp(-t / .004) + .3 * rng.standard_normal(len(t)) * np.exp(-t / .0015), r, r, .0004, .01)
    t = np.arange(int(.09 * r)) / r; one('cmove', (np.sin(2 * np.pi * 740 * t) + .3 * np.sin(2 * np.pi * 2220 * t)) * np.exp(-t / .016) + .12 * rng.standard_normal(len(t)) * np.exp(-t / .002), r, r, .0015, .02)
    one('floor', slow(trim(ken('creak3'), .05), 2.2), SR, 11025, .01, .15)
    g = sum(x * np.exp(-((np.arange(int(.9 * 20000)) / 20000 - d) % 9) / .10) * (np.arange(int(.9 * 20000)) / 20000 > d) * np.sin(2 * np.pi * q * (np.arange(int(.9 * 20000)) / 20000 - d)) for d in np.cumsum([.0, .055, .05, .06, .048, .07, .055, .08, .06]) for q, x in ((2310, .5 * rng.uniform(.5, 1)), (3890, .4 * rng.uniform(.4, 1)), (6120, .22 * rng.uniform(.3, 1)))); one('glass', g, 20000, 16000, .001, .2)
    r = 14000; n = int(.55 * r); t = np.arange(n) / r; one('flame', noise(n, r, [(60, -20), (250, 0), (900, -4), (3000, -12), (7000, -20)], 41) * (np.exp(-((t - .09) / .05) ** 2) + .25 * np.exp(-((t - .28) / .12) ** 2)), r, r, .01, .15)
    x = trim(ken('metalLatch')); one('rattle', mix(*[(d, q, x[:int(.13 * SR)]) for d, q in ((0, .7), (.09, 1), (.17, .6), (.33, .9), (.41, .5))]), SR, 18000, .0005, .06, drive=2)

def gulp():   # the end of being pulled away: a burst of wind and a deep blow, turned round, so that it swells and stops dead
    r = 11025; n = int(.95 * r); t = np.arange(n) / r; w = t / t[-1]; a = noise(n, r, [(60, -20), (200, -4), (700, 0), (2500, -3), (5000, -8)], 41); b = noise(n, r, [(60, -60), (1200, -30), (2600, 0), (5200, 0)], 42); a /= a.std(); b /= b.std()
    k = np.sin(2 * np.pi * np.cumsum(38 + 74 * w ** 2) / r); x = a * np.exp((w - 1) * 5.2) + .55 * b * np.exp((w - 1) * 9) + 2.6 * k * np.exp((w - 1) * 4); add(Smp('gulp', fade(np.tanh(.45 * x), .02, .004, r), r))
def build(env): music(); choir('chr0', 'C4', 14000, 1.5, env); choir('chr1', 'A4', 18000, 1.3, env); ambience(); hits(); effects(); gulp(); return BANK
if __name__ == '__main__':
    env = lambda f: np.interp(np.log(f), np.log([200, 620, 1080, 1900, 2950, 3900, 6000, 9000]), [-6, 0, -4, -22, -18, -26, -40, -50]); build(env); os.makedirs(HERE + '/smp', exist_ok=True)
    for s in BANK.values():
        n = len(s.data) // 16 * 28; x = s.y if s.loop is None else np.r_[s.y, np.tile(s.y[s.loop:], 1 + int(3 * s.sr / max(1, len(s.y) - s.loop)))][:int(4 * s.sr)]; sf.write(HERE + '/smp/%s.wav' % s.name, x * .8, int(s.sr)); print('%-7s %6.0f Hz %5.2f s %6d bytes  snr %4.1f  loud %5.1f  base %s tau %s' % (s.name, s.sr, len(s.y) / s.sr, len(s.data), s.snr, s.loud, s.base and round(s.base, 2), s.tau and round(s.tau, 2)))
    print(sum(len(s.data) for s in BANK.values()))
