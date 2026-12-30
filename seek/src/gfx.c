// the display (two pages, 320x240), the drawing list, files from the disc, letters
#include "seek.h"
#include <psxcd.h>
#include <psxapi.h>
#include <psxetc.h>
#include <psxpad.h>
#include "snd.h"
#define PKT 15000
static uint32_t pk[2][PKT], *tail, head[2]; static DISPENV disp[2]; static DRAWENV draw[2]; static int page, last; static uint8_t padbuf[2][34];
volatile int vbl; int pads, pressed; uint32_t *pp; volatile int32_t dbg[DEBUG_WORDS]; static struct { int16_t x, w, adv, off; } glyph[95];
static void on_vblank(void) { vbl++; snd_tick(); }
int now(void) { return TIMER_VALUE(1) & 0xffff; }
int rnd(void) { static uint32_t s = 12345; s = s * 1103515245 + 12345; return s >> 16 & 0x7fff; }
void add(void *p) { setaddr(tail, p); tail = p; pp = (uint32_t *)p + getlen(p) + 1; }
void add_ot(uint32_t *ot, int n) { setaddr(tail, ot + n - 1); tail = ot; }            // things sorted by depth; bucket 0 must stay empty
static void begin(void) { pp = pk[page]; head[page] = 0; tail = &head[page]; DR_STP *s = (DR_STP *)pp; setDrawStp(s, 0, 0); add(s); }
void mode(int abr) { DR_TPAGE *t = (DR_TPAGE *)pp; setDrawTPage(t, 0, 1, getTPage(0, abr, 0, 0)); add(t); }
void mask(int set, int check) { DR_STP *s = (DR_STP *)pp; setDrawStp(s, set, check); add(s); }
void tile(int x, int y, int w, int h, int r, int g, int b, int abr) { mode(abr < 0 ? 0 : abr); TILE *t = (TILE *)pp; setTile(t); setRGB0(t, r, g, b); setSemiTrans(t, abr >= 0); setXY0(t, x, y); setWH(t, w, h); add(t); }
void quad(int x, int y, int w, int h, int u, int v, int tpage, int clut, int rgb, int semi) {
    POLY_FT4 *q = (POLY_FT4 *)pp; setPolyFT4(q); setColor0(q, rgb); setcode(q, semi ? 0x2e : 0x2c); setXYWH(q, x, y, w, h); int u1 = u + w > 255 ? 255 : u + w, v1 = v + h > 255 ? 255 : v + h; setUV4(q, u, v, u1, v, u, v1, u1, v1); q->tpage = tpage; q->clut = clut; add(q);
}
void gfx_init(void) {
    ResetGraph(0); InitGeom(); gte_SetGeomOffset(160, 120); CdInit(); TIMER_CTRL(1) = 0x100; InitPAD(padbuf[0], 34, padbuf[1], 34); StartPAD(); ChangeClearPAD(0);
    for (int i = 0; i < 2; i++) { SetDefDispEnv(&disp[i], 0, i * SLOTY, 320, 240); SetDefDrawEnv(&draw[i], 0, (i ^ 1) * SLOTY, 320, 240); draw[i].dtd = 1; draw[i].isbg = 0; }
    RECT all = {0, 0, 1023, 511}; (void)all; FILL *f = (FILL *)pk[0]; setFill(f); setRGB0(f, 0, 0, 0); f->x0 = 0; f->y0 = 0; f->w = 1008; f->h = 511; termPrim(f); DrawOTag((uint32_t *)f); DrawSync(0);
    uint8_t *d = load("\\FONT.DAT;1", pk[1]); for (int i = 0; i < 95 * 4; i++) ((int16_t *)glyph)[i] = ((int16_t *)d)[i];
    RECT a = {FONT_X, STRIP_Y, 208, 16}, b = {0, TITLE_Y, 960, 16}, c = {704 + 3 * 16, 240, 16, 1}; LoadImage(&a, (uint32_t *)(d + 760)); LoadImage(&b, (uint32_t *)(d + 760 + 6656)); DrawSync(0);
    static uint16_t gray[16] __attribute__((aligned(4))); for (int i = 1; i < 16; i++) { int k = i * 31 / 15; gray[i] = 0x8000 | k | k << 5 | k << 10; } LoadImage(&c, (uint32_t *)gray); DrawSync(0);
    VSyncCallback(on_vblank); page = 0; begin(); SetDispMask(1);
}
// show the last picture once more: the one that is finished lies in the other half of the picture memory
void gfx_hold(void) {
    int y = page ? 256 : 0; for (int k = 0; k < 2; k++) { POLY_FT4 *q = (POLY_FT4 *)pp; int w = k ? 64 : 256, u = k ? 64 : 255; setPolyFT4(q); setColor0(q, 0x808080); setcode(q, 0x2d); setXYWH(q, k * 256, 0, w, 240); setUV4(q, 0, 0, u, 0, 0, 240, u, 240); setTPage(q, 2, 0, k * 256, y); add(q); }
}
// one picture is being drawn by the graphics chip while the program prepares the next: 30 pictures/s
void gfx_flip(void (*upload)(void)) {
    termPrim(tail); int cpu = now(); static int t0; dbg[1] = (cpu - t0) & 0xffff; if (pp - pk[page] > PKT - 200) dbg[15]++; dbg[14] = pp - pk[page];
    DrawSync(0); dbg[2] = (now() - t0) & 0xffff; if (vbl - last >= 2) { int v = vbl; while (vbl == v) ; dbg[3]++;
#ifdef PROF
        if (dbg[0] > 20) { extern int film_now(void); static int n; volatile int32_t *w = dbg + 24 + 4 * (n++ % 60); w[0] = film_now(); w[1] = dbg[1]; w[2] = dbg[2]; w[3] = dbg[14]; }      // when and why
#endif
    } else while (vbl - last < 2) ; last = vbl;      /* always swap between two screens: a late picture waits for the next one */ PutDispEnv(&disp[page]); t0 = now(); upload(); head[page] |= 0; DrawOTagEnv(&head[page], &draw[page]); dbg[0]++;
    page ^= 1; begin(); PADTYPE *p = (PADTYPE *)padbuf[0]; int b = p->stat ? 0 : ~p->btn & 0xffff; pressed = b & ~pads; pads = b;
}
// ---- disc
static CdlFILE cf; int file_size(const char *n) { return CdSearchFile(&cf, n) ? cf.size : 0; }
void load_start(const char *n, void *to) { for (int k = 0; k < 5; k++) if (CdSearchFile(&cf, n)) { CdControl(CdlSetloc, &cf.pos, 0); CdRead((cf.size + 2047) >> 11, to, CdlModeSpeed); return; } dbg[13] = 0xDEAD; }
int loading(void) { return CdReadSync(1, 0) > 0; }
void *load(const char *n, void *to) { load_start(n, to); CdReadSync(0, 0); return to; }
// ---- letters
int text_width(const char *s) { int w = 0; for (; *s; s++) w += glyph[*s - 32].adv; return w; }
int text(int x, int y, const char *s, int n, int c) {   // the first n letters, light added to the picture
    for (int i = 0; s[i] && i < n; i++) { int k = s[i] - 32; if (k > 0) { int gx = glyph[k].x + FONT_X * 4, pg = gx >> 8; quad(x + glyph[k].off, y, glyph[k].w, 15, gx & 255, STRIP_Y, getTPage(0, 1, pg << 6, 0), CLUT16(3), c | c << 8 | (c * 7 / 8) << 16, 1); } x += glyph[k].adv; } return x;
}
void title(int which, int x, int y, int c) { for (int b = 0; b < 4; b++) { int wx = which * 200 + b * 50, pg = wx >> 6, u = (wx & 63) * 4, w = u + 200 > 256 ? 256 - u : 200; quad(x, y + b * 16, w, 16, u, 240, getTPage(0, 1, pg << 6, 256), CLUT16(3), c * 0x10101, 1); if (w < 200) quad(x + w, y + b * 16, 200 - w, 16, 0, 240, getTPage(0, 1, (pg + 1) << 6, 256), CLUT16(3), c * 0x10101, 1); } }
