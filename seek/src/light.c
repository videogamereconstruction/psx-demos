// The moving lamp. A shot holds one picture of the room for every place the lamp can be, each path traced ahead of time. While the film runs this part
// finds the nearest two or three, has the movie chip (MDEC) unpack them, keeps them in picture memory, and adds them up by weight over the moonlit picture.
#include "seek.h"
#include <psxpress.h>
Shot *shot; MATRIX view; int lit[3], lit_w[3], lit_tri;
const int16_t SX[4] = {320, 640, 320, 640}, SY[4] = {0, 0, 256, 256};     // three lamp pictures and the moonlit one
static uint32_t codes[2 * FILM_CODES], *code = codes, pix[320 * 240 / 2];                             // run codes for the chip, and one unpacked picture waiting for its slot
static int have[3], job, job_step, ready, put = -1, guess, wanted; static VLC_Context vlc; static P4 *node; static Tri *tri;
#define AT(o) ((void *)((uint8_t *)shot + (o)))
static const uint32_t *packed(int pic) { return FILM(shot) ? movie_picture(pic - 1) : AT(((int32_t *)AT(shot->o_pic))[pic]); }        // in a film: 0 while it has not come from the disc yet

static void to_slot(int slot) { DrawSync(0); for (int i = 0; i < 20; i++) { RECT r = {SX[slot] + i * 16, SY[slot], 16, 240}; LoadImage2(&r, pix + i * 1920); while (!(GPU_GP1 & (1 << 26)) || (DMA_CHCR(2) & (1 << 24))) ; } DrawSync(0); }
static void unpack_start(void) { DecDCTin(code, DECDCT_MODE_16BPP_BIT15); DecDCTout(pix, 320 * 240 / 2); }
// The run codes of one picture in small slices, one per picture shown, so that no picture gets late. Four traps of the SDK's routine: every slice begins with a header word
// of its own (it lands on the last word of the slice before, which is put back), and the brightness step of the picture is lost between slices (it is handed over again).
// And if a picture ends shortly before a slice does, the rest of the slice is not written: old codes would stay there and throw the movie chip out of step. So it is filled first.
// In that case the next call would read the end mark again and write junk: two end-of-block codes in a row mean that the picture is complete
int light_slots = 3; int light_slice = 0x700; static int filled;
static int slice(int pic, int size) {       // 1: more to come
    const uint32_t *b = packed(pic); int r; uint32_t *to = code + filled, keep = *to; for (uint32_t *p = to, *e = to + size; p < e; p += 8) p[0] = p[1] = p[2] = p[3] = p[4] = p[5] = p[6] = p[7] = 0xfe00fe00;
    if (!filled) r = DecDCTvlcStart(&vlc, code, size, b); else { vlc.quant_scale = (b[1] & 63) << 10; r = DecDCTvlcContinue(&vlc, to, size); *to = keep; }
    if (r == 1 && to[size - 1] == 0xfe00fe00) { for (int i = filled + size, n = (b[0] & 0xffff) + 1; i < n; i++) code[i] = 0xfe00fe00; r = 0; }
    filled += size - 1; if (r != 1) code[0] = 0x38000000 | (b[0] & 0xffff), filled = 0; return r == 1;
}
static void unpack_now(int pic, int slot) { code = codes; DecDCTvlcStart(&vlc, code, 0, packed(pic)); unpack_start(); DecDCToutSync(0); to_slot(slot); }

