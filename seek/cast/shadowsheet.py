import preview as pv, sys
from PIL import Image
for n, t in (('vera', 1.66), ('jonas', 1.12)):
    a = sys.argv[1 + 2 * (n == 'jonas')] if len(sys.argv) > 4 else ('walk' if n == 'vera' else 'still'); f = int(sys.argv[2 + 2 * (n == 'jonas')]) if len(sys.argv) > 4 else 3; ims = []
    for m in ('shadow', 'fine', 'full'): pv.shadow(n, a, f, t, out='_a.png', size=270, mesh=m); im = Image.open('work/_a.png'); ims += [im.crop((k * 272, r * 272, k * 272 + 270, r * 272 + 270)) for r in (0, 1) for k in range(4) if not (r == 1 and k == 0)]
    pv.sheet(ims, 7).save(f'work/shadow_{n}.png')
