# The child: one invented voice (tts.py, take 1: every word falls, nothing is acted). Cut into words, raised 7 % so that pitch (about 292 Hz) and vocal tract (about 12 cm) fit a child of seven, stored for the chip
import numpy as np; from lib import *
TAKE, UP = 'all_1', 1.07
WORDS = '97 98 99 100 ready here foundyou turn 1 2 10 20 30 50 70 98b 99b 100b'.split()
def cut(a, sr, need=None, gap=.18, th=.02):
    h = int(.01 * sr); e = np.array([np.sqrt((a[i:i + h] ** 2).mean()) for i in range(0, len(a) - h, h)]); on = e > th * e.max(); seg, i, g = [], 0, int(gap * 100)
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j:j + g].any(): j += 1
            if j - i > 12: seg.append((i, j))
            i = j
        i += 1
    assert need is None or len(seg) == need, (len(seg), seg); return [a[max(0, int((i - 3) * h)):int((j + 4) * h)] for i, j in seg]
def press(a, sr, r=.5, win=.02):   # even out loud and soft inside a word a little, so quiet endings stay audible
    n = int(win * sr); e = np.sqrt(np.convolve(a * a, np.hanning(n) / np.hanning(n).sum(), 'same')) + 1e-5; g = (e / e.max()) ** (r - 1); return a * np.minimum(g, 3.2)
def take(f): a, r = sf.read(HERE + '/takes/%s.wav' % f); return np.asarray(a, float), r
# What counts together with him: each number once more, lowered but not slowed, so it lies exactly under his word. With GRIP it goes down to 18 semitones and opens up from a rumble to a full voice,
# while his own voice loses its body and is dragged down 5 semitones
between = lambda a, b, g: [(f, x + (y - x) * g) for (f, x), (_, y) in zip(a, b)]
def lower(x, r, semi, rough=2.4):   # like a tape played slower, then pressed back to its old length
    import subprocess
    k = 2 ** (semi / 12); y = resample(x, int(len(x) * k / UP)).astype(np.float32); y = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(r), '-ac', '1', '-i', '-', '-af', 'atempo=%.6f,atempo=%.6f' % (k ** .5, k ** .5), '-f', 'f32le', '-'], input=y.tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(y, np.float32).astype(float); n = int(len(x) / UP); y = np.r_[y, np.zeros(max(0, n - len(y)))][:n]; y /= np.abs(y).max(); return np.tanh(rough * y) / np.tanh(rough) if rough else y      # a little rough: small speakers cannot play the lowest tones, but they can play these overtones
def pitch(y, r, lo=60, hi=420):   # the voice's own tone over time (Hz), smooth, also through breathy parts
    n, h = int(.05 * r), int(.01 * r); T, P, C = [], [], []
    for i in range(0, max(1, len(y) - n), h):
        x = y[i:i + n] * np.hanning(n); c = np.fft.irfft(np.abs(np.fft.rfft(x, 4 * n)) ** 2); a, b = int(r / hi), int(r / lo); k = a + int(np.argmax(c[a:b])); T.append(i + n / 2); P.append(r / k); C.append(c[k] / (c[0] + 1e-9) * (x ** 2).mean() ** .5)
    P, C = np.array(P), np.array(C); m = np.median(P[C > .3 * C.max()]); P = np.where((C > .2 * C.max()) & (abs(np.log2(P / m)) < .35), P, m); return np.interp(np.arange(len(y)), T, np.convolve(np.pad(P, 3, 'edge'), np.ones(7) / 7, 'valid'))
