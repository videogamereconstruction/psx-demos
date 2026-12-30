// The film: who walks where, what is said, when the light goes. Times are film seconds (see DESIGN.md); the sound follows the same clock by itself.
#include "seek.h"
#include <psxpad.h>
#include "snd.h"
#ifndef M_MUSICBOX
enum { M_MUSICBOX, M_DOOR1, M_DOOR2 };
#endif
#define LIFT 17         // the picture of the blowing clip where she begins to raise the lamp; her breath is on 32
#define BREATH ((32 - LIFT) * 4)
#ifndef START_AT
#define START_AT 0
#endif
int moon_level = 118; static int lamp_level, strength = 128; static uint8_t pool[1168 * 1024] __attribute__((aligned(4)));
static int T, film0, scene, new_scene, free_walk, dt, frame_t; static Actor vera, jonas, lamp, prop; static V3 flame; static Light li;

// ---- files: loaded one after the other while nothing needs the movie chip
enum { EXT, H1, H2, H3, GOLD, D1, C1, N1, N2, W1, H1R, H4R, C1R, N1R, COUNT, DARK, POUR, RINGBUF, PROPS, FILES, FIRST = -1 };        // RINGBUF is no file: room for the films that play from the disc
static const char *const NAME[FILES] = {"\\EXT.CAM;1", "\\H1.CAM;1", "\\H2.CAM;1", "\\H3.CAM;1", "\\GOLD.CAM;1", "\\D1.CAM;1", "\\C1.CAM;1", "\\N1.CAM;1", "\\N2.CAM;1", "\\W1.CAM;1", "\\H1R.CAM;1", "\\H4R.CAM;1", "\\C1R.CAM;1", "\\N1R.CAM;1", "\\COUNT.DAT;1", "\\DARK.DAT;1", "\\POUR.DAT;1", 0, "\\PROPS.DAT;1"};
static uint8_t *at[FILES]; static int q[8], qn, qi, top; static int sizes[FILES];
static int room_for, room_end;         // the props stay in memory for good, at the end of the pool; rooms come and go in front of them
static int room_of(int f) { return (sizes[f] + 2047) & ~2047; }
static void load_pump(void) {
    while (qn && !loading()) {
        if (++qi >= qn) { qn = 0; return; } int f = q[qi], n = room_of(f); if (top + n > room_end) { dbg[13] = 0xF00 + f; at[f] = 0; continue; }    // never past the end (tools/fit.py checks this when building)
        at[f] = pool + top; top += n; if (NAME[f]) { load_start(NAME[f], at[f]); return; }
    }
}
static void load_all(void) { while (qn) load_pump(); }
static void have_now(int f) { while (qn && (!at[f] || q[qi] == f)) load_pump(); }      // this one must be here; the others may go on loading
static void fill_room(int from, int to, int n, const int *f) { load_all(); for (int i = 0; i < PROPS; i++) if (at[i] && at[i] - pool >= from && at[i] - pool < to) at[i] = 0; top = from; room_end = to; for (int i = 0; i < n; i++) q[i] = f[i]; qn = n; qi = -1; load_pump(); }
#define LIST(...) static const int l[] = {__VA_ARGS__}; if (!at[l[0]])
#define COUNTED sizeof l / sizeof *l, l
#define NEED(...) do { static const int l[] = {__VA_ARGS__}; fill_room(0, room_for, COUNTED); } while (0)                                              // everything else goes
#define OVER(A, B, ...) do { LIST(__VA_ARGS__) fill_room((A) < 0 ? 0 : at[(A) < 0 ? 0 : (A)] - pool, at[B] - pool, COUNTED); } while (0)             // from where A lies up to B: what lies there has been played
#define AFTER(A, B, ...) do { LIST(__VA_ARGS__) fill_room(at[A] - pool + room_of(A), at[B] - pool, COUNTED); } while (0)                             // from behind A up to B
static void film_open(const char *name) { load_all(); movie_open(name, at[RINGBUF]); }
static void props_stay(void) { room_for = sizeof pool - ((sizes[PROPS] + 2047) & ~2047); if (sizes[PROPS]) load(NAME[PROPS], at[PROPS] = pool + room_for); }
// ---- walking along the line the room gives
static P4 *feet; static int nfeet, length; static int root(int v) { return SquareRoot0(v); }
static void line(void) { feet = (P4 *)((uint8_t *)shot + shot->o_feet); nfeet = shot->nf; length = 0; for (int i = 0; i + 1 < nfeet; i++) { int x = feet[i + 1].x - feet[i].x, z = feet[i + 1].z - feet[i].z; length += root(x * x + z * z); } }
static void on_line(int s, int *x, int *z) { if (s < 0) { int dx = feet[1].x - feet[0].x, dz = feet[1].z - feet[0].z, d = root(dx * dx + dz * dz) + 1; *x = feet[0].x + dx * s / d; *z = feet[0].z + dz * s / d; return; } for (int i = 0; i + 1 < nfeet; i++) { int dx = feet[i + 1].x - feet[i].x, dz = feet[i + 1].z - feet[i].z, d = root(dx * dx + dz * dz) + 1; if (s <= d || i + 2 == nfeet) { if (s > d) s = d; *x = feet[i].x + dx * s / d; *z = feet[i].z + dz * s / d; return; } s -= d; } }
static int angle(int dx, int dz) { int a = 0, best = -0x7fffffff; for (int s = 1024; s; s >>= 1) for (int k = -1; k <= 1; k++) { int t = a + k * s, v = dx * isin(t) + dz * icos(t); if (v > best) best = v, a = t; } return a & 4095; }
static int turn(int from, int to, int most) { int d = ((to - from + 2048) & 4095) - 2048; return (from + clamp(d, -most, most)) & 4095; }
static void put_on_line(Actor *a, int s) { int x0, z0, x1, z1; on_line(s - 60, &x0, &z0); on_line(s + 110 > length ? length : s + 110, &x1, &z1); on_line(s, &a->at.x, &a->at.z); a->at.y = 0; if (s < length - 4) a->yaw = angle(x1 - x0, z1 - z0); }
// steps you hear: twice per walk cycle, on the frame the foot lands
static void steps(Actor *a, int fx, int vol) { static int before; int f = act_frames(a), p = (a->t * 15 / 60 % f) * 2 / f; if (p != before) { before = p; int x, y; V3 v = a->at; project(&v, &x, &y); snd_fx(fx, vol, clamp((x - 160) / 3, -50, 50)); } }
#define WALK (S(1) ? 512 * 95 / 100 : 0)
static int walk_to(int t0, int from, int to, int t, int clip, int stand, int fx) { int s = from + (t - t0) * WALK / 60; if (s >= to) { act(&vera, stand, 18); s = to; } else { act(&vera, t < t0 ? stand : clip, 14); if (t >= t0 && fx >= 0) steps(&vera, fx, fx == FX_STEP_RUG ? 127 : 112); } if (s < from) s = from; put_on_line(&vera, s); return s >= to; }

// a walk with stops: pairs of time (1/10 s of the scene) and place (1/1000 of the way). Her steps keep pace with the ground
typedef struct { int16_t at, to; } Step; static int pace = 256, came;       // came: how far she is outside (units, 0 = in the picture)
static int go(const Step *p, int n, int t, int clip, int stand, int fx) {
    int i = 0, s, move = 0; while (i + 1 < n && t >= p[i + 1].at * 6) i++; s = p[i].to * length / 1000; pace = 256;
    if (t >= p[0].at * 6 && i + 1 < n && p[i + 1].to > p[i].to) { int d = (p[i + 1].to - p[i].to) * length / 1000, dur = (p[i + 1].at - p[i].at) * 6; s += d * (t - p[i].at * 6) / dur; pace = clamp(d * 60 / dur * 256 / WALK, 90, 330); move = 1; }
    act(&vera, move ? clip : stand, 16); if (move && fx >= 0) steps(&vera, fx, (fx == FX_STEP_RUG ? 127 : 112) - (s < 0 ? clamp(-s / 16, 0, 50) : 0)); put_on_line(&vera, s); came = s < 0 ? -s : 0; return i + 1 == n;
}
#define GO(clip, stand, fx, ...) do { static const Step l[] = {__VA_ARGS__}; go(l, sizeof l / sizeof *l, t, clip, stand, fx); } while (0)
static int paced(int n) { static int rest; rest += n * pace; n = rest >> 8; rest &= 255; return n; }

