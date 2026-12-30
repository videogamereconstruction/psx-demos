from meshkit import *
import jonas_mesh as JM, jonas_anims as JA
def main():
    m = JM.build(); A = JA.build_all(); sh = None; ex = {}
    try:
        import shadows; sh = shadows.jonas(); ex = dict(shadow_fine=shadows.jonas_fine())
    except ImportError: pass
    export('out/jonas.json', m, [(n, p, h) for n, p, h in JM.BONES], A, sh, ex); print('jonas', len(m.t), 'triangles', len(m.v), 'corners', len(JM.BONES), 'bones', {k: len(v['frames']) for k, v in A.items()})
if __name__ == '__main__': main()
