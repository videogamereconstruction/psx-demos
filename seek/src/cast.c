// Live models: bones, light from the lamp per corner, and real shadows
#include "seek.h"
#include <inline_c.h>
#define NEAR 40
typedef struct { int16_t hx, hy, hz, parent; uint16_t n, sn, pad[2]; } Bone; typedef struct { uint16_t a, b, c, dbl; uint8_t uv[6]; int8_t bias, pad; } Face; typedef struct { int16_t frames, fps, loop, pad; } Clip;
struct Model { int32_t nb, nv, nt, nsv, nst, na, r0, r1, bones, pos, nor, tri, spos, stri, anim[24]; };
#define PART(m, o) ((void *)((uint8_t *)(m) + (m)->o))
Model *models[8]; int bones_of(Model *m) { return m->nb; }  Light sun_only;

static void unlz(const uint8_t *s, uint8_t *d, int n) { uint8_t *e = d + n; while (d < e) { int c = *s++; if (c < 128) { c++; while (c--) *d++ = *s++; } else { int k = s[0] | s[1] << 8; s += 2; c -= 125; while (c--) *d = d[-k], d++; } } }
static int32_t *bundle(void *p, int n) { int32_t *h = p; for (int i = 0; i < n; i++) if (h[2 + i]) models[h == p ? i : i] = (Model *)((uint8_t *)p + h[2 + i]); return h; }
void cast_init(void *p) {
    int32_t *h = bundle(p, 3); RECT c = {CLUT_X, 240, 256, 1}, t = {PEOPLE_X, 0, 64, 256}; static uint8_t buf[32768] __attribute__((aligned(4))); LoadImage(&c, (uint32_t *)((uint8_t *)p + h[0])); DrawSync(0); unlz((uint8_t *)p + h[1], buf, 32768); LoadImage(&t, (uint32_t *)buf); DrawSync(0);
}
void props_init(void *p, int x) { int32_t *h = p; for (int i = 0; i < 3; i++) models[3 + i] = (Model *)((uint8_t *)p + h[2 + i]); RECT c = {CLUT_X, 241, 256, 1}, t = {x, 0, 128, 256}; DrawSync(0); LoadImage(&c, (uint32_t *)((uint8_t *)p + h[0])); DrawSync(0); LoadImage(&t, (uint32_t *)((uint8_t *)p + h[1])); DrawSync(0); }
void props_colors(void *p, int k) { RECT c = {CLUT_X, 241, 256, 1}; DrawSync(0); LoadImage(&c, (uint32_t *)((uint8_t *)p + ((int32_t *)p)[0] + 512 * k)); DrawSync(0); }      // 0 as painted, 1 the front door green, 2 the inner doors red

// ---- motion: two clips blended, bones chained from the hips outward
static Clip *clip_of(Model *m, int k) { return (Clip *)((uint8_t *)m + m->anim[k]); }
void act(Actor *a, int clip, int blend) { if (a->clip == clip) return;       // may be called on every picture: a move that is already running goes on
    a->adj[0] = a->adj[1] = 0; a->clip0 = a->clip; a->t0 = a->t; a->clip = clip; a->t = 0; a->mix = 0; a->mixn = blend; }