// ---- the lamp in her hand: it hangs upright, sways, flickers
static int flicker(void) { return (isin(T * 97) + isin(T * 61 + 900) + isin(T * 23)) >> 9; }     // -24..24
static void hold_lamp(void) {
    static const int16_t g[3] = VERA_GRIP, f[3] = LAMP_FLAME; bone_point(&vera, VERA_GRIP_BONE, g, &lamp.at); lamp.yaw = vera.yaw + (isin(T * 40) >> 7); pose(&lamp); flame.x = lamp.at.x + f[0]; flame.y = lamp.at.y + f[1]; flame.z = lamp.at.z + f[2];
}
static void lamp_light(int level) { int k = clamp(level + flicker() * level / 700, 0, 160); lamp_level = k; li = sun_only; li.on = k > 3; li.at = flame; li.r = 255 * k >> 7; li.g = 165 * k >> 7; li.b = 84 * k >> 7; }
static V3 shaking(void) { V3 p = flame; p.x += (isin(T * 150) + isin(T * 71)) >> 11; p.z += isin(T * 113 + 500) >> 11; p.y += isin(T * 131) >> 11; return p; }

#define LAMP_ARM (1 << VERA_HAND_R | 1 << VERA_FARM_R)     // the arm at the lamp would throw an endless shadow
// ---- one picture of a room with people in it
enum { NO_LAMP = 1, NO_VERA = 2, JONAS = 4, JONAS_SHADOW = 8, NO_SHADOW = 16, LOOSE_LAMP = 32, BOX = 64, WARDROBE = 128, RED = 256, PAINT = 512, DOOR = 1024, DARKNESS = 2048 };     // RED: the light is not hers but what falls through the paint outside; PAINT: and one sees the window
static int red_level;
static int contact;         // a faint shade where her feet touch the floor, for scenes in which the dark circle has left her
static int wardrobe_open, door_open;    // 0: shut, 1024: at a right angle
static int dark_at, dark_soft = 300; static const int16_t DARK_FROM[3] = {M(2.0), M(-.4), M(-1)}, DARK_TO[3] = {M(8.4), M(11.4), M(11.5)};       // how far the darkness has come (the same distances as in tools/dark.py): hall seen from inside, hall, corridor
static void dark_come(int room, int units) { dark_at = ((units - DARK_FROM[room]) * 240 / (DARK_TO[room] - DARK_FROM[room]) + 8) * 16; }
static int shade_back;      // shadows only: the lamp hangs so close to her that her true shadow fills the wall. From a little nearer to us one can read it as a person
static int vera_fade = 128, jonas_fade = 128; static int blob_r = 170, blob_dark = 70, blob_x, blob_z, blob_own; static int dust = 60, flakes = 60;
static void box_of(Actor *a, int b[4]) { b[0] = b[1] = 999; b[2] = b[3] = -999; for (int i = 0; i < bones_of(a->m); i++) { int x, y, z = project(&a->pos[i], &x, &y); if (!z) continue; int r = 190 * shot->focal / z; if (x - r < b[0]) b[0] = x - r; if (y - r < b[1]) b[1] = y - r; if (x + r > b[2]) b[2] = x + r; if (y + r > b[3]) b[3] = y + r; } }
static void person(Actor *a, int slot) { int b[4]; box_of(a, b); V3 mid = {a->at.x, a->at.y - 400, a->at.z}; int d = depth_of(&mid); if (d < 60 || b[2] < 0 || b[0] > 319) return; behind(slot, d, b[0], b[1], b[2], b[3]); mask(0, 1); draw_actor(a, &li, a == &jonas ? jonas_fade : a == &vera ? vera_fade : 128); mask(0, 0); }
#ifdef PROF
#define LAP(k) do { int n_ = now(); dbg[16 + k] += (n_ - lap) & 0xffff; lap = n_; } while (0)
#else
#define LAP(k)
#endif
static void small_box(int x, int y, int z) {        // the music box as it stands on the nursery table: too small there to need its texture
    static const int8_t F[3][4][3] = {{{-1, 1, -1}, {1, 1, -1}, {-1, 1, 1}, {1, 1, 1}}, {{-1, 1, -1}, {1, 1, -1}, {-1, 0, -1}, {1, 0, -1}}, {{-1, 1, 1}, {-1, 1, -1}, {-1, 0, 1}, {-1, 0, -1}}}; static const uint8_t C[3][3] = {{150, 44, 34}, {118, 26, 22}, {84, 18, 18}};
    mode(0); for (int f = 0; f < 3; f++) { POLY_F4 *q = (POLY_F4 *)pp; setPolyF4(q); int k = 40 + lamp_level * 5 / 8; setRGB0(q, C[f][0] * k >> 7, C[f][1] * k >> 7, C[f][2] * k >> 7); int X[4], Y[4], ok = 1; for (int i = 0; i < 4; i++) { V3 p = {x + F[f][i][0] * M(.1), y - F[f][i][1] * M(.098), z + F[f][i][2] * M(.065)}; ok &= project(&p, &X[i], &Y[i]) > 0; } if (!ok) continue; setXY4(q, X[0], Y[0], X[1], Y[1], X[2], Y[2], X[3], Y[3]); add(q); }
}
// Doors that are part of the painted room. To open one, its place is covered with darkness, and a leaf is drawn that wears the picture of a shut one: its own, or (wardrobe) the one beside it
typedef struct { int16_t x, z, ax, az, ox, oz, wide, high, up, from_z, from_a, u; } Leaf;      // hinge, direction when shut, direction when open (1 or -1), size, height above the floor, where its picture lies: hinge and direction, left edge of the texture page
static const Leaf CLOSET_LEAF = {M(5.78), M(2.63), 0, -1, -1, 0, M(.728), M(2.11), M(.10), M(1.17), 1, 192}, ROOM_LEAF = {M(.0), M(2.18), 0, -1, 1, 0, M(.92), M(2.07), M(.025), M(2.18), -1, 0};
static V3 leaf_at(const Leaf *l, int angle, int along, int up) { V3 p = {l->x + ((l->ax * icos(angle) + l->ox * isin(angle)) * along >> 12), -l->up - up, l->z + ((l->az * icos(angle) + l->oz * isin(angle)) * along >> 12)}; return p; }
static void leaf(const Leaf *l, int open, int red) {
    enum { U = 3, V = 6 }; int X[4], Y[4]; V3 p; if (open <= 0) return;
    for (int i = 0; i < 4; i++) { p = leaf_at(l, 0, i & 1 ? l->wide : 0, i & 2 ? 0 : l->high); if (!project(&p, &X[i], &Y[i])) return; }
    mode(0); POLY_F4 *h = (POLY_F4 *)pp; setPolyF4(h); setRGB0(h, 3, 0, 0); setXY4(h, X[0], Y[0], X[1], Y[1], X[2], Y[2], X[3], Y[3]); add(h);
    int slot[4] = {3}, c[4] = {moon_level}, n = 1 + (red > 0 ? light_layers(red, slot + 1, c + 1) : 0); for (int k = 0; k < n; k++) c[k] = clamp(c[k] * (150 - open / 16) >> 7, 0, 255);
    for (int k = 0; k < n; k++) for (int v = 0; v < V; v++) for (int u = 0; u < U; u++) {
        int u0[4], v0[4]; for (int i = 0; i < 4; i++) { int a = l->wide * (u + (i & 1)) / U, b = l->high * (V - v - (i >> 1)) / V; p = leaf_at(l, open, a, b); project(&p, &X[i], &Y[i]); p.x = l->x; p.y = -l->up - b; p.z = l->from_z + l->from_a * a; project(&p, &u0[i], &v0[i]); u0[i] = clamp(u0[i] - l->u, 0, 255); }
        POLY_FT4 *q = (POLY_FT4 *)pp; setPolyFT4(q); setRGB0(q, c[k], c[k], c[k]); setSemiTrans(q, k > 0); setXY4(q, X[0], Y[0], X[1], Y[1], X[2], Y[2], X[3], Y[3]); setUV4(q, u0[0], v0[0], u0[1], v0[1], u0[2], v0[2], u0[3], v0[3]); setTPage(q, 2, 1, SX[slot[k]] + l->u, SY[slot[k]]); add(q);
    }
}
static int jonas_shade = 256;       // his shadow without a body, 0..256
static void room(int what) {
    int lap = now(); (void)lap;
    int show_lamp = !(what & NO_LAMP); light_run(); LAP(0); int mix = what & RED ? red_level : lamp_level; light_lamp(mix); V3 L = shaking(); L.x += view.m[2][0] * -shade_back >> 12; L.z += view.m[2][2] * -shade_back >> 12; int cast = mix > 8 && !(what & NO_SHADOW); if (what & RED) L.x = vera.at.x + li.sun[0] * 3 / 2, L.y = li.sun[1] * 3 / 2, L.z = vera.at.z + li.sun[2] * 3 / 2;      // twelve meters toward the window: as good as a sun
    if (blob_dark || cast) { receivers_only(0, 0, 320, 240); LAP(1); if (cast && !(what & NO_VERA)) draw_shadow(&vera, &L, what & RED ? (shot == (Shot *)at[H1R] ? -650 : 0) : 26, what & RED ? 0 : LAMP_ARM, 256); if (cast && what & JONAS_SHADOW) draw_shadow(&jonas, &L, 0, 0, jonas_shade); }
    light_moon(moon_level); if (what & PAINT) paint_draw(128); if (blob_dark && (blob_own || !(what & NO_VERA))) { receivers_only(0, 0, 320, 240); mask(0, 1); draw_blob(blob_own ? blob_x : vera.at.x, blob_own ? blob_z : vera.at.z, blob_r, blob_dark, T); mask(0, 0); }
    if (contact && !(what & NO_VERA)) { receivers_only(0, 0, 320, 240); mask(0, 1); draw_blob(vera.at.x, vera.at.z, M(.36), contact, 0); mask(0, 0); }
    if (what & DOOR) leaf(&ROOM_LEAF, door_open, red_level); if (what & WARDROBE) leaf(&CLOSET_LEAF, wardrobe_open, red_level);
    if (what & DARKNESS) { snow(dust, &flame, 0, 1); dark_draw(dark_at, dark_soft); }     // the darkness takes the dust too
    if (what & BOX) small_box(shot->top[0], shot->top[1], shot->top[2]);
    LAP(2); V3 v = {vera.at.x, -400, vera.at.z}, j = {jonas.at.x, -300, jonas.at.z}; int dv = depth_of(&v), dj = depth_of(&j), dl = depth_of(&lamp.at), near_lamp = dl < dv || what & (NO_VERA | LOOSE_LAMP);
    if (what & JONAS && dj >= dv) person(&jonas, 2); if (show_lamp && !near_lamp) { person(&lamp, 1); draw_flame(&flame, lamp_level * 3 / 2); } if (!(what & NO_VERA)) person(&vera, 1); if (what & JONAS && dj < dv) person(&jonas, 2); if (show_lamp && near_lamp) { person(&lamp, 1); draw_flame(&flame, lamp_level * 3 / 2); }
    LAP(3); if (flakes) snow(flakes, &flame, lamp_level > 8 ? lamp_level : 0, 0); else if (dust && !(what & DARKNESS)) snow(dust, &flame, lamp_level > 8 ? lamp_level : 0, 1); LAP(4);
}
static void enter(int f, int slot_wait) {        // a cut: unpack the first pictures of the new room before showing it
    have_now(f); tile(0, 0, 320, 240, 0, 0, 0, -1); shot_begin((Shot *)at[f]); if (shot->nf) line(); jonas.mixn = vera.mixn = 0; blob_own = contact = came = 0; (void)slot_wait;
}
static void settle(void) { for (int k = 0; k < 60 && !light_ready(); k++) { light_run(); light_upload(); } }
static void fade(int k) { if (k > 0) tile(0, 0, 320, 240, clamp(k, 0, 255), clamp(k, 0, 255), clamp(k, 0, 255), 2); }

