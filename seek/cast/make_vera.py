import sys, json, numpy as np
from meshkit import *
import vera_mesh as VM, vera_anims as VA
def main():
    m = VM.build(); A = VA.build_all(); sh = None; ex = {}
    try:
        import shadows; sh = shadows.vera(); ex = dict(shadow_fine=shadows.vera_fine())
    except ImportError: pass
    export('out/vera.json', m, [(n, p, h) for n, p, h in VM.BONES], A, sh, dict(grip=dict(bone=VA.RIG.i['hand_R'], pos=[round(float(x), 5) for x in VA.GRIP]), **ex))
    print('vera', len(m.t), 'triangles', len(m.v), 'corners', len(VM.BONES), 'bones', {k: len(v['frames']) for k, v in A.items()})
if __name__ == '__main__': main()