void act_new(Actor *a, int clip) { a->clip = -1; act(a, clip, 0); }           // from its beginning, for cuts
int act_frames(Actor *a) { return clip_of(a->m, a->clip)->frames; }
int act_done(Actor *a) { Clip *c = clip_of(a->m, a->clip); return !c->loop && a->t * c->fps / 60 >= (c->frames - 1) << 8 >> 8; }
void act_tick(Actor *a, int n) { a->t += n; a->t0 += n; if (a->mix < a->mixn) a->mix += n; }
static void sample(Model *m, int k, int t, int16_t (*q)[4], int16_t *root) {
    Clip *c = clip_of(m, k); int nb = m->nb, sz = 4 + nb * 4, f = t * c->fps * 256 / 60, i, j; const int16_t *d = (int16_t *)(c + 1); if (c->loop) { f %= c->frames << 8; i = f >> 8; j = i + 1 == c->frames ? 0 : i + 1; } else { if (f > (c->frames - 1) << 8) f = (c->frames - 1) << 8; i = f >> 8; j = i + 1 < c->frames ? i + 1 : i; } f &= 255;
    const int16_t *a = d + i * sz, *b = d + j * sz; for (int x = 0; x < 3; x++) root[x] = a[x] + ((b[x] - a[x]) * f >> 8); a += 4; b += 4;
    for (int x = 0; x < nb; x++, a += 4, b += 4) { int s = a[0] * b[0] + a[1] * b[1] + (a[2] * b[2] + a[3] * b[3]) < 0 ? -1 : 1; for (int y = 0; y < 4; y++) q[x][y] = a[y] + ((s * b[y] - a[y]) * f >> 8); }
}
void act_from(Actor *a, int clip, int blend) {      // the next clip starts where this one has carried the body
    static int16_t q[24][4]; int16_t r[3]; sample(a->m, a->clip, a->t, q, r); int c = icos(a->yaw), s = isin(a->yaw); act(a, clip, blend); a->adj[0] = r[0]; a->adj[1] = r[2]; a->at.x += (c * r[0] + s * r[2]) >> 12; a->at.z += (c * r[2] - s * r[0]) >> 12;
}
static void quat(const int16_t *q, int16_t m[3][3]) {   // also evens out the length after blending
    int w = q[0], x = q[1], y = q[2], z = q[3], n = (w * w + x * x + y * y + z * z) >> 12; if (n < 256) n = 256; int s = (2 << 24) / n;       // 2 / |q|^2
    int xs = x * s >> 12, ys = y * s >> 12, zs = z * s >> 12, wx = w * xs >> 12, wy = w * ys >> 12, wz = w * zs >> 12, xx = x * xs >> 12, xy = x * ys >> 12, xz = x * zs >> 12, yy = y * ys >> 12, yz = y * zs >> 12, zz = z * zs >> 12;
    m[0][0] = 4096 - yy - zz; m[0][1] = xy - wz; m[0][2] = xz + wy; m[1][0] = xy + wz; m[1][1] = 4096 - xx - zz; m[1][2] = yz - wx; m[2][0] = xz - wy; m[2][1] = yz + wx; m[2][2] = 4096 - xx - yy;
}
static void mul(const int16_t a[3][3], const int16_t b[3][3], int16_t o[3][3]) { for (int j = 0; j < 3; j++) { int x = b[0][j], y = b[1][j], z = b[2][j]; for (int i = 0; i < 3; i++) o[i][j] = (a[i][0] * x + a[i][1] * y + a[i][2] * z) >> 12; } }
void bone_sink(Model *m, int bone, int by) { static Model *was; static int rest; Bone *b = (Bone *)PART(m, bones) + bone; if (was != m) was = m, rest = b->hy; b->hy = rest + by; }      // y points down
void pose(Actor *a) {
    static int16_t q[24][4], q0[24][4]; int16_t r[3], r0[3], l[3][3]; Model *m = a->m; Bone *b = PART(m, bones); if (m->na) sample(m, a->clip, a->t, q, r); else for (int i = 0; i < 24; i++) q[i][0] = 4096, q[i][1] = q[i][2] = q[i][3] = r[0] = r[1] = r[2] = 0;
    if (a->mix < a->mixn) { int f = a->mix * 256 / a->mixn; f = f * f * (768 - 2 * f) >> 16; sample(m, a->clip0, a->t0, q0, r0); r0[0] -= a->adj[0]; r0[2] -= a->adj[1]; for (int i = 0; i < 3; i++) r[i] = r0[i] + ((r[i] - r0[i]) * f >> 8); for (int i = 0; i < m->nb; i++) { int s = q[i][0] * q0[i][0] + q[i][1] * q0[i][1] + q[i][2] * q0[i][2] + q[i][3] * q0[i][3] < 0 ? -1 : 1; for (int k = 0; k < 4; k++) q[i][k] = q0[i][k] + ((s * q[i][k] - q0[i][k]) * f >> 8); } }
    int c = icos(a->yaw), s = isin(a->yaw); int16_t Y[3][3] = {{c, 0, s}, {0, 4096, 0}, {-s, 0, c}};     // yaw 0 looks into the picture (z), positive turns to the right
    for (int i = 0; i < m->nb; i++) {
        quat(q[i], l); int p = b[i].parent; const int16_t (*R)[3] = p < 0 ? Y : a->rot[p]; int x = b[i].hx, y = b[i].hy, z = b[i].hz; if (p < 0) x += r[0], y += r[1], z += r[2]; V3 *o = p < 0 ? &a->at : &a->pos[p];
        a->pos[i].x = o->x + ((R[0][0] * x + R[0][1] * y + R[0][2] * z) >> 12); a->pos[i].y = o->y + ((R[1][0] * x + R[1][1] * y + R[1][2] * z) >> 12); a->pos[i].z = o->z + ((R[2][0] * x + R[2][1] * y + R[2][2] * z) >> 12); mul(R, l, a->rot[i]);
    }
}
void bone_point(Actor *a, int b, const int16_t *p, V3 *o) { int16_t (*R)[3] = a->rot[b]; o->x = a->pos[b].x + ((R[0][0] * p[0] + R[0][1] * p[1] + R[0][2] * p[2]) >> 12); o->y = a->pos[b].y + ((R[1][0] * p[0] + R[1][1] * p[1] + R[1][2] * p[2]) >> 12); o->z = a->pos[b].z + ((R[2][0] * p[0] + R[2][1] * p[1] + R[2][2] * p[2]) >> 12); }