// ---- words
typedef struct { int from, to; const char *a, *b; } Line;
static const Line LINES[] = {
    {S(5.6), S(8.8), "It came under my door.", 0},
    {S(17.0), S(18.9), "My brother's writing.", 0},
    {S(19.0), S(21), "Twenty years after he vanished.", 0},
    {S(21.8), S(25), "I went back to the house.", 0},
    {S(36.4), S(39), "Christmas Eve.", 0},
    {S(39.4), S(43.4), "We played until the candles burned low.", 0},
    {S(43.8), S(47.3), "He hid. I counted to a hundred.", 0},
    {S(51.4), S(56), "Jonas always hid too well.", 0},
    {S(64.6), S(69.6), "They searched the house with lamps till morning.", 0},
    {S(90.8), S(93), "His room.", 0},
    {S(95.4), S(98.6), "Mice, I told myself.", 0},
    {S(101.6), S(106.6), "They looked in every corner.", 0},
    {S(108.9), S(115.1), "JONAS'S MUSIC BOX", "It still knows the tune."},
    {S(116.4), S(120.6), "Every corner a lamp could reach.", 0},
    {S(133.6), S(137.2), "Seek me where no lamp will show.", 0},
    {S(137.4), S(140.3), "It is darkest under the lamp.", 0},
    {S(167.6), S(172), "Found you.", 0},
    {S(190.9), S(193), "There was a door here.", 0},
{0, 0, 0, 0}};
static void band(int y, int c) {        // the picture gets darker towards the bottom, so that words can be read on any room
    for (int k = 0; k < 2; k++) {
        mode(2); POLY_G4 *q = (POLY_G4 *)pp; int d = c * 3 / 4 * 0x10101; setPolyG4(q); setColor0(q, k ? d : 0); setColor1(q, k ? d : 0); setColor2(q, d); setColor3(q, d); setcode(q, 0x3a);
        if (k) setXY4(q, 0, y + 4, 320, y + 4, 0, 240, 320, 240); else setXY4(q, 0, y - 26, 320, y - 26, 0, y + 4, 320, y + 4); add(q);
    }
}
static void words(void) {
    for (const Line *l = LINES; l->a; l++) if (T >= l->from && T < l->to) {
        int n = (T - l->from) / 3, c = clamp((l->to - T) * 6, 0, 128), card = 0; static int said; int y = card ? 100 : l->b ? 196 : 206; const char *p = l->a; int len = 0; while (p[len]) len++;
        if (!card) band(y, c);
        text(160 - text_width(l->a) / 2, y, l->a, n, c); if (l->b) text(160 - text_width(l->b) / 2, y + (card ? 26 : 16), l->b, n - len, c * 3 / 4); if (n != said && n < len && p[n] != ' ') snd_fx(FX_TEXT, 112, 0); said = n;
    }
}
static void ask(int t) {        // Put out the lamp?   YES  NO
    if (t < 0 || t > S(5.5)) return; int yes = t >= S(3); band(184, clamp(t < S(5) ? t * 4 : (S(5.5) - t) * 4, 0, 128)); text(160 - text_width("Put out the lamp?") / 2, 188, "Put out the lamp?", t / 3, 128); if (t < S(1)) return; int blink = 90 + (isin(t * 60) >> 7); text(116, 208, "YES", 9, yes ? 128 : 60); text(184, 208, "NO", 9, yes ? 60 : 128);
    POLY_F3 *q; mode(1); q = (POLY_F3 *)pp; setPolyF3(q); setColor0(q, blink | blink << 8 | (blink / 2) << 16); int x = yes ? 104 : 172; setXY3(q, x, 211, x + 7, 215, x, 219); add(q);
   
}