// ---- the walk-behind map: 4 bits per dot, sent once per shot
static void send_map(void) {
    uint16_t *d = (uint16_t *)pix, *e = d; const uint16_t *s = AT(shot->o_map); for (;;) { int n = (int16_t)*s++; if (!n) break; if (n > 0) { uint16_t v = *s++; while (n--) *e++ = v; } else while (n++) *e++ = *s++; }
    RECT a = {MAP_X, 256, 64, 240}, b = {0, STRIP_Y, 240, 16}; DrawSync(0); LoadImage(&a, (uint32_t *)d); DrawSync(0); LoadImage(&b, (uint32_t *)(d + 64 * 240)); DrawSync(0);
}
static int shown, coded, cjob;
void light_init(void) { static int done; if (done) return; done = 1; DecDCTReset(0); DecDCTvlcCopyTableV2((VLC_TableV2 *)0x1f800000); }
void film_begin(Shot *s) {       // the same machine fed from the disc: no camera, no still picture, only one picture after the other
    light_init(); if (job_step == 2) DecDCToutSync(0);
    job_step = ready = filled = 0; put = shown = -1; shot = s; for (int i = 0; i < 3; i++) have[i] = lit[i] = -1, lit_w[i] = 0; lit_tri = 0; guess = -1; wanted = coded = 0;
}
void shot_begin(Shot *s) {
    light_init();
    if (job_step == 2) DecDCToutSync(0);
    job_step = ready = filled = 0; put = shown = -1; shot = s; node = AT(s->o_node); tri = AT(s->o_tri); for (int i = 0; i < 9; i++) ((int16_t *)view.m)[i] = s->rot[i]; for (int i = 0; i < 3; i++) view.t[i] = s->tr[i];
    gte_SetGeomScreen(s->focal); send_map(); unpack_now(0, 3); for (int i = 0; i < 3; i++) have[i] = lit[i] = -1, lit_w[i] = 0; lit_tri = 0; guess = -1; wanted = 0;
}
// ---- which pictures, how much of each
static void want(int n, const int *id, const int *w, int next) { for (int i = 0; i < 3; i++) lit[i] = i < n ? id[i] : -1, lit_w[i] = i < n ? w[i] : 0; guess = next; }
void light_off(void) { for (int i = 0; i < 3; i++) lit[i] = -1, lit_w[i] = 0; guess = -1; }
void light_step(int pos) {
    static int before; int n = shot->nn - 1, i = clamp(pos >> 8, 0, n), f = i == n ? 0 : pos & 255, id[2] = {i, i + 1}, w[2] = {256 - f, f}; int up = pos >= before; before = pos; want(i == n ? 1 : 2, id, w, up ? (i + 2 <= n ? i + 2 : -1) : i - 1);
}
void light_pair(int a, int b, int f, int next) { int id[2] = {a, b}, w[2] = {256 - f, f}; want(2, id, w, next); }
void light_cycle(int first, int n, int pos) { int i = pos >> 8, f = pos & 255, id[2] = {first + i % n, first + (i + 1) % n}, w[2] = {256 - f, f}; want(2, id, w, first + (i + 2) % n); }
void light_at(const V3 *p) {
    if (shot->kind == 0) {      // along a walk: the nearest point of the line through the positions
        static int seg; if (seg > shot->nn - 2) seg = 0; int best = 0x7fffffff, bi = 0, bf = 0;
        for (int i = 0; i < shot->nn - 1; i++) { P4 *a = node + i, *b = a + 1; int ux = b->x - a->x, uy = b->y - a->y, uz = b->z - a->z, l = ux * ux + uy * uy + uz * uz, vx = p->x - a->x, vy = p->y - a->y, vz = p->z - a->z, f = clamp((ux * vx + uy * vy + uz * vz) / ((l >> 8) + 1), 0, 256); vx -= ux * f >> 8; vy -= uy * f >> 8; vz -= uz * f >> 8; int d = vx * vx + vy * vy + vz * vz; if (d < best) best = d, bi = i, bf = f; }
        seg = bi; light_step(bi * 256 + bf); return;
    }
    int t = lit_tri, w[3]; long A;   // on the grid: step from triangle to triangle until the lamp is inside; the weights are its position in the triangle
    for (int k = 0; k < 40; k++) {
        P4 *a = node + tri[t].p[0], *b = node + tri[t].p[1], *c = node + tri[t].p[2]; A = (long)(b->x - a->x) * (c->z - a->z) - (long)(c->x - a->x) * (b->z - a->z);
        w[0] = ((long)(b->x - p->x) * (c->z - p->z) - (long)(c->x - p->x) * (b->z - p->z)) / (A / 256); w[1] = ((long)(c->x - p->x) * (a->z - p->z) - (long)(a->x - p->x) * (c->z - p->z)) / (A / 256); w[2] = 256 - w[0] - w[1];
        int m = w[0] < w[1] ? (w[0] < w[2] ? 0 : 2) : (w[1] < w[2] ? 1 : 2); if (w[m] >= -1 || tri[t].n[m] < 0) break; t = tri[t].n[m];
    }
    int s = 0, id[3], m = 0; for (int i = 0; i < 3; i++) { w[i] = w[i] < 0 ? 0 : w[i]; s += w[i]; id[i] = tri[t].p[i]; if (w[i] < w[m]) m = i; } for (int i = 0; i < 3; i++) w[i] = w[i] * 256 / s;
    int o = tri[t].n[m], g = -1; if (o >= 0) for (int i = 0; i < 3; i++) if (tri[o].p[i] != id[0] && tri[o].p[i] != id[1] && tri[o].p[i] != id[2]) g = tri[o].p[i]; lit_tri = t; want(3, id, w, g);
}
static int held(int id) { for (int i = 0; i < 3; i++) if (have[i] == id) return 1; return 0; }
int light_ready(void) { for (int i = 0; i < 3; i++) if (lit[i] >= 0 && lit_w[i] > 6 && !held(lit[i])) return 0; return 1; }
// Films have two hands and two halves of the code memory: while the chip paints one picture into memory, the processor already reads the code of the next. So each needs only one picture's time, twice as fast as it plays
static void film_next(void) { if (coded && !job_step && !ready) unpack_start(), job = cjob, job_step = 2, coded = 0; }
static void film_take(void) {   // is the chip done? Then this picture gets a place
    if (job_step == 2 && !DecDCToutSync(1)) { job_step = 0; ready = 1; }
    int i = lit[0]; if (i >= 0 && ready && put < 0) { if (job < i) ready = 0; else for (int k = 0; k < 3; k++) if (have[k] < i || have[k] > i + 2) { put = k; have[k] = job; break; } }
}
static void film_run(void) {
    film_take(); int i = lit[0]; if (i < 0) return;
    if (coded && cjob < i) coded = 0; if (!coded) for (int k = i; k < i + 4 && k < shot->nn; k++) { if (held(k) || ((job_step || ready) && job == k)) continue; if (!packed(k + 1)) break; int t = now(); filled = 0; code = code == codes ? codes + FILM_CODES : codes; while (slice(k + 1, FILM_CODES - 8)) ; coded = 1; cjob = k; dbg[5]++; t = (now() - t) & 0xffff; if (t > dbg[6]) dbg[6] = t; break; }
    film_next();
}
// called once per picture: keep the next picture coming. Unpacking runs beside everything else and takes two or three pictures
void light_run(void) {
    if (FILM(shot)) { film_run(); return; }
    if (job_step == 2 && !DecDCToutSync(1)) { job_step = 0; ready = 1; }
    int need = -1; for (int i = 0; i < 3; i++) if (lit[i] >= 0 && !held(lit[i]) && (need < 0 || lit_w[i] > lit_w[need])) need = i; need = need < 0 ? -1 : lit[need];
    if (ready && job == need && put < 0) for (int i = 0; i < light_slots; i++) if (have[i] < 0 || (have[i] != lit[0] && have[i] != lit[1] && have[i] != lit[2])) { put = i; have[i] = job; break; }
    if (ready && put < 0 && need >= 0 && job != need) ready = 0;        // guessed wrong
    if (job_step == 1) { int t = now(); if (!slice(job + 1, light_slice)) { unpack_start(); job_step = 2; } t = (now() - t) & 0xffff; if (t > dbg[6]) dbg[6] = t; return; }
    if (job_step || ready) return;
    int go = need >= 0 ? need : guess >= 0 && !held(guess) ? guess : -1; if (go < 0 || go >= shot->nn + (PANE(shot) ? 0 : shot->spare)) return; if (!packed(go + 1)) return;
    job = go; dbg[5]++; int t = now(); filled = 0; if (slice(go + 1, light_slice)) job_step = 1; else { unpack_start(); job_step = 2; } t = (now() - t) & 0xffff; if (t > dbg[6]) dbg[6] = t;
}
void light_upload(void) { if (shot && FILM(shot)) film_take(); if (put >= 0) { int t = now(); to_slot(put); put = -1; ready = 0; if (FILM(shot)) film_next(); dbg[7] = (now() - t) & 0xffff; } }
// ---- the mix
static void layer(int slot, int c, int semi) {
    c = clamp(c, 0, 255); c |= c << 8 | c << 16; for (int k = 0; k < 2; k++) { POLY_FT4 *q = (POLY_FT4 *)pp; int w = k ? 64 : 256, x = k * 256, u = k ? 64 : 255; setPolyFT4(q); setColor0(q, c); setcode(q, semi ? 0x2e : 0x2c); setXYWH(q, x, 0, w, 240); setUV4(q, 0, 0, u, 0, 0, 240, u, 240); setTPage(q, 2, 1, SX[slot] + x, SY[slot]); add(q); }
}
void light_lamp(int lamp) {      // the lamp's light: two or three pictures by weight. Shadows are painted black over this, then the moonlit picture is added
    int have_w = 0, first = 1; for (int i = 0; i < 3; i++) if (lit[i] >= 0) for (int k = 0; k < 3; k++) if (have[k] == lit[i]) have_w += lit_w[i];
    if (lamp > 0 && have_w > 0) for (int i = 0; i < 3; i++) if (lit[i] >= 0) for (int k = 0; k < 3; k++) if (have[k] == lit[i]) { int c = lamp * lit_w[i] / have_w; if (c > 1 || first) { if (first) shown = k; layer(k, c, !first), first = 0; } }
    if (first && lamp > 0 && shown >= 0) layer(shown, lamp, 0), first = 0;       // nothing we want is unpacked yet: rather the last picture than a black room
    if (first) tile(0, 0, 320, 240, 0, 0, 0, -1);
}
int light_layers(int lamp, int slot[3], int c[3]) {      // the same mix for something that wears a piece of the picture
    int n = 0, sum = 0; for (int i = 0; i < 3; i++) if (lit[i] >= 0) for (int k = 0; k < 3; k++) if (have[k] == lit[i]) slot[n] = k, c[n++] = lit_w[i], sum += lit_w[i]; for (int i = 0; i < n; i++) c[i] = sum ? lamp * c[i] / sum : 0; return n;
}
void light_moon(int moon) { if (moon > 0) layer(3, moon, 1); }
// ---- geometry of the shot
int depth_of(const V3 *p) { return (view.m[2][0] * p->x + view.m[2][1] * p->y + view.m[2][2] * p->z >> 12) + view.t[2]; }
int project(const V3 *p, int *x, int *y) { int z = depth_of(p); if (z < 32) return 0; int a = (view.m[0][0] * p->x + view.m[0][1] * p->y + view.m[0][2] * p->z >> 12) + view.t[0], b = (view.m[1][0] * p->x + view.m[1][1] * p->y + view.m[1][2] * p->z >> 12) + view.t[1]; *x = 160 + a * shot->focal / z; *y = 120 + b * shot->focal / z; return z; }
// ---- the depth test by palette. The map's 16 colors are set to "leave alone" or "black, and lock this dot" by comparing their depth with the walker's; adding black changes nothing but the lock
static uint16_t pal[2][4][16] __attribute__((aligned(4))); static int flip_;
static void draw_map(int clutk, int x0, int y0, int x1, int y1) {
    x0 = clamp(x0, 0, 319); x1 = clamp(x1, 0, 320); y0 = clamp(y0, 0, 239); y1 = clamp(y1, 0, 240); if (x1 <= x0 || y1 <= y0) return; tile(x0, y0, x1 - x0, y1 - y0, 0, 0, 0, 1);   // adding black without the lock bit opens every dot
    int c = CLUT16(clutk); if (x0 < 256) { int w = (x1 < 256 ? x1 : 256) - x0; quad(x0, y0, w, y1 - y0, x0, y0, getTPage(0, 1, MAP_X, 256), c, 0x808080, 1); }
    if (x1 > 256) { int a = x0 > 256 ? x0 : 256; for (int k = y0 >> 4; k <= (y1 - 1) >> 4; k++) { int wx = k * 16, u = (wx & 63) * 4 + a - 256, ya = k * 16 > y0 ? k * 16 : y0, yb = k * 16 + 16 < y1 ? k * 16 + 16 : y1; quad(a, ya, x1 - a, yb - ya, u, STRIP_Y + ya - k * 16, getTPage(0, 1, wx & ~63, 0), c, 0x808080, 1); } }
}
static void set_pal(int k, int depth) { uint16_t *p = pal[flip_][k]; for (int i = 0; i < 16; i++) p[i] = depth < 0 ? (i ? 0x8000 : 0) : shot->depth[i] < depth && i > 1 ? 0x8000 : 0; }
void behind(int k, int depth, int x0, int y0, int x1, int y1) { set_pal(k, depth); draw_map(k, x0, y0, x1, y1); }
void receivers_only(int x0, int y0, int x1, int y1) { set_pal(0, -1); draw_map(0, x0, y0, x1, y1); }
void light_palettes(void) { for (int k = 0; k < 3; k++) { RECT r = {704 + k * 16, 240, 16, 1}; LoadImage2(&r, (uint32_t *)pal[flip_][k]); while (DMA_CHCR(2) & (1 << 24)) ; } flip_ ^= 1; }
// ---- Paint outside the window. Two looks into one marble field, every dot, every step: the value found first bends the place of the second look, and both looks drift.
// So drops grow, touch, melt together and tear off, and nothing of it is a stored film. tools/pour.py does the same sums for the light in the room
typedef struct { int16_t x[4], y[4], w, h, step, u, v, shift; } Pane;       // corners in the picture, dots, their distance, first dot, clock
static uint32_t paint[96 * 96 / 4]; static const uint8_t *field; static const Pane *pane; static int panes, paint_s, paint_half, paint_new;
void paint_field(const void *pour) { field = pour; }
void paint_begin(void) { const int16_t *p = AT(shot->spare); panes = PANE(shot) ? p[0] : 0; pane = (const Pane *)(p + 2); paint_s = -1; paint_half = 0; }
static void paint_rows(const Pane *p, uint32_t *o, int s, int y, int end) {
    s = s + p->shift * 256 / 960 & 255; int h = s >> 1, st = p->step; o += y * p->w / 4;
    for (; y < end; y++) {
        int Y = p->v + y * st, X = p->u + h; const uint8_t *r = field + ((Y + s & 127) << 7); Y += h;
        for (int n = p->w / 4; n; n--) { uint32_t v = 0; for (int k = 0; k < 32; k += 8, X += st) { int a = r[X & 127], b = field[(Y + (a >> 2) & 127) << 7 | (X - 2 * h + (a >> 3) & 127)]; v |= (uint32_t)(b + (a >> 1) + s & 255) << k; } *o++ = v; }
    }
}
static void paint_part(int k) { if (panes == 2) paint_rows(pane + k, paint + (k ? pane->w * pane->h / 4 : 0), paint_s, 0, pane[k].h); else paint_rows(pane, paint, paint_s, k ? pane->h / 2 : 0, k ? pane->h : pane->h / 2); }
void paint_mix(int t) {     // sixteen new states a second, each in two halves, so that no picture has to wait for the paint
    int s = (t % 960) * 256 / 960; if (!panes) { paint_s = s; return; } if (paint_s < 0) { paint_s = s; paint_part(0); paint_part(1); paint_new = 1; return; }
    if (paint_half) { paint_part(1); paint_half = 0; paint_new = 1; } else if (s != paint_s) { paint_s = s; paint_part(0); paint_half = 1; }
}
void paint_upload(void) {
    if (!paint_new) return; paint_new = 0; uint32_t *o = paint; DrawSync(0); for (int k = 0, x = SX[2]; k < panes; o += pane[k].w * pane[k].h / 4, x += pane[k].w / 2, k++) { RECT r = {x, SY[2], pane[k].w / 2, pane[k].h}; LoadImage(&r, o); DrawSync(0); }
    RECT c = {SX[2] + 64, SY[2], 256, 1}; LoadImage(&c, (uint32_t *)(field + 128 * 128)); DrawSync(0);
}
void paint_draw(int level) {    // only where the map says: here one looks out
    uint16_t *c = pal[flip_][2]; for (int i = 0; i < 16; i++) c[i] = i == 1 ? 0 : 0x8000;
    for (int k = 0, u = 0; k < panes; u += pane[k].w, k++) {
        const Pane *p = pane + k; int x0 = 999, y0 = 999, x1 = -999, y1 = -999; for (int i = 0; i < 4; i++) { if (p->x[i] < x0) x0 = p->x[i]; if (p->x[i] > x1) x1 = p->x[i]; if (p->y[i] < y0) y0 = p->y[i]; if (p->y[i] > y1) y1 = p->y[i]; }
        x0 = clamp(x0, 0, 320); y0 = clamp(y0, 0, 240); x1 = clamp(x1, 0, 320); y1 = clamp(y1, 0, 240); draw_map(2, x0, y0, x1, y1); mask(0, 1); for (int i = 0; i < 2; i++) tile(x0, y0, x1 - x0, y1 - y0, 0, 0, 0, 0);     // the haze in front of the window down to a quarter, so that black paint is black
        POLY_FT4 *q = (POLY_FT4 *)pp; setPolyFT4(q); setColor0(q, level * 0x10101); setcode(q, 0x2e); setXY4(q, p->x[0], p->y[0], p->x[1], p->y[1], p->x[2], p->y[2], p->x[3], p->y[3]); setUV4(q, u, 0, u + p->w, 0, u, p->h, u + p->w, p->h); q->tpage = getTPage(1, 1, SX[2], SY[2]); q->clut = getClut(SX[2] + 64, SY[2]); add(q); mask(0, 0);
    }
}
int paint_light(int x, int y, int shift) {
    const uint16_t *c = (const uint16_t *)(field + 128 * 128); int s = paint_s + shift * 256 / 960 & 255, h = s >> 1, sum = 0;
    for (int k = 0; k < 16; k++) { int X = x + (k & 3) * 3, Y = y + (k >> 2) * 3, a = field[(Y + s & 127) << 7 | (X + h & 127)], b = field[(Y + h + (a >> 2) & 127) << 7 | (X - h + (a >> 3) & 127)]; sum += c[b + (a >> 1) + s & 255] & 31; } return sum >> 2;
}
// ---- The darkness that comes after her. A picture of 160 x 120 numbers says for every place of the room how far the dark has to come to swallow it (tools/dark.py). It is drawn once over everything,
// taking light away, and what runs through the room is only its palette. It lies beside the paint in the third lamp slot
enum { DARK_X = 448, DARK_V = 16 }; static uint16_t dark_pal[2][256] __attribute__((aligned(4))); static int dark_flip, dark_new;
void dark_load(const uint8_t *map) { RECT r = {DARK_X, 256 + DARK_V, 80, 120}; DrawSync(0); LoadImage(&r, (uint32_t *)map); DrawSync(0); }
void dark_draw(int front, int soft) {       // front: the number the dark has reached, times 16. soft: over how many numbers it grows black
    uint16_t *p = dark_pal[dark_flip]; for (int i = 0; i < 256; i++) { int k = clamp((front - i * 16) * 32 / soft, 0, 31); p[i] = k ? 0x8000 | k | k << 5 | k << 10 : 0; } dark_new = 1; if (front <= 0) return;
    POLY_FT4 *q = (POLY_FT4 *)pp; setPolyFT4(q); setColor0(q, 0x808080); setcode(q, 0x2e); setXYWH(q, 0, 0, 320, 240); setUV4(q, 0, DARK_V, 160, DARK_V, 0, DARK_V + 120, 160, DARK_V + 120); q->tpage = getTPage(1, 2, DARK_X, 256); q->clut = getClut(SX[2] + 64, SY[2] + 1); add(q);
}
void dark_upload(void) { if (!dark_new) return; dark_new = 0; RECT c = {SX[2] + 64, SY[2] + 1, 256, 1}; LoadImage2(&c, (uint32_t *)dark_pal[dark_flip]); while (DMA_CHCR(2) & (1 << 24)) ; dark_flip ^= 1; }
// ---- look inside (free walk, SELECT): 1 the four pictures being mixed, 2 the walk-behind map
void light_debug(int what) {
    if (what == 1) for (int i = 0; i < 4; i++) { int k = i, x = 6 + i * 78, on = i == 3; for (int j = 0; j < 3; j++) if (i < 3 && lit[j] == have[i] && lit_w[j] > 0) on = 1; tile(x - 1, 5, 76, 58, on ? 220 : 60, on ? 200 : 60, on ? 120 : 60, -1);
        for (int q = 0; q < 2; q++) { POLY_FT4 *p = (POLY_FT4 *)pp; setPolyFT4(p); setColor0(p, 0x808080); setXYWH(p, x + q * 59, 6, q ? 15 : 59, 56); int u = q ? 63 : 255; setUV4(p, 0, 0, u, 0, 0, 239, u, 239); setTPage(p, 2, 1, SX[k] + q * 256, SY[k]); add(p); } }
}