// ---- drawing: every bone turns, projects and lights its own corners on the geometry chip, three at a time
static DVECTOR sxy[720]; static int32_t sz[720]; static CVECTOR rgb[720];
static void light_bone(Actor *a, int i, const Light *l) {
    MATRIX L, C; int dir[2][3], k[2][3], bk[3] = {l->ar, l->ag, l->ab}; V3 *p = &a->pos[i]; int dx = l->at.x - p->x, dy = l->at.y - p->y, dz = l->at.z - p->z; for (int c = 0; c < 3; c++) k[0][c] = 0, dir[0][c] = 0;
    if (l->on) { int d2 = (dx * dx + dy * dy + dz * dz) >> 8, d = SquareRoot0(dx * dx + dy * dy + dz * dz) + 1, I = 65536 * 4 / (d2 / 4 + 64); I = I > 1700 ? 1700 : I;       // falls off with the square of the distance, half a meter = 1024
        dir[0][0] = dx * 4096 / d; dir[0][1] = dy * 4096 / d; dir[0][2] = dz * 4096 / d; k[0][0] = l->r * I >> 6; k[0][1] = l->g * I >> 6; k[0][2] = l->b * I >> 6; bk[0] += l->r * I >> 12; bk[1] += l->g * I >> 12; bk[2] += l->b * I >> 12; }
    for (int c = 0; c < 3; c++) dir[1][c] = l->sun[c]; k[1][0] = l->sr * 16; k[1][1] = l->sg * 16; k[1][2] = l->sb * 16; int16_t (*R)[3] = a->rot[i];
    for (int r = 0; r < 2; r++) for (int c = 0; c < 3; c++) L.m[r][c] = (R[0][c] * dir[r][0] + R[1][c] * dir[r][1] + R[2][c] * dir[r][2]) >> 12; for (int c = 0; c < 3; c++) { L.m[2][c] = 0; C.m[c][0] = clamp(k[0][c], 0, 32000); C.m[c][1] = clamp(k[1][c], 0, 32000); C.m[c][2] = 0; }
    gte_SetLightMatrix(&L); gte_SetColorMatrix(&C); gte_SetBackColor(clamp(bk[0], 0, 255), clamp(bk[1], 0, 255), clamp(bk[2], 0, 255));
}
static int near_, far_; static int corners(Actor *a, const Light *l) {
    Model *m = a->m; Bone *b = PART(m, bones); SVECTOR *v = PART(m, pos), *n = PART(m, nor); int k = 0; near_ = 0x7fffffff; far_ = 0; CVECTOR white = {128, 128, 128, 0}; gte_ldrgb(&white);
    for (int i = 0; i < m->nb; i++) {
        if (!b[i].n) continue; MATRIX M; mul((const int16_t (*)[3])view.m, a->rot[i], M.m); V3 *p = &a->pos[i]; for (int c = 0; c < 3; c++) M.t[c] = ((view.m[c][0] * p->x + view.m[c][1] * p->y + view.m[c][2] * p->z) >> 12) + view.t[c];
        if (M.t[2] < near_) near_ = M.t[2]; if (M.t[2] > far_) far_ = M.t[2]; gte_SetRotMatrix(&M); gte_SetTransMatrix(&M); light_bone(a, i, l);
        for (int e = b[i].n; e > 0; e -= 3, v += 3, n += 3, k += 3) {
            gte_ldv3(v, v + 1, v + 2); gte_rtpt(); if (e >= 3) { gte_stsxy3(&sxy[k], &sxy[k + 1], &sxy[k + 2]); gte_stsz3(&sz[k], &sz[k + 1], &sz[k + 2]); gte_ldv3(n, n + 1, n + 2); gte_nct(); gte_strgb3(&rgb[k], &rgb[k + 1], &rgb[k + 2]); }
            else { DVECTOR s[3]; int32_t z[3]; CVECTOR c[3]; gte_stsxy3(&s[0], &s[1], &s[2]); gte_stsz3(&z[0], &z[1], &z[2]); gte_ldv3(n, n + 1, n + 2); gte_nct(); gte_strgb3(&c[0], &c[1], &c[2]); for (int j = 0; j < e; j++) sxy[k + j] = s[j], sz[k + j] = z[j], rgb[k + j] = c[j]; v += e - 3; n += e - 3; k += e - 3; }
        }
    } return near_ > NEAR;
}
static void faces(Actor *a, int tpage, int clut, int semi) {
    Model *m = a->m; Face *f = PART(m, tri); uint32_t *ot = pp; pp += 256; ClearOTagR(ot, 256); int z0 = near_ - 400, sh = 3; while ((far_ + 400 - z0) * 1 >> sh > 250) sh++; uint32_t *P = pp;
    for (int i = m->nt; i > 0; i--, f++) {
        DVECTOR *A = &sxy[f->a], *B = &sxy[f->b], *C = &sxy[f->c]; int k = (B->vx - A->vx) * (C->vy - A->vy) - (C->vx - A->vx) * (B->vy - A->vy); if (k >= 0 && !(f->dbl && k)) continue;
        POLY_GT3 *q = (POLY_GT3 *)P; setlen(q, 9); *(uint32_t *)&q->r0 = (*(uint32_t *)&rgb[f->a] & 0xffffff) | (semi ? 0x36000000 : 0x34000000); *(uint32_t *)&q->r1 = *(uint32_t *)&rgb[f->b]; *(uint32_t *)&q->r2 = *(uint32_t *)&rgb[f->c]; *(uint32_t *)&q->x0 = *(uint32_t *)A; *(uint32_t *)&q->x1 = *(uint32_t *)B; *(uint32_t *)&q->x2 = *(uint32_t *)C;
        *(uint16_t *)&q->u0 = *(uint16_t *)&f->uv[0]; *(uint16_t *)&q->u1 = *(uint16_t *)&f->uv[2]; *(uint16_t *)&q->u2 = *(uint16_t *)&f->uv[4]; q->clut = clut; q->tpage = tpage; int z = ((sz[f->a] + sz[f->b] + sz[f->c]) / 3 + f->bias - z0) >> sh; z = clamp(z, 1, 255); addPrim(ot + z, q); P += 10;
    } pp = P; add_ot(ot, 256);
}
void draw_actor(Actor *a, const Light *l, int fade) {
    if (!corners(a, l)) return; if (fade < 128) for (int i = 0; i < a->m->nv; i++) rgb[i].r = rgb[i].r * fade >> 7, rgb[i].g = rgb[i].g * fade >> 7, rgb[i].b = rgb[i].b * fade >> 7;
    faces(a, getTPage(1, 0, PEOPLE_X, 0), CLUT_PEOPLE, 0);
}
void draw_prop(Actor *a, const Light *l, int x) { if (corners(a, l)) faces(a, getTPage(1, 0, x, 0), CLUT_PROPS, 0); }

