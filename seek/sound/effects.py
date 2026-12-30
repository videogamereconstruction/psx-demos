# every effect alone, stops and jumps, from the MODE 1 recording (out/snd1.s16 + out/sndtest1.trace)
import numpy as np
raw = np.fromfile('out/snd1.s16', '<i2').reshape(-1, 2) / 32768; d = np.fromfile('out/sndtest1.trace', '<u4').reshape(-1, 8).astype(np.int64); d[d > 2**31] -= 2**32
F = len(raw) / len(d); m = d[:, 6]; ch = np.r_[np.where(np.diff(m) != 0)[0] + 1, len(m)]; print('frames %d, tick at most %.3f ms' % (len(d), d[:, 2].max() * 8 / 33868.8))
ids = 'STEP_WOOD STEP_SNOW STEP_RUG RUN LATCH OPEN CLOSE LAMP BLOW TEXT MOVE CHOOSE GIGGLE FLOOR GLASS CANDLE RATTLE'.split(); db = lambda x: 20 * np.log10(np.abs(x).max() + 1e-6); rows = {}
for a, b in zip(ch[:-1], ch[1:]):
    if m[a] <= 0: continue
    z = raw[int(a * F):int(min(b, a + 100) * F)]; rows.setdefault((m[a] - 1) // 16, []).append('%.0f/%.0f' % (db(z), 20 * np.log10(np.sqrt((z**2).mean()) + 1e-6)))
print('peak/rms in dBFS'); [print('  %-9s' % ids[i], ' '.join(r)) for i, r in rows.items()]
p = d[:, 0]; env = np.array([np.abs(raw[int(i * F):int((i + 1) * F)]).max() for i in range(len(d))])
for j in np.where(np.abs(np.diff(p)) > 5)[0]: print('jump %d -> %d :' % (p[j], p[j + 1]), (20 * np.log10(env[max(0, j - 4):j + 10] + 1e-6)).round().astype(int).tolist(), 'biggest step %.3f' % np.abs(np.diff(raw[int((j - 3) * F):int((j + 8) * F)], axis=0)).max())
w = [k for k in range(1, len(p)) if m[k] > 0 and m[k] == m.max() and p[k] == -1]; a = w[0] + 180; z = raw[int(a * F):int((a + 58 * 60 + 60) * F)]; n = int(F * 60)     # the free walk, over its loop point (57.6 s)
print('free walk, rms per 4 s:', [round(float(20 * np.log10(np.sqrt((z[i:i + 4 * n]**2).mean()) + 1e-6)), 1) for i in range(0, len(z) - 4 * n + 1, 4 * n)], 'peak %.1f' % db(z), 'biggest step %.3f' % np.abs(np.diff(z, axis=0)).max())
q = np.abs(np.diff(z, axis=0)).max(1); i = int(q.argmax()); print('  at %.2f s of the loop recording; 99.99 %% of steps are below %.3f' % (i / n + 3, np.percentile(q, 99.99)))
