#!/usr/bin/env python3
# bake/<SHOT>/ -> cd/<SHOT>.CAM : one shot for the console. Camera, lamp positions, surfaces that take live shadows, walk-behind map, and every picture in the movie chip's format
# pack.py SHOT [bytes per picture]        everything
# pack.py SHOT=NAME moon                  only the moonlit picture (for scenes without a lamp)
# pack.py SHOT+OTHER [bytes]              the moonlit picture of OTHER instead, and OTHER's sequence behind the lamp pictures (W1+W1R)
import sys, os, json, struct, subprocess, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TOOLS = os.path.dirname(ROOT) + '/tools'; U = 512   # console units per meter
GL, GM, SAT = 8.0, 7.0, 1.1   # the grade, the same numbers as rooms/lib.py
W, H = 320, 240
def curve(a, gain, sat=SAT):
    a = np.maximum(a.astype(np.float32) * gain, 0); l = (a @ np.array([.2126, .7152, .0722], np.float32))[..., None]; a = np.maximum(l + (a - l) * sat, 0); a = a * (1 + a / 9) / (1 + a)
    return np.clip(np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055), 0, 1)
def encode(frames, size, tag):
    'n * (h, w, 3) bytes -> what the encoder writes, cut into pieces of the given size'
    assert size % 2048 == 0, 'psxavenc writes past its buffer unless the size is a multiple of 2048'
    t = f'{ROOT}/out/{tag}'; h, w = frames[0].shape[:2]
    if os.path.exists(t + '.sbs'): os.unlink(t + '.sbs')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', '15', '-i', '-', '-c:v', 'ffv1', '-pix_fmt', 'bgr0', t + '.avi'], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); assert p.wait() == 0
    r = subprocess.run(['docker', 'run', '--rm', '--init', '--platform', 'linux/amd64', '-v', f'{TOOLS}:/t', '-v', f'{ROOT}:/w', 'psx-dev', '/t/psxavenc/bin/psxavenc', '-q', '-t', 'sbs', '-v', 'v2', '-s', f'{w}x{h}', '-a', str(size), f'out/{tag}.avi', f'out/{tag}.sbs'], capture_output=True, text=True, timeout=300); assert r.returncode == 0, r.stderr
    d = open(t + '.sbs', 'rb').read(); os.unlink(t + '.avi'); os.unlink(t + '.sbs'); return [d[i:i + size] for i in range(0, len(d), size)]
def order(n, h, w, size, tag):
    'psxavenc picks pictures by time: it repeats some and loses others, also in the middle. So every picture is sent twice, and first n numbered gray ones, to read from the result where each one ended up. All n must come back'
    assert n <= 200; at = {}
    for k, b in enumerate(encode([np.full((h, w, 3), 20 + i, np.uint8) for i in range(n) for _ in (0, 1)], size, tag)):
        if not any(b): continue
        bits = ''.join(f'{v:016b}' for v in struct.unpack_from('<4H', b, 8)); y = int(bits[24:34], 2); at.setdefault(y - 1024 * (y > 511), k)       # brightness of the first block: after two color blocks of 10 + 2 bits
    v = sorted(at); assert len(v) == n, f'the encoder lost pictures: {n} sent, {len(v)} came back'; o = [at[q] for q in v]; assert o == sorted(o), o; return o
def movie(frames, size, tag):
    'list of (h, w, 3) 0..1 pictures -> list of compressed pictures'
    h, w = frames[0].shape[:2]; f8 = [(np.clip(f, 0, 1) * 255 + .5).astype(np.uint8) for f in frames]; n = len(f8); o = order(n, h, w, size, tag); d = encode([f for f in f8 for _ in (0, 1)], size, tag); out = []
    for i in range(n): b = d[o[i]].rstrip(b'\0'); b += b'\0' * (8 + -len(b) % 4); out.append(b)
    for i in range(1, n): assert out[i] != out[i - 1] or (f8[i] == f8[i - 1]).all(), f'picture {i} repeats'
    return out
def ps1(v): return (v[0], -v[2], v[1])          # Blender x right, y in, z up -> console x right, y down, z in
def runs(words):
    'word runs: n > 0: the next word n times; n < 0: -n words as they are; 0: end'
    out = []; i = 0; n = len(words); lit = []
    def flush():
        if lit: out.append(-len(lit)); out.extend(int(x) for x in lit); lit.clear()
    while i < n:
        j = i
        while j < n and words[j] == words[i] and j - i < 32767: j += 1
        if j - i >= 3: flush(); out += [j - i, int(words[i])]; i = j
        else:
            lit.append(words[i]); i += 1
            if len(lit) == 32767: flush()
    flush(); out.append(0); out += [0] * (len(out) & 1); return struct.pack(f'<{len(out)}H', *[x & 0xffff for x in out])
