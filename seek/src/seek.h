// SEEK: what the parts of the program know about each other. World units: 512 per meter, x right, y down, z into the picture. Angles: 4096 = full turn. Fractions: 4096 = 1
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <psxgpu.h>
#include <psxgte.h>
#include <hwregs_c.h>
#include <inline_c.h>
// the SDK's versions of these change $t0 and $t1 without telling the compiler
#undef gte_SetRotMatrix
#undef gte_SetTransMatrix
#undef gte_SetLightMatrix
#undef gte_SetColorMatrix
#define GTE_MATRIX(p, a, b, c, d, e) __asm__ volatile("lw $8,0(%0); lw $9,4(%0); lw $10,8(%0); ctc2 $8,$" #a "; ctc2 $9,$" #b "; lw $8,12(%0); lhu $9,16(%0); ctc2 $10,$" #c "; ctc2 $8,$" #d "; ctc2 $9,$" #e ";" : : "r"(p) : "$8", "$9", "$10", "memory")
#define gte_SetRotMatrix(p) GTE_MATRIX(p, 0, 1, 2, 3, 4)
#define gte_SetLightMatrix(p) GTE_MATRIX(p, 8, 9, 10, 11, 12)
#define gte_SetColorMatrix(p) GTE_MATRIX(p, 16, 17, 18, 19, 20)
#define gte_SetTransMatrix(p) __asm__ volatile("lw $8,20(%0); lw $9,24(%0); lw $10,28(%0); ctc2 $8,$5; ctc2 $9,$6; ctc2 $10,$7;" : : "r"(p) : "$8", "$9", "$10", "memory")
#include "cast.h"
typedef struct { int x, y, z; } V3;
#define M(meters) ((int)((meters) * 512))
#define S(seconds) ((int)((seconds) * 60))              // film time counts 60ths of a second
static inline int clamp(int v, int a, int b) { return v < a ? a : v > b ? b : v; }
static inline int lerp(int a, int b, int t, int n) { return t <= 0 ? a : t >= n ? b : a + (b - a) * t / n; }

// ---- gfx.c: the display, the drawing list, disc files, text
extern volatile int vbl; extern int pads, pressed; extern uint32_t *pp;                         // pp: next free word of the drawing list
void gfx_init(void); void gfx_hold(void); void gfx_flip(void (*upload)(void)); int now(void);                          // now(): raster lines, 63.6 us each
void add(void *prim); void add_ot(uint32_t *ot, int n);                                           // append to the drawing list
void mode(int abr); void mask(int set, int check); void tile(int x, int y, int w, int h, int r, int g, int b, int abr);
void quad(int x, int y, int w, int h, int u, int v, int page, int clut, int rgb, int semi);
int file_size(const char *name); void *load(const char *name, void *to); void load_start(const char *name, void *to); int loading(void); // whole files from the disc
int text(int x, int y, const char *s, int n, int shade); int text_width(const char *s); void title(int which, int x, int y, int shade);
enum { SLOTY = 256, PEOPLE_X = 960, MAP_X = 960, STRIP_Y = 240, FONT_X = 240, CLUT_X = 448, TITLE_Y = 496 };
#define CLUT_PEOPLE getClut(CLUT_X, 240)
#define CLUT_PROPS getClut(CLUT_X, 241)
#define CLUT16(k) getClut(704 + (k) * 16, 240)      // 0 shadows, 1 2 people behind things, 3 letters, 4 debug

