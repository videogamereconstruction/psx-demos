// Shots that were rendered ahead of time and play from the disc. The disc never stops reading while there is room: sectors go into a ring in memory, light.c unpacks from there
// and fades from one picture to the next, so that 15 pictures a second move like 30.
#include "seek.h"
#include <psxcd.h>
typedef struct { uint16_t at, words; } Entry; typedef struct { char id[4]; uint32_t n; Entry e[510]; } Table;
static Table table; static uint32_t *ring; static volatile int got, reading; static int have_from, total, first, open_, begun, shown; static Shot film; int movie_late;
// got: how many sectors of the file have come in. have_from: the first sector that is still needed
static void sector(CdlIntrResult irq, uint8_t *result) {
    if (!reading) return; if (irq != CdlDataReady) { if (irq == CdlDiskError) reading = 0; return; }
    if (got >= total || (got && got - have_from >= RING)) { reading = 0; CdControlF(CdlPause, 0); return; }
    CdGetSector(got ? ring + (got % RING) * 512 : (uint32_t *)&table, 512); got++;
}
static void go_on(void) { CdlLOC l; CdIntToPos(first + got, &l); uint8_t m = CdlModeSpeed; CdControl(CdlSetmode, &m, 0); CdControl(CdlSetloc, &l, 0); reading = 1; CdControl(CdlReadN, 0, 0); }
void movie_open(const char *name, void *to) {
    CdlFILE f; if (open_) movie_close(); if (!CdSearchFile(&f, name)) { dbg[13] = 0xF111; return; } first = CdPosToInt(&f.pos); total = (f.size + 2047) >> 11; ring = to; got = have_from = 0; table.n = 0; open_ = 1; begun = shown = 0;
    for (int i = 0; i < (int)sizeof film; i++) ((char *)&film)[i] = 0; film.kind = 3; film.focal = 300; CdReadyCallback(sector); go_on();
}
int movie_busy(void) { return open_; }
void movie_close(void) { if (!open_) return; reading = 0; CdReadyCallback(0); CdControlB(CdlPause, 0, 0); open_ = 0; }
const uint32_t *movie_picture(int k) {
    if (!open_ || got < 1 || k < 0 || k >= (int)table.n) return 0; Entry *e = &table.e[k]; int end = e->at + (e->words * 4 + 2047) / 2048; return e->at >= have_from && end <= got ? ring + (e->at % RING) * 512 : 0;
}
void movie_play(int t) {
    if (!open_ || got < 1) { gfx_hold(); return; }
    if (!begun) film.nn = table.n, film_begin(&film), begun = 1;
    int pos = clamp(t * 64, 0, (film.nn - 1) << 8), k = pos >> 8; if (table.e[k].at > have_from) have_from = table.e[k].at;       // everything before the picture being shown may be written over
    if (!reading && got < total && RING - (got - have_from) >= 30) go_on();
    light_step(pos); light_run(); if (!shown) { if (!light_ready()) { gfx_hold(); return; } shown = 1; }      /* the cut waits for the first picture */ if (!light_ready() && t > 4) movie_late++; light_lamp(128);
}
int movie_fill(void) { return got - have_from; }