def body(y, r, k, f0):   # moves the formants by the factor k and leaves the pitch alone: k > 1 smaller body, k < 1 larger. Envelope from the cepstrum, below the pitch period
    n, h = 2048, 256; w = np.hanning(n + 1)[:n]; y = np.r_[np.zeros(n), y, np.zeros(n)]; o = np.zeros(len(y)); u = np.zeros(len(y)); q = int(.62 * r / f0); bins = np.arange(n // 2 + 1)
    for i in range(0, len(y) - n, h):
        F = np.fft.rfft(y[i:i + n] * w); L = np.log(np.abs(F) + 1e-5); E = L.copy()
        for _ in range(12): c = np.fft.irfft(np.maximum(L, E)); c[q:-q] = 0; E = np.fft.rfft(c).real        # lies on the tips of the overtones, not between them
        G = np.interp(bins / k, bins, E) - E; o[i:i + n] += np.fft.irfft(F * np.exp(np.clip(G, -3.5, 3.5))) * w; u[i:i + n] += w * w
    return (o / np.maximum(u, 1e-3))[n:-n]
GROWL, DRIVE, SQUASH = .75, 4.5, .28
def monster(x, r, g):   # x: the boy's word, g: grip 0..1. Pitch, body, growl, compression, distortion, each a little more than the last time
    y = lower(x, r, 18 * g, 0); tape = 2 ** (-18 * g / 12); size = 1 - .44 * g; f = pitch(y, r); y = body(y, r, size / tape, float(np.median(f)))      # throat 1.8 times as long as the boy's
    ph = 2 * np.pi * np.cumsum(f / 2) / r; rng = np.random.default_rng(7); j = np.interp(np.arange(len(y)), np.arange(0, len(y) + 400, 400), rng.normal(0, .5, len(y) // 400 + 2)[:len(np.arange(0, len(y) + 400, 400))])
    y = y / np.abs(y).max() * (1 + GROWL * g * np.sin(ph + j)); y = press(y, r, .6 - SQUASH * g, .015); y /= np.abs(y).max(); d = 1.5 + DRIVE * g; b = .22 * g; y = np.tanh(d * (y + b)) - np.tanh(d * b)
    y -= np.convolve(y, np.ones(400) / 400, 'same'); y = press(y, r, 1 - .35 * g, .03); return y / np.abs(y).max()
def limit(y, r, g):   # last stage, behind the EQ: whatever stands out by more than a little is held down within 4 ms, then the tips are rounded
    y = y / np.abs(y).max(); n = int(.004 * r) | 1; e = np.lib.stride_tricks.sliding_window_view(np.pad(np.abs(y), n, 'edge'), 2 * n + 1).max(1); t = 1 - .72 * g; a = np.minimum(1, t / np.maximum(e, 1e-6)); a = np.convolve(np.pad(a, n // 2, 'edge'), np.hanning(n) / np.hanning(n).sum(), 'valid')
    return np.tanh((1 + 1.1 * g) * y * a / t)
def build(add):
    a, r = take(TAKE); w = dict(zip(WORDS, cut(a, r, len(WORDS)))); out = {}
    near = [(60, -30), (130, -8), (220, 0), (1500, 0), (3000, 3), (5000, 2), (6800, -3), (8000, -5)]; far = [(60, -40), (200, -20), (380, -3), (900, 0), (2200, 1), (3500, -4), (5500, -14)]
    def put(name, x, pts, sr, k=.6, tune=UP): x = rate(eq(press(x, r, k), pts, r), r, sr); add(Smp(name, fade(x, .004, .05, sr), sr), tune=tune, word=1)
    poem, sr = take('rhyme2_16')
    assert sr == r
    for i, line in enumerate(cut(poem, r, 7, gap=.30)[:5]):
        put('verse%d' % i, line, near, 8000, tune=1.08)
    ready = np.r_[w['ready'], np.zeros(int(.16 * r)), w['here']]; put('farready', ready, far, 10500)
    put('near_turn', w['turn'], near, 15000)
    small0 = [(60, -30), (130, -8), (220, 0), (450, 0), (900, 0), (1500, 0), (3000, 3), (5000, 2), (6800, -3)]; small1 = [(60, -60), (130, -45), (220, -34), (450, -20), (900, -7), (1500, 0), (3000, 6), (5000, 8), (6800, 5)]
    deep0 = [(40, -30), (85, 0), (260, 3), (650, 1), (1100, -5), (1800, -16), (2800, -34), (3800, -40)]; deep1 = [(40, -24), (80, 2), (200, 3), (450, 0), (900, 1), (1600, 4), (2600, 5), (3800, 0)]
    a5, r5 = take('fives_6'); assert r5 == r; five = dict(zip(NUMBERS, cut(a5, r, 20))); big = [0, 0]
    def number(s, k, voice): s.slot = SLOTS[voice * 2 + NUMBERS.index(k) % 2]; big[voice] = max(big[voice], len(s.data)); add(s, tune=1.0, word=1)
    for k, g in GRIP.items():
        x = five[k]; sr = 14000
        number(Smp('near' + k, fade(rate(eq(press(lower(x, r, 5 * g, 0), r, .6), between(small0, small1, g), r), r, sr), .004, .05, sr), sr), k, 0)
        q = 8000; number(Smp('deep' + k, fade(rate(limit(eq(monster(x, r, g), between(deep0, deep1, g), r), r, g), r, q), .006, .05, q), q), k, 1)
    for i, n in enumerate(SLOTS): size = big[i // 2]; add(Slot(n, size + -size % 64))
    g, r2 = take('giggle_30'); g = cut(g, r2, gap=.5)[0]; add(Smp('giggle', fade(rate(eq(g, [(60, -30), (200, -6), (500, 0), (4000, 1), (7000, -6)], r2), r2, 10500), .004, .12, 10500), 10500), tune=1.0, word=1)
    put('near_found', w['foundyou'], near, 15000)      # caught: only the boy, plain and close
def vowel():   # spectral envelope of the child's own "aah" (the middle of "come"), for the choir
    a, r = take(TAKE); x = dict(zip(WORDS, cut(a, r, len(WORDS))))['here']; n = 1024; S = []; E = [((x[i:i + n] ** 2).mean(), i) for i in range(int(len(x) * .5), len(x) - n, 200)]; top = sorted(E)[-10:]
    for _, i in top: S.append(np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n), 4096)) ** 2)
    P = np.mean(S, 0); f = np.fft.rfftfreq(4096, 1 / r); w = int(300 / (r / 4096)); env = np.array([P[max(0, i - w // 2):i + w // 2 + 1].max() for i in range(len(P))]); k = np.hanning(w); env = np.convolve(env, k / k.sum(), 'same'); d = 10 * np.log10(env + 1e-12); d -= d.max(); fmt = [int(f[i] * UP) for i in range(5, len(d) - 5) if d[i] == d[i - 5:i + 6].max() and d[i] > -45 and f[i] < 6000]
    return (lambda q: np.interp(np.asarray(q) / UP, f, d) - np.maximum(0, np.log2(np.maximum(q, 1) / 3500)) * 6), fmt
