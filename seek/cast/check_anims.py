"""numbers: sliding feet, stretched limbs, flame position, feet under the floor"""
import sys, numpy as np, preview as pv
def check(name):
    m = pv.Model(name); ids = {b['name']: i for i, b in enumerate(m.d['bones'])}; V0 = m.V
    sole = {S: [i for i in range(len(V0)) if m.B[i] == ids['foot_' + S] and V0[i, 2] < .03] for S in 'RL'}
    L = pv.Model('lamp') if name == 'vera' else None
    for a, d in m.d['anims'].items():
        n = len(d['frames']); v = d.get('speed', 0); slides = []; low = 9; fl = []; prev = None; st = 0
        for i in list(range(n)) + ([0] if d['loop'] else []):
            fr = d['frames'][i]; V, N, S, mats = m.pose(fr); low = min(low, V[:, 2].min())
            cur = {s: V[sole[s]] for s in 'RL'}
            if prev is not None:
                for s in 'RL':
                    both = (cur[s][:, 2] < .006) & (prev[s][:, 2] < .006)
                    if both.any(): slides.append(np.linalg.norm((cur[s] - prev[s])[both][:, :2] + (0, v / 15), axis=1).min())
            prev = cur
            if L is not None: fl.append(pv.lamp_world(m, mats, L) + L.d['flame'])
        msg = f'{a:12s} {n:3d} frames  worst slide {max(slides) * 1000 if slides else 0:5.1f} mm/frame  lowest {low * 1000:6.1f} mm'
        if L is not None and a in ('idle', 'walk', 'walk_hold', 'blow'): f = np.array(fl); msg += f'  flame x {f[:,0].min():.3f}..{f[:,0].max():.3f} y {f[:,1].min():.3f}..{f[:,1].max():.3f} z {f[:,2].min():.3f}..{f[:,2].max():.3f}'
        print(msg)
if __name__ == '__main__': [check(x) for x in sys.argv[1:] or ('vera', 'jonas')]
