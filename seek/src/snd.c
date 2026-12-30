// Sound driver. The score (sound/score.py) has already decided which voice plays what, so a tick only copies numbers into the chip.
// Voices 0..15 music and speech, 12..15 the candles' notes while the tree is lit, 16..19 effects, 20 21 wind left and right, 22 house, 23 lamp
#include "snd.h"
#include <hwregs_c.h>
#include <psxapi.h>
#include <psxspu.h>
#define REVERB_SIZE 0xade0
#define RREG(n) (*(volatile uint16_t *)(0x1f801dc0 + (n) * 2))
typedef struct { uint16_t addr, adsr1, adsr2; uint8_t flags, pad; } Inst; // flags: 1 reverb, 2 holds until let go, 4 music, 8 candle note
typedef struct { uint8_t id, delay, inst, vol; uint16_t pitch; uint8_t rnd, turn, turns, pad[3]; } Part;
typedef struct { uint16_t t; uint8_t op, inst; uint16_t pitch; uint8_t vol; int8_t pan; } Ev; // op: kind << 5 | voice
typedef struct { char id[4]; uint32_t bytes, score, pad; uint16_t ninst, nfx, nfilm, nfree, filmlen, freelen, pad2[2], off[6], pad3[2]; } Head;
typedef struct { uint16_t vtab[128]; uint8_t pan[128]; int8_t gust[2][256]; } Tab;
typedef struct { int32_t vol, dvol, pitch, dpitch; int16_t nvol, npitch; int8_t pan; uint8_t inst, on; } Voice; // vol: half dB steps << 16, pitch << 12
enum { NOTE, OFF, AMB, BEND, REV, STOP, GO, VOL };
static uint32_t score[SND_SCORE_BYTES / 4]; static const Head *H; static const Inst *in; static const Part *fx; static const Tab *T; static const uint16_t *ambinst;
static Voice v[24]; static uint16_t ks; static uint32_t kon, koff, revon, revnow;
static struct { const Ev *e; int n, i, len; } song; static volatile int lock, playing, slew; volatile int32_t snd_pos = -1; static int fade, master, clockt, late;
static struct { int32_t vol, d; int n; } amb[3], rev, wall; static uint8_t turns[FX_COUNT]; static int fxnext, cnext, level;
static volatile struct { uint8_t id, vol; int8_t pan; } q[16]; static volatile uint8_t qw, qr; static struct { const Part *p; uint8_t vol; int8_t pan; int wait; } hold[12];
static uint32_t held; static uint16_t heldp[24]; static uint8_t heldi[24], heldv[24]; static int8_t heldn[24]; // sounds to pick up after a jump
static const uint16_t HALL[32] = {0x01A5, 0x0139, 0x6000, 0x5000, 0x4C00, 0xB800, 0xBC00, 0xC000, 0x6000, 0x5C00, 0x15BA, 0x11BB, 0x14C2, 0x10BD, 0x11BC, 0x0DC1, 0x11C0, 0x0DC3, 0x0DC0, 0x09C1, 0x0BC4, 0x07C1, 0x0A00, 0x06CD, 0x09C2, 0x05C1, 0x05C0, 0x041A, 0x0274, 0x013A, 0x8000, 0x8000};

static int loud(int32_t x) { if (x <= 0) return 0; int i = x >> 16, f = x >> 8 & 255; return i >= 127 ? T->vtab[127] : T->vtab[i] + ((T->vtab[i + 1] - T->vtab[i]) * f >> 8); }
static void setvol(int n, int a, int pan) { SPU_CH_VOL_L(n) = a * T->pan[pan + 64] >> 8; SPU_CH_VOL_R(n) = a * T->pan[63 - pan] >> 8; }
static void start(int n, int i, int pitch, int a, int pan)
{
    const Inst *p = &in[i]; SPU_CH_ADDR(n) = p->addr; SPU_CH_ADSR1(n) = p->adsr1; SPU_CH_ADSR2(n) = p->adsr2; SPU_CH_FREQ(n) = pitch; setvol(n, a, pan);
    if (p->flags & 1) revon |= 1u << n; else revon &= ~(1u << n); kon |= 1u << n; koff &= ~(1u << n); v[n].inst = i; v[n].on = 1; v[n].pan = pan;
}
static void quiet(void) { for (int n = 0; n < 20; n++) { SPU_CH_ADSR2(n) = 0x4000 | 0x1fc0 | 0x20 | 5; v[n].on = 0; v[n].nvol = v[n].npitch = 0; } koff |= 0xfffff; kon &= 0xf00000; for (int i = 0; i < 12; i++) hold[i].p = 0; }
static void unmute(void) { fade = 0; master = 1; SPU_MASTER_VOL_L = SPU_MASTER_VOL_R = 0x3fff; }
static void shut(void) { if (master) { SPU_MASTER_VOL_L = SPU_MASTER_VOL_R = 0xa000 | 9 << 2 | 1; master = 0; fade = 4; } } // the chip itself slides the volume to zero in 30 ms
static void toward(int32_t *x, int32_t *d, int *n, int32_t to, int ticks) { *n = ticks < 1 ? 1 : ticks; *d = (to - *x) / *n; if (*n == 1) *x = to, *n = 0; }

