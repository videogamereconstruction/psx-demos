# check.py : loudness, peaks and every spoken line (heard by Whisper) in the last recorded take. Run from seek/ with ../tools/venv-sound/bin/python
import sys, numpy as np, re, os, pickle; sys.path.insert(0,'sound'); from lib import *; from scipy.signal import resample_poly, sosfilt
x=np.fromfile('out/v7/seek-v7_take.pcm','<i2').reshape(-1,2)/32768.; TS=60*len(x)/16491; x0=x[int(351*TS/60):]; T=lambda s:int(s*TS); TOP=24570/32768
import subprocess
r=subprocess.run(['ffmpeg','-hide_banner','-i','out/v7/seek-v7.mp4','-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; print(re.findall(r'I:\s+(\S+) LUFS',r)[-1],re.findall(r'Peak:\s+(\S+)',r)[-1])
rms=lambda a:20*np.log10(np.sqrt((a**2).mean())+1e-9)
print('peak %.1f dB under chip limit, at limit %d'%(-20*np.log10(np.abs(x0).max()/TOP),(np.abs(x0)>=TOP).sum()))
print(' '.join('%d:%.0f/%.0f'%(s,rms(x0[T(s):T(s+3)]),20*np.log10(np.abs(x0[T(s):T(s+3)]).max()+1e-9)) for s in range(0,267,3)))
song=pickle.load(open('sound/song.pkl','rb')); os.environ['HF_HUB_OFFLINE']='1'; import hear
seen=set()
for n in song['notes']:
    w=n['inst']
    if not w.startswith('say:') or w.startswith('say:deep'): continue
    t=n['t']/60; a=x0[max(0,T(t-.3)):T(t+(1.5 if 'near' in w and 'found' not in w and 'turn' not in w else 2.8))].mean(1); b=resample_poly(a,160,441).astype(np.float32); b=np.r_[np.zeros(4800,np.float32),b/np.abs(b).max()*.6,np.zeros(8000,np.float32)]; print('%6.1f %-12s %.0f dB  %s'%(t,w[4:],rms(a),hear.words(b)[0]))
