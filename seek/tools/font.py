#!/usr/bin/env python3
# lettering: IM Fell English (SIL Open Font License, art/OFL.txt) -> cd/FONT.DAT : 95 letters 16 dots high and the two title words in 16 shades
import os, struct, numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = ImageFont.truetype(ROOT + '/art/IMFell.ttf', 15); big = ImageFont.truetype(ROOT + '/art/IMFell.ttf', 66); BASE = 12; OFF = 240 * 4
def pack(a): a = (np.clip(a, 0, 255).astype(np.uint16) * 15 + 127) // 255; return (a[:, 0::4] | a[:, 1::4] << 4 | a[:, 2::4] << 8 | a[:, 3::4] << 12).astype('<u2')
s = Image.new('L', (832, 16)); d = ImageDraw.Draw(s); x = 0; tab = b''
USE = set(" !',-./0123456789:?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
for c in map(chr, range(32, 127)):
    if c not in USE: tab += struct.pack('<4h', 0, 0, 0, 0); continue
    b = F.getbbox(c, anchor='ls'); w = max(1, b[2] - min(b[0], 0)) + 1; adv = round(F.getlength(c)) + (c == ' '); page = (OFF + x) // 256      # a letter must not cross a texture page; the strip starts at dot 960 of picture memory
    if (OFF + x + w - 1) // 256 != page: x = (page + 1) * 256 - OFF
    assert x + w <= 832, 'letters do not fit'
    if c != ' ': d.text((x - min(b[0], 0), BASE), c, font=F, fill=255, anchor='ls')
    if c == 'J': q = s.load(); stem = max(range(x, x + w), key=lambda i: sum(q[i, j] for j in range(3, 11))); [q.__setitem__((i, j), 0) for i in range(x, stem - 1) for j in range(11, 16)]     # its tail reaches below the strip: without this a loose dot is left
    tab += struct.pack('<4h', x, w, max(adv, 1), min(b[0], 0)); x += w
print('letters use', x, 'of 832 dots'); a = np.array(s).astype(float) ** .8 * 255 ** .2; strip = pack(a)
T = np.zeros((16, 960), np.uint16); tw = []
for k, word in enumerate(('SEEK', 'HIDE')):
    i = Image.new('L', (200, 64)); q = ImageDraw.Draw(i); gap = 7; w = [q.textlength(c, font=big) for c in word]; x = (200 - sum(w) - gap * 3) / 2
    for c, cw in zip(word, w): q.text((x, 55), c, font=big, fill=255, anchor='ls'); x += cw + gap
    p = pack(np.array(i).astype(float)); [T.__setitem__((slice(0, 16), slice(k * 200 + b * 50, k * 200 + b * 50 + 50)), p[b * 16:b * 16 + 16]) for b in range(4)]
open(ROOT + '/cd/FONT.DAT', 'wb').write(tab + strip.tobytes() + T.astype('<u2').tobytes()); s.save(ROOT + '/out/font.png')
