# What was said, when, how high: whisper words with times, pitch and brightness of each. hear.py FILE.wav...
import sys, glob, os, numpy as np, soundfile as sf, mlx_whisper; from scipy.signal import resample_poly, lfilter
W = glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--mlx-community--whisper-small-mlx/snapshots/*'))[0]
def load(f, sr=16000):
    a, r = sf.read(f, dtype='float32', always_2d=True); a = a.mean(1); g = np.gcd(sr, r); return resample_poly(a, sr // g, r // g).astype(np.float32)
def f0(a, sr=16000, lo=120, hi=600):
    out = []
    for i in range(0, len(a) - 800, 160):
        x = a[i:i + 800] * np.hanning(800); e = (x * x).mean()
        if e < 1e-5: out.append((0, 0)); continue
        c = np.fft.irfft(np.abs(np.fft.rfft(x, 2048)) ** 2)[:400]; c /= c[0]; w = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(800), 2048)) ** 2)[:400]; c = c / (w / w[0]); k = int(sr / hi); j = k + np.argmax(c[k:int(sr / lo)]); out.append((sr / j, c[j]))
    return np.array(out)
def words(a, prompt=None): r = mlx_whisper.transcribe(a, path_or_hf_repo=W, language='en', word_timestamps=True, initial_prompt=prompt, condition_on_previous_text=False, fp16=False); return r['text'].strip(), [(w['word'].strip(), w['start'], w['end'], w['probability']) for s in r['segments'] for w in s['words']]
if __name__ == '__main__':
    for f in sys.argv[1:]:
        a = load(f); p = f0(a); v = p[p[:, 1] > .6][:, 0]; t, w = words(a); print(f, '%.1f s' % (len(a) / 16000), 'pitch %d (%d..%d)' % (np.median(v), *np.percentile(v, (10, 90))) if len(v) else 'no voice', '|', t)
        if len(sys.argv) < 4:
            for x, s, e, q in w: g = p[int(s * 100):int(e * 100)]; g = g[g[:, 1] > .6][:, 0]; print('   %5.2f %5.2f %-14s %.2f  %s Hz' % (s, e, x, q, int(np.median(g)) if len(g) else '-'))
