#!/usr/bin/env python3
# sheet.py OUT.png COLUMNS picture ... : contact sheet; peek.py-style memory read: sheet.py --ram PREFIX.ram ADDRESS COUNT
import sys, struct
if sys.argv[1] == '--ram':
    d = open(sys.argv[2], 'rb').read(); a = int(sys.argv[3], 16) & 0x1fffff; print(struct.unpack_from('<%di' % int(sys.argv[4]), d, a)); sys.exit()
from PIL import Image, ImageDraw
P = sys.argv[3:]; I = [Image.open(p).convert('RGB') for p in P]; c = int(sys.argv[2]); w, h = I[0].size; r = -(-len(I) // c); s = Image.new('RGB', (w * c, (h + 10) * r)); d = ImageDraw.Draw(s)
for i, (p, m) in enumerate(zip(P, I)): x, y = i % c * w, i // c * (h + 10); s.paste(m, (x, y + 10)); d.text((x + 2, y - 1), p.split('_')[-1].split('.')[0], fill=(255, 255, 0))
s.save(sys.argv[1])