def receivers(shot):
    out = []
    for r in shot.get('receivers', []):
        o, u, v = (np.array(ps1(r[k]), float) for k in 'ouv'); n = np.cross(u, v); a = int(np.argmax(abs(n))); assert abs(n[a]) > .999 * np.linalg.norm(n), f'{r["name"]} is not straight'
        c = np.array([o, o + u, o + v, o + u + v]); b, d = (a + 1) % 3, (a + 2) % 3; out.append((a, o[a], c[:, b].min(), c[:, b].max(), c[:, d].min(), c[:, d].max()))
    return out
def layers(shot, d):
    'per picture dot a 4 bit number: 0 takes live shadows and never hides anyone, 1 never hides anyone, 2..15 depth steps. Returns the map and the depth of each step'
    c = shot['cam']; R = np.array([ps1(c['right']), [-x for x in ps1(c['up'])], [-x for x in ps1(c['back'])]]); e = np.array(ps1(c['eye'])); f = np.load(d + '/depth.npz'); z = f['z']
    x, y = np.meshgrid((np.arange(W) + .5 - W / 2) / c['focal'], (np.arange(H) + .5 - H / 2) / c['focal']); P = e + (np.stack([x, y, np.ones_like(x)], -1) * z[..., None]) @ R; rec = np.zeros((H, W), bool)
    for a, k, b0, b1, d0, d1 in receivers(shot): b, q = (a + 1) % 3, (a + 2) % 3; rec |= (abs(P[..., a] - k) < shot.get('uneven', .045)) & (P[..., b] > b0 - .03) & (P[..., b] < b1 + .03) & (P[..., q] > d0 - .03) & (P[..., q] < d1 + .03)
    pts = [ps1((*p[:2], 0)) for p in (shot.get('feet') or shot['nodes']) if p[2:3] != [-50]] or [ps1((*p, 0)) for p in shot.get('walk', [])] or [e + R[2] * 3]; dz = [(np.array(p) - e) @ R[2] for p in pts]; lo, hi = min(dz) - .4, max(dz) + .5
    if shot.get('depth_range'): lo, hi = shot['depth_range']
    if shot.get('outside'):      # step 1 only where one looks out of the window: live paint goes there. What is far away in the room gets step 15, too far to hide anyone
        m = np.where(z > 900, 1, np.where(z >= hi, 15, np.where(z <= lo, 2, 3 + np.clip((z - lo) / (hi - lo) * 12, 0, 11).astype(int)))); m[rec] = 0; return m.astype(np.uint16), [30000, 30000, int(lo * U)] + [int((lo + (hi - lo) * (k + .5) / 12) * U) for k in range(12)] + [30000]
    m = np.where(z >= hi, 1, np.where(z <= lo, 2, 3 + np.clip((z - lo) / (hi - lo) * 13, 0, 12).astype(int))); m[rec] = 0; t = [30000, 30000, int(lo * U)] + [int((lo + (hi - lo) * (k + .5) / 13) * U) for k in range(13)]
    return m.astype(np.uint16), t
def header(shot):
    c = shot['cam']; R = [ps1(c['right']), [-x for x in ps1(c['up'])], [-x for x in ps1(c['back'])]]; e = ps1(c['eye']); T = [-sum(r[k] * e[k] for k in range(3)) * U for r in R]
    return [round(v * 4096) for r in R for v in r], [round(t) for t in T], round(c['focal']), [round(v * U) for v in e]