// ---- shadows: every corner of a simplified body is thrown from the lamp onto each floor or wall. The outlines are painted black over the lamp's light;
// the moonlit picture is added afterwards, so in the shadow one sees the house as it is now
#define NEAR_S 128
typedef struct { int x, y; } P2; typedef struct { int16_t x, y; } H2; typedef struct { P2 f; int16_t g, code, far, rim; } Sh; static Sh sh[96]; static DVECTOR ss[96]; static int32_t sd[96];
static P2 pa[16], pb[16]; static struct { int16_t n, rim, x[14], y[14], r[14]; } out_[200]; static int nout;
static __attribute__((noinline)) P2 *cut_line(P2 *p, int *n, int a, int b, int c) {       // keep the side where a x + b y + c >= 0 (a, b: 4096 = 1)
    P2 *o = p == pa ? pb : pa, *w = o, *q = p + *n - 1; int dq = (a * q->x + b * q->y >> 12) + c;
    for (int i = *n; i > 0; i--, q = p, p++) { int d = (a * p->x + b * p->y >> 12) + c; if ((d ^ dq) < 0) { int u = (dq << 11) / (dq - d); w->x = q->x + ((p->x - q->x) * u >> 11); w++->y = q->y + ((p->y - q->y) * u >> 11); } if (d >= 0) *w++ = *p; dq = d; } *n = w - o; return o;
}
static __attribute__((noinline)) int cut_big(int16_t *X, int16_t *Y, int16_t *R, int n, int g) {
    P2 *p = pa; for (int i = 0; i < n; i++) p[i].x = X[i], p[i].y = Y[i]; p = cut_line(p, &n, 4096, 0, 40); p = cut_line(p, &n, -4096, 0, 360); p = cut_line(p, &n, 0, 4096, 10); p = cut_line(p, &n, 0, -4096, 250); if (n > 14) return 0; for (int i = 0; i < n; i++) X[i] = p[i].x, Y[i] = p[i].y, R[i] = g; return n;
}
static int faces_lamp; static void keep(int n) {       // the graphics chip leaves out anything taller than 511 or wider than 1023 dots without a word: cut such pieces to the screen
    if (nout > 199) return; int16_t *X = out_[nout].x, *Y = out_[nout].y, *R = out_[nout].r; int x0 = X[0], x1 = x0, y0 = Y[0], y1 = y0, g = 0; for (int i = 0; i < n; i++) { if (X[i] < x0) x0 = X[i]; if (X[i] > x1) x1 = X[i]; if (Y[i] < y0) y0 = Y[i]; if (Y[i] > y1) y1 = Y[i]; g += R[i]; }
    if (x1 < -20 || x0 > 340 || y1 < 0 || y0 > 240) return;
    if (x1 - x0 > 980 || y1 - y0 > 500) { n = cut_big(X, Y, R, n, g / n); if (n < 3) return; }
    out_[nout].rim = faces_lamp; out_[nout++].n = n;
}
static __attribute__((noinline)) void slow(const Recv *r, const Sh *a, const Sh *b, const Sh *c, int code, const int *nl) {      // reaches over an edge of this wall, or behind us
    P2 *p = pa; int n = 3; p[0] = a->f; p[1] = b->f; p[2] = c->f; if (code & 1) p = cut_line(p, &n, 4096, 0, -r->b0); if (code & 2) p = cut_line(p, &n, -4096, 0, r->b1); if (code & 4) p = cut_line(p, &n, 0, 4096, -r->d0); if (code & 8) p = cut_line(p, &n, 0, -4096, r->d1); if (code & 16) p = cut_line(p, &n, nl[0], nl[1], nl[2]); if (n < 3 || n > 9 || nout > 199) return;
    SVECTOR v[3]; int16_t *V = &v[0].vx; int ax = r->axis, bx = (ax + 1) % 3, dx = (ax + 2) % 3, g = (a->rim + b->rim + c->rim) / 3;  for (int k = 0; k < 3; k++) V[k * 4 + ax] = r->k; DVECTOR s[12]; for (int i = 0; i < n; i += 3) { for (int e = 0; e < 3; e++) V[e * 4 + bx] = p[i + e].x, V[e * 4 + dx] = p[i + e].y; gte_ldv3(&v[0], &v[1], &v[2]); gte_rtpt(); gte_stsxy3(&s[i], &s[i + 1], &s[i + 2]); }
    for (int i = 0; i < n; i++) out_[nout].x[i] = s[i].vx, out_[nout].y[i] = s[i].vy, out_[nout].r[i] = g; keep(n);
}
void draw_shadow(Actor *a, const V3 *lamp, int soft, int without, int full) {      // full: 256 black, less: the shadow is only coming or going and takes away a part of the lamp's light, in the color of that light.
        // soft < 0: the light is a large window. No core: four outlines at half strength each, one on the other at the feet, wide apart at the head.
    int window = soft < 0; if (window) soft = -soft;      // call after receivers_only(): dots of furniture are locked. Every dot painted locks itself, so nothing is darkened twice
    Model *m = a->m; Bone *b = PART(m, bones); P4 *sp = PART(m, spos); uint8_t (*st)[4] = PART(m, stri); static P4 w[96]; static uint8_t drop[96]; int n = 0; nout = 0;
    for (int i = 0; i < m->nb; i++) if (b[i].sn) { MATRIX M; for (int j = 0; j < 9; j++) ((int16_t *)M.m)[j] = ((int16_t *)a->rot[i])[j]; M.t[0] = a->pos[i].x; M.t[1] = a->pos[i].y; M.t[2] = a->pos[i].z; gte_SetRotMatrix(&M); gte_SetTransMatrix(&M); for (int k = b[i].sn; k > 0; k--, sp++, n++) { VECTOR o; gte_ldv0(sp); gte_rtv0tr(); gte_stlvnl(&o); drop[n] = without >> i & 1; w[n].x = o.vx; w[n].y = o.vy; w[n].z = o.vz; } }
    Recv *r = (Recv *)((uint8_t *)shot + shot->o_recv); gte_SetRotMatrix(&view); gte_SetTransMatrix(&view); int L[3] = {lamp->x, lamp->y, lamp->z}, F = shot->focal;
    for (int i = 0; i < shot->nr; i++, r++) {
        int ax = r->axis, bx = (ax + 1) % 3, dx = (ax + 2) % 3, D = r->k - L[ax], sg = D < 0 ? -1 : 1, all = 0xff, nfar = 0, Lb = L[bx], Ld = L[dx]; D *= sg; if (D < 20 || ((ax ? ax == 1 ? a->at.y : a->at.z : a->at.x) - L[ax]) * sg > D + 40) continue; /* the light is outside, behind this wall */ int h0 = D >> 4, nl[3] = {view.m[2][bx], view.m[2][dx], (view.m[2][ax] * r->k >> 12) + view.t[2] - NEAR_S}, b0 = r->b0, b1 = r->b1, d0 = r->d0, d1 = r->d1; Sh *q = sh;
        for (int k = 0; k < n; k++, q++) {
            int16_t *P = &w[k].x; int h = (P[ax] - L[ax]) * sg; q->far = 0; if (h < h0) h = h0, q->far = 1, nfar++; int t = (D << 12) / h; if (t < 4096) t = 4096; int x = q->f.x = Lb + ((P[bx] - Lb) * t >> 12), y = q->f.y = Ld + ((P[dx] - Ld) * t >> 12); q->g = (t - 4096) >> 6;
            int c = (x < b0) | (x > b1) << 1 | (y < d0) << 2 | (y > d1) << 3; if ((nl[0] * x + nl[1] * y >> 12) + nl[2] < 0) c |= 16; q->code = c; all &= c;
        }
        if (all || nfar == n) continue; SVECTOR v[3]; int16_t *V = &v[0].vx; for (int k = 0; k < 3; k++) V[k * 4 + ax] = r->k; q = sh;
        for (int k = 0; k < n; k += 3, q += 3) { for (int e = 0; e < 3; e++) V[e * 4 + bx] = clamp(q[e].f.x, -30000, 30000), V[e * 4 + dx] = clamp(q[e].f.y, -30000, 30000); gte_ldv3(&v[0], &v[1], &v[2]); gte_rtpt(); gte_stsxy3(&ss[k], &ss[k + 1], &ss[k + 2]); gte_stsz3(&sd[k], &sd[k + 1], &sd[k + 2]); }
        if (soft) for (int k = 0; k < n; k++) { int z = sd[k], g = sh[k].g; sh[k].rim = z < NEAR_S ? 12 : clamp((soft * g >> 6) * F / z, 0, 16); }
        uint8_t (*s)[4] = st; for (int k = m->nst; k > 0; k--, s++) {
            int ia = s[0][0], ib = s[0][1], ic = s[0][2]; if (drop[ia] | drop[ib] | drop[ic]) continue; Sh *A = sh + ia, *B = sh + ib, *C = sh + ic; if (A->code & B->code & C->code) continue; int f = A->far + B->far + C->far; if (f == 3) continue; faces_lamp = f || (((B->f.x - A->f.x) * (C->f.y - A->f.y) - (C->f.x - A->f.x) * (B->f.y - A->f.y) < 0) != (sg > 0));      // bodies are open below and where parts meet: the core needs both sides, the soft rim only the lit one
           
            int code = A->code | B->code | C->code; if (code) { slow(r, A, B, C, code, nl); continue; } if (nout > 199) break;
            int16_t *X = out_[nout].x, *Y = out_[nout].y, *R = out_[nout].r; X[0] = ss[ia].vx; Y[0] = ss[ia].vy; X[1] = ss[ib].vx; Y[1] = ss[ib].vy; X[2] = ss[ic].vx; Y[2] = ss[ic].vy; R[0] = A->rim; R[1] = B->rim; R[2] = C->rim; keep(3);
        }
    }
    if (window) {
        static const int8_t DX[4] = {-2, 0, 0, 2}, DY[4] = {0, -1, 1, 0}; mode(0); mask(0, 1);
        for (int j = 0; j < 4; j++) for (int i = 0; i < nout; i++) { int16_t *X = out_[i].x, *Y = out_[i].y, *R = out_[i].r; int k = out_[i].n, a = DX[j], b = DY[j]; for (int u = 1; u + 1 < k; u++) { uint32_t *p = pp; ((P_TAG *)p)->len = 4; p[1] = 0x22000000; int16_t *q = (int16_t *)(p + 2); q[0] = X[0] + (a * R[0] >> 1); q[1] = Y[0] + (b * R[0] >> 1); q[2] = X[u] + (a * R[u] >> 1); q[3] = Y[u] + (b * R[u] >> 1); q[4] = X[u + 1] + (a * R[u + 1] >> 1); q[5] = Y[u + 1] + (b * R[u + 1] >> 1); add(p); } }
        mask(0, 0); return;
    }
    if (full <= 0) return; int part = full < 256, d = full * 176 >> 8; mode(part ? 2 : 0); mask(1, 1); for (int j = 0; j < (soft && !part ? 3 : 1); j++) {     // the core, then the soft rim: the same outlines from both sides of the flame at half strength
        int c = part ? 0x22000000 | d | (d * 3 / 4) << 8 | (d * 27 >> 6) << 16 : j ? 0x22000000 : 0x20000000, e = j == 1 ? 1 : j == 2 ? -1 : 0; for (int i = 0; i < nout; i++) { if (j && !out_[i].rim) continue; int16_t *X = out_[i].x, *Y = out_[i].y, *R = out_[i].r; int k = out_[i].n; for (int u = 1; u + 1 < k; u++) { uint32_t *p = pp; ((P_TAG *)p)->len = 4; p[1] = c; ((int16_t *)p)[4] = X[0] + e * R[0]; ((int16_t *)p)[5] = Y[0]; ((int16_t *)p)[6] = X[u] + e * R[u]; ((int16_t *)p)[7] = Y[u]; ((int16_t *)p)[8] = X[u + 1] + e * R[u + 1]; ((int16_t *)p)[9] = Y[u + 1]; add(p); } }
    } mask(0, 0);
}
// ---- small things drawn on the picture
static void fan(const P2 *c, const P2 *p, int n, int in, int out, int abr, int closed) { mode(abr); for (int i = 0; i < n - !closed; i++) { const P2 *a = p + i, *b = p + (i + 1) % n; POLY_G3 *q = (POLY_G3 *)pp; setPolyG3(q); setColor0(q, in); setColor1(q, out); setColor2(q, out); setcode(q, 0x32); setXY3(q, c->x, c->y, a->x, a->y, b->x, b->y); add(q); } }
void draw_glow(int x, int y, int r, int cr, int cg, int cb) { P2 c = {x, y}, p[16]; for (int i = 0; i < 16; i++) p[i].x = x + (r * icos(i * 256) >> 12), p[i].y = y + (r * isin(i * 256) >> 12); fan(&c, p, 16, cr | cg << 8 | cb << 16, 0, 1, 1); }
void draw_blob(int x, int z, int r, int dark, int phase) {      // the dark circle under somebody's feet: light is taken away from the floor
    P2 c, in[20], out[20]; V3 p = {x, -4, z}; if (!project(&p, &c.x, &c.y)) return;
    for (int i = 0; i < 20; i++) { int a = i * 4096 / 20, w = r + (r * (isin(a * 3 + phase * 7) + isin(a * 5 - phase * 11)) >> 16); V3 q = {x + (w * icos(a) >> 12), -4, z + (w * isin(a) >> 12)}, k = {x + (w * icos(a) * 5 >> 15), -4, z + (w * isin(a) * 5 >> 15)}; if (!project(&q, &out[i].x, &out[i].y) || !project(&k, &in[i].x, &in[i].y)) return; }
    int d = clamp(dark, 0, 255) * 0x10101; mode(2); for (int i = 0; i < 20; i++) { int j = (i + 1) % 20; POLY_F3 *f = (POLY_F3 *)pp; setPolyF3(f); setColor0(f, d); setcode(f, 0x22); setXY3(f, c.x, c.y, in[i].x, in[i].y, in[j].x, in[j].y); add(f); POLY_G4 *g = (POLY_G4 *)pp; setPolyG4(g); setColor0(g, d); setColor1(g, d); setColor2(g, 0); setColor3(g, 0); setcode(g, 0x3a); setXY4(g, in[i].x, in[i].y, in[j].x, in[j].y, out[i].x, out[i].y, out[j].x, out[j].y); add(g); }
}
void draw_flame(const V3 *p, int bright) {
    int x, y, z = project(p, &x, &y); if (z < 60 || bright < 4) return; int h = 40 * shot->focal / z, w = h / 5, f = rnd() % 5 - 2; if (w < 1) w = 1; if (h < 3) h = 3; int k = bright; mode(1);
    for (int j = 0; j < 2; j++) { int W = j ? w : w * 2, T = j ? h * 2 / 3 : h; POLY_G4 *q = (POLY_G4 *)pp; setPolyG4(q); setcode(q, 0x3a); setColor0(q, 0); setColor1(q, j ? k | k << 8 | (k * 3 / 4) << 16 : k | (k / 2) << 8); setColor2(q, j ? k | k << 8 | (k * 3 / 4) << 16 : k | (k / 2) << 8); setColor3(q, 0); setXY4(q, x + f * h / 24, y - T, x - W, y, x + W, y, x, y + T / 3); add(q); }
    draw_glow(x, y - h / 4, 150 * shot->focal / z + 6, k * 3 / 5, k / 3, k / 9); draw_glow(x, y - h / 4, 50 * shot->focal / z + 3, k * 3 / 4, k / 2, k / 4);
}
// snow (kind 0) and dust (1): cold in moonlight, gold where the lamp reaches
int dust_red;
void snow(int n, const V3 *lamp, int on, int kind) {
    static P4 f[220]; static int first = 1; if (first) { first = 0; for (int i = 0; i < 220; i++) f[i].x = rnd() & 4095, f[i].y = rnd() & 2047, f[i].z = rnd() & 4095, f[i].pad = rnd() & 63; } if (n > 220) n = 220;
    mode(1); V3 c = {shot->eye[0], shot->eye[1], shot->eye[2]}; int fx = view.m[2][0] / 2, fz = view.m[2][2] / 2; for (int i = 0; i < n; i++) {
        P4 *p = f + i; int s = 6 + (p->pad & 7); if (kind) p->y = (p->y + (s >> 3) * ((dbg[0] & 3) == 0)) & 2047, p->x = (p->x + (isin(dbg[0] * 8 + p->pad * 64) >> 11)) & 4095; else p->y = (p->y + s) & 2047, p->x = (p->x + 3 + (isin(dbg[0] * 20 + p->pad * 64) >> 10)) & 4095;
        V3 q = {c.x + fx + ((p->x - 2048 - (c.x + fx)) & 4095) - 2048, -2047 + p->y, c.z + fz + ((p->z - 2048 - (c.z + fz)) & 4095) - 2048}; int x, y, z = project(&q, &x, &y); if (z < 200 || x < 1 || x > 318 || y < 1 || y > 238) continue;
        int far = clamp((5200 - z) >> 5, 0, 90), r = far * 5 / 9, g = far * 7 / 9, b = far; if (kind) r = r / 3, g /= 3, b /= 3; if (dust_red) r = far * 3 / 2, g = far / 5, b = far / 12; if (on) { int dx = q.x - lamp->x, dy = q.y - lamp->y, dz = q.z - lamp->z, d = (dx * dx + dy * dy + dz * dz) >> 9; if (d < 2600) { int k = (2600 - d) * 230 / 2600 * on >> 7; r += k; g += k * 5 / 8; b += k / 4; } } if (r + g + b < 24) continue;
        TILE *t = (TILE *)pp; setTile(t); setcode(t, 0x62); setColor0(t, clamp(r, 0, 255) | clamp(g, 0, 255) << 8 | clamp(b, 0, 255) << 16); setXY0(t, x, y); int w = z < 900 && !kind ? 2 : 1; setWH(t, w, w); add(t); }
}
