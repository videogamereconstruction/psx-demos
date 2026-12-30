// Sound of SEEK: everything comes out of the PlayStation's sound chip (24 voices, hardware reverb). Score, voices and timing: sound/score.py
#pragma once
#include <stdint.h>
#include "sndcues.h" // SND_FILM_TICKS, SND_CANDLE_AT[12]
void snd_init(const uint32_t *data);        // SOUND.DAT in main memory (4 byte aligned). Copies everything, the memory is free again afterwards. Takes about 1/5 s (measured 185 ms). Call once, before snd_tick runs
void snd_tick(void);                        // 60 times a second, from the vertical blank interrupt
void snd_film(int tick);                    // start or jump. Calling it again with nearly the right tick (within 12) at most nudges the clock, nothing restarts: safe at every cut
void snd_free(void);                        // the player walks about
void snd_count(const void *data, int tick);  // COUNT.DAT in main memory: brings the next spoken number into sound memory in time. Call it on every picture while the file is there
void snd_stop(void);                        // silence in 30 ms
void snd_fx(int id, int volume, int pan);   // volume 0..127 (127 = as mixed), pan -64..63. Any time, also while snd_tick interrupts
int snd_level(void);                        // music loudness now, 0..127
void snd_amb(int layer, int volume, int ticks); // outside the film: 0 wind, 1 house, 2 lamp; volume 0..127 in half dB steps, reached after so many ticks
extern volatile int32_t snd_pos;            // film tick now playing (-1: not in the film)
enum { FX_STEP_WOOD, FX_STEP_SNOW, FX_STEP_RUG, FX_RUN, // wood, snow and run take turns between their recordings by themselves
       FX_LATCH, FX_OPEN, FX_CLOSE, FX_LAMP, FX_BLOW, FX_TEXT, FX_MOVE, FX_CHOOSE, FX_GIGGLE, FX_FLOOR, FX_GLASS, FX_CANDLE, FX_RATTLE, FX_SLAM, FX_SUCK, FX_THUD, FX_COUNT };