// ---- light.c: one shot = camera + pictures. Unpacks the pictures of the nearest lamp positions and mixes them
typedef struct {
    char id[4]; int16_t rot[9], kind; int32_t tr[3], eye[3], focal, nn, nt, nf, nr, nw, nb, o_node, o_tri, o_feet, o_recv, o_walk, o_blk, o_map, o_pic; int16_t depth[16]; int32_t lift, door; int32_t top[3], rug[2], spare;
} Shot;
#define PANE(s) ((s)->lift == -1)     // a room with live paint outside its windows: spare = where its panes are, door = where the marble field is (one file only). Else spare = pictures behind those of the lamp
#define FILM(s) ((s)->kind == 3)      // no room at all: pictures that come from the disc while they play (movie.c)
typedef struct { int16_t p[3], n[3]; } Tri; typedef struct { int16_t axis, k, b0, b1, d0, d1; } Recv; typedef struct { int16_t x, y, z, pad; } P4;
extern Shot *shot; extern MATRIX view; extern int lit[3], lit_w[3], lit_tri;                       // the lamp pictures in use and their weights (sum 256)
void shot_begin(Shot *s); void light_at(const V3 *lamp); void light_step(int pos); void light_pair(int a, int b, int f, int next); extern int light_slice; void light_cycle(int first, int count, int pos); void light_off(void); extern int light_slots; extern const int16_t SX[4], SY[4]; int light_layers(int lamp, int slot[3], int c[3]); // where the lamp is; or a position in the sequence (256 per picture)
void light_palettes(void); void light_run(void); void light_upload(void); void light_lamp(int lamp); void light_moon(int moon);  // brightness 0..160, 128 = as painted
int light_ready(void); void light_debug(int what); int depth_of(const V3 *p); int project(const V3 *p, int *x, int *y); // depth along the view, 0 = behind us
void behind(int clut_slot, int depth, int x0, int y0, int x1, int y1);                            // forbid drawing where the room is nearer than this
void receivers_only(int x0, int y0, int x1, int y1);
void paint_field(const void *pour); void paint_begin(void); void paint_mix(int t); void paint_upload(void); void paint_draw(int level); int paint_light(int x, int y, int shift); // the live paint outside the windows (light_slots must be 2: it lives in the third). paint_light: how bright it is at a place of a pane, 0..124

void dark_load(const uint8_t *map); void dark_draw(int front, int soft); void dark_upload(void);         // the darkness that swallows a room place by place

// ---- movie.c: shots rendered ahead of time, 15 pictures a second, read from the disc while they play
enum { RING = 80, FILM_CODES = 0x2600 };                                                                               // sectors of 2 KB in memory at once (tools/movie.py knows this number too)
void movie_open(const char *name, void *ring); int movie_busy(void); void movie_play(int t); void movie_close(void); const uint32_t *movie_picture(int k); extern int movie_late; // open some time before the first picture; t: ticks since the first one
void film_begin(Shot *s); void light_init(void);

// ---- cast.c: people, lamp, props
typedef struct Model Model; int bones_of(Model *m);
typedef struct { Model *m; V3 at; int yaw; int clip, clip0, t, t0, mix, mixn; int adj[2]; int16_t rot[24][3][3]; V3 pos[24]; } Actor;
typedef struct { int on, r, g, b; V3 at; int sun[3], sr, sg, sb, ar, ag, ab; } Light;                // lamp (color at half a meter), one far light, ambient
extern Model *models[8]; extern Light sun_only;
void cast_init(void *people); void props_init(void *props, int vram_x); void props_colors(void *props, int k); void act(Actor *a, int clip, int blend); void act_new(Actor *a, int clip); void bone_sink(Model *m, int bone, int by); void act_from(Actor *a, int clip, int blend); void act_tick(Actor *a, int ticks); int act_done(Actor *a); int act_frames(Actor *a);
void pose(Actor *a); void bone_point(Actor *a, int bone, const int16_t *p, V3 *out); void draw_actor(Actor *a, const Light *l, int fade); void draw_shadow(Actor *a, const V3 *lamp, int soft, int without, int full);
void draw_prop(Actor *a, const Light *l, int page_x); extern int dust_red;
void draw_blob(int x, int z, int radius, int dark, int phase); void draw_flame(const V3 *p, int bright); void draw_glow(int x, int y, int r, int cr, int cg, int cb);
void snow(int n, const V3 *lamp, int lamp_on, int kind);

// ---- film.c
void film_init(void); void film_frame(void);
int rnd(void);
#define DEBUG_WORDS 272
extern volatile int32_t dbg[DEBUG_WORDS];