// ---- scenes without a room: doors and the music box turn in black
static Shot stage = {.focal = 300}; static void on_stage(int file) { load_all(); shot = &stage; stage.eye[0] = stage.eye[1] = stage.eye[2] = 0; for (int i = 0; i < 9; i++) ((int16_t *)view.m)[i] = i % 4 ? 0 : 4096; view.t[0] = view.t[1] = view.t[2] = 0; gte_SetGeomScreen(300); if (sizes[file]) props_init(at[file], 768); prop.yaw = 0; prop.clip = prop.t = prop.mix = prop.mixn = 0; }
static void door(int which, int t, int len) {
    if (new_scene && at[PROPS]) props_colors(at[PROPS], which + 1);
    tile(0, 0, 320, 240, 0, 0, 0, -1); if (!models[4]) return; prop.m = models[3 + M_DOOR1 + which]; act(&prop, 0, 0); int open = t - S(0.9), k = clamp(open, 0, len - S(0.9)), n = act_frames(&prop); prop.t = clamp(k * n * 4 / (len - S(which ? 1.35 : 1.1)), 0, n * 4 - 5); prop.at.x = 0; prop.at.y = M(which ? 1.05 : 1.35); prop.at.z = M(which ? 3.3 : 4.4) - k * k * (which ? M(1.7) : M(2.6)) / ((len - S(0.9)) * (len - S(0.9))); prop.yaw = 2048 + (which ? 150 : -110) * (len - S(.6) - clamp(t, 0, len - S(.6))) / (len - S(.6));       // seen a little from the side at first; then we walk through
    pose(&prop);
    Light l = sun_only; l.on = 1; l.at.x = (which ? -M(.75) : M(.25)) + (isin(T * 50) >> 8); l.at.y = M(.2); l.at.z = prop.at.z - (which ? M(1.7) : M(1.1)); int f = (which ? 190 : 128) + flicker() / 4; l.r = clamp(255 * f >> 7, 0, 383); l.g = 165 * f >> 7; l.b = 84 * f >> 7; l.ar = 6; l.ag = 9; l.ab = 16; draw_prop(&prop, &l, 768); fade(255 - t * 8); fade((t - len + 24) * 11);
}
static void music_box(int t) {
    tile(0, 0, 320, 240, 0, 0, 0, -1); if (!models[3]) return; if (new_scene) props_colors(at[PROPS], 0); prop.m = models[3 + M_MUSICBOX]; if (t < 4) act_new(&prop, MUSICBOX_A_OPEN), prop.t = 0; else if (t > S(1.2) + 34 * 4) act(&prop, MUSICBOX_A_PLAY, 0); if (t > S(1.2)) act_tick(&prop, dt);
    prop.at.x = 0; prop.at.y = 0; prop.at.z = M(.5); prop.yaw = 1500 + t * 5; { int u = prop.clip == MUSICBOX_A_OPEN && prop.t < 38 ? 1444 - prop.t * prop.t : 0; bone_sink(prop.m, 3, M(.036) * u / 1444); } pose(&prop);       // the dancers are taller than the box: their plate rises with the lid
    MATRIX old = view; int a = 290, c = icos(a), s = isin(a), h = M(.29); int16_t R[9] = {4096, 0, 0, 0, c, -s, 0, s, c}; for (int i = 0; i < 9; i++) ((int16_t *)view.m)[i] = R[i]; view.t[1] = c * h >> 12; view.t[2] = s * h >> 12;     // we look down on it from a little above
    Light l = sun_only; l.on = 1; l.at.x = -M(.45); l.at.y = -M(.5); l.at.z = M(.1); int f = 128 + flicker() / 4; l.r = 120 * f >> 7; l.g = 80 * f >> 7; l.b = 44 * f >> 7; l.ar = 12; l.ag = 14; l.ab = 24; draw_prop(&prop, &l, 768); view = old; fade(255 - t * 10); fade((t - S(8) + 24) * 11);
}

// ---- red light. From her chest back along the light to the window: is it glass or wall there, and what color is the paint right now? That much light falls on her
static int through(int along, int up, int a0, int a1, int b0, int b1, int left, int high, int shift) { return along < a0 || along > a1 || up < b0 || up > b1 ? 0 : paint_light((left < 0 ? -left - along : along - left) * 75 >> 10, (high - up) * 75 >> 10, shift); }
static void red_light(int where) {      // 0 hall, 1 corridor, 2 nursery
    static const int16_t D[4][3] = {{-3282, -2379, -595}, {1045, -1117, -3802}, {245, -2130, 3480}, {585, -2297, 3341}}; static int glow, way[3]; int x = vera.at.x, z = vera.at.z, up = M(1.1) - vera.at.y, v = 0, d = where;
    if (where == 0) { int g = x + M(.4), h = M(9.4) - z; if (x > M(6.1) && z < M(5.9) || x > M(7)) d = 3, v = through(x + h * 14 / 80, up + h * 55 / 80, M(7.75), M(9.15), M(2.75), M(5.4), M(7.3), M(6.2), 400); else v = through(z - g * 145 / 800, up + g * 58 / 80, M(2.55), M(4.15), M(.85), M(5.3), M(1.95), M(6), 0); }
    if (where == 1) { int g = z + M(2.3), a = x + g * 22 / 80, b = up + g * 235 / 800; for (int i = 0; i < 4; i++) v += through(a, b, M(1.35 - .62) + i * M(2.6), M(1.35 + .62) + i * M(2.6), M(.7), M(3.2), -M(10.9), M(3.6), 0); }
    if (where == 2) { int g = M(5.56) - z; v = through(x + g * 6 / 85, clamp(up + g * 52 / 85, 0, M(2.6)), M(2.38), M(4.42), M(.62), M(2.62), M(2.2), M(2.82), 0); }
    if (new_scene) glow = v; glow += (v - glow) / 4; li = sun_only; for (int i = 0; i < 3; i++) { if (new_scene) way[i] = D[d][i]; way[i] += (D[d][i] - way[i]) / 5; li.sun[i] = way[i]; } /* from one window's light into the other's her shadow swings round */ li.sr = 52 + glow * 3 / 2; li.sg = 5 + glow / 5; li.sb = 4 + glow / 10; li.ar = 58; li.ag = 9; li.ab = 12; if (where == 0) li.sr += 50, li.sg += 8, li.sb += 6, li.ar = 112, li.ag = 20, li.ab = 26;      /* in the hall the bright floor shines back at her */
    if (where == 2) li.sr += 46, li.sg += 8, li.sb += 6, li.ar = 116, li.ag = 20, li.ab = 20;      // the room is lit by the glow on door and wardrobe
    if (where == 1) li.sr = 84 + glow * 5 / 2, li.sg = 9 + glow / 2, li.sb = 7 + glow / 4;      // in the corridor the windows are on our side: it falls on her face
}
static void red_step(int t, int per) { paint_mix(t); light_step(t * 256 / per); if (new_scene) settle(); }      // t: the clock of the paint; per: ticks from one picture of its light to the next
// along corners (x, z) for d units. Returns which piece she is on, or the number of pieces when she has arrived
static int follow(const int *X, const int *Z, int n, int d) { for (int i = 0; i < n; i++) { int dx = X[i + 1] - X[i], dz = Z[i + 1] - Z[i], l = root(dx * dx + dz * dz) + 1; if (d < l) { vera.at.x = X[i] + dx * d / l; vera.at.z = Z[i] + dz * d / l; vera.yaw = turn(vera.yaw, angle(dx, dz), 130 * dt); return i; } d -= l; } vera.at.x = X[n]; vera.at.z = Z[n]; return n; }
static int sprint(int t) { return t < 18 ? t * t * M(3.4) / (36 * 60) : (t - 9) * M(3.4) / 60; }     // how far after t ticks

