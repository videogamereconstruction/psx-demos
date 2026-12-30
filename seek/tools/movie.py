#!/usr/bin/env python3
# bake/movies/NAME/f*.npy -> cd/NAME.MOV : pictures for the movie chip in a row, read from the disc while they play. movie.py NAME [bytes per picture]
# File: sector 0: 'MOVE', number of pictures, then for each picture where it starts (in sectors, 16 bit) and its length in words (16 bit); pictures begin on sector borders
import sys, os, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pack import curve, movie, ROOT
RING, CODES = 80, 0x2600 - 16      # the same numbers as in src/seek.h
GRADE = dict(NOTE=(7.0, 1.08, 0), SHADOW=(3.0, 1.08, 0), CLOSET=(7.5, 1.03, .42), DAYS=(7.0, 1.0, .12))      # gain, color, how much bright light is held back (so that scratches and ink stay visible in it)
def grade(a, gain, sat, hold): a = a.astype(np.float32); m = a.max(-1, keepdims=True) * gain; a = a / (1 + hold * m); return curve(a, gain, sat)
if __name__ == '__main__':
    n = sys.argv[1]; size = int(sys.argv[2]) if len(sys.argv) > 2 else 12288; name = n.split('_')[0]; d = f'{ROOT}/bake/movies/{n}'; F = sorted(f for f in os.listdir(d) if f.endswith('.npy')); P = [grade(np.load(f'{d}/{f}'), *GRADE[name]) for f in F]; out = []
    for i in range(0, len(P), 150): out += movie(P[i:i + 150], size, name)
    assert max(struct.unpack_from('<H', b)[0] for b in out) <= CODES, 'too much detail for the memory of the unpacker: give fewer bytes per picture'
    at = 1 + (8 + 4 * len(out) - 1) // 2048; head = struct.pack('<4sI', b'MOVE', len(out)); body = b''
    for b in out:
        k = (len(b) + 2047) // 2048; here = at + len(body) // 2048
        if here // RING != (here + k - 1) // RING: body += b'\0' * 2048 * (-here % RING)       # no picture lies across the end of the ring in memory
        head += struct.pack('<HH', at + len(body) // 2048, len(b) // 4); body += b + b'\0' * (-len(b) % 2048)
    assert len(head) <= 2048; head += b'\0' * (-len(head) % 2048); open(f'{ROOT}/cd/{name}.MOV', 'wb').write(head + body); s = [len(b) for b in out]; print(f'{name}: {len(out)} pictures, {min(s)}..{max(s)} bytes, file {len(head + body) / 1024:.0f} KB, {len(body) / 2048 / len(out):.2f} sectors a picture')
