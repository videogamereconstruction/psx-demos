# which take of the count in fives: all twenty words there, alone, and close to the voice the film already has (all_1)
import sys, glob, os, re, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hear import load, f0, words; from voices import cut
WANT = [5 * i for i in range(1, 21)]
def mel(a, sr=16000, n=26):
    F = np.abs(np.lib.stride_tricks.sliding_window_view(a, 512)[::160] * np.hanning(512)); S = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(a, 512)[::160] * np.hanning(512))) ** 2; e = S.sum(1); S = S[e > e.max() * .003]; m = lambda f: 2595 * np.log10(1 + f / 700); p = 700 * (10 ** (np.linspace(m(150), m(7500), n + 2) / 2595) - 1); f = np.fft.rfftfreq(512, 1 / sr); B = np.array([np.interp(f, p[i:i + 3], [0, 1, 0]) for i in range(n)]); L = np.log(S @ B.T + 1e-8); L -= L.mean(1, keepdims=True); return L.mean(0), L.std(0)
def tone(a): p = f0(a); v = p[p[:, 1] > .6][:, 0]; return np.median(v), np.percentile(v, 90) - np.percentile(v, 10)
ref = load('sound/takes/all_1.wav'); rm, rs = mel(ref); rt = tone(ref); print('all_1', rt)
for f in sorted(glob.glob('sound/takes/fives*_*.wav')):
    a = load(f); seg = None
    for gap in (.18, .24, .14, .30, .36):
        try: s = cut(a, 16000, None, gap)
        except Exception: continue
        if len(s) == 20: seg = s; break
    t, w = words(a); num = [int(x) for x in re.findall(r'\d+', t.replace('one hundred', '100').replace('One hundred', '100'))]; m, sd = mel(a); d = np.sqrt(((m - rm) ** 2).mean()); q = tone(a); L = [len(x) / 16000 for x in seg] if seg else []
    print('%-12s %s  voice %.2f  pitch %3d (%3d)  words %s  %s' % (os.path.basename(f)[:-4], 'ok ' if num == WANT else '-- ', d, *q, '%d gap %.2f, %.2f..%.2f s' % (len(seg), gap, min(L), max(L)) if seg else 'not 20 pieces', '' if num == WANT else t[:110]))