// ---- the scenes
enum { BLACK, NOTE_, OUTSIDE, DOOR1, HALL, WALL, DOOR2, DINING, CORRIDOR, NURSERY, ITEM, ABOVE, GLIDE, RUG, GOLDEN, SHADOW_, ALONE, NODOOR, FLEE, RUN1, RUN2, CLOSET_, RETURNING, WIND, DAYS_, END, SCENES };      // the four with _ play from the disc
static const int START[SCENES + 1] = {S(0), S(1), S(21), S(31), S(35.5), S(47.5), S(58), S(60.5), S(76), S(89.5), S(107.5), S(115.5), S(128), S(131), S(152.5), S(177), S(186.2), S(189.6), S(193.4), S(197.4), S(202), S(207), S(224.2), S(244), S(247), S(263.2), S(269)};
#define IS_FILM(s) ((s) == NOTE_ || (s) == SHADOW_ || (s) == CLOSET_ || (s) == DAYS_)
// what is read from the disc when. While a film plays the disc is busy: what comes after it must be here before
static void stock(int s) {
    switch (s) {
    case END: case BLACK: if (!at[EXT] || !at[RINGBUF]) NEED(RINGBUF, EXT); break;
    case DOOR1: NEED(H1, H2); break;
    case DOOR2: NEED(D1, C1, N1, N2); break;
    case ITEM: NEED(N2, H3, GOLD, H1R, H4R, RINGBUF, DARK, POUR); break;
    case GOLDEN: OVER(FIRST, GOLD, COUNT); break;
    case ALONE: OVER(GOLD, H1R, C1R, N1R); break;
    case RUN1: AFTER(N1R, RINGBUF, W1); break;
    }
}
static void red_room(int windows) { (void)windows; light_slots = 2; paint_field(at[POUR]); paint_begin(); dust_red = 1; dust = 80; red_level = 128; }
enum { HAND_IN = S(2.3), HAND_OUT = S(10.7) };      // corridor: from when to when he holds her hand
static void begin_scene(int s) {
    if (movie_busy() && !IS_FILM(s)) movie_close();
    sun_only = (Light){.sun = {-2300, -2900, -1700}, .sr = 26, .sg = 38, .sb = 66, .ar = 10, .ag = 13, .ab = 22}; blob_r = 170; blob_dark = 70; shade_back = 0; strength = 128; pace = 256; light_slice = s == RETURNING ? 0x1400 : s == GOLDEN ? 0xa00 : s == RUN2 ? 0x480 : 0x700; flakes = 0; dust = 70; moon_level = 118; light_slots = 3; dust_red = 0; red_level = 0; wardrobe_open = door_open = dark_at = 0;
    switch (s) {
    case BLACK: stock(s); film_open("\\NOTE.MOV;1"); break;
    case OUTSIDE: enter(EXT, 1); flakes = 220; act_new(&vera, VERA_A_WALK); break;
    case DOOR1: on_stage(PROPS); stock(s); break;
    case HALL: enter(H1, 1); flakes = 60; act_new(&vera, VERA_A_WALK); strength = 136; moon_level = 76; break;
    case WALL: enter(H2, 1); act_new(&vera, VERA_A_WALK); blob_r = 185; strength = 104; moon_level = 60; break;
    case DOOR2: on_stage(PROPS); stock(s); break;
    case DINING: enter(D1, 1); act_new(&vera, VERA_A_WALK); blob_r = 205; blob_dark = 90; strength = 116; moon_level = 70; break;
    case CORRIDOR: enter(C1, 1); act_new(&vera, VERA_A_WALK); act_new(&jonas, JONAS_A_WALK_HOLD); blob_r = 220; blob_dark = 100; shade_back = M(.55); strength = 92; moon_level = 100; break;
    case NURSERY: enter(N1, 1); act_new(&vera, VERA_A_WALK); blob_r = 235; blob_dark = 120; strength = 88; moon_level = 96; break;
    case ITEM: on_stage(PROPS); stock(s); break;
    case ABOVE: enter(N2, 1); act_new(&vera, VERA_A_IDLE); put_on_line(&vera, 0); vera.yaw = angle(feet[1].z - feet[0].z, feet[0].x - feet[1].x); blob_own = 1; blob_x = vera.at.x; blob_z = vera.at.z; blob_r = M(.5); blob_dark = 230; strength = 96; moon_level = 108; break;
    case GLIDE: enter(GOLD, 1); light_off(); blob_own = 1; blob_r = M(.55); blob_dark = 255; moon_level = 128; dust = 50; break;
    case RUG: enter(H3, 1); act_new(&vera, VERA_A_WALK); blob_own = 1; blob_x = shot->rug[0]; blob_z = shot->rug[1]; blob_r = M(.55); blob_dark = 255; strength = 108; moon_level = 84; break;
    case GOLDEN: enter(GOLD, 1); stock(s); act_new(&vera, VERA_A_NOLAMP_IDLE); act_new(&jonas, JONAS_A_STILL); jonas_fade = 0; blob_own = 1; blob_x = jonas.at.x = shot->rug[0]; blob_z = jonas.at.z = shot->rug[1]; blob_r = M(.6); blob_dark = 255; jonas.yaw = vera.yaw = angle(-view.m[2][2], view.m[2][0]); if (jonas.yaw > 2048) jonas.yaw -= 0;
        vera.at = jonas.at; vera.at.x -= isin(vera.yaw) * M(1.05) >> 12; vera.at.z -= icos(vera.yaw) * M(1.05) >> 12; jonas.yaw = (vera.yaw + 2048) & 4095; break;
    case ALONE: enter(H1R, 1); stock(s); red_room(1); contact = 130; act_new(&vera, VERA_A_NOLAMP_IDLE); blob_own = 1; blob_x = shot->rug[0]; blob_z = shot->rug[1]; blob_r = M(.6); blob_dark = 255; vera.yaw = angle(shot->rug[0] - vera.at.x, shot->rug[1] - vera.at.z); break;
    case NODOOR: enter(H4R, 1); red_room(1); dark_load(at[DARK]); contact = 130; blob_dark = 0; act_new(&vera, VERA_A_NOLAMP_IDLE); vera.at.x = M(.95); vera.at.z = M(5.85); vera.yaw = angle(-1, 0); break;
    case FLEE: enter(H1R, 1); red_room(1); dust = 24; dark_load(at[DARK] + 19200); contact = 130; act_new(&vera, VERA_A_RUN); vera.yaw = angle(3, 1); blob_own = 1; blob_x = shot->rug[0]; blob_z = shot->rug[1]; blob_dark = 255; break;
    case RUN1: enter(C1R, 1); stock(s); red_room(0); dark_load(at[DARK] + 38400); contact = 130; act_new(&vera, VERA_A_RUN); break;
    case RUN2: enter(N1R, 1); red_room(1); contact = 130; act_new(&vera, VERA_A_RUN); vera.yaw = 1024; door_open = 940; break;
    case RETURNING: enter(W1, 1); light_off(); dust_red = 1; blob_own = 1; blob_r = M(.45); blob_dark = 0; dust = 90; break;
    case WIND: film_open("\\DAYS.MOV;1"); break;
    case END: stock(s); break;
    }
    if (s != GOLDEN) vera_fade = jonas_fade = 128;
}
static void run_scene(int s, int t) {     // t: since the scene began
    int k;
    switch (s) {
    case WIND: case BLACK: tile(0, 0, 320, 240, 0, 0, 0, -1); break;
    case NOTE_: movie_play(t); fade(255 - t * 4); fade((t - S(19.5)) * 9); break;
    case SHADOW_: movie_play(t); break;
    case CLOSET_: movie_play(t); fade((t - S(16.8)) * 10); break;
    case DAYS_: movie_play(t); fade(255 - t * 4); fade((t - S(15.6)) * 10); break;
    case OUTSIDE: k = length - (S(9.7) - t) * WALK / 60; put_on_line(&vera, k); steps(&vera, FX_STEP_SNOW, 112); act_tick(&vera, dt); pose(&vera); hold_lamp(); light_at(&flame); lamp_light(128); room(NO_SHADOW); k = t - S(4.2); if (k > 0 && k < S(5)) title(0, 92, 40, clamp(k < S(4) ? k * 2 : (S(5) - k) * 3, 0, 128)); fade(255 - t * 5); fade((t - S(9.4)) * 8); break;
    case DOOR1: door(0, t, S(4.5)); break;
    case HALL: GO(VERA_A_WALK, VERA_A_IDLE, FX_STEP_WOOD, {0, -60}, {31, 480}, {58, 480}, {95, 1000}); goto lampwalk;      // she stops by the tree, then goes on to the edge of the rug
    case WALL: { static int yaw; GO(VERA_A_WALK, VERA_A_IDLE, FX_STEP_WOOD, {0, -60}, {54, 650}, {80, 650}, {107, 1000}); int ahead = vera.yaw; if (new_scene) yaw = ahead; vera.yaw = yaw = turn(yaw, t > S(5.1) && t < S(7.6) ? angle(-M(1), M(.45)) : ahead, 14 * dt); goto lampwalk; }     // she stops at his portrait; when she goes on, her shadow takes it
    case DOOR2: door(1, t, S(2.5)); break;
    case DINING: { static int yaw; GO(VERA_A_WALK, VERA_A_IDLE, FX_STEP_WOOD, {0, -190}, {43, 460}, {74, 460}, {134, 1000}); if (t < S(13.5)) yaw = vera.yaw; else vera.yaw = yaw = turn(yaw, 3700, 9 * dt); goto lampwalk; }     // she stands and listens; while she goes on, the heads turn; then she looks at the wall
    case CORRIDOR: GO(t > HAND_IN && t < HAND_OUT ? VERA_A_WALK_HOLD : VERA_A_WALK, VERA_A_IDLE, FX_STEP_WOOD, {0, -110}, {126, 1000}, {140, 1100}); goto lampwalk;      // the small shadow comes after the first window and is gone before the door; then the giggle
    case NURSERY: {
        static int yaw;
        GO(VERA_A_WALK, t > S(12.4) ? VERA_A_LOOK_DOWN : VERA_A_IDLE, FX_STEP_WOOD, {0, -420}, {26, 450}, {82, 450}, {110, 1000});
        if (new_scene) yaw=vera.yaw;
        if (t<S(3.6) && t>S(2.6)) vera.yaw=angle(1,1);
        vera.yaw=yaw=turn(yaw,t>S(3.6)&&t<S(7.4)?angle(M(5.78)-vera.at.x,M(1.9)-vera.at.z):vera.yaw,10*dt);
        goto lampwalk; }
    case ITEM: music_box(t); break;
    case ABOVE:                                          // she steps aside, and the dark circle does not
        if (t > S(5.6)) { if (t > S(8.6)) { if (vera.clip == VERA_A_STEP_ASIDE) act_from(&vera, VERA_A_LOOK_DOWN, 24); } else if (t > S(6.7)) act(&vera, VERA_A_STEP_ASIDE, 12); else act(&vera, VERA_A_LOOK_DOWN, 30); }
        blob_r = M(.5) + (t > S(6.7) ? clamp((t - S(6.7)) / 3, 0, 40) : 0); if (t > S(10.4)) { k = t - S(10.4); blob_x = feet[0].x - (k * k >> 4); blob_z = feet[0].z - (k * k >> 6); } goto lampwalk;
    case GLIDE: {                                        // down in the hall, in the moonlight. It comes down the stairs and lies down on the rug
        static const V3 A = {M(8.0), 0, M(4.7)}; int f = clamp((t - 14) * 4096 / S(2.1), 0, 4096); f = (long)f * f / 4096 * (3 * 4096 - 2 * f) / 4096 / 1; f = clamp(f, 0, 4096); blob_x = A.x + ((shot->rug[0] - A.x) * (f >> 2) >> 10); blob_z = A.z + ((shot->rug[1] - A.z) * (f >> 2) >> 10) - (isin(f / 2) * M(.35) >> 12); lamp_level = 0; li = sun_only; room(NO_LAMP | NO_VERA | NO_SHADOW); fade(180 - t * 12); break; }
    case RUG: walk_to(0, -M(.5), length - M(1.0), t, VERA_A_WALK, VERA_A_IDLE, FX_STEP_RUG); if (t > S(4.6)) act(&vera, VERA_A_LOOK_DOWN, 30); if (t >= S(15.4) - BREATH && vera.clip != VERA_A_BLOW) act(&vera, VERA_A_BLOW, 16), vera.t = LIFT * 4;       // up to the edge, not into it
        act_tick(&vera, dt); pose(&vera); hold_lamp(); light_at(&flame); if (new_scene) settle(); k = t < S(15.4) ? 128 : clamp(128 - (t - S(15.4)) * 12, 0, 128); if (t > S(15.4) - 12 && t < S(15.4)) k += isin(t * 700) >> 7; lamp_light(k);
        if (t > S(15.4)) blob_r = M(.55) + clamp((t - S(15.4)) / 4, 0, 90), dust = 0; room(0); fade(200 - t * 12); ask(t - S(9.4)); break;
    case GOLDEN: {                                       // every candle he ever counted by
        enum { WALTZ = S(162.7) }; static int lit_; if (new_scene) lit_ = 0; while (lit_ < 12 && T >= SND_CANDLE_AT[lit_]) snd_fx(FX_CANDLE, 127, lit_ * 8 - 44), lit_++;      // each candle lights on its note
        int last = SND_CANDLE_AT[11] + 14, u = lit_ ? T - SND_CANDLE_AT[lit_ - 1] : 0; if (!lit_) light_step(0); else if (T < last) light_step(clamp((lit_ - 2) * 256 + clamp(u * 256 / 12, 0, 256), 0, 11 << 8));
        else if (T < WALTZ) { int v = (T - last) * 8 * 256 / (WALTZ - last), a = 11 + (v >> 8) * 2; light_pair(a, a + 2, v & 255, a < 25 ? a + 4 : 28); } else light_cycle(28, 12, (T - WALTZ) * 12 * 256 / 264);       // then walls, fire and chandelier; then the family dances, one round in four bars
        if (new_scene) settle(); int g = T - SND_CANDLE_AT[0]; lamp_level = lit_ ? clamp(g * 6, 0, 112) + (T > WALTZ ? snd_level() / 6 : 0) : 0; moon_level = clamp(118 - (T - S(154.5)) / 3, 0, 118); k = clamp(g / 5, 0, 110);
        li = sun_only; li.on = 0; li.sr = 26 + k; li.sg = 38 + k / 3; li.sb = clamp(66 - k / 2, 20, 66); li.ar = 10 + k * 5 / 8; li.ag = 13 + k * 3 / 8; li.ab = clamp(22 + k / 9, 0, 60); li.sun[0] = lerp(-2300, 2400, k, 110); li.sun[1] = -2400; li.sun[2] = -2100;
        k = t - S(9); jonas_fade = clamp(k * 2, 0, 128); blob_r = lerp(M(.6), M(.24), k, 90); blob_dark = lerp(255, 70, k, 90); act(&jonas, t > S(12) ? JONAS_A_HOLD : JONAS_A_STILL, 24); if (t > S(12)) act(&vera, t > S(13.5) ? VERA_A_KNEEL_HOLD : VERA_A_KNEEL_DOWN, 10);
        if (t > S(11) && t < S(12)) { int d = M(1.05) - (t - S(11)) * M(.5) / 60; vera.at.x = jonas.at.x - (isin(vera.yaw) * d >> 12); vera.at.z = jonas.at.z - (icos(vera.yaw) * d >> 12); } act_tick(&vera, dt); act_tick(&jonas, dt); pose(&vera); pose(&jonas); dust = 140; room(NO_LAMP | NO_SHADOW | (k > 0 ? JONAS : 0)); fade(140 - t * 6); if (t > S(22) && !movie_busy()) film_open("\\SHADOW.MOV;1"); break; }
    case ALONE: {                                        // the lights are out, the world outside is gone. She runs to the front door
        static int x0, z0; if (new_scene) x0 = vera.at.x, z0 = vera.at.z; lamp_level = 0; vera.at.y = 0; int X[2] = {x0, M(.95)}, Z[2] = {z0, M(5.85)}, go = t - S(.95);
        if (go > 0) { if (follow(X, Z, 1, sprint(go)) == 0) act(&vera, VERA_A_RUN, 6), steps(&vera, FX_RUN, 112); else act(&vera, VERA_A_NOLAMP_IDLE, 10), vera.yaw = turn(vera.yaw, angle(-1, 0), 130 * dt); } else if (t > S(.35)) act(&vera, VERA_A_STARTLE, 8);
        blob_r = M(.6) + t; act_tick(&vera, dt); pose(&vera); red_light(0); red_step(t, 45); room(NO_LAMP | RED | PAINT); fade((S(.5) - t) * 9); break; }
    case NODOOR: {                                       // wallpaper. He begins to count, and from the window side the room goes out
        static int x0, z0; if (new_scene) x0 = vera.at.x, z0 = vera.at.z; int go = t - S(3.0); vera.at.y = 0;
        if (go > 0) { const int X[2] = {x0, M(3.4)}, Z[2] = {z0, M(6.6)}; follow(X, Z, 1, sprint(go)); act(&vera, VERA_A_RUN, 6); steps(&vera, FX_RUN, 112); }
        else { if (t > S(2.1)) act(&vera, VERA_A_STARTLE, 8); if (t > S(1.5)) vera.yaw = turn(vera.yaw, angle(1, -4), 40 * dt); }
        k = clamp(t - S(.7), 0, S(4)); dark_come(0, M(2.0) + k * M(1.25) / 60); act_tick(&vera, dt); pose(&vera); red_light(0); li.ar = 84; li.ag = 14; li.ab = 18; red_step(t, 45); room(NO_LAMP | RED | PAINT | DARKNESS); break; }
    case FLEE: {                                         // away from it, round the dark circle and up the stairs, deeper into the house
        static const int X[7] = {M(1), M(2.9), M(6.25), M(6.4), M(7.4), M(8.2), M(8.2)}, Z[7] = {M(5.85), M(6.25), M(5.7), M(4.35), M(4.2), M(4.95), M(8.2)}; int d = M(1.6) + t * M(3) / 60, on = follow(X, Z, 6, d);
        vera.at.y = 0; if (on >= 5) { contact = 0; vera.at.z = M(4.95) + (vera.at.z - M(4.95)) * 3 / 4; vera.at.y = -(vera.at.z - M(4.9)) * 17 / 29; } if (new_scene) vera.yaw = angle(3, 0); act(&vera, VERA_A_RUN, 6); steps(&vera, FX_RUN, 112);
        dark_come(1, M(1.6) + t * M(2.3) / 60);      /* the darkness has its own clock: it grows without a stop, wherever she runs */ blob_r = M(1.05) + t; act_tick(&vera, dt); pose(&vera); red_light(0); red_step(t + S(3.4), 45); room(NO_LAMP | RED | PAINT | DARKNESS); fade((t - S(3.9)) * 40); vera.at.y = 0; break; }
    case RUN1: {                                         // along the corridor. Behind her one window after the other goes out
        k = -M(1.3) + t * M(3) / 60; act(&vera, VERA_A_RUN, 0); int over_ = k - length; put_on_line(&vera, k); if (over_ > 0) vera.at.x += over_; vera.yaw = 1024; steps(&vera, FX_RUN, 112); act_tick(&vera, dt); pose(&vera); lamp_level = 0; blob_dark = 0; blob_own = 1;
        dark_come(2, k < length + M(1.2) ? feet[0].x + k - M(1.2) : feet[0].x + length + (t - S(3.65)) * M(5) / 60); red_light(1); red_step(t, 45); room(NO_LAMP | (over_ > M(1.6) ? NO_VERA : 0) | RED | DARKNESS); fade(160 - t * 20); break; }
    case RUN2: {                                         // she throws the door shut behind her. The wardrobe opens. It takes her
        enum { IN = 6, TURN = 40, PUSH = 55, SHUT = 71, CREAK = S(2.5), PULL = S(4.35), SLAM = S(4.8), Y = M(1.72) }; int gone = t >= SLAM;
        lamp_level = 0; blob_own = 1; blob_dark = 0; vera.at.y = 0; vera_fade = 128;
        if (t < TURN) { k = clamp(t - IN, 0, 999); act(&vera, VERA_A_RUN, 0); vera.at.x = -M(.25) + k * M(3.1) / 60; vera.at.z = Y; vera.yaw = 1024; vera_fade = clamp(k * 11, 0, 128); steps(&vera, FX_RUN, 112); }
        else if (t < PULL) { k = clamp(t - TURN, 0, PUSH - TURN); vera.yaw = turn(vera.yaw, 3072, 135 * dt); if (t >= PUSH) act(&vera, VERA_A_SLAM, 6); int x = M(1.50) + k * M(.10) / (PUSH - TURN), u = clamp(t - PUSH, 0, SHUT - PUSH); vera.at.x = x - u * (x - M(.64)) / (SHUT - PUSH); vera.at.z = Y; }
        else { act(&vera, VERA_A_YANK, 4); k = t - PULL; int d = k * k * M(5.4) / ((SLAM - PULL) * (SLAM - PULL)); vera.at.x = M(.64) + d; vera.at.z = Y + d / 10; vera.at.y = -clamp(k * 6, 0, M(.14)); vera.yaw = 3072; if (vera.at.x > M(5.5)) vera_fade = clamp(128 - (vera.at.x - M(5.5)) / 3, 0, 128); }
        door_open = t < TURN ? 940 : t < PUSH ? lerp(940, 800, t - TURN, PUSH - TURN) : lerp(800, 0, (t - PUSH) * (t - PUSH), (SHUT - PUSH) * (SHUT - PUSH)); if (t >= SHUT && t < SHUT + 10) door_open = (SHUT + 10 - t) * 3 & 31;
        k = clamp((t - CREAK) * 256 / S(1.5), 0, 256); wardrobe_open = 1130 * (k * k * (768 - 2 * k) >> 16) >> 8; if (gone) wardrobe_open = clamp(1130 - (t - SLAM) * 190, 0, 1130);
        if (t > S(3.4) && !movie_busy()) film_open("\\CLOSET.MOV;1");
        act_tick(&vera, dt); pose(&vera); contact = gone || vera.at.y < 0 ? 0 : vera_fade; red_light(2); red_step(t, 30); room(NO_LAMP | (gone ? NO_VERA : 0) | RED | WARDROBE | DOOR | PAINT); fade(200 - t * 16); break; }
    case RETURNING: {                                       // a lamp comes in, and nobody carries it
        P4 *n = (P4 *)((uint8_t *)shot + shot->o_node); int g = T - S(234), last = shot->nn - 1, D = shot->door << 8, O = D + (3 << 8), p = g < S(2) ? g * (D - 128) / S(2) : g < S(4) ? D - 128 + (g - S(2)) * (O - D + 128) / S(2) : O + (g - S(4)) * ((last << 8) - O) / S(4); p = clamp(p, 0, last << 8); /* light under the door, the door swings open, the lamp comes to us */ int i = p >> 8, f = p & 255, j = i < last ? i + 1 : i;
        flame.x = n[i].x + ((n[j].x - n[i].x) * f >> 8); flame.y = n[i].y + ((n[j].y - n[i].y) * f >> 8) + (isin(t * 45) >> 9); flame.z = n[i].z + ((n[j].z - n[i].z) * f >> 8); static const int16_t o[3] = LAMP_FLAME; lamp.at.x = flame.x - o[0]; lamp.at.y = flame.y - o[1]; lamp.at.z = flame.z - o[2]; lamp.yaw = isin(t * 45) >> 6; pose(&lamp);
        if (g > 0) light_step(p); else light_cycle(shot->nn, shot->spare, (T - START[RUN2]) % 960 * 256 / 120); red_level = clamp(-g * 2, 0, 128); if (new_scene) settle();       // the red light goes on wandering over the floor, and holds its breath as the lantern enters
        lamp_light(clamp(g * 2, 0, 128)); blob_x = flame.x; blob_z = flame.z; blob_dark = i > shot->door + 2 ? 255 : 0; moon_level = 104 + (isin(t * 26) >> 8); room(NO_VERA | NO_SHADOW | (g <= 0 ? RED : 0) | (i > shot->door ? LOOSE_LAMP : NO_LAMP)); fade(255 - t * 6); break; }
    case END: tile(0, 0, 320, 240, 0, 0, 0, -1); k = t - S(.4); if (k > 0 && k < S(4.2)) title(1, 60, 86, clamp(k < S(3.3) ? k * 2 : (S(4.2) - k) * 3, 0, 128)); break;      
    lampwalk: act_tick(&vera, paced(dt)); pose(&vera); hold_lamp(); light_at(&flame); if (new_scene) settle(); lamp_light(strength * (256 - clamp(came * 256 / M(1.7), 0, 200)) >> 8);
        k = 0; if (s == CORRIDOR && t > HAND_IN && t < HAND_OUT) { int f = clamp((t < S(6) ? t - HAND_IN : HAND_OUT - t) * 256 / S(1.6), 0, 256); jonas_shade = f * f * (768 - 2 * f) >> 16; int side = vera.yaw - 1024; jonas.at = vera.at; jonas.at.x += (isin(vera.yaw) * M(.55) + isin(side) * M(.5)) >> 12; jonas.at.z += (icos(vera.yaw) * M(.55) + icos(side) * M(.5)) >> 12; jonas.yaw = vera.yaw; jonas.t = vera.clip == VERA_A_WALK_HOLD ? vera.t : 0; pose(&jonas); k = JONAS_SHADOW; }      // hand in hand, both clips in step, but he goes a little ahead: he leads her
        if (s == NURSERY) k |= BOX; room(k); fade(200 - t * 12); break;
    }
}
// ---- START: the player walks through the hall
static int inside(int x, int z) { int16_t (*w)[2] = (void *)((uint8_t *)shot + shot->o_walk), (*b)[4] = (void *)((uint8_t *)shot + shot->o_blk); int in = 0; for (int i = 0, j = shot->nw - 1; i < shot->nw; j = i++) if ((w[i][1] > z) != (w[j][1] > z) && x < (w[j][0] - w[i][0]) * (z - w[i][1]) / (w[j][1] - w[i][1]) + w[i][0]) in ^= 1; for (int i = 0; i < shot->nb; i++) if (x > b[i][0] && x < b[i][2] && z > b[i][1] && z < b[i][3]) return 0; return in; }
static void free_begin(void) { snd_free(); if (movie_busy()) movie_close(); NEED(H1); load_all(); begin_scene(HALL); vera.at.x = feet[nfeet - 1].x; vera.at.z = feet[nfeet - 1].z; vera.yaw = 2048; act_new(&vera, VERA_A_IDLE); }
static void free_frame(void) {
    static int out, look; int dx = !!(pads & PAD_RIGHT) - !!(pads & PAD_LEFT), dz = !!(pads & PAD_UP) - !!(pads & PAD_DOWN);
    if (dx || dz) { int fx = view.m[2][0], fz = view.m[2][2], f = root(fx * fx + fz * fz) + 1; fx = fx * 4096 / f; fz = fz * 4096 / f; int wx = fx * dz + fz * dx, wz = fz * dz - fx * dx, y = angle(wx >> 6, wz >> 6); vera.yaw = turn(vera.yaw, y, 28 * dt); int st = WALK * dt / 60, x = vera.at.x + (isin(vera.yaw) * st >> 12), z = vera.at.z + (icos(vera.yaw) * st >> 12); if (inside(x, z)) vera.at.x = x, vera.at.z = z; else if (inside(x, vera.at.z)) vera.at.x = x; else if (inside(vera.at.x, z)) vera.at.z = z; act(&vera, VERA_A_WALK, 10); steps(&vera, FX_STEP_WOOD, 112); } else act(&vera, VERA_A_IDLE, 14);
    if (pressed & PAD_CIRCLE) { out ^= 1; if (out) snd_fx(FX_BLOW, 90, 0); } if (pressed & PAD_SELECT) look = (look + 1) % 2;      // circle: lamp, select: look inside
    static int level = 128; level += clamp((out ? 0 : 128) - level, -24, 6); act_tick(&vera, dt); pose(&vera); hold_lamp(); light_at(&flame); if (new_scene) settle(); lamp_light(level); flakes = 60; room(0); light_debug(look);
}
int film_now(void) { return T; }
// effects at fixed times: film time, effect, loudness (127: as mixed), place. Steps, letters and candles are played by the scenes themselves
static const struct { int16_t t, fx, vol, pan; } CUES[] = {
    {S(31.3), FX_LATCH, 127, 0}, {S(31.9), FX_OPEN, 127, 0}, {S(34.6), FX_CLOSE, 110, 0}, {S(36), FX_LAMP, 70, 0}, {S(45.3), FX_FLOOR, 90, 20}, {S(58.3), FX_LATCH, 110, 0}, {S(58.8), FX_OPEN, 100, 0}, {S(60.1), FX_CLOSE, 90, 0}, {S(72.3), FX_GLASS, 110, 0},
    {S(103.9), FX_FLOOR, 110, -20}, {S(143.4), FX_MOVE, 127, 0}, {S(145.4), FX_CHOOSE, 127, 0}, {S(145.6), FX_LAMP, 60, 0}, {S(146.4), FX_BLOW, 127, 0},
    {S(203.17), FX_SLAM, 112, -48}, {S(204.5), FX_OPEN, 92, 44}, {S(206.28), FX_SUCK, 127, 20}, {S(206.8), FX_SLAM, 110, 48}, {S(207), FX_THUD, 106, 0}, {S(235.2), FX_LATCH, 100, 0}, {S(236), FX_OPEN, 110, 0}, {S(241.6), FX_LAMP, 70, 0}};
