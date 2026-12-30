# Tools: recordings in, PlayStation samples out.
import os, ctypes, numpy as np, soundfile as sf
from scipy.signal import resample, resample_poly, butter, sosfiltfilt, sosfilt, firwin2, fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); L = ctypes.CDLL(HERE + '/adpcm.dylib'); L.encode.restype = ctypes.c_double; SR = 44100
GAUSS = np.array([int(x[:-1], 16) for x in open(HERE + '/gauss.txt').read().split()]) / 32768.
def ptr(a, t): return a.ctypes.data_as(ctypes.POINTER(t))
def note(n):   # 'D5' -> 74
    i = 'C D EF G A B'.index(n[0]); k = 1; i += {'#': 1, 'b': -1}.get(n[1], 0) if len(n) > 2 or n[1] in '#b' else 0; return i + 12 * (int(n.lstrip('ABCDEFG').lstrip('#b')) + 1)
def hz(m): return 440. * 2 ** ((m - 69) / 12)
def load(f, sr=SR):
    a, r = sf.read(HERE + '/rec/' + f if not f.startswith('/') else f, dtype='float64', always_2d=True); a = a.mean(1); g = np.gcd(sr, r); return resample_poly(a, sr // g, r // g) if r != sr else a
def bp(a, lo=None, hi=None, sr=SR, n=2, causal=False):
    s = butter(n, hi, 'low', fs=sr, output='sos') if lo is None else butter(n, lo, 'high', fs=sr, output='sos') if hi is None else butter(n, (lo, hi), 'band', fs=sr, output='sos'); return (sosfilt if causal else sosfiltfilt)(s, a)
def eq(a, pts, sr=SR, n=1025):   # pts: [(Hz, dB)...], linear phase
    f = np.r_[0, [p[0] for p in pts], sr / 2]; g = np.r_[pts[0][1], [p[1] for p in pts], pts[-1][1]]; grid = np.linspace(0, sr / 2, 513); G = 10 ** (np.interp(np.log(grid + 20), np.log(np.array(f) + 20), g) / 20); return fftconvolve(a, firwin2(n, grid / (sr / 2), G), 'same')
def trim(a, th=.02, pre=.002, sr=SR): i = np.argmax(np.abs(a) > th * np.abs(a).max()); return a[max(0, i - int(pre * sr)):]
def fade(a, i=0, o=0, sr=SR):
    a = a.copy(); i, o = int(i * sr), int(o * sr)
    if i: a[:i] *= .5 - .5 * np.cos(np.pi * np.arange(i) / i)
    if o: a[-o:] *= .5 + .5 * np.cos(np.pi * np.arange(o) / o)
    return a
def rate(a, sr, new): n = int(round(len(a) * new / sr)); p = int(.02 * sr); b = np.r_[np.zeros(p), a, np.zeros(p)]; m = int(round(len(b) * new / sr)); c = resample(b, m); q = int(round(p * new / sr)); return c[q:q + n]
# The chip reads samples through a soft 4 point curve that swallows the top. Undo most of it beforehand
def _resp(f): x = np.arange(1024) / 256. - 2 + 1 / 512; k = np.r_[GAUSS[:512], GAUSS[:512][::-1]]; return np.array([abs((k * np.exp(-2j * np.pi * v * x)).sum()) for v in f]) / k.sum()
_f = np.linspace(0, .5, 65); _g = np.minimum(1 / _resp(_f), 10 ** (8 / 20)); _fir = firwin2(63, _f * 2, _g)
def bright(a, loop=None):
    if loop is None: return fftconvolve(np.r_[np.zeros(31), a, np.zeros(31)], _fir, 'same')[31:-31]
    b = np.r_[a, np.resize(a[loop:], 200)]; return fftconvolve(np.r_[np.zeros(31), b], _fir, 'same')[31:31 + len(a)]
def loud(a, sr):   # loudness of the loudest .4 s, dB, frequency weighted like the ear (K weighting)
    a = rate(a, sr, 48000) if sr != 48000 else a; b = np.array([1.53512485958697, -2.69169618940638, 1.19839281085285]); c = np.array([1, -1.69065929318241, .73248077421585]); d = np.array([1, -1.99004745483398, .99007225036621]); a = sosfilt(np.array([np.r_[b, c], np.r_[[1, -2, 1], d]]), a); w = min(len(a), 19200); e = np.convolve(a * a, np.ones(w) / 19200, 'valid').max(); return -.691 + 10 * np.log10(e + 1e-12)
class Smp:
    """name, data at sr (float), loop start in samples or None. base: the MIDI note it sounds at sr"""
    def __init__(s, name, a, sr, base=None, loop=None, peak=.92):
        a = np.asarray(a, float); s.name, s.sr, s.base = name, sr, base
        if loop is None: a = np.r_[a, np.zeros(-len(a) % 28)]; a = bright(a)
        else: assert loop % 28 == 0 and (len(a) - loop) % 28 == 0, (name, loop, len(a)); a = bright(a, loop)
        s.a = a * peak / np.abs(a).max(); s.loop = loop; s.encode(); s.loud = loud(s.y[:len(s.a)], sr)
    def encode(s):
        x = (s.a * 32767).astype(np.float32); n = len(x); out = np.zeros(n // 28 * 16, np.uint8); A, B = ctypes.c_int(0), ctypes.c_int(0)
        def enc(x, off, first): x = np.ascontiguousarray(x); L.encode(ptr(x, ctypes.c_float), len(x), ctypes.byref(A), ctypes.byref(B), first, ptr(out[off // 28 * 16:], ctypes.c_uint8))
        if s.loop is None: enc(x, 0, 0); out[-16 + 1] = 1
        else:
            if s.loop: enc(x[:s.loop], 0, 0)
            enc(x[s.loop:], s.loop, 1)   # first block of the loop leans on nothing before it, so the jump back is exact
            out[1::16][s.loop // 28] |= 4; out[1::16][-1] |= 3
        a, b = ctypes.c_int(0), ctypes.c_int(0); r = 1 if s.loop is None else 3; y = np.zeros(n, np.int16); L.decode(ptr(out, ctypes.c_uint8), n // 28, ctypes.byref(a), ctypes.byref(b), ptr(y, ctypes.c_int16)); s.y = y / 32768.; s.data = out.tobytes()
        e = x / 32768. - s.y; s.snr = 10 * np.log10((s.y ** 2).mean() / ((e ** 2).mean() + 1e-15))
    def pitch(s, m=None, cents=0): return int(round(4096 * s.sr / 44100 * (1 if m is None else 2 ** ((m - s.base + cents / 100) / 12))))
def xloop(a, sr, start, length, cross, base=None):
    """steady sound -> attack + seamless loop: the end of the loop melts into what came before its start (equal power). Lengths in samples, multiples of 28"""
    b = a[:start + length].copy(); w = np.arange(cross) / cross; b[start + length - cross:] = b[start + length - cross:] * np.cos(w * np.pi / 2) + a[start - cross:start] * np.sin(w * np.pi / 2); return b
def m28(x): return int(round(x / 28)) * 28
def f0(a, sr, guess):   # fine pitch near guess (Hz), from the first few harmonics
    n = 1 << 18; s = a[:n] * np.hanning(min(len(a), n)); S = np.abs(np.fft.rfft(s, n)); v = []
    for h in (1, 2, 3):
        i, j = int(guess * h * .975 * n / sr), int(guess * h * 1.025 * n / sr) + 2
        if j < len(S): k = i + np.argmax(S[i:j]); v.append((k * sr / n / h, S[k] ** 2))
    return sum(p * w for p, w in v) / sum(w for _, w in v)
def even(a, sr, win=.12, keep=0):   # remove slow swells after 'keep' seconds; returns sound and the gain that was taken out
    n = int(win * sr); e = np.sqrt(np.convolve(np.pad(a * a, (n // 2, n - n // 2 - 1), 'edge'), np.hanning(n) / np.hanning(n).sum(), 'valid')); k = int(keep * sr); r = e[k]; g = np.where(np.arange(len(a)) < k, 1, r / np.maximum(e, r * .003)); return a * g, e
# How far the other one has taken over the boy's voice at each number, 0..1: a hyperbola. It grabs him early, gains only a few percent later and is complete from ninety on.
# He counts in fives, every two seconds, without a stop: she runs, the door slams, the wardrobe takes her, and one still hears him counting outside
NUMBERS = [str(5 * i) for i in range(1, 21)]; GRIP = {k: min(1., .12 + .88 * (.75 * x / (1 + .75 * x)) / (.75 * 7 / (1 + .75 * 7))) for k, x in ((k, i * 7 / 17) for i, k in enumerate(NUMBERS))}
SLOTS = ('near_a', 'near_b', 'deep_a', 'deep_b')      # the twenty numbers wait in main memory (cd/COUNT.DAT); two at a time lie in sound memory, always the next one
class Slot:       # an empty place in the bank
    def __init__(s, name, size): s.name, s.data, s.y, s.sr, s.snr, s.loud, s.loop, s.base, s.tau, s.tune = name, bytes(size), np.zeros(28), 8000, 0, -99, None, None, None, 1.