static void event(const Ev *e)
{
    int n = e->op & 31; Voice *p = &v[n];
    switch (e->op >> 5) {
    case NOTE: p->vol = e->vol << 16; p->pitch = e->pitch << 12; p->nvol = p->npitch = 0; start(n, e->inst, e->pitch, T->vtab[e->vol], e->pan); break;
    case OFF: koff |= 1u << n; p->on = 0; p->npitch = p->nvol = 0; break;
    case AMB: toward(&amb[n].vol, &amb[n].d, &amb[n].n, e->vol << 16, e->pitch); break;
    case BEND: { int k = *(const uint16_t *)&e->vol; if (k < 1) k = 1; p->npitch = k; p->dpitch = ((e->pitch << 12) - p->pitch) / k; break; }
    case VOL: p->nvol = e->pitch ? e->pitch : 1; p->dvol = ((e->vol << 16) - p->vol) / p->nvol; break;
    case REV: toward(&rev.vol, &rev.d, &rev.n, e->vol << 16, e->pitch); if (e->pan) toward(&wall.vol, &wall.d, &wall.n, e->pan << 16, e->pitch); break;
    case STOP: shut(); break;
    case GO: unmute(); break;
    }
}
static int drift(const int8_t *g, int x) { int a = g[x >> 4 & 255], b = g[(x >> 4) + 1 & 255]; return a * 16 + (b - a) * (x & 15); } // slow table, 16 steps between entries, value * 16
static void effect(const Part *p, int vol, int pan)
{
    int n, a = T->vtab[p->vol] * vol / 127, pitch = p->pitch; clockt = clockt * 25173 + 13849; if (p->rnd) pitch += pitch * ((int)(clockt >> 8 & 255) - 128) / 128 * p->rnd / 100;
    if (in[p->inst].flags & 8) n = 12 + (cnext++ & 3);
    else { int best = 0x7fffffff; n = 16; for (int k = 0; k < 4; k++) { int c = 16 + ((fxnext + k) & 3), x = (kon >> c & 1) ? 0x40000 : SPU_CH_ADSR_VOL(c); if (x < best) best = x, n = c; } fxnext = n + 1; }
    v[n].nvol = v[n].npitch = 0; start(n, p->inst, pitch, a, pan);
}
static void sequence(void)
{
    if (snd_pos < 0 && playing == 1) return; int t = playing == 1 ? snd_pos : ks;
    while (song.i < song.n && song.e[song.i].t <= t) event(&song.e[song.i++]);
    if (playing == 1) { if (snd_pos < SND_FILM_TICKS) snd_pos = snd_pos + 1; } else if (++ks >= song.len) ks = 0, song.i = 0;
}
void snd_tick(void)
{
    if (!H || lock) return; static int age; age++; kon = koff = 0;
    if (late && !--late) { for (int n = 0; n < 16; n++) if (held >> n & 1) { v[n].vol = heldv[n] << 16; v[n].pitch = heldp[n] << 12; start(n, heldi[n], heldp[n], T->vtab[heldv[n]], heldn[n]); } held = 0; }
    if (playing && !late) { if (slew < 0) slew++; else { sequence(); if (slew > 0) { sequence(); slew--; } } }
    if (fade && !--fade) { quiet(); rev.vol = rev.n = 0; }
    // sounds that glide
    for (int n = 0; n < 16; n++) { Voice *p = &v[n]; if (p->npitch) { p->npitch--; p->pitch += p->dpitch; SPU_CH_FREQ(n) = p->pitch >> 12; } if (p->nvol) { p->nvol--; p->vol += p->dvol; setvol(n, loud(p->vol), p->pan); } }
    // effects asked for by the main program
    for (int i = 0; i < 12; i++) if (hold[i].p && !--hold[i].wait) { effect(hold[i].p, hold[i].vol, hold[i].pan); hold[i].p = 0; }
    while (qr != qw) {
        int id = q[qr].id, vol = q[qr].vol, pan = q[qr].pan; qr = (qr + 1) & 15; int turn = turns[id], of = 1; if (!master || fade) continue;
        for (int i = 0; i < H->nfx; i++) { const Part *p = &fx[i]; if (p->id != id) continue; of = p->turns; if (p->turn != turn) continue;
            if (!p->delay) effect(p, vol, pan); else for (int k = 0; k < 12; k++) if (!hold[k].p) { hold[k].p = p; hold[k].vol = vol; hold[k].pan = pan; hold[k].wait = p->delay; break; } }
        turns[id] = turn + 1 >= of ? (id == FX_CANDLE ? of : 0) : turn + 1;
    }
    // wind, house, lamp: endless loops, the wind wanders in pitch and strength
    for (int i = 0; i < 3; i++) if (amb[i].n) amb[i].n--, amb[i].vol += amb[i].d;
    { int g = drift(T->gust[0], age), h = drift(T->gust[0], age + 1440), f = T->gust[1][age & 255], b = ambinst[4];
      setvol(20, loud(amb[0].vol ? amb[0].vol + (g << 9) : 0), -44); SPU_CH_FREQ(20) = b + b * g / 6700; setvol(21, loud(amb[0].vol ? amb[0].vol + (h << 9) : 0), 44); SPU_CH_FREQ(21) = b * 9 / 10 + b * h / 6700;
      setvol(22, loud(amb[1].vol), 0); setvol(23, loud(amb[2].vol ? amb[2].vol + (f << 12) : 0), 10); SPU_CH_FREQ(23) = ambinst[6] + ambinst[6] * drift(T->gust[1], age * 4) / 14400; }
    if (rev.n) rev.n--, rev.vol += rev.d; { int r = rev.vol >> 8; r = r * r >> 15; SPU_REVERB_VOL_L = r; SPU_REVERB_VOL_R = r; } // depth 0..127, squared
    if (wall.n) { wall.n--; wall.vol += wall.d; RREG(7) = (wall.vol >> 8) * 32767 / 25600; }
    if (revon != revnow) { revnow = revon; SPU_REVERB_ON1 = revon; SPU_REVERB_ON2 = revon >> 16; }
    { int s = 0; for (int n = 0; n < 16; n++) if (v[n].inst < H->ninst && in[v[n].inst].flags & 4) s += (SPU_CH_ADSR_VOL(n) >> 4) * (SPU_CH_VOL_L(n) + SPU_CH_VOL_R(n) >> 4) >> 10; s = s * 11 >> 10; if (s > 127) s = 127; if (!master) s = 0; level += (s - level) * (s > level ? 3 : 1) / 4 + (s > level) - (s < level); if (level < 0) level = 0; }
    if (koff) { SPU_KEY_OFF1 = koff; SPU_KEY_OFF2 = koff >> 16; } if (kon) { SPU_KEY_ON1 = kon; SPU_KEY_ON2 = kon >> 16; }
}

