# All samples -> sound/bank.pkl and listening copies in sound/smp/
import pickle; from lib import *; import samples, voices
env, fmt = voices.vowel(); print('vowel peaks (Hz):', fmt); B = samples.build(env); voices.build(samples.add); os.makedirs(HERE + '/smp', exist_ok=True); tot = 0
for s in B.values():
    if isinstance(s, Slot): tot += len(s.data); print('%-9s empty place of %d bytes' % (s.name, len(s.data))); continue
    if not hasattr(s, 'tune'): s.tune = 1.
    tot += 0 if hasattr(s, 'slot') else len(s.data); x = s.y if s.loop is None else np.r_[s.y, np.tile(s.y[s.loop:], 1 + int(3 * s.sr / max(1, len(s.y) - s.loop)))][:int(4 * s.sr)]; sf.write(HERE + '/smp/%s.wav' % s.name, x * .8, int(s.sr * s.tune)); print('%-9s %6.0f Hz %5.2f s %6d bytes  snr %4.1f  loud %5.1f' % (s.name, s.sr, len(s.y) / s.sr / s.tune, len(s.data), s.snr, s.loud))
print(tot, 'bytes'); pickle.dump(B, open(HERE + '/bank.pkl', 'wb'))
