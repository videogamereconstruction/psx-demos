# Posed figures as triangle soups for rooms/movies.py: out/v7/bodies.npz. Uses the same clips as the console
import sys, os, numpy as np; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/cast'); os.chdir(R + '/cast'); from preview import Model
out = {}
for n, clips in (('vera', ['kneel_hold']), ('jonas', ['hold', 'tilt']), ('musicbox', ['play'])):
    m = Model(n); out[n + '_tri'] = m.T; out[n + '_uv'] = m.UV; out[n + '_bone'] = m.B
    for c in clips: out[f'{n}_{c}'] = np.stack([m.pose(m.frame(c, i))[0] for i in range(len(m.d['anims'][c]['frames']))]).astype(np.float32)
np.savez_compressed(R + '/out/v7/bodies.npz', **out); print({k: v.shape for k, v in out.items()}); v = out['jonas_hold'][0]; print(v.min(0), v.max(0), out['vera_kneel_hold'][0].min(0), out['vera_kneel_hold'][0].max(0), out['musicbox_play'][0].min(0), out['musicbox_play'][0].max(0))