if __name__ == '__main__':
    name, _, new = sys.argv[1].partition('='); name, _, other = name.partition('+'); new = new or name; moon = sys.argv[2:] == ['moon']; size = 8192 if moon or len(sys.argv) < 3 else int(sys.argv[2])
    d = f'{ROOT}/bake/{name}'; shot = json.load(open(d + '/shot.json')); N = [] if moon else shot['nodes']; tris = [] if moon else shot.get('tris', []); rot, tr, foc, eye = header(shot); i16 = lambda v: round(v * U)
    if moon: shot['nodes'] = []
    pics = [curve(np.load(d + '/moon.npy'), GM)] + [curve(np.load(f'{d}/n{i:03d}.npy'), GL) for i in range(len(N))]; more = 0
    if other: e = f'{ROOT}/bake/{other}'; more = len(json.load(open(e + '/shot.json'))['nodes']); pics = [curve(np.load(e + '/moon.npy'), GM)] + pics[1:] + [curve(np.load(f'{e}/n{i:03d}.npy'), GL) for i in range(more)]
    bs = movie(pics, size, new)
    edge = {}
    for t, q in enumerate(tris):
        for k in range(3): edge.setdefault(frozenset((q[(k + 1) % 3], q[(k + 2) % 3])), []).append((t, k))
    nbr = [[next((t2 for t2, _ in edge[frozenset((q[(k + 1) % 3], q[(k + 2) % 3]))] if t2 != t), -1) for k in range(3)] for t, q in enumerate(tris)]
    rec = receivers(shot); m, dep = layers(shot, d); w = lambda a: (a[:, 0::4] | a[:, 1::4] << 4 | a[:, 2::4] << 8 | a[:, 3::4] << 12)
    big, side = w(m[:, :256]), w(m[:, 256:]); strip = side.reshape(15, 16, 16).transpose(1, 0, 2).reshape(16, 240); mp = runs(list(big.ravel()) + list(strip.ravel()))
    feet = [ps1((*p[:2], 0)) for p in shot.get('feet', [])]; walk = shot.get('walk', []); blk = shot.get('blockers', [])
    blobs = [b''.join(struct.pack('<4h', *map(i16, ps1(p)), 0) for p in N) if shot.get('kind') != 'steps' else b'\0' * 8 * len(N), b''.join(struct.pack('<3h3h', *t, *n) for t, n in zip(tris, nbr)), b''.join(struct.pack('<4h', *map(i16, p), 0) for p in feet),
             b''.join(struct.pack('<6h', a, *map(i16, q)) for a, *q in rec), b''.join(struct.pack('<2h', i16(x), i16(y)) for x, y in walk), b''.join(struct.pack('<4h', *map(i16, b)) for b in blk), mp]
    head = 4 + 18 + 2 + 12 + 12 + 4 + 6 * 4 + 7 * 4 + 4 + 32 + 32; off = []; pos = head
    for b in blobs: b += b'\0' * (-len(b) % 4); off.append(pos); pos += len(b)
    blobs = [b + b'\0' * (-len(b) % 4) for b in blobs]; table = pos; pos += 4 * len(bs); po = []
    for b in bs: po.append(pos); pos += len(b)
    kind = {'chain': 0, 'grid': 1, 'steps': 2}[shot['kind']]; extra = [shot.get('lift_from', 0), shot.get('door_open', 0), *map(i16, ps1(shot.get('table_top', (0, 0, 0)))), *(i16(v) for v in shot.get('rug', (0, 0))), more]; tail = b''
    if shot.get('panes'):       # windows with live paint: the four corners in the picture, how many dots of paint, how far apart, where the visible part begins, how much later its clock is. The marble field is in one file only
        P = []; used = 0; Q = 37.5; R = np.array(rot).reshape(3, 3) / 4096
        for k, p in enumerate(shot['panes']):
            a0, a1, b0, b1 = p['live']; st = p['stride']; pw = round((a1 - a0) * Q / st / 8) * 8; ph = round((b1 - b0) * Q / st / 8) * 8;      # by eights: the SDK sends pictures in blocks of 64 bytes, and what is left over would reach the graphics chip as commands
            o, u = np.array(p['o']), np.array(p['u']); used += pw * ph; assert used <= 96 * 96 and pw <= (128 if len(shot['panes']) == 1 else 64), (pw, ph)
            v = [R @ (np.array(ps1(o + u * (a0 + a * pw * st / Q) - np.array([0, 0, b0 + b * ph * st / Q]))) - np.array(eye) / U) for b in (0, 1) for a in (0, 1)]; xy = [round(W / 2 + q[0] * foc / q[2]) for q in v] + [round(H / 2 + q[1] * foc / q[2]) for q in v]; print('pane', xy, pw, ph); P.append(struct.pack('<14h', *xy, pw, ph, st, round(a0 * Q), round(b0 * Q), p.get('shift', 0)))
        tail = struct.pack('<2h', len(P), 0) + b''.join(P); extra[0] = -1; extra[-1] = pos; extra[1] = pos + len(tail) if shot.get('field') else 0; tail += open(ROOT + '/cd/POUR.DAT', 'rb').read() if shot.get('field') else b''
    h = struct.pack('<4s9hh3i3ii6i7ii16h8i', b'SEEK', *rot, kind, *tr, *eye, foc, len(N), len(tris), len(feet), len(rec), len(walk), len(blk), *off, table, *dep, *extra); assert len(h) == head, (len(h), head)
    open(f'{ROOT}/cd/{new}.CAM', 'wb').write(h + b''.join(blobs) + struct.pack(f'<{len(po)}i', *po) + b''.join(bs) + tail); s = [len(b) for b in bs]
    print(f'{new}: {len(N)} lamp positions, {len(tris)} triangles, {len(rec)} shadow surfaces, map {len(mp)} bytes, pictures {min(s)}..{max(s)}, file {pos / 1024:.0f} KB')
