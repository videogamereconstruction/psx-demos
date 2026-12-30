// Plays the film's sound with the effects a picture would ask for (MODE 0), or every effect alone, the free walk, jumps and stops (MODE 1). dbg[] is watched from outside.
#include "snd.h"
#include <hwregs_c.h>
#include <psxapi.h>
#include <psxcd.h>
#include <psxetc.h>
#include <psxgpu.h>
#ifndef MODE
#define MODE 0
#endif
static uint32_t file[600 * 1024 / 4]; volatile int32_t dbg[8]; static volatile int ticks;
static void vblank(void) { int a = TIMER_VALUE(2) & 0xffff; snd_tick(); a = (TIMER_VALUE(2) - a) & 0xffff; dbg[0] = snd_pos; dbg[1] = a; if (a > dbg[2]) dbg[2] = a; dbg[3] = snd_level(); dbg[4] = ++ticks; }
#define S(s) ((int)((s) * 60))
typedef struct { short t, id, vol, pan; } Cue;
static const Cue C[] = { {S(34.8), FX_LATCH, 127, 0}, {S(35.4), FX_OPEN, 127, 0}, {S(38.5), FX_CLOSE, 110, 0}, {S(40.5), FX_LAMP, 80, 0}, {S(50), FX_FLOOR, 90, 20}, {S(63.4), FX_LATCH, 110, 0}, {S(63.9), FX_OPEN, 100, 0}, {S(65.4), FX_CLOSE, 90, 0}, {S(79.6), FX_GLASS, 110, 0},
    {S(100.3), FX_LATCH, 110, 0}, {S(100.8), FX_OPEN, 100, 0}, {S(102.3), FX_CLOSE, 80, 0}, {S(119), FX_FLOOR, 110, -20}, {S(159), FX_MOVE, 127, 0}, {S(161), FX_CHOOSE, 127, 0}, {S(161.2), FX_LAMP, 60, 0}, {S(162), FX_BLOW, 127, 0},
    {S(214.2), FX_OPEN, 60, 30}, {S(214.3), FX_CLOSE, 78, -50}, {S(218.4), FX_RATTLE, 120, 0}, {S(255.2), FX_LATCH, 100, 0}, {S(256), FX_OPEN, 110, 0}, {S(261.6), FX_LAMP, 70, 0}, {-1} };
static const struct { short a, b, step, id, vol; } W[] = { {S(24.5), S(36.1), 38, FX_STEP_SNOW, 110}, {S(40.1), S(53.5), 38, FX_STEP_WOOD, 120}, {S(52.4), S(62.6), 38, FX_STEP_WOOD, 110}, {S(66.5), S(83.6), 38, FX_STEP_WOOD, 110}, {S(84.4), S(97), 38, FX_STEP_WOOD, 110}, {S(103.6), S(120), 38, FX_STEP_WOOD, 110}, {S(139.5), S(140.6), 32, FX_STEP_WOOD, 100}, {S(146.6), S(151), 38, FX_STEP_RUG, 127}, {S(201.4), S(218.2), 19, FX_RUN, 115} };
static const struct { short t, n; } X[] = { {S(6),21},{S(12),21},{S(16.5),31},{S(23),25},{S(40),14},{S(43.5),39},{S(48),31},{S(56),26},{S(69),48},{S(104),9},{S(109.2),20},{S(117),28},{S(125.2),17},{S(133),32},{S(145),32},{S(151),29},{S(183),10},{S(201.8),22} };
int main(void)
{
    ResetGraph(0); CdInit(); CdlFILE f; if (!CdSearchFile(&f, "\\SOUND.DAT;1")) { dbg[7] = 0xBAD; for (;;); }
    CdControl(CdlSetloc, &f.pos, 0); CdRead((f.size + 2047) / 2048, file, CdlModeSpeed); CdReadSync(0, 0);
    TIMER_CTRL(2) = 0x200; TIMER_CTRL(1) = 0x100; int a = TIMER_VALUE(1); snd_init(file); dbg[5] = (TIMER_VALUE(1) - a) & 0xffff; /* in picture lines, 15734 a second */ for (int i = 0; i < 600 * 256; i++) file[i] = 0xdeadbeef; // the caller takes the memory back
    VSyncCallback(vblank); 
#if MODE == 0
    int last = -1; snd_film(0);
    for (;;) {
        int t = snd_pos; if (t == last) continue; for (int k = last + 1; k <= t; k++) {
            for (int i = 0; C[i].t >= 0; i++) if (C[i].t == k) snd_fx(C[i].id, C[i].vol, C[i].pan);
            for (int i = 0; i < sizeof(W) / sizeof(*W); i++) if (k >= W[i].a && k <= W[i].b && (k - W[i].a) % W[i].step == 0) snd_fx(W[i].id, W[i].vol, (k - (W[i].a + W[i].b) / 2) * 40 / (W[i].b - W[i].a));
            for (int i = 0; i < sizeof(X) / sizeof(*X); i++) if (k >= X[i].t && k < X[i].t + X[i].n * 3 && (k - X[i].t) % 3 == 0) snd_fx(FX_TEXT, 127, 0);
            for (int i = 0; i < 12; i++) if (SND_CANDLE_AT[i] == k) snd_fx(FX_CANDLE, 127, i * 8 - 44);
            if (k % 600 == 599) snd_film(k); }
        last = t;
    }
#else
    #define WAIT(s) { int e = ticks + S(s); while (ticks < e); }
    snd_free(); WAIT(1); snd_amb(0, 0, 10); snd_amb(1, 0, 10); snd_amb(2, 0, 10); snd_stop(); WAIT(1);
    snd_film(SND_FILM_TICKS); snd_amb(0, 0, 1); snd_amb(1, 0, 1); snd_amb(2, 0, 1); WAIT(1); for (int i = 0; i < FX_COUNT; i++) for (int k = 0; k < (i == FX_CANDLE ? 12 : 3); k++) { dbg[6] = i * 16 + k + 1; snd_fx(i, 127, 0); WAIT(i == FX_CANDLE ? .5 : 1.8); }
    snd_stop(); WAIT(2); snd_free(); WAIT(62); snd_stop(); WAIT(2); snd_film(S(170)); WAIT(6); snd_film(S(100)); WAIT(4); snd_film(S(222)); WAIT(10); dbg[6] = -1; for (;;) __asm__ volatile("");
#endif
}