static void upload(uint32_t to, const uint32_t *p, int bytes) { SpuSetTransferMode(SPU_TRANSFER_BY_DMA); SpuSetTransferStartAddr(to); SpuWrite(p, bytes); while (DMA_CHCR(4) & 0x01000000); SpuIsTransferCompleted(SPU_TRANSFER_WAIT); } // the SDK's own wait returns while the transfer still runs
void snd_init(const uint32_t *data)
{
    const Head *h = (const Head *)data; H = 0; if (h->score > sizeof score) return; SpuInit(); SPU_MASTER_VOL_L = SPU_MASTER_VOL_R = 0; SPU_KEY_OFF1 = 0xffff; SPU_KEY_OFF2 = 0xff; SPU_REVERB_ON1 = SPU_REVERB_ON2 = 0; SPU_FM_MODE1 = SPU_FM_MODE2 = 0; SPU_NOISE_MODE1 = SPU_NOISE_MODE2 = 0; SPU_REVERB_VOL_L = SPU_REVERB_VOL_R = 0;
    for (int i = 0; i < (int)h->score / 4; i++) score[i] = data[i]; const uint8_t *b = (const uint8_t *)score;
    upload(0x1000, data + ((h->score + 63) & ~63) / 4, h->bytes); static const uint32_t zero[256] = {0}; for (int a = 0x80000 - REVERB_SIZE & ~63; a < 0x80000; a += 1024) upload(a, zero, 0x80000 - a < 1024 ? 0x80000 - a : 1024);
    h = (const Head *)score; in = (const Inst *)(b + h->off[0]); fx = (const Part *)(b + h->off[1]); T = (const Tab *)(b + h->off[4]); ambinst = (const uint16_t *)(b + h->off[5]);
    SPU_REVERB_ADDR = (0x80000 - REVERB_SIZE) / 8; for (int i = 0; i < 32; i++) RREG(i) = HALL[i]; SPU_CTRL = 0xc080; wall.vol = -50 << 16;
    for (int n = 0; n < 24; n++) { v[n].inst = 255; v[n].on = 0; SPU_CH_VOL_L(n) = SPU_CH_VOL_R(n) = 0; }
    kon = 0; revon = revnow = 0; for (int i = 0; i < 4; i++) start(20 + i, ambinst[i < 2 ? 0 : i - 1], ambinst[4 + (i < 2 ? 0 : i - 1)], 0, 0); v[20].inst = v[21].inst = v[22].inst = v[23].inst = 255; SPU_REVERB_ON1 = 0; SPU_REVERB_ON2 = 0;
    SPU_KEY_ON1 = 0; SPU_KEY_ON2 = kon >> 16; playing = 0; snd_pos = -1; H = h; unmute();
}
// The count: twenty numbers, each said by the boy and by the other one. They would fill a quarter of the sound memory, so only two pairs are there: the one now spoken and the next
void snd_count(const void *data, int tick)
{
    typedef struct { char id[4]; uint32_t n, addr[2][2]; struct { int32_t t; uint32_t off[2], size[2]; } w[]; } Count; const Count *c = data; static int has[2] = {-1, -1}; int i = 0, n = c->n;
    while (i < n && c->w[i].t + 40 < tick) i++;
    for (int k = i; k < i + 2 && k < n; k++) if (has[k & 1] != k && (k < 2 || tick >= c->w[k - 2].t + 95)) { for (int v = 0; v < 2; v++) upload(c->addr[v][k & 1], (const uint32_t *)((const uint8_t *)data + c->w[k].off[v]), c->w[k].size[v]); has[k & 1] = k; return; }
}
static void begin(int kind, const Ev *e, int n, int len, int tick)
{
    lock = 1; song.e = e; song.n = n; song.len = len; held = 0; int i = 0; for (int k = 0; k < 3; k++) amb[k].n = 0; if (!master || fade) { for (int k = 0; k < 3; k++) amb[k].vol = 0; for (int n = 20; n < 24; n++) SPU_CH_VOL_L(n) = SPU_CH_VOL_R(n) = 0; } rev.n = wall.n = 0; wall.vol = -50 << 16; RREG(7) = HALL[7];
    int keep[3] = {0}, depth = 50, off = 0;
    for (; i < n && e[i].t < tick; i++) { int c = e[i].op & 31; uint32_t m = 1u << c; switch (e[i].op >> 5) {
        case NOTE: if (in[e[i].inst].flags & 2) { held |= m; heldi[c] = e[i].inst; heldp[c] = e[i].pitch; heldv[c] = e[i].vol; heldn[c] = e[i].pan; } else held &= ~m; break;
        case OFF: held &= ~m; break; case AMB: keep[c] = e[i].vol; break; case REV: depth = e[i].vol; break; case STOP: off = 1; held = 0; break; case GO: off = 0; break; } }
    for (int k = 0; k < 3; k++) toward(&amb[k].vol, &amb[k].d, &amb[k].n, keep[k] << 16, 20); toward(&rev.vol, &rev.d, &rev.n, depth << 16, 10); song.i = i; ks = kind == 2 ? tick : 0; snd_pos = kind == 1 ? tick : -1;
    for (int k = 0; k < FX_COUNT; k++) turns[k] = 0; cnext = 0; slew = 0; quiet(); fade = 0; if (!master && !off) { master = 1; SPU_MASTER_VOL_L = SPU_MASTER_VOL_R = 0x3fff; } if (off) shut(); late = 3; playing = kind; { uint32_t k = koff; SPU_KEY_OFF1 = k; SPU_KEY_OFF2 = k >> 16; } lock = 0;
}
void snd_film(int tick)
{
    if (!H) return; int d = tick - (snd_pos + slew); if (playing == 1 && d >= -12 && d <= 12) { if (d > 2 || d < -2) slew += d; return; }
    begin(1, (const Ev *)((uint8_t *)score + H->off[2]), H->nfilm, H->filmlen, tick < 0 ? 0 : tick);
}
void snd_free(void) { if (H && playing != 2) begin(2, (const Ev *)((uint8_t *)score + H->off[3]), H->nfree, H->freelen, 0); }
void snd_stop(void) { lock = 1; playing = 0; snd_pos = -1; late = 0; held = 0; shut(); lock = 0; }
void snd_fx(int id, int volume, int pan)
{
    if ((unsigned)id >= FX_COUNT) return; uint8_t n = (qw + 1) & 15; if (n == qr) return; q[qw].id = id; q[qw].vol = volume < 0 ? 0 : volume > 127 ? 127 : volume; q[qw].pan = pan < -64 ? -64 : pan > 63 ? 63 : pan; __asm__ volatile("" ::: "memory"); qw = n;
}
void snd_amb(int layer, int volume, int ticks) { if ((unsigned)layer < 3) { lock = 1; toward(&amb[layer].vol, &amb[layer].d, &amb[layer].n, volume << 16, ticks); lock = 0; } }
int snd_level(void) { return level; }
