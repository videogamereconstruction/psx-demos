#!/usr/bin/env python3
# listen.py [out/snd.s16 out/sndtest.trace] : reads the sound recorded from the emulator and says what is wrong with it. Writes out/sound-film.wav (film time 0 = first sample) and out/sound-film.png
import sys, os, pickle, re, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *; from scipy.signal import spectrogram
A = [a for a in sys.argv[1:] if not a.startswith('-')]; raw, tr = (A + ['out/snd.s16', 'out/sndtest.trace'][len(A):])[:2]; x = np.fromfile(raw, '<i2').reshape(-1, 2) / 32768.; d = np.fromfile(tr, '<i4').reshape(-1, 8); fr = len(x) / len(d)
on = np.argmax(d[:, 0] >= 1); start = int((on - d[on, 0] + 1) * fr); L_ = d[:, 0].max(); film = x[start:start + int(L_ / 60 * 60 * fr)]; TS = 60 * fr   # samples per film second
T = lambda s: int(s * TS); song = pickle.load(open(HERE + '/song.pkl', 'rb')); bad = 0
def lufs(a):   # integrated and short-term, ITU BS.1770
    b = sosfilt(np.array([[1.5308412300503478, -2.6509799951547297, 1.169079079921587, 1, -1.6636551132560204, .7125954280732254], [1, -2, 1, 1, -1.9891696736297957, .9891990357870394]]), a, axis=0) ** 2; p = b.sum(1); c = np.r_[0, np.cumsum(p)]; w, h = 17640, 4410; m = (c[w::h] - c[:-w:h][:len(c[w::h])]) / w; l = -.691 + 10 * np.log10(m + 1e-12); g = m[l > -70]; g = g[-.691 + 10 * np.log10(g) > -.691 + 10 * np.log10(g.mean()) - 10]; return -.691 + 10 * np.log10(g.mean()), l
I, M = lufs(film); S = lambda a, b: M[int(a * TS / 4410):max(int(a * TS / 4410) + 1, int(b * TS / 4410) - 3)]
TOP = 24570 / 32768; full = np.where(np.abs(film).max(1) >= TOP)[0]   # the emulator puts out 3/4 of the chip's level: here the chip itself is at its limit
print('film %.1f s, integrated %.1f LUFS, peak %.1f dB below the chip\'s limit, samples at the limit: %d %s' % (len(film) / 44100, I, -20 * np.log10(np.abs(film).max() / TOP), len(full), sorted(set(np.round(full / TS, 1).tolist()))[:12]))
print('peaks below the limit, every 5 s: ' + ' '.join('%d:%.0f' % (s, -20 * np.log10(np.abs(film[T(s):T(s + 5)]).max() / TOP)) for s in range(0, int(len(film) / TS) - 4, 5)))
u = d[on:][:, 1][:L_]; print('snd_tick: mean %.3f ms, longest %.3f ms; snd_init %.1f ms' % (u.mean() * 8 / 33868.8, u.max() * 8 / 33868.8, d[-1, 5] / 15.734)); print('light level: max %d, GOLD %d..%d' % (d[:, 3].max(), d[(d[:, 0] > 10710) & (d[:, 0] < 11420), 3].min(), d[(d[:, 0] > 10710) & (d[:, 0] < 11420), 3].max()))
print('loudness, every 5 s (momentary, median / max):'); print('  ' + '  '.join('%d:%.0f/%.0f' % (s, np.median(S(s, s + 5)), S(s, s + 5).max()) for s in range(0, int(len(film) / TS) - 4, 5)))
# clicks: a jump in the wave that its surroundings do not explain (second difference against its own neighborhood)
m = film.mean(1); q = np.abs(np.diff(bp(m, 6000), 1)); w = 2205; env = np.sqrt(np.convolve(q * q, np.ones(w) / w, 'same')) + 2e-4; r = q / env; hit = [i for i in np.where((r > 14) & (q > .004))[0]]; g = []; [g.append(i) for i in hit if not g or i - g[-1] > 2205]; ev = [n['t'] / 60 for n in song['notes']]
print('sharp edges (time, jump, how unusual, nearest note start):', [(round(i / TS, 2), round(float(q[i]), 3), int(r[i]), round(min(ev, key=lambda e: abs(e - i / TS)), 2)) for i in g][:40])
# notes against the score
N, H = 8192, 512; ff, tt, P = spectrogram(m, 44100, 'blackmanharris', N, N - H, mode='magnitude'); P = 20 * np.log10(P + 1e-9); miss = []; ok = 0
for n in song['notes']:
    if n['m'] is None or n['inst'].startswith('say') or n['bend']: continue
    f = hz(n['m'] + n['cents'] / 100); k = f * N / 44100; i = int((n['t'] / 60 * TS + (2500 if n['dur'] < 60 else 9000)) / H) - 4; j = i + max(6, min(60, int(n['dur'] / 60 * 44100 / H)));
    if k < 6 or j >= P.shape[1]: continue
    lo, hi = int(round(k)) - 2, int(round(k)) + 3; best = P[lo:hi, i:j].max(); near = np.median(P[max(0, lo - 14):hi + 14, i:j]); pk = lo + np.argmax(P[lo:hi, i:j].max(1))
    if best - near > 9: ok += 1
    else: miss.append((round(n['t'] / 60, 2), n['inst'], n['m'], round(float(best - near), 1), n['db']))