static void cues(void) { static int before; if (T > before && T - before < 30) for (unsigned i = 0; i < sizeof CUES / sizeof *CUES; i++) if (CUES[i].t > before && CUES[i].t <= T) snd_fx(CUES[i].fx, CUES[i].vol, CUES[i].pan); before = T; }
static void uploads(void) { light_upload(); light_palettes(); paint_upload(); dark_upload(); }
void film_init(void) {
    void *c = load("\\CAST.DAT;1", pool); extern void *memcpy(void *, const void *, size_t); static uint8_t keep[CAST_ROOM] __attribute__((aligned(4))); memcpy(keep, c, file_size("\\CAST.DAT;1") < CAST_ROOM ? file_size("\\CAST.DAT;1") : CAST_ROOM); cast_init(keep); vera.m = models[M_VERA]; jonas.m = models[M_JONAS]; lamp.m = models[M_LAMP]; vera.clip = jonas.clip = lamp.clip = 0;
    if (file_size("\\SOUND.DAT;1")) { load("\\SOUND.DAT;1", pool); snd_init((uint32_t *)pool); } for (int i = 0; i < FILES; i++) sizes[i] = NAME[i] ? file_size(NAME[i]) : RING * 2048;
    props_stay(); stock(BLACK); load_all(); scene = -1; film0 = vbl - S(START_AT); frame_t = vbl;
#if START_AT
    int to = 0; for (int i = 0; i < SCENES; i++) if (S(START_AT) >= START[i]) to = i; on_stage(PROPS); for (int i = 1; i < to; i++) if (i != END) stock(i), load_all();      // tests: the same reading order as the film, only faster
    if (IS_FILM(to) && to != NOTE_) { const char *f = to == SHADOW_ ? "\\SHADOW.MOV;1" : to == CLOSET_ ? "\\CLOSET.MOV;1" : "\\DAYS.MOV;1"; film_open(f); }
    scene = -1; film0 = vbl - S(START_AT);
#endif
    snd_film(vbl - film0);
}
void film_frame(void) {
    int v = vbl; dt = clamp(v - frame_t, 1, 8); frame_t = v; T = v - film0; new_scene = 0; load_pump();
    if (pressed & PAD_START) { free_walk ^= 1; if (free_walk) { while (loading()) ; qn = 0; free_begin(); new_scene = 1; } else { while (loading()) ; qn = 0; for (int i = 0; i < PROPS; i++) at[i] = 0; scene = -1; film0 = vbl; T = 0; snd_film(0); } }
    if (free_walk) { T = v; free_frame(); gfx_flip(uploads); return; }
    if (T >= START[SCENES]) { film0 += START[SCENES]; T -= START[SCENES]; snd_film(T); }
    int s = 0; while (T >= START[s + 1]) s++; if (s != scene) { scene = s; new_scene = 1; begin_scene(s); }
    dbg[8] = scene; dbg[9] = T; dbg[10] = movie_late; if (at[COUNT] && !(qn && q[qi] == COUNT)) snd_count(at[COUNT], T); cues(); run_scene(s, T - START[s]); words(); gfx_flip(uploads);
}
