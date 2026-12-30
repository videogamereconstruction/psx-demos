#!/usr/bin/env python3
# fit.py FILE ... : plays through what film.c reads into its pool, in the order of the scenes, and checks that every file has its place. Reads the groups (stock()) and the pool size from film.c itself
import sys, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); s = open(ROOT + '/src/film.c').read(); up = lambda n: n + 2047 & ~2047
size = {os.path.basename(f).split('.')[0]: up(os.path.getsize(f)) for f in sys.argv[1:]}; size['RINGBUF'] = int(re.search(r'RING = (\d+)', open(ROOT + '/src/seek.h').read())[1]) * 2048
end = eval(re.search(r'pool\[([\d *]+)\]', s)[1]) - size.get('PROPS', 0); at = {}; bad = 0; body = s[s.index('static void stock(int s)'):]; body = body[:body.index('\n}\n')]
for scene, what, args in re.findall(r'case (\w+):[^\n]*?\b(NEED|OVER|AFTER)\(([^)]*)\)', body):
    a = [x.strip() for x in args.split(',')]
    if what == 'NEED': lo, hi, new = 0, end, a
    else: x, b, new = a[0], a[1], a[2:]; lo = 0 if x == 'FIRST' else at[x] + (size[x] if what == 'AFTER' else 0); hi = at[b]
    at = {k: v for k, v in at.items() if not lo <= v < hi}; n = sum(size[f] for f in new); p = lo
    for f in new: at[f] = p; p += size[f]
    print(f'{scene:8} {n / 1024:5.0f} of {(hi - lo) / 1024:4.0f} KB  {" ".join(new)}' + ('   DOES NOT FIT' if n > hi - lo else '')); bad |= n > hi - lo
sys.exit(bad)