print('notes found in the recording: %d, not clearly heard: %d' % (ok, len(miss)), miss[:30])
for a, b, name in ((150.9, 155.9, 'after the blow'), (209.9 + .6, 211.9, 'after one hundred'), (222.06, 224.4, 'after the cut')): z = film[T(a):T(b)]; print('silence %s: %.1f dBFS peak' % (name, 20 * np.log10(np.abs(z).max() + 1e-9)))
sf.write('out/sound-film.wav', film, 44100, subtype='PCM_16')
if '-fast' not in sys.argv:
    os.environ['HF_HUB_OFFLINE'] = '1'; import hear; say = [(n['t'] / 60, n['inst'][4:]) for n in song['notes'] if n['inst'].startswith('say:')]; want = dict(far97='97', far98='98', far99='99', far100='100', farready='ready or not here i come', near_turn='my turn', near_found="found you", verse0="seek me high", verse1="seek me where", verse2="find me", verse3="i go home", verse4="the house keeps you", giggle='', **{'near%s' % k: k for k in '1 2 10 20 30 50 70 98 99 100'.split()}); num = dict(one='1', two='2', ten='10', twenty='20', thirty='30', fifty='50', seventy='70', to='2')
    norm = lambda s: ' '.join(num.get(w, w) for w in re.sub('one hundred|a hundred', '100', re.sub(r'[^a-z0-9 ]', '', s.lower().replace('-', ' ').replace('ninety seven', '97').replace('ninety eight', '98').replace('ninety nine', '99'))).split())
    for t, w in say:
        a = film[max(0, T(t - .35)):T(t + 3.0 if w not in ('near2', 'near1') else t + 1.25)].mean(1); b = resample_poly(a, 160, 441).astype(np.float32); b = np.r_[np.zeros(4800, np.float32), b / np.abs(b).max() * .6, np.zeros(8000, np.float32)]; h = hear.words(b)[0]; print('  %6.1f %-9s heard: %-34s %s' % (t, w, h[:34], 'ok' if want.get(w,"") in norm(h) else '<<<'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; fig, ax = plt.subplots(4, 1, figsize=(22, 20)); span = len(film) / TS / 4
for k, a in enumerate(ax): z = film[T(k * span):T((k + 1) * span)].mean(1); f_, t_, G = spectrogram(z, 44100, 'hann', 4096, 3072, mode='magnitude'); a.pcolormesh(t_ * 44100 / TS + k * span, f_[4:700], 20 * np.log10(G[4:700] + 1e-8), vmin=-110, vmax=-35, cmap='magma', shading='auto'); a.set_yscale('log'); a.set_ylim(43, 7500); b = a.twinx(); b.plot(np.arange(len(M)) * 4410 / TS, M, 'c', lw=.8); b.set_ylim(-70, 0); a.set_xlim(k * span, (k + 1) * span); a.set_xticks(np.arange(int(k * span), int((k + 1) * span) + 1, 2))
plt.tight_layout(); plt.savefig('out/sound-film.png', dpi=60)
